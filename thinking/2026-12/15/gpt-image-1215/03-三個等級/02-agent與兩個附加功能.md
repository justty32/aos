這檔是線 gpt-image-1215「三種 fsm」計畫的第 2 分檔：agent 本體一份，收圖與收模型畫的圖能不能搬成附加功能（ext）、現在散在哪、ext 機制夠不夠、沒掛時的明確行為（只擬計畫，程式沒動）。

← [入口](../03-三個等級.md)

## 結論

- **能搬，不用加新種類的掛點。**現有的 ext 就是「一個名字＋在入口查 `has_ext`＋帶上／拿掉時各跑一個函式」（`goal`、`compact`、`tools-call` 都是這樣做的，程式本來就各在自己的 mixin 檔）。收圖照這個做法就夠。
- 新增兩個 agent 那一級的 ext：`image`（收圖）、`image-gen`（收下模型畫的圖；需要 `image`）。
- **搬不乾淨的有一小段，留在本體**：圖進了 history 之後「跟著那一則走」的程式（約 25 行，散在 5 個檔）。它們不查 ext，沒有圖的 agent 跑到這幾行什麼都不做。要連這些也搬走，得在本體加一種「每個步驟都問 ext 一次」的掛點，為 25 行不值得。
- 代價在別處：**現在跑著的 agent 換版後預設沒有 `image`**（見最後一節）。

## 收圖的程式現在散在哪

| 在哪 | 做什麼 | 分法 |
|---|---|---|
| `agentcalls.py` 88、104～114 | `say`／`ask` 的 `--image`，叫 `media_take` | **入口** |
| `agenthist.py` 62～79 | `history append --image`，叫 `media_take` | **入口** |
| `agent-src` 49～63、`agent.py` 294～316 | 一次性 `S agent ask --image`，叫 `media_take` | **入口**（看 S 的清單） |
| `agentmedia.py` 整檔 132 行 | 查檔、抄、保護、清 | 已經是自己的 mixin。三個入口都經過它的 `media_take`，**查 `image` 只寫在這一處** |
| `agentround.py` 83～84、138 | 那句話進 history 時連 `media` 一起抄；`round` 帶 `media` | 跟著走，不查 |
| `agenttalk.py` 12～27、64～72 | `say`／`ask` 把 `media` 往下傳，事件與 inbox 帶著 | 跟著走，不查 |
| `agenthist.py` 54、97 | `history ls` 印記號；`set` 拿掉圖 | 跟著走，不查 |
| `agent.py` 42、105、240 | 欄位初值、存檔時與起來時 `media_gc` | 跟著走，不查 |
| `agentcompact.py` | 沒有圖的分支（history 原樣交給 llm） | 不用動 |

## `image`（收圖）

帶了才算第62～66條。**沒帶時**：

| 遇到什麼 | 怎樣 |
|---|---|
| `say`／`ask --image`、`history append --image`、一次性 `ask --image` | 返回碼 2，什麼都不收，照現有 `ext_missing` 的句型：`--image: this agent does not carry the extension image ("X agent ext ls" has no image; "X agent ext add image" takes it on); nothing done` |
| 別的路進不來 | 信不帶圖、工具結果不帶圖（現在就這樣），所以沒帶 `image` 的 agent，history 裡不會有圖 |
| 停著時有人手改清單拿掉 `image`，而 history 裡有圖 | 圖照留、照送（沒人叫它拿掉）；起來時警告一行，說 `ext add image` 或 `ext rm image` |

**`X agent ext add image`**：下一個呼叫起就收 `--image`。沒有要準備的東西。

**`X agent ext rm image`**（降等用的一行，也是卡住時的出路）：先把 history 與 inbox 裡每一則的圖拿掉，再銷登記；同現有的「拿掉 `goal` 先 `goal clear`」。

- 每張圖在那一則的字前面留一個記號（`history ls` 印的那種 `[image png 97B red.png]`），字照留，模型還知道那裡有過圖。
- 本體裡的圖檔在下一次存檔時照第64條清掉。**模型畫的圖只有這一份，拿掉就沒了**，所以 stdout 要說清楚：`took off image: 5 pictures in 3 history entries are gone (their words stay)`；有帶 `image-gen` 時多一行 `image-gen needs image: pictures the model draws are not kept from now on`。
- 在鎖裡做（`on_rm_locked`，跟 `goal` 同一個位置），正在跑的那一輪照樣跑完。
- 第66條原本的「agent 不自己把圖拿掉再送」不變：那句講的是 llm 拒收時 agent 不能自作主張；這裡是人明白下的指令。

這一行同時是 **審查必修 6**（畫過圖後換成不收圖的 llm，每句都失敗，連 `compact` 也失敗）與 **fsm-try 毛病 2**（圖檔不見後只能一則一則 `history rm`）的出路。所以 `agentbase.py` 第 117 行起那段提示要加一句（現在只說 `ctl cancel`，對這兩種沒用）。

## `image-gen`（收下模型畫的圖）

帶了（而且也帶著 `image`）才算 01 計畫改的那幾句（第15條加句、第63、64、66條的「模型回的圖」）。做法照 01-計畫/03 與審查必修 3、4、5：擴 `media_take`、先記用量再收圖、一次性 ask 印 llm 的原路徑。

**沒帶時 llm 回了圖**（例如只 `llm set` 換成 `litellm-image-gen`、忘了 `ext add image-gen`）：

- 字與工具呼叫照常，這一輪**不算失敗**（算失敗的話下一句會重送、再畫一次、再花一次額度）。
- 圖不抄、不進 history，模型下一輪看不到自己畫的，不能接著改。
- **不偷偷丟**：回答後面每張圖多一行，寫 llm 給的原路徑與怎麼開：`[image png 998404B /tmp/aos-litellm-media-1000/ab12.png not kept: this agent does not carry the extension image-gen (X agent ext add image-gen); the file stays there at least one hour]`；`X/log` 記同一行。人還是拿得到圖（llm介面第4條改後：至少留一小時）。
- 跟一次性 `ask` 的做法（審查必修 3：印原路徑、不抄）是同一種。

**`ext add image-gen`**：沒帶 `image` 時拒絕，返回碼非 0：`image-gen needs image: X agent ext add image first`（`on_add`，同 `kernel` 帶不上時的回法）。原始碼夾清單寫了 `image-gen` 沒寫 `image`：起來時警告一行，圖照「沒帶」的走。

**`ext rm image-gen`**：只是之後不再收；history 裡已經有的圖照留照送（它們歸 `image` 管）。沒有要收的東西。

## 程式動哪幾支（agent 那側，連 01 計畫原有的）

| 檔 | 現在 | 做完預估 | 動什麼 |
|---|---|---|---|
| `agentext.py` | 260 | 約 275 | 清單加兩個名字；`image` 的 `on_rm_locked` 與說明；`image-gen` 的 `on_add` |
| `agentmedia.py` | 132 | 約 195 | `media_take` 查 `image`、擴參數（必修 4）；拿掉全部圖的那一支；收回覆裡的圖的那一支（查、抄、或組「not kept」那一行），讓 `agentround.py` 只多幾行 |
| `agentround.py` | **320** | **≤ 300** | 第67條那段（約 37 行）搬去 `agentcalls.py`（必修 8）；`llm_done` 之後叫 `agentmedia` 那一支（必修 5） |
| `agentcalls.py` | 219 | 約 258 | 收下搬來的那段 |
| `agenthist.py` | 109 | 約 112 | `append --image` 放行 `--role assistant` |
| `agent.py` | 317 | 不變長 | 一次性 ask 的改動放進 `agentmedia.py`，這檔只換呼叫 |
| `agentbase.py` | 231（home-ref 的補丁會再加） | +2 | 提示加 `ext rm image` 那句 |
| `agentcompact.py` | 130 | +3 | 摘要的回覆帶 `media` 算失敗（01 計畫）；認檔名那處見 [01](01-三支llm.md) |
| `fake-llm` | 135 | 約 160 | `drawpic`、`drawpic N`、`badpic`、`sumpic` |

`agentround.py` 很擠（搬走 37 行後能加的不到 17 行），所以收回覆裡的圖要寫在 `agentmedia.py`，任務書要寫明。

## 代價：現在收圖的 agent 換版後預設不收

`--image` 以前每一隻都收；改成 ext 之後，清單沒寫 `image` 的就不收。

- **出廠的 `src/eca-claude`**：清單加 `image`（照今天；eca 經 `ecamedia.py` 把圖交給 CLI，那段不動）。原型的 `defs/eca`、`defs/alice` 同。
- **`defs/wca`**：不加。webchat 本來就不收圖，現在是進了 history 之後每句失敗；改完在門口就回 2，比現在好。
- **`src/human`**（`defs/human`）：加。`human-llm --mode park` 把那一輪連圖的路徑寫給人看，照今天。
- **公司這台活樹上跑著的 9 隻 eca**：本體裡的清單是舊的，沒有 `image`，換版後 `--image` 回 2。原型不寫遷移，所以換版單加一步：要收圖的那幾隻各下一行 `X agent ext add image`（當場生效、不用重起），由窗口照發佈帽子做。
