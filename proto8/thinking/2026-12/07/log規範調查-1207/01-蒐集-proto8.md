這檔是「log 規範」調查的資料蒐集之一：proto8 裡有哪些 log／像 log 的東西、實際長多大、被濫用或混淆的例子、已有的規定與使用者原話（只蒐集，不設計）。

蒐集日：2026-12-07。來源：proto8/py、proto8/cpp、proto8/docs、proto8/knowledge、proto8/thinking，以及活的樹 `~/aos-home/.stack/`（321M）、`~/.aos/`（scratch 3.6G、user 116K、stack 20K）。

## A. proto8 有哪些 log／像 log 的東西

「寫」＝誰寫；「讀」＝誰會讀；「清」＝誰清。路徑都相對一隻 proc 的 stack（`$AOS_STACK`），除非另寫。

| 名字 | 路徑 | 寫 | 讀 | 格式 | 只附加？ | 上限／輪替 | 誰清 |
|---|---|---|---|---|---|---|---|
| daemon／loop 的 log | 印到 stdout，**沒有檔**（`--enable-logs` 才印，預設不印） | aos-daemon、aos-loop（cpp/aos-daemon/src/main.cpp:7、cpp/aos-loop/src/main.cpp:10） | 開 daemon 的人（終端機） | 一行一個 JSON：daemon 是 `{at,name,phase,pid,code,signal[,ws]}`，loop 是 `{started_at,counter_runs,code,signal,elapsed_ms}` | 是（串流） | 無（沒有檔） | 無 |
| 子項 stderr | `stderr.txt`（名字可改：daemon.json 的 `procs_stderr`） | daemon 起子項時把子項 stderr 接到這（cpp/aos-daemon/src/child/child.hpp:9、42）；子項是 aos 程式、agent-fsm、工具 | 人（tutorial 08「先看表、再看 stderr.txt」）；daemon 自己讀「這次之後新寫的尾巴」當表上 `reason`（child.hpp:87 `err_off`） | 純文字，一行 `程式: error: 代號 原因` 或 `程式: warning: 句子`（N-43） | 是（O_APPEND，跨好幾輩子） | 不輪替（N-28「使用者自己承擔」）；清道夫 aos-sweeper 超過 1 MiB 就 gzip 複製到 `stderr_archives/<UTC毫秒>.txt.gz` 再截成 0（copytruncate），封存留 7 天 | aos-sweeper（`_sweeper` 那列，每 10 分鐘）、`aos-daemon-ctl sweep [--purge]` |
| stack 的 history | `history.jsonl` | agent-fsm 的 idle／act／wait（py/aos/apps/agent_fsm/*.py）、eca（py/aos/apps/eca/history.py:73）、`aos-agent history`、`/clear` | brain 組請求、act 找最後一則 assistant、gdb look、eca 重組 | 一行一則 OpenAI message JSON | 名義上只附加（P-41），但 `aos-agent history rm/set`、compact（compact.py:328）、`/clear`（eca/slash.py）會整份重寫 | 無；有 compact | 使用者／agent 自己；改掉的原文接到 `history_removed.jsonl` |
| history 被改掉的原文 | `history_removed.jsonl` | `aos-agent history rm`、`/clear`、cli_hook.py:52 | 人 | 同 history | 是 | 無 | 無人 |
| observed | `observed.jsonl`（interfaces.json 宣告 `aos-observed`） | agent-fsm 的 wait（每次問腦一列）、act（每次工具一列）、py/aos/observed.py（best effort，寫不進只印 warning） | `/usage`（slash.py:105）、`context_wrap` 讀 usage、gdb look 與 gdb watcher（輪詢它觸發 pause）、aos-feedback | 一行 JSON：`kind`＝self／think／compact／tool、`letter`、`endpoint`、`model`、`usage`、`elapsed_ms`、sizes；**部分行有 ISO 時間、部分沒有** | 是 | 無 | 無人；sweeper 明說不碰（sweeper README:40） |
| llm kernel 帳本 | `llm/ledger.jsonl`（`aos-ledger`） | llm kernel 每次問腦一行 | 額度／feedback／人 | `{id,endpoint,sender,model,seen_at,mounted_at,finished_at,elapsed_ms,usage,code,child,switched}`，時間是 epoch 浮點數 | 是 | 無 | 無人；sweeper 不碰；gitignore 指南把它歸「帶走 carry」 |
| eca 非互動即時紀錄 | `<cli>/live.jsonl`（claude stream-json／codex --json／pi 事件，原樣） | cli_print.py:177、cli_pi_rpc.py:127 | `aos-eca-screen watch`（main_screen.py:280）、/usage（pi 靠它）、cli_fault 判斷 result | 第三方 CLI 自己的事件格式，一行一事件 | 是（10-28 起只接不重寫） | 無 | 無人 |
| eca 互動每輪回答 | `<cli>/turns.jsonl` | CLI 的 hook 每講完一輪接一行（cli_hook.py:316） | agent 從這裡拿回答、`/goal` | `{answered_at,text}` | 是 | 無 | 無人 |
| eca 收件回執 | `<cli>/a2a_acks.jsonl` | 畫面 hook（cli_a2a.py:8） | eca 判斷信是不是真進了對話 | `{at,id}` | 是 | 無 | 無人 |
| gdb 字條 | `gdb/log.jsonl` | aos.gdb 的 hook、REPL、watcher 三方都寫（trigger.py:297，O_APPEND 一次寫完） | `a.look`／REPL（gdb/__init__.py:538） | `{kind: stop/pause_failed/hold_ended/resume, at, by, trigger…}` | 是 | 無 | 無人 |
| 使用者專區帳 | `~/.aos/user/log.jsonl`（11 行） | aos-user（init／seen／answered／ok） | `aos-user verify`（拿它跟 `done/` 比對）——知識庫 user_zone.md:56 | `{at: "2026-11-23T12:02:39+0800", ev, …}`（本地時區＋ev 欄） | 是 | 無 | 無人 |
| aos-mcp 呼叫紀錄 | `<stack>/aos-mcp-logs.jsonl`（`--enable-logs [--logs-path]`，預設不記） | aos-mcp（py/aos/apps/mcp/main.py:54、78） | 人 | 一次呼叫一行 | 是 | 無 | 無人；gitignore 指南列在擋的清單 |
| fsm 的 trace | `trace.jsonl` | aos-fsm 一拍一行 | — | — | — | **11-03 使用者「整個拿掉」**（cpp/aos-fsm/src/state/state.hpp:3） | — |
| 狀態窗 | `state.json`、`state_flux.json`、`procs_state.json`（N-13「跟 stdin／stdout／stderr 完全無關」） | loop／fsm／daemon | 人、ctl、gdb、daemon-ctl | JSON，先寫 `.` 暫存再改名（N-05） | 否（覆寫） | — | — |
| 留證 | `*.bad-<UTC毫秒>`（壞狀態檔改名保留）、`stop_cause.json`、`sweeper_report.json` | daemon、sweeper | 人 | JSON 或原檔 | — | sweeper 只數份數不刪 | 人 |
| 信箱的信 | `mailbox/`、`queue/`、`done/` 歸檔信 | aos-post | agent | 一封一個資料夾 | — | — | sweeper 不碰歸檔信 |
| 舊日誌 | `wf/session_logs/`（480K，11-17 起整夾凍結） | 人／AI 手寫 markdown | 人 | markdown 每天一檔 | — | 凍結 | — |
| 工具自己印的 | stdout／stderr，agent-fsm 的 act 失敗時把 stderr 尾 2048 bytes 附進 tool 訊息；aos-mcp 同樣附尾 2 KB | — | 腦、外部 agent | 文字 | — | — | — |

另有：hook handler 例 `log_letters`（py/aos/apps/hook/docs/03-寫handler.md:61，示範「每個事件記一行到 log」）、kernel 的 log（knowledge troubleshooting.md:24、32 提到「your log has one warning line…」，指的其實是 stderr）。C++ 底層沒有 log 函式庫，只有 `log_line(Json)` 印 stdout（body.cpp:47）。

## B. 實際大小與內容（活樹 `~/aos-home/.stack`，321M）

- 檔案型態計數：observed.jsonl 120 份（合計 5.7 MB，單檔最大 634 KB）；history.jsonl 63 份（合計 7.3 MB，單檔最大 277 KB）；**history_removed.jsonl 28 份，合計 24.8 MB**；**live.jsonl 18 份，合計 47.1 MB**；turns.jsonl 10 份（2.0 MB）；ledger.jsonl 1 份（3.3 MB、6186 行：sol 3673、astra 2412、terra 96、fake 5）；stderr.txt 85 份，**合計只有 41 KB**；a2a_acks.jsonl 3 份（幾百 bytes）。
- 最大的是 live.jsonl：mine_arena/main 9.98 MB、eca-aos-core 9.69 MB、eca-aos-kb 5.6 MB。拆 eca-aos-core 那份（6613 行、約 9.7 MB）：assistant 1643 行 4.26 MB、user 811 行 3.55 MB（兩者就是整段對話原文）、`system/thinking_tokens` 3148 行 0.61 MB（行數佔近一半、位元組只佔 6%，純雜訊）、tool_progress 637 行、`init` 24 行各約 3.5 KB（每次開都把整份工具清單重印一遍）。
- history_removed.jsonl 單檔最大 3.8 MB（mine_mecha/main），比同一隻現在的 history.jsonl（最大 277 KB）大十幾倍：被改掉／clear 掉的原文一直堆著，沒人清、sweeper 不碰。
- stderr 內容很短（85 份加起來 41 KB），常見內容：`glob: warning: git failed … timed out after 20.0 seconds`、`ls: error: FileMissing …`、`agent-fsm: warning: tool ls timed out`、`aos-llm: error: EndpointFailed HTTP 429 {…}`（整段 HTTP 回應 JSON 被塞進一行，同一個原因還再被 agent-fsm 的 warning 完整抄一次）。目前這台 `.stack` 下沒有 `stderr_archives/`：stderr 沒長到 1 MiB，封存機制沒觸發過。
- 一個 ledger 行有 `sender: /mnt/c/code/mine/...` 路徑，絕對路徑寫進帳本（gitignore 指南:139 說「只記當時路徑、不拿來解路徑」）。
- 金鑰：這次對 ledger、live.jsonl、stderr.txt 掃 `sk-…`、`Bearer`、`api_key` 樣式沒有命中；live.jsonl 的 init 行有 `"apiKeySource":"none"`。但 live.jsonl／history.jsonl 是整段對話原文（含使用者的訊息、檔案內容、工具輸出），**這些 log 裡看得到工作內容與路徑**；日後有金鑰進對話就會原樣留下。
- `~/.aos/scratch/` 3.6G：測試留下的 `*.log`（all.log 1.8 MB 三份、daemon-all.log 110 KB 多份、build.log 40 KB 十幾份、各個 fakehome 裡的 claude `*.jsonl`、`requests.jsonl` 42 KB 同一份複製九次）全是測試殘留，沒人清。
- `~/.aos/user/log.jsonl`：11 行、1.7 KB，Nov 24 後沒再長（專區沒在用）。
- 活樹裡 `work/` 底下還有別的專案自己的 `log.txt`、`events.jsonl`（580 KB）、`optimization_history.csv` 之類，是 workload 的輸出、跟 aos 的 log 無關，只是名字撞（用檔名統計會混進來）。

## C. 濫用、混淆的例子

1. **log 當資料通道（程式去解析 log）**
   - `observed.jsonl` 名義是「流水帳」，實際三條讀者：`/usage` 靠它加總 token（agent_fsm/slash.py:105）、`context_wrap` 從它讀 usage、gdb watcher「輪詢 observed.jsonl、看到就 pause，約 2.5 秒內停住」（gdb/watcher.py:4）。寫它是「best effort」（寫不進只印 warning），但讀的人把它當事實來源——best effort 的寫者配上「需要它才對」的讀者。
   - daemon 把 `stderr.txt` 最後一行接進表上 `reason`（C-52 例外表 ⑦，docs/CONCEPTS/01-設計理念/03-續-C-52-例外.md:20）、llm kernel 取端點函數的 stderr 第一行當 `EndpointFailed` 的原因（同表 ③）、act 與 mcp 附 stderr 尾 2 KB（同表 ①④）。所以 stderr 這條「給人看的 log」其實是原因的資料通道；為此還要記 `err_off`（起它那一刻的檔長）才不會讀到前幾輩子的話（child.hpp:87），並把控制字元換空白。
   - 回答被「從 turns.jsonl 拿」而不去解析畫面（cli_session.py:21）：這是刻意用檔當通道的例子；`live.jsonl` 在 pi 被拿來當 /usage 的來源（eca/slash.py:149）。
   - `~/.aos/user/log.jsonl` 被 `aos-user verify` 當驗證依據（user_zone.md:56）：log 兼做憑證。
2. **同一份資訊在 log 與 history 重複**：`live.jsonl`（claude 原始事件）與 `history.jsonl`（OpenAI message）、`turns.jsonl`（每輪回答）都含同一輪回答；eca 還要在 history 被別人改過時偵測（`.history_sum`，history.py:53）並開新對話。`history_removed.jsonl` 是被改掉的原文，24.8 MB 對 7.3 MB 的現行 history。
3. **log 與 history 邊界糊**：history.jsonl 名義只附加（P-41）卻被 rm／set／compact／`/clear` 整份重寫，所以另外開 `history_removed.jsonl` 當「後悔藥」；`history`、`observed`、`ledger`、`live` 四個「記錄每次問腦」的檔各記一部分（usage 在 observed 與 ledger 與 live 都有）。
4. **沒人讀的 log**：`a2a_acks.jsonl` 之外，`history_removed.jsonl`、`turns.jsonl`（只有互動畫面才用）、`aos-mcp-logs.jsonl`、`~/.aos/user/log.jsonl`、`gdb/log.jsonl` 都沒有任何排程讀者；daemon／loop 的 log 使用者自己說「感覺都沒啥用」（見 D）。
5. **多寫者交錯**：gdb/log.jsonl 三個寫者靠 O_APPEND 一次寫整行避免互蓋（trigger.py:297）；daemon 自己的「身體」繼承 daemon 的 stdout「會跟 log 交錯」（cpp/aos-daemon/docs/03-起-停-暫停.md:62）；stderr.txt 跨好幾次重起一直附加，要靠 offset 分輩子；`aos-agent` 的 `/clear` 與 hook 同時動 history 靠鎖。
6. **時間格式不一**：daemon log 是 ISO 8601 UTC 毫秒；ledger 是 epoch 浮點秒；observed 的 self 行是 `…Z`、turns 是 `+00:00`、user log 是本地 `+0800`；封存檔名是 `2026-…T…-…Z`（冒號換 `-`）。
7. **log 在 git／搬家範圍裡**：`stack.gitignore` 要逐項擋 `stderr.txt`、`stderr_archives/`、`live.jsonl`、`turns.jsonl`、`observed.jsonl`、`a2a_acks.jsonl`、`aos-mcp-logs.jsonl`（agent/docs/05-gitignore指南.md:22、59、71、83–93），同時要保留 `history.jsonl`、`history_removed.jsonl`、`ledger.jsonl`。指南原話：「不擋這些本機檔，常見結果是多出 log 與暫存的 diff」；又說只認檔名會撞名（專案自己的 `app/stderr.txt` 被 `**/stderr.txt` 擋）、stderr 改名成 `err.log` 要自己補規則。也就是「哪些是 log、哪些是要帶走的狀態」要逐檔人工分類。repo 根 .gitignore 另有 `wf/.../.aos/agents/*/log.md`（line 28）、`archive/proto/play-logs/`（line 20）。
8. **殘骸**：`.history.jsonl.tmp`（compact.py:328）、`*.lock.releasing.*`（/mnt/c 上每 200～300 次放鎖留一個，sweeper 專門清）、`.bad-*` 留證檔沒人刪。
9. **debug print**：proto8 py/aos 內幾個核心檔（flags.py、json.py、index.py）有 `print(`，但屬正常 CLI 輸出；沒找到明顯遺留的 debug print。**不確定**，沒逐個檢視。
10. **log 這個詞本身多義**：同一詞指 (a) daemon stdout 的 JSON 行、(b) stderr.txt、(c) 帳本 ledger、(d) 呼叫紀錄 aos-mcp-logs.jsonl、(e) gdb 字條 log.jsonl、(f) wf/session_logs 人寫日誌、(g) 知識庫 troubleshooting 裡「its log」（其實是 stderr）。「--enable-logs」在 daemon／loop 是印 stdout、在 aos-mcp 卻是寫檔（同名旗標兩種行為）。
11. **雙份失敗訊息**：工具錯誤「印兩次」（stdout、stderr 各一行，tutorial 06-3:109）；429 的整段回應在 llm 的 stderr 與 agent-fsm 的 warning 各一份。

## D. 文件與討論裡已有的規定（原文）

- N-43 原則（docs/NORMS.md:13）：「aos 的程式說自己的錯一律退 1；stderr 只有兩種行：錯誤行 `程式: error: 代號 原因`、提醒行 `程式: warning: 句子`；有錯誤行就不准退 0」。
- P-21（docs/CONVENTION/00-慣例-下.md:10）：「誰的錯誰自己講：格的錯寫在格自己的 stderr，fsm 不轉述，loop 只說『第幾次、誰、結束碼幾』」。
- P-09（docs/CONVENTION.md:22）：「fsm 只看格的結束碼，不讀格的 stderr」。
- N-13（docs/NORMS/00-規範-2-窗.md:19）：「state／ctl＝程式內部狀態的外顯，跟 stdin／stdout／stderr 完全無關」。
- N-28（s6-runit.md:36 轉述）：「aos-daemon 把子項 stderr 全部 append 到小格的 stderr、不輪替；N-28：aos 不保證子項輸出不無限長、使用者自己承擔」；對照 s6：「aos 直接 append 到檔（C-64），服務重起時不會有『管道斷了掉 log』的問題，代價是檔會一直長」。
- C-52 例外表「准讀下層 stderr：一條判準」（docs/CONCEPTS/01-設計理念/03-續-C-52-例外.md:10）：一層的出口讀者看不到下層 stderr 時，**失敗時**才可以附下層 stderr 最後 2 KB；成功不附；「aos 內部上下層之間（讀者是程式）不適用」。
- cpp/aos-daemon/docs/03-起-停-暫停.md:57：「使用者『daemon和loop他們就是把log輸出到stdout』，『應該要改成默認不印』：`--enable-logs` 才印到 stdout（同 aos-loop；不寫 log 檔）」。
- 使用者 11-02（thinking/2026-11/02/state-window/01-使用者原文-11-02-逐字.md:11）：「然後log這塊，要給argv讓使用者選擇是否要印出。kind沒人在用，那就拿掉。心跳這塊就直接看pid就好，從檔案判斷...檔案的更新本來就會受到多方面因素影響，這其實不太好」。
- 使用者 11-02 晚（thinking/2026-11/02/loop-stdio.md:11）：「aos-loop和aos-daemon他們印出的log感覺都沒啥用，應該要改成默認不印。」
- 使用者 11-02（stack-tools/01-使用者原文-11-02-逐字.md:17）：「aos-mcp留下的calls.jsonl，這好像也是固定的。我希望能改一下，改成可以透過aos-mcp的argv來切換是否要留紀錄，默認不留，要留的話可以指定留在哪裡(默認是AOS_STACK的aos-mcp-calls.jsonl)」。
- 使用者 11-03：fsm 的 trace.jsonl「整個拿掉」（cpp/aos-fsm/src/state/state.hpp:3）。
- 使用者 11-07：小格的 stderr「每次重開就重寫，只留原機」（stack.gitignore 註解，sol 審查 #20-1）——但實際是附加不是重寫，文字與 N-28 不一致。
- 使用者 11-11：「三個都進 git」（goal／todo／tasks，stack.gitignore 註解），說明「該不該進 git」一直是逐檔裁。
- 使用者 11-10：清道夫「每台 daemon 自己掛、只管自己」（sweeper README:19）。
- 知識庫 knowledge/aos/me.md:43 對 observed.jsonl 的描述：「Your body writes it, best effort; `context_wrap` reads `usage` from it.」（有給 agent 看的欄位說明，但沒有「讀者可以倚賴多少」的規定。）
- 使用者 12-07 第 89 段（任務說明給的）：「log這塊幫我記一下，以後要專門出一個針對這個的規範。不然一堆子領域都用他，我會怕有濫用、混淆的情況出現。」；proto9 已在 agent介面-1207.md 記下「kernel 自己的 log 放 `K/kernel/log`、等 log 規範後才允許 `K/log`」（第 104 段）；另一份蒐集見同夾 `01-蒐集-規範.md`。
- proto8 沒有一份專談 log 的規範：N-28（不輪替）、N-43（stderr 兩種行）、C-52 例外表（讀 stderr 的判準）、gitignore 指南（逐檔分類）、sweeper（stderr 輪替）各管一角。

## E. 學到的教訓（事實，不是設計）

- proto8 的 log 沒有統一定義：至少 10 種「像 log 的檔」，各有自己的格式、時間欄、讀者、是否輪替；只有 stderr.txt 有輪替機制。
- 名義上「記錄」的檔被當資料通道：observed.jsonl（/usage、context_wrap、gdb watcher）、stderr.txt（表上 reason、EndpointFailed 原因、act 回腦的尾 2 KB）、log.jsonl（aos-user verify）。為了讓這些通道可靠，要加 offset、截尾 2 KB、換控制字元等補丁。
- 最大的檔不是人看的 log，是對話原文的副本：live.jsonl 47 MB、history_removed.jsonl 25 MB；行數最多的 `thinking_tokens` 只佔位元組 6%。實際 stderr 才 41 KB，輪替機制沒觸發過。
- 只有 stderr 有清道夫；observed、ledger、live、turns、history_removed 都沒人清，sweeper 明說不碰。
- daemon／loop 的 log 在使用者要求下預設關掉（「感覺都沒啥用」），一個旗標名 `--enable-logs` 在不同程式意義不同（印 stdout vs 寫檔）。
- 判斷「這檔要不要進 git／搬家」要逐檔人工寫在 gitignore 指南，名字撞到（`stderr.txt`、`err.log`）會誤擋或漏擋。
- 時間欄位格式至少五種；有些 log 行有時間、有些沒有（observed 的 tool 行）。
- 多寫者靠「O_APPEND 一次寫整行」處理（gdb log）；跨輩子的附加檔靠位元組偏移區分；daemon 身體的輸出與 daemon log 混在同一個 stdout。
- 「best effort 寫」（observed）與「有讀者倚賴」並存，沒有規定誰負責保證一致。
- 這次沒在活樹的 log 裡掃到金鑰樣式，但對話原文副本（live／history）含工作內容與絕對路徑。
- 測試／scratch 殘留（`~/.aos/scratch` 3.6G）佔空間遠大於真正 stack 內的 log，沒有清理規則。
