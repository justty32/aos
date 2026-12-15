這檔是線 gpt-image-1215「三種 fsm」計畫的第 2 分檔：agent 本體一份，收圖（人給的與模型畫的）搬成一個附加功能 `image`、現在散在哪、ext 機制夠不夠、沒掛時的明確行為（已照審查 04 必修改過，`image-gen` 併進 `image`；檔名沒改，免得連結斷；只擬計畫，程式沒動）。

← [入口](../03-三個等級.md)

## 結論

- **能搬，不用加新種類的掛點。**現有的 ext 就是「一個名字＋在入口查 `has_ext`＋帶上／拿掉時各跑一個函式」（`goal`、`compact`、`tools-call` 都是這樣做的）。審查對過 `extdom.ExtList` 的 `on_add`、`on_rm_locked`、`notes` 與 `agentext.has_ext`，夠用。
- **只新增一個 agent 那一級的 ext：`image`**。帶了就收人給的圖，也收 llm 回的圖（審查必修 4：`image-gen` 不另開）。**能不能生圖由配哪一支 llm 決定**：`litellm-image` 不畫、`litellm-image-gen` 畫。這就是使用者說的「差別在範本」。
- **搬不乾淨的有一小段，留在本體**：圖進了 history 之後「跟著那一則走」的程式（約 25 行，散在 5 個檔），都是「有 `media` 才動作」，沒有圖時走過去不做事。
- 代價：現在跑著的 agent 換版後預設沒有 `image`，**由窗口在換版時替它們帶上**（見最後一節），不交給使用者。

## 收圖的程式現在散在哪

| 在哪 | 做什麼 | 分法 |
|---|---|---|
| `agentcalls.py` 106～114 | `say`／`ask` 的 `--image`，叫 `media_take` | **入口** |
| `agenthist.py` 70 | `history append --image`，叫 `media_take` | **入口** |
| `agent.py` 300～305（一次性 ask；`extl` 由 `apply_source` 從原始碼夾填好，第 74 行） | 一次性 `S agent ask --image`，叫 `media_take` | **入口**（看 S 的清單） |
| `agentmedia.py` 整檔 202 行（fsm-fix 加了 `size_of`、`MEDIA_MAX_PIXELS`） | 查檔、量寬高、抄、保護、清 | 已經是自己的 mixin。三個入口都經過它的 `media_take`，**查 `image` 只寫在這一處，而且寫在查檔之前**（沒帶時不讀檔） |
| `agentround.py` 83～84、138 | 那句話進 history 時連 `media` 一起抄；`round` 帶 `media` | 跟著走，不查 |
| `agenttalk.py` | `say`／`ask` 把 `media` 往下傳，事件與 inbox 帶著 | 跟著走，不查 |
| `agenthist.py` 54、97 | `history ls` 印記號；`set` 拿掉圖 | 跟著走，不查 |
| `agent.py` 42、105、240 | 欄位初值、存檔時與起來時 `media_gc`（沒有 `agent/media/` 夾時不建夾） | 跟著走，不查 |

## 帶了 `image`

第62～66條全算，含 01 計畫改的「模型回的圖」那幾句（第15條加句、第63、64、66條）。做法照 01-計畫/03 與審查 02 必修 3、4、5：擴 `media_take`、先記用量再收圖、一次性 ask 印 llm 的原路徑。fsm-fix 加的收圖檢查（讀不出寬高、冒充格式、超過 2500 萬像素就擋）照留。

## 沒帶 `image`

| 遇到什麼 | 怎樣 |
|---|---|
| `say`／`ask --image`、`history append --image`、一次性 `ask --image` | 返回碼 2，什麼都不收，照現有 `ext_missing` 的句型（`CALLS` 加一筆）：`--image: this agent does not carry the extension image ("X agent ext ls" has no image; "X agent ext add image" takes it on); nothing done` |
| llm 回了圖（例如只 `llm set` 成 `litellm-image-gen`、清單沒有 `image`） | 字與工具呼叫照常，這一輪**不算失敗**（算失敗的話下一句會重送、再畫一次、再花一次額度）。圖不抄、不進 history。**不偷偷丟**：回答後面每張圖多一行 `[image png 998404B /tmp/aos-litellm-media-1000/ab12.png not kept: this agent does not carry the extension image (X agent ext add image); the file stays there at least one hour]`；`X/log` 記同一行 |
| 別的路進不來 | 信不帶圖、工具結果不帶圖，所以沒帶 `image` 的 agent，history 裡不會有圖 |
| 停著時有人手改清單拿掉 `image`，而 history 裡有圖 | 圖照留、照送；起來時警告一行，說 `ext add image` 或 `ext rm image` |

**`X agent ext add image`**：下一個呼叫起就收。沒有要準備的東西。

**`X agent ext rm image`**（降成純文字用的一行）：先把 history 與 inbox 裡每一則的圖拿掉，再銷登記；同現有的「拿掉 `goal` 先 `goal clear`」。

- 每張圖在那一則的字前面留一個記號（`history ls` 印的那種 `[image png 97B red.png]`），字照留。
- 本體裡的圖檔在下一次存檔時照第64條清掉。**模型畫的圖只有這一份，拿掉就沒了**；人給的圖原檔還在人自己的路徑。
- 不加 `--force`、不問（前例 `goal`、`history rm`、`compact` 都是直接做、事後說）。
- 在鎖裡做（`on_rm_locked`）。它只能回空字串或拒絕原因，報數走 `notes`：在鎖裡數好存起來，拿掉後印。形狀照 `ExtList`：`took off image` 下一行才是張數，例如 `5 pictures in 3 history entries are gone, 2 of them drawn by the model (their words stay)`。
- 停著的那幾輪（擱著的、`ctl retry` 的）的話都已在 history 裡，所以拿乾淨就是全部。正在跑的那一輪拿的是同一個字典：`ext rm image` 之後，它下一步問模型就沒有圖了。
- 第66條原本的「agent 不自己把圖拿掉再送」不變：那句講的是 llm 拒收時 agent 不能自作主張；這裡是人明白下的指令。

**跟毛病 1、2 不是同一件事**（審查必修 3）：某一張圖壞了、被拒、抄本讀不到，出路是 `history rm N`（fsm-fix 已經這樣提示，照留）；`ext rm image` 是「這隻不要收圖了」，用在 llm 根本不收圖時。`agentbase.py` 的卡住提示（`ask_stalled_text`，第 107 行起；home-ref 補丁也動這檔）**只在 history 有圖時**加兩句，各說是哪種情況。

## 程式動哪幾支（agent 那側，連 01 計畫原有的）

| 檔 | 現在（HEAD） | 做完預估 | 動什麼 |
|---|---|---|---|
| `agentext.py` | 260 | 約 272 | 清單加 `image`；`on_rm_locked`、`notes` 與說明 |
| `agentmedia.py` | 202 | 約 260 | `media_take` 查 `image`、擴參數（02 必修 4）；拿掉全部圖的那一支；收回覆裡的圖的那一支（查、抄、或組「not kept」那一行），讓 `agentround.py` 只多幾行 |
| `agentround.py` | **320** | **≤ 300** | 第67條那段（約 37 行）搬去 `agentcalls.py`（02 必修 8）；`llm_done` 之後叫 `agentmedia` 那一支（02 必修 5） |
| `agentcalls.py` | 219 | 約 258 | 收下搬來的那段 |
| `agenthist.py` | 109 | 約 112 | `append --image` 放行 `--role assistant` |
| `agent.py` | 317 | 不變長 | 一次性 ask 的改動放進 `agentmedia.py`，這檔只換呼叫 |
| `agentbase.py` | 231（home-ref 的補丁會再加） | 約 +4 | 有圖時的兩句提示 |
| `agentcompact.py` | 130 | +3 | 摘要的回覆帶 `media` 算失敗（01 計畫）；認檔名那處見 [01](01-三支llm.md) |
| `fake-llm` | 135 | 約 160 | `drawpic`、`drawpic N`、`badpic`、`sumpic` |

`agentmedia.py`、`agentround.py` 都近三百行上限：任務書寫明做到 290 就停下回報，不硬塞。

## 代價：現在收圖的 agent 換版後預設不收

`--image` 以前每一隻都收；改成 ext 之後，清單沒寫 `image` 的就不收。

- **出廠的 `src/eca-claude`、`src/human`**：清單加 `image`（照今天）。原型的 `defs/eca`、`defs/alice`、`defs/human` 同。eca 經 `ecamedia.py` 把圖交給 CLI，那段不動；eca 條文檔頭跟著加 `image ≥ 0.1.0`（[04](04-毛病與條文.md)）。
- **`defs/wca`**：不加。webchat 本來就不收圖，改完在門口就回 2，比現在好。
- **公司這台活樹上跑著的 9 隻 eca**：本體裡的清單是舊的。**換版時由窗口一個迴圈 `X agent ext add image`**（當場生效、不用重起），寫進施工的換版單（任務書待重排後寫），不交給使用者（審查必修 8）。
