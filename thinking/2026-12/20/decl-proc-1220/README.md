這夾是線 decl-proc-1220（decl-all 第 1 波第一批）的紀錄：proc、proc/kernel、proc/hook、proc/ns、other/peer 五個 spec 夾的唯讀 decl 檔與它們的 fixture、表，以及沒寫進去的規則清單。

# decl-proc-1220：proc 子樹的唯讀 decl

← [12-20](../README.md)｜任務書 [wave1.md §3](../decl-fit0-1220/wave1.md)｜指南 [writing-decl.md](../../../../proto9/spec/spec/writing-decl.md)

## 他的原話與裁決（照 decl-all-1220）

「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」：沒有預期退出碼欄位，反向規則在 require 自己的 shell 裡先探正再看碼。散文一字不動，只在各夾 readme.md 的表加 decl 那一列。

## 做了什麼

opus 帶隊，四隻 sonnet 各寫一塊，opus 逐條看過再改。

| spec | 檔 | require | 探針 | 合的物件 |
|---|---|---|---|---|
| proc | `decl/main.json`、`decl/log.json`、`decl/cwd.json`（`decl.json` 不動） | 8＋6＋5 | `X state` | root、kernel、proc、agent、agent-kernel、procl、hook-proc、ns-proc、ns-open |
| proc/kernel | `decl.json` | 12 | `X kernel ls` | root、kernel、agent-kernel |
| proc/hook | `decl.json` | 10 | `X hook ls`（X＝面向夾 `R/D`） | hook-dom、agent-hook |
| proc/ns | `decl.json` | 4 | `X/ns/list.json` 能讀成物件 | ns-proc、ns-open |
| other/peer | `decl.json` | 7 | `aos exec X help` 列出五個動作（X＝`N/peer`） | peer |

fixture 分四檔（`tree-proc-main.sh`、`tree-proc-kernel.sh`、`tree-proc-hookns.sh`、`tree-proc-peer.sh`，表也各一檔 `kinds-proc-*.tsv`）：合成一檔會逼近 8 KB，各塊的變數前綴（PM_、PK_、PH_、PP_）也分得開。新物件：`procl`（帶 log 的 bare proc）、`agent-kernel`（fsm-text 在假模型上 `ext add kernel`）、`hook-proc` 與 `hook-dom`（用 prochook 的 proclib proc 與它的 `X/holder`）、`agent-hook`（核心 agent 的 `X/agent`）、`ns-proc` 與 `ns-open`（真的用 `kernel exec --ns` 關起來的 bare proc）、`peer`（手搭、沒 hub 的 port 的 `N/peer`）。

opus 審時改掉的：peer 的 `status` 不再釘我們實作的鍵名（散文沒給鍵）；cwd「讀兩次一樣」不是規則，拿掉；kernel 的 `ext rm kernel` 拒絕拿掉（實作壞時這條會把 kernel 拔掉，移去 test/）；kernel 分頁一頁一條改三條一頁（root 底下物件多，省呼叫）；ns 檢 kernel 那三條拿掉（見下「留著的」）。

## 驗了什麼

- `proto9/test/run`（暫存 home，HEAD 裝的）：check 39、ns 三支、eca 兩支、llm-edge、fit 289、fit-test 51 全過。`mail` 8 條不過：那是線 mail-v2-1220 還沒交的新 harness 與程式，HEAD 裝的 home 裡沒有它的程式，不是這條線的。
- 交叉表：12 spec × 20 物件，8.7 s（-P 8）；最慢的一條 require 約 0.3 s，在 2 s 內。這條線的列全過，folder、stopped 什麼都不合。
- `wf/tools/end-check`：這條線的檔都沒問題。

## 規則數（約數）

寫進 require 的約 89 條：proc 頂層約 21、kernel 約 34、hook 約 14、ns 約 13、peer 約 7。其餘留散文：會動東西或要等的（T，第 2 波 test/）、從外面驗不了的、impl.md 與「should」、以及下面兩張表。

## 實作沒做到的（沒寫進 decl）

| 規則 | 現況 |
|---|---|
| proc/main.md:34–37「`X/state` 是檔、`X state` 印它」 | `proclib.py` 的 `run()` 不寫 `X/state`（子類自己要叫 `set_state`），核心 `proc` 沒這檔，`X state` 靠預設印 `running`。修法：`run()` 在 `up()` 前 `set_state('running')`；修了再加「`X state` 等於 `cat X/state`」 |
| proc/hook/main.md「Blocking hooks」只有 `before_` 事件能掛 `-b` | agent 的 hook 有擋；`prochook.py` 的 mixin 沒擋（事件 `after_go` 掛 `-b` 回 0）。llm kernel、webchat 只有 `before_` 事件，現在碰不到 |

## 散文沒說清的

- proc/hook：X 是誰。介面寫 `R D hook …`，D 由各領域自己定，又不准用環境變數指層級；這裡讀成 X＝面向夾 `R/D`（base/ext「Two spellings of one call」），require 寫 `hook ls` 不帶領域字。各層的 spec 要用就拿自己的 `X/D` 去 sub-check。要窗口確認這讀法。
- proc/ns：一個夾講兩種物件（被關起來的 proc；會關 proc 的 kernel，kernel.md）。decl 只檢前者；kernel.md 能唯讀檢的（`ls -j` 的 `ns`、`X/kernel/ns.json` 的格式、`exec --ns` 給相對路徑被拒）沒地方放，要窗口定放 proc/kernel 的 decl 還是另開。
- proc/kernel/main.md:24「第一次起時 `ext`、`ext-original` 都是 `["kernel"]`」「`ext rm kernel` 拿不掉」對 `ext add kernel` 的 agent 不成立（as-kernel.md 准拿掉），散文沒分開講；require 只對沒有 `agent` 的 kernel 檢。
- proc/pause.md「可有」：沒有唯讀的辦法分辨沒有 `ctl pause` 與有；整頁留散文。
- proc/log.md:119–131 0600 與 UTC 分隔行寫的是「開檔的人」；require 對任何存在的 log 檔檢，比散文嚴一點，現在都過。核心 kernel 用 `--log kernel.log` 起，`X log` 找不到這名字，所以只有 `procl` 真的帶 log。
- proc/main.md、kernel/main.md 未知字「說明接受什麼」沒定文字，只檢 stdout 非空；kernel `ls` 的拒絕只說非 0。
- other/peer：main.md:52「五個動作」其實列了六個字（含 `help`）；`status` 沒列鍵；`ls` 的位址沒說要絕對路徑；`hold` 的壞時間只試 `3x`。
- proc/hook：沒掛 hook 的事件 `hook ls` 列不列，散文沒說。

## 留給窗口

- `proto9/test/fit/README.md` 的檔表沒列後面各線的 `tree-*`、`kinds-*`，end-check 因此報錯（各線都有），但各線不准改那份 README：要窗口改成一句話涵蓋，或准各線加列。
- 中文 `spec-zh` 五份 readme 要跟上（照規矩這條線不跑 `spec-zh gen`）：proc、proc/kernel、proc/hook、proc/ns、other/peer 的 readme.md。
- 線 mail-v2-1220 同時在改 other/peer 的散文與 `tool/peer`；peer 的 require 寫得寬，應該不受影響，它交件後再跑一次 fit 就知道。

## 檔

| 檔 | 是什麼 |
|---|---|
| [README.md](README.md) | 本檔 |
