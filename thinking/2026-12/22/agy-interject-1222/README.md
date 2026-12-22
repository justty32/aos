agy-interject-1222：agy（Antigravity CLI，經 ACP）畫面外一輪中途說的話併進同一輪；調查結論：agy 1.6.0 在一輪跑著時收第二個 session/prompt 會併進去，照 Claude Code 那套 X/eca/interject/ 做，agent 那邊不改。

# agy 畫面外一輪中途插話（線 agy-interject-1222）

他 12-22「太好了。agy那邊派一條線去做」（指 eca 畫面外一輪中途插話）、「都走正規調查與實作流程」。opus 帶隊，sol 寫檔，sonnet 跑殼。

## 調查結論

- **ACP 規範**：穩定版 v1 沒有「往跑著的一輪加話」的方法，也沒說能不能在一輪跑著時再送 `session/prompt`。v2（11-20 起 Preview）明寫可以在任何狀態送 `session/prompt`，agent 可以馬上插進去或先排著，排隊、steering 的能力留給以後的 RFD。`session/cancel` 讓那個 prompt 以 `cancelled` 結束。agy 不回送 `user_message_chunk`。
- **agy 1.6.0 實測**（`agy.exe acp`，模型 `gemini-helium-low`，scratch，五次真呼叫）：一輪跑著時送第二個 `session/prompt`，agy **馬上**把第一個 prompt 回 `end_turn`（帶到那時的 usage，還沒問過模型就沒有 usage），這一輪接著跑、把兩句一起答完，答在第二個 prompt 的回應上。三種時間點都一樣：
  - r1：模型還在想第一步時送：第一個 prompt 0.1 秒內回 `end_turn`、沒有 usage；工具跑完後一段話同時答了兩句（第一句的工具輸出＋BANANA）。
  - r2：工具（`Start-Sleep 8`）跑到一半時送：第一個 prompt 回 `end_turn` 帶第一步的 usage（9796）；工具跑完，一行「Output: `done` — BANANA.」，第二個 prompt 帶後面那步的 usage（9966）。
  - r3：不用工具、模型正在寫一段話時送：那段話照寫完（step-1），接著同一輪再問一次模型、補一句「BANANA」（step-3），都在第二個 prompt 回應之前；第一個 prompt 先回、沒有文字也沒有 usage。
  - r4（fable 問的三句連發）：第二句在想第一步時送、第三句在工具跑時送：#1 先回（沒 usage）、#2 被第三句頂掉時回（帶第一步的 usage），工具完後一行「`done` — BANANA CHERRY」答在 #3 上（後面那步的 usage）。usage 是各段的差額，加總不重算。
  - r5（兩個 prompt 時取消）：#2 送出後 #1 馬上回；再送 `session/cancel`，#2 回 `cancelled`、agy 正常退出。被頂掉的 prompt 都先回了，所以同時只有一個沒回的。
  - 結論：agy 會把話併進跑著的這一輪（不是排在下一輪之後），沒有工具邊界也會在這一步結束後接著答。usage 分在各 prompt 的回應上，加起來就是這一輪的。
- 腳本與輸出：`~/aos/scratch/agy-interject-1222/exp/`（`acp.py`、`twoprompt.log`、`r2.log`～`r5.log`；五次真呼叫）。注意 Windows 的 agy 跑指令用 PowerShell 5.1（`&&` 不能用）。
- argon 在 win-eca-1222 列的三個洞（`work/review-argon.md`）：第 1 點「`Acp` 繞過 `ecallmrun.spawn`、`close()` 只殺 `agy.exe`，取消時留下 aos-mcp」碰得到這件（插話跟著的一輪被取消時同樣的收法），但只在 Windows 原生跑才有，本線不修；另兩點（`mcp_servers` 給 Windows 原生 `agy.exe` 傳 `#!` 腳本、共用背景 server 與額度）跟插話無關。

## 做法（opus 定，fable、astra 各看一輪）

- 規範：`proto9/spec/agent/eca/main.md` 的「Joining a running turn」本來就說「哪些 CLI、怎麼做由實作定」，不改；`impl/main.md` 同名節加 agy 的做法。
- 程式：`ecaagy.py` 讀 stdout 改成背景執行緒＋佇列（每 0.2 秒有空看一次夾）；一輪（有 root、是 round、開頭不是 `/`）時建 `X/eca/interject/`，看到 `<id>.json` 就送一個新的 `session/prompt`（文字同 Claude 那條：`ecamedia.block_of`）。**收進去＝agy 回了它前一個 prompt**（或它自己的回應先到），這時寫 `<id>.taken`；最後一個 prompt 回了才寫 `closed`、再看一次（看到的照送、照等）。回覆是全部 `agent_message_chunk`；usage 各 prompt 回應加總；成敗看最後一個 prompt 的 `stopReason`；任一個 prompt 回錯就整通失敗（已收進的跟著這一輪）。agent 那邊（`agentinterject.py`）不改。
- 測試：`proto9/test/misc/p-agy-join.sh`（假 agy 講 ACP，audit-misc 自動跑）。
- fable、astra 各一輪（回覆在 `~/aos/scratch/agy-interject-1222/fable.txt`、`astra.txt`）：fable 認可「前一個回了就算收進」，加兩條：只算成功的回應、同時只留一句送出未收進的（已採用）；並要失敗時先 `session/cancel`（已採用）、量三句連發與取消（r4、r5 已量）。astra 主張改成「它自己的回應到了才算收進」；沒採用：那樣取消落在中間時 agy 已經答了、這句卻留在收件匣跟下一輪再答一次，違反「不答兩次」；而 agy 實測每次都當場接下第二個 prompt，前一個回了就表示接了。被頂掉的回應一定比後一個早到，假收進只會發生在 agy 回錯或當掉，這時整通失敗、那句跟著這一輪重來，不會丟。

## 進度

第 1 個 commit：規範、程式、測試、文件一次交（下列都在裡面）。

- 規範（sol7）、程式（sol6：`ecaagy.py` 改佇列、新檔 `ecaagyjoin.py`、`ecallmturn.py` 傳 join）、測試（sol8）寫好，opus 審過；sol6 順手改了 `ecallmturn.py` 的 codex 錯誤訊息（與本線無關），已還原。`docs/01-modules.md` 加兩行。
- 真 agy 走新程式（`~/aos/scratch/agy-interject-1222/real/drive.sh`，repo 的 eca-llm、假 root、`gemini-helium-low`，一次真呼叫）：工具跑時放 `m7.json`，0.17 秒後 `m7.taken`，結束寫 `closed`，退 0，回覆一行「`done` — BANANA.」，usage 加總（in 12126、out 184、cache_read 7449）。
- 審時補：`ledger.md` 要「一個回應一行」，sol6 改成每個 prompt 回應記一行 `usage.jsonl`（`sec` 從整通開始算，opus 調），回給 agent 的是加總；規範 impl/main.md 跟著改。再跑真 agy 一次：兩行（9801、9974），加起來等於回覆的 usage。`docs/02-choices.md` 的「只有 claude」改成 claude 與 agy、加 agy 一條；lib README 列 `ecaagyjoin.py`。
- 驗證（sonnet 在 scratch 跑、opus 在 repo 樹上跑）：p-agy-join 26 過（跑了 5 次，都 0 敗）；p-eca 8、eca-peek-llm 5、eca-kernel-line 14、eca-stat 12、eca-guard 16、eca-usage-mask 6、eca-clear 30、eca-screen-seam 3、compact-hold 90，全過；規範檢查 ok；end-check 沒有本線檔。audit-misc 全套（舊快照）596 過 8 敗：concept 5 個是機器忙時 2 秒逾時（單跑 35 全過），orphan 3 個是 orphan-impl-1222 做到一半的快照，都不是本線。
- 端到端（假 agy、scratch 裡一隻真 eca，`run/e2e/e2e.sh`）：輪中再 `ask`（沒 `--queue`）→ 兩個 ask 都回「A1. B1.」、假 agy 收兩個 prompt、history 是 user user assistant、usage.jsonl 兩行；第二句帶 `--queue` → 不併、下一輪自己跑。

## 沒做、留給下一棒

- 沒在活樹的 argon（他的 agy eca）上試：活樹不碰，裝上去由窗口換版；換版後他對 argon 一輪中途說句話就看得到。
- argon review 的第 1 點（Windows 原生跑時 `Acp` 不走 `ecallmrun.spawn`、取消留下 aos-mcp）本線沒修，跟 win-eca 那條一起做。
- sol6 兩次自己改 `ecallmturn.py` 的 codex 失敗訊息（`R.tail(err)` → `R.tail(err or out)`），跟本線無關，兩次都還原；若真有需要另開。
