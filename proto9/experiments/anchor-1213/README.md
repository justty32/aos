# anchor-1213：三條護欄型的錨（只做第一塊「描述」）

**這是什麼**：把我們自己寫了還是犯的三條規矩，寫成三個「識別器」，對一串錄下來的工具呼叫事件邊走邊判，每筆回 `idle／matching／matched／rejected`。只觀察：不導引、不擋、不接活的 agent、不叫模型、不靠 aos。純 Lua（5.1／5.4／5.5／LuaJIT 都過）。出處：`~/aos9/persist/company/tasks/007-lua-lib/think-502.md` 第 5 節提案、`argon-1212.md` (B)1/3/4、原話第 506 段。

**怎麼跑**
```
lua run.lua events/mixed.jsonl                      # 每筆事件後列出每條錨的結果
lua run.lua --json --ledger /tmp/l.jsonl events/mixed.jsonl
lua run.lua --only no-pkill events/no-pkill.jsonl   # 單獨一條
lua run.lua --reverse ... / --order a,b,c ...       # 換呼叫順序（stdout 不會變）
./test.sh                                           # 最後一行 TOTAL pass N fail M
```
檔案：`lib/json.lua`（小 JSON 讀寫）、`lib/shell.lua`（分辨「當程式跑的字」與「資料」）、`lib/events.lua`（讀事件檔）、`anchors/*.lua`（三條錨）、`run.lua`（疊在一起跑＋帳）、`CONTRACT.md`（識別器約定一頁）、`events/*.jsonl`（假事件）、`test.sh`。

## 事件格式
一行一個 JSON 物件＝**直接就是 Claude Code hook 的 stdin**（PreToolUse／PostToolUse），不另定格式。理由：真的 hook 給的就是 JSON，轉成別的格式本來就要先解析 JSON；在 Lua 裡寫一次解析器（約 110 行）比多一道轉換簡單，之後 hook 只要 `cat >> events.jsonl` 就接得上。
- 照抄的欄位：`session_id`、`transcript_path`、`cwd`、`permission_mode`、`hook_event_name`、`tool_name`、`tool_input`（Bash 的 `command`、Read／Edit／Write 的 `file_path`）、`tool_use_id`、`tool_response`（只有 Post；Bash 的 `interrupted`）。
- **拿不準**：`agent_id`、`agent_type`——子 agent 的識別。較新的 Claude Code 在子 agent 內的 hook 會帶，但沒有在真的 hook 上驗過；不帶的話錄事件的人要自己補。
- **自訂**：`ts`（記錄時間；hook 沒給，錄的人加；只進帳、不參與判斷）。
- 事件編號＝事件檔的行號（空行跳過但照算）。

## 識別器約定
見 `CONTRACT.md`（一頁）。重點：一條一檔、一個 session 一個實例、`finish` 只能給 `matched`／`rejected`、出軌要指到「第幾筆、哪一欄、第幾個 byte、哪個字」；runner 每筆都檢查，不合就 exit 3。

## 三條錨
- **env-clean**（`layer=veto`）：子 agent（有 `agent_id`；`SCOPE` 改成 `"all"` 就連主 agent 一起管）的 Bash 呼叫裡，若跑了觸發程式，就要在**同一個呼叫裡、它之前、同一個 shell 或上層 shell**清掉 `AOS*`、`CLAUDE_CODE_MESSAGING_SOCKET`、`CLAUDE_CODE_SESSION_ID`（出處 `wf/ws/main/notes.md`）。觸發：`aos`（任何子指令）、`eca-llm`、`eca.sh`、`eca-attach`、`eca-a2a-hook`、`eca-usage`、`llm-kernel`、`tracks-llm`、`human-llm`、`agent-src`、`aos-mcp`、`claude`、`codex`；`kernel`／`run.sh`／`real.sh` 只在路徑落在 `agent-1207/` 裡才算。算清掉：`unset $(env | grep … AOS …)`、`for v in $(env|grep … AOS …); do unset "$v"; done`、`env -i`（含 `env -i bash -c '…'` 包住的）、名字用 `unset NAME` 或 `env -u NAME`。`AOS*` 只有「整批」才算，逐名 unset 會被擋並說清了哪幾個。`( unset … )`、管線裡、`&` 背景裡的 unset 不算（傳不到下一個指令）。一個呼叫＝一段：沒觸發 `idle`、清乾淨 `matched`（payload 說誰用什麼清的）、沒清 `rejected`（指到觸發字）。
- **no-pkill**（`layer=veto`）：`pkill`／`killall` 被當程式跑就 `rejected`。算：前面有 `sudo／env／timeout／xargs／nohup／nice…`、在 `$(…)`、反引號、`( … )`、`bash -c '…'`、`eval '…'`、餵給 bash 的 here-doc 裡、`/usr/bin/pkill`。不算：引號裡給別的程式的字（`echo "do not pkill"`、`git commit -m '…pkill'`）、註解、`grep pkill`、`which／man／type／command -v pkill`、餵給 cat 的 here-doc、PostToolUse。第一筆 Bash 前 `idle`，之後 `matching`，流結束 `matched {bash_calls}`。
- **read-before-submit**（`layer=exact`）：`commit-request submit --files A B …`（PreToolUse）之前，同一 session 要「看過」每個檔，而且是在它最後一次被 Edit／Write 之後。看過＝跑完的（PostToolUse、沒被中斷）`git diff`，pathspec 是那個檔、它上層的資料夾、或不給（整棵）；或 Read 那個檔。`--stat／--name-only／--quiet…` 不算（沒看到內容）；`--dry-run` 不算交件。四種都用到：沒有待用的讀＝`idle`；讀了還沒交＝`matching`；交了且都讀過＝`matched`（payload：每檔在第幾筆、用什麼讀的、`exact／suffix` 比對）；有檔沒讀＝`rejected`（指到那個檔名，並說「讀過但之後被改」「那次 diff 用了 --stat」「被中斷」）。一次讀只抵一次交。**流結束還在 matching＝`matched`**，payload 列出「讀了沒交」的檔：規矩只管交件，讀了不交不違規。路徑：`--files` 是從 repo 根算；repo 根從 submit 的 `--repo` 或錨檔常數 `REPO` 來，都沒有就用「路徑尾巴」比對（已知會誤放：`old/a.lua` 被當成 `a.lua`，測試 3.16 故意留著）。

**shell 讀不準的地方**（盡力分辨，分不出的照下面算）：程式名來自變數或 `$(…)`（`$K -f x`）一律不算；`ssh host 'pkill x'` 不解析（遠端）；`find -exec pkill`、`alias`、函式定義裡的字不認；`case` 的 `pat)` 在 `$(…)` 裡可能讀錯；`eval` 多個參數時位移是近似；雙引號裡有跳脫時 `bash -c "…"` 內的位移可能差幾個 byte；`git diff` 沒有 `--` 時，像 `HEAD~1`、`a..b`、7 位以上十六進位、`main`、`origin/…` 的字當版本，其餘當路徑；`cat file`／`sed -n` 不算讀（照規矩只認 git diff 和 Read，要加是一行）；用 `sed -i` 改檔不算「改了」；未追蹤的新檔 `git diff` 其實看不到內容，這裡仍當讀過。

## 做完的觀察（這是驗證的目的）
**(a) 四種結果夠不夠用、哪裡卡**
- 對「一段」夠用：read-before-submit 四種全用上，而且自然。
- 卡 1：護欄是**沒有盡頭的流**，Argon 的「rejected＝退場」不適用。我加了「段」：一次 matched／rejected 後自動開新一段，runner 數段號。沒有這個，同一 session 第二次犯就沒法報。
- 卡 2：**點型的護欄沒有正面結論可說**。no-pkill 中途只有 idle／matching／rejected，matched 只能在流結束；env-clean 一個呼叫就是一段，matching 用不到。四種是「段」的語言，點型只用三種——不是缺，但寫的人要知道。
- 卡 3：**「流結束」必須強制定案**，否則 matching 永遠懸著。我定 finish 只能 matched／rejected，每條錨自己寫明怎麼算。
- 卡 4：**缺「分不出來」**。repo 根不知道時只能用路徑尾比對，硬判 matched（3.16 誤放）。目前把把握程度塞在 payload 的 `match: exact|suffix`；真要導引時應該是正式欄位（或第五種結果 `unsure`），不然上層會把猜的當確定的。
- 卡 5：在 PreToolUse 說 matched，其實是「**假如這個呼叫真的執行**」的條件式結論（見 c）。

**(b)「一段」用程式寫要幾行、麻煩在哪**
- 段的邏輯本身很短：read-before-submit 的「讀→（改了就失效）→交時逐檔對帳→用掉」約 40 行；env-clean 的判斷約 30 行；no-pkill 約 15 行。
- 麻煩全在**把觀察翻成語意**：事件給的是一串 shell 字串，不是「這一步讀了哪些檔、改了哪些檔、跑了哪個程式、環境裡有什麼」。為此寫了 shell 讀取（約 260 行）、路徑對齊（repo 相對／絕對／`~`、`cd` 後的相對路徑、`git -C`）、「什麼算讀」（`--stat`、中斷、同一呼叫裡 diff 完馬上交其實模型還沒看到）、session 分開。read-before-submit 全檔約 180 行程式碼，有一半以上是這些。
- JSON schema 確實表不了：先後順序、跨筆的資料比對（交的檔＝先前讀的檔）、失效（讀後又改）、「一次讀只抵一次交」都是程式。但更大的收穫是：**錨短不短取決於視角**。若有個視角直接給「這步讀／改／執行了什麼」（state 的第二個視角），三條各可縮到 20～40 行。先做視角，比先做 lua lib 的語法糖划算。

**(c) 三條獨立疊在一起有沒有互咬、沒順序行不行**
- 機制上不咬：每條各自狀態、每 session 一個實例、runner 給每條各一份事件複本。三種呼叫順序 stdout 與帳逐 byte 相同（測試 4.2、4.3）；單獨跑與一起跑結果相同（4.9）。沒順序完全可行。
- 語意上有牽連：`mixed.jsonl` 第 8 筆（`killall -q sleep; commit-request submit …`）no-pkill 要擋這個呼叫，read-before-submit 卻已說 matched 並把那次讀「用掉」——若導引真的擋下，submit 沒發生，後者的帳就錯了。觀察層彼此獨立，但 **matched 預設了「這一步會發生」**。
- 第 3 筆兩條 veto 擋同一個 `tool_use_id`、同樣 `deny`：可直接合併，不需要仲裁。輸出裡留了 `layer` 與 `wants {ctl, target}`，之後同目標不同 ctl 才仲裁。

**(d) 之後接「導引」時這個約定缺什麼**
1. **撤銷**：導引擋下某筆時，要能告訴各錨「第 n 筆沒發生」。做法二選一：判斷在 Pre、入帳等 Post（多一種「暫定」狀態），或 step 可回滾。
2. **ctl 不只 deny**：真接 eca 的 PreToolUse，還會想要「改寫指令」（自動在前面補 unset）、Stop 時塞話；改寫和 deny 互斥，才真正需要分層仲裁。`reason.why` 已可直接當給模型看的理由。
3. **時鐘**：現在只吃事件，沒有 tick；「十分鐘內沒交就…」這種帶時間的錨寫不出來（`ts` 只記帳）。
4. **段的身分**：段號是 runner 數的；導引要針對「哪一段」（例如哪一次 submit），payload 要帶穩定的 id（tool_use_id）。
5. **設定從視角來**：`SCOPE`、`REPO`、觸發清單現在是錨檔裡的常數；應該由視角提供（repo 根、這是不是子 agent），不然每條錨各猜一次。
6. **子 agent 欄位**要接上真的 hook 才知道是不是 `agent_id`。

## 讀視角的版本（12-13，線 alt-steps-1213）
**是什麼**：agent-1207 的 `eca-steps-hook` 把每一步原樣記成 `X/eca/steps/events.jsonl`，`eca-steps-view` 翻成 `view.jsonl`（一步一行：`read`／`wrote`／`ran`／`asked`，每項帶 `sure`；見 agent-1207 README「實作現況：步」）。這裡加一條讀它的路，驗「先有視角、錨才短」。原本的檔一個都沒改（`test.sh` 只在後面加第 8 節）。
- 新檔：`lib/view.lua`（照 `events.lua` 的樣子讀 view：一步當一筆「事件」，`hook_event_name` 填 `Step(<狀態>)` 給 run.lua 印）、`run-view.lua`（換掉 `events` 模組、預設 `--anchors anchors-view`，再 `dofile` 原本的 `run.lua`：同一套約定檢查、輸出、帳）、`anchors-view/*.lua`（三條錨只看 `read`／`wrote`／`ran`）、`events/paired.jsonl`（Pre 與 Post 共用 `tool_use_id` 的真實樣子，原本的四份是各自一個 id）。
- 跑：`eca-steps-hook X < 每一行` → `eca-steps-view X` → `lua run-view.lua [--json] X/eca/steps/view.jsonl`。`test.sh` 第 8 節自動做（要 python3 與 `../agent-1207/`，沒有就 SKIP），並排印出每個被判 rejected／matched 的呼叫兩版各說什麼。

**行數**（全檔／去掉註解與空行）：no-pkill 40／28 → 27／20；env-clean 121／98 → 52／43；read-before-submit 210／180 → 120／106。前兩條的 shell 判讀全部消失（`cleared` 由視角給：為這個程式清了哪些環境變數）。read-before-submit 只少了 `git diff` 的解讀（約 40 行）；剩下的大半是路徑比對（repo 根不知道時用路徑尾）與解 `commit-request submit` 的參數——視角沒給 repo 根，也不懂 submit，這兩樣還在錨裡。

**兩版判得不一樣的地方**（五份事件、41 個至少一版有結論的呼叫，36 個相同；第 8.3 項釘住這 5 個）：
| 呼叫 | 原版 | 視角版 | 為什麼 |
|---|---|---|---|
| no-pkill `toolu_nopkill_14`、env-clean `toolu_envclean_13` | 不看（只看 PreToolUse） | rejected | 這兩筆只有 PostToolUse。視角把每個呼叫算成一步、不分 Pre／Post，只看到 Post 的步照樣判。真的 hook 裡 Pre 與 Post 同一個 id、合成一步，不會判兩次 |
| read-before-submit `toolu_readbeforesubmit_07` | 不看 | rejected | 同上：假事件裡 submit 的 Post 是另一個 id，視角當成第二次交件，讀過的已被第一次用掉。真事件不會這樣 |
| read-before-submit `toolu_p03`（paired） | matched | rejected | Read 之後用 `sed -i` 改了檔再交。原版只認 Edit／Write 工具是「改」，視角的 `wrote` 也含 Bash 的 `sed -i`、`>`、`cp`… ——視角版對、原版漏 |
| no-pkill `toolu_p07`（paired） | rejected | matching（算一筆 unknown） | 指令 5000 多 byte，hook 截在 4 KiB，後面的 `pkill` 沒記到；視角說 `unknown`、不猜，錨不判、只在結束的 payload 數 `unknown`。原版讀的是整條指令。要擋的錨不能只靠截過的視角 |

其餘一樣，包括難的：`sudo`／`xargs`／`bash -c`／here-doc 裡的 pkill、`( unset … )` 傳不出來、`env -i bash -c` 包住的、被中斷的 `git diff` 不算讀（理由也照說）、`--stat` 不算讀、別的 session 的讀不算。視角版的 rejected 指到的 offset 跟原版同一個 byte（`ran` 每項帶 `at`）。
