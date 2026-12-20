這夾是線 decl-llm-1220（decl-all 第 1 波第二批）的紀錄：llm/kernel 與 webchat 交了唯讀 decl 與 fixture；llm/ 介面頁（含 tooldef）沒有能把關的唯讀探針，沒寫，留給窗口裁。

# decl-llm-1220：llm、llm kernel、webchat 的唯讀 decl

← [12-20](../README.md)｜任務書 [wave1.md §5](../decl-fit0-1220/wave1.md)｜指南 [writing-decl.md](../../../../proto9/spec/spec/writing-decl.md)

## 他的原話與裁決（照 decl-all-1220）

「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」：反向規則在 require 自己的 shell 裡先探正再看碼；散文一字不動，只在 readme.md 的表加 decl 那一列。webchat 送出那一側只留散文：沒有一條 require 叫 `webchat send`。

## 做了什麼

opus 帶隊，三隻 sonnet（llm kernel 主頁五頁、llm kernel 的 hook 與 as-llm、webchat）各寫一塊，opus 逐條看過再改。

| spec | 檔 | require | 探針 | 合的物件 |
|---|---|---|---|---|
| llm/kernel | `decl/main.json`、`main-detail.json`、`queue.json`、`tokens.json`、`hook.json`、`as-llm.json` | 8＋5＋5＋6＋7＋6 | `X llm status` | llm-kernel、agent-llm、llm-kernel-hook |
| webchat | `decl.json` | 13 | `X webchat status` 第一行四字之一 | webchat、webchat-feat |

fixture：`tree-llm-kernel.sh`（llm-kernel＝`$H/src/llm` 起的 proc；agent-llm＝fsm-text 在假模型上 `ext add llm`，自己的 `X/llm/conf.json` 帶 fake 與一個 preset；各做一次 fake 的 `llm call` 讓帳本存在）、`tree-llm-kernel-hook.sh`（llm-kernel-hook 掛兩個 before_call hook，另把它的 `X/llm` 當物件 llm-kernel-hook-dom 給 proc/hook 查）、`tree-webchat.sh`（webchat 預設設定、webchat-feat 開 rm、model、effort、hook；兩隻都沒分頁、沒瀏覽器）。表各一檔 `kinds-*.tsv`；agent-llm 也合 agent、agent/goal、agent/mail、agent/timer（d3df866d2 的規範），都列了。

**第一件（review fix 6）確認了**：webchat proc 不用分頁、不用瀏覽器就起得來，`webchat status` 回 `offline`，help、limit、queue、features、ls、forget 都答。

opus 審時改掉的：拿掉 `key.json` 與物件 llm-kernel-key（那條 require 只搜 fixture 自己埋的一串密文，換一個 L 就空過，等於把 fixture 寫進規範）；拿掉 main-detail 的 `ext rm llm`／`ext add 別的` 被拒（實作壞時會把 llm 拔掉，同 decl-proc 的 `ext rm kernel`，移去第 2 波 test/）；main.json 一行多餘的 assert。

## 驗了什麼

- `proto9/test/run`（暫存 home）：check 39、ns 三支、eca 兩支、llm-edge 4、llm-from 23、fit 641、fit-test 121、mail 21，全過。
- 交叉表：17 spec × 31 物件 527 格，28.2 s（-P 8）；這條線的列全過，folder、stopped、core 的 proc／agent／kernel 都不合 llm/kernel 與 webchat。sonnet 另做過反證：埋一行壞帳本、把 L hold 住，對應 require 會不過或走保護分支。
- `wf/tools/end-check`：見交件訊息。

## 實作沒做到的（沒寫進 decl）

| 規則 | 現況 |
|---|---|
| llm/kernel/main-detail.md:67 名字不准有空白或 TAB（`--from`） | `llm call --from "a b"` 照收、叫模型、帳本記 `"from": "a b"`；同一條對 stdin 的 `"agent": "a b"` 有擋（退 2） |
| llm/kernel/queue.md:83 按鈕沒給 `--from` 時是 `-` | `hold`／`go` 印 `held by unknown (no --from)`、`by unknown (no --from)`（`llmkwords.py:34`）；帳本與 `llm call` 用的是 `-` |

## 沒寫、要窗口裁的

- **llm/ 介面（main、media、image-gen）沒有唯讀的正探針。** 任務書寫「run it with `help`」，但 llm 規範沒定 `help`，`fake-llm help` 讀空 stdin 直接 traceback 退 1。唯一不碰模型的規則是「不認得的 `--model` 退非 0、非 3、stdout 說英文」，是反向的；實測 `hu`（不是 llm）與一支只印 usage 退 2 的腳本跟 fake-llm 一樣過，擋不住別的執行檔。正向只有真的叫一次（T，而且多模型的 llm 不給名字就不答，test/ 也「不准點名模型」）。選項：(a) llm/ 整夾留散文；(b) 准拿「不帶 `--model` 叫一次」當探針（只合單模型 llm、真模型要花錢）；(c) 規範加一個唯讀字（例如列模型名），要他定名。
- **tooldef.md 是另一種物件（工具 X），卻放在 llm/ 夾裡。** 一夾的 decl 每條都要在同一個 X 上過，tooldef 的 require 不可能跟 llm 的放一起；要查就得另開一夾（名字要他定）。
- **key.md**：「key 不出現在 L 的輸出與檔裡」從外面驗要知道 key；key 放哪是 impl（impl/main.md），遮罩要叫模型。留散文，`proto9/test/llm/edge.sh` 已測遮罩。
- **webchat**：log 行首 `<time> webchat:` 從 X 找不到 log 檔（名字由 `--log` 給）；`ls -j` 散文沒說有 `id` 鍵；`hook <壞事件> add` 只說非 0、沒定碼。llm hook：`hook ls -a` 沒 hook 時印不印空事件，散文沒說；撞名退 1 也沒定碼。
- **as-llm.md「沒帶 llm 的 X 答 `X llm …` 退 2」**：講的是不合這份 spec 的物件，不能寫成它的 require；交叉表上不合的物件確實都退 2。

## 留給窗口

- `proto9/test/fit/README.md` 檔表沒列各線的 tree-*、kinds-*（同前幾條線）。
- fit 全表現在 28 s（第一批時 8.7 s），物件 31 個；第三批再加會更慢，但離 2 分鐘還遠。
- 中文頁已出 repo，這條線沒跑 spec-zh。

## 檔

| 檔 | 是什麼 |
|---|---|
| [README.md](README.md) | 本檔 |
