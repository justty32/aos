蒐集（只列事實）：kernel／agent 兩份規範與相關規範的骨架，以及董事長第 451 段六點規範寫了什麼、程式做到哪（線 alt-dept-1212，12-12，alt/main 蒐集員；量時 `~/repo/aos` 在 `25a5ae96f`）。

標法：規＝`proto9/spec/aos/` 的檔加條號；程＝程式路徑加行號；「〔推論〕」＝我的讀法、沒查證。全程唯讀（`~/aos9` 只 `command ls`、`cat` 小檔、`stat`；沒讀信、沒下令）。

## 0. 兩份規範的骨架

**kernel**：`kernel.md` 0.6.0，分件兩份共 34 條。
- `kernel/01-exec-kill-add.md`（1～17）：exec／kill（1～5）、共通規矩（6～10）、add／rm／ls／procs 與本體放哪（11～17）。
- `kernel/02-再起-log-sock.md`（18～34）：停了再起（18～26）、log（27～29）、收死 proc 的 .sock（30～33）、kernel 底下的 kernel（34）。
- 管什麼：八個子指令 exec、kill、add、rm、ls、start、sleep、wake＋procs（13，把請求轉給 proc 的 sock）；名單在 `X/kernel/procs/<id>`（14～16）；狀態 running／stopped／sleeping（19），`ls -l` 另有 added（20、21）；kill 先讓它自己停、最多 5 秒才強收（3）；kernel 停時在跑的記 sleeping、再起自動叫醒（24）；巢狀 kernel（34），帶 as-kernel 的 agent 自己是 kernel（`ext/as-kernel.md` 0.3.0 第 1 條）；env 給 `AOS_PROC_SELF`、`AOS_KERNEL`（1、4）。
- 資源：kernel 規範沒有 cpu、mem、額度、時間上限條文（見第 2 節）。

**agent**：`agent.md` 0.9.0（執行中的本體），分件六份共 66 條：`agent/01`（1～13 對話 say／ask／listen／chat、ctl、status、history、system）、`02`（14～18 llm、tools）、`03`（19～25 hook 與事件）、`04`（26～37 再起、cwd、擱著、`--from`）、`05`（38～61 用量、被停、timer、mail、ext）、`06`（62～66 給圖）。

**agent 物件由哪些部份組成**：llm＝agent 14、`llm.md` 0.3.0；tools＝agent 17、18、`tooldef.md` 0.5.0；hooks＝agent 19～25、`hook.md` 0.2.0；mail＝agent 56～60、`mail.md` 0.4.0；history／system＝agent 13；goal、compact＝`ext/goal.md` 0.2.0、`ext/compact.md` 0.2.1；timer＝agent 51～55、`timer.md` 0.3.0；ext＝agent 61、`ext-common.md` 0.10.0（meta 與 .aosm 在 5～7）；cwd＝agent 28（agent 沒有自己的 cwd，用 proc 的：proc 8、kernel 5 的 `--cwd`，沒給就是本體夾）；用量＝agent 38～42；notes＝規範沒寫（`notes_path` 是安裝程式與 `wf/tools/compact_reload.sh` 的做法）。

**範本夾**（規範叫「原始碼」S）：`agent-src.md` 0.5.0 共 7 條。1：必須能 `kernel exec <S>` 起成一隻；3、4：預設放 `S/agent/{llm,system,tools/,hooks/<事件>/{notify,blockable}/}`，找檔 N > N.json > N.md > N.txt；7＋`ext-common.md` 5：帶哪些擴充寫在 `S/.aosm`（`{"meta":"meta.json"}`）指到的 `S/meta.json`（例 `{"ext":["agent","eca"]}`），agent 那級另有 `S/agent/.aosm` 與 `meta.json`（例 `{"ext":["goal","compact","tools-call","llm-self","aos-mcp"]}`；實物 `~/aos9/run/src/main` 一致，實測）。exec 唯一參數 `--cwd <絕對路徑>`（kernel 5）；實際叫法 `aos req <kernel> kernel exec --cwd <cwd> <S>`（`~/aos9/home/doc/agent.md`）。

**相關規範一覽**（版號取自 `spec/aos/README.md`）：`base.md` 0.5.0 基礎操作、版本號；`req.md` 0.1.0 往 .sock／.in／.out 發請求；`proc.md` 0.6.0 stop、state、cwd、log；`mail.md` 0.4.0 信；`timer.md` 0.3.0 時間到了跑程式；`hook.md` 0.2.0 事件到了跑程式、可擋；`llm.md` 0.3.0 llm 介面；`llm-kernel.md` 0.5.0 問模型的 kernel（模型名單、排隊、金鑰、流水帳、before_call）；`tooldef.md` 0.5.0 工具描述與呼叫；`ext-common.md` 0.10.0 `X ext ls／add／rm`；`eca.md` 0.17.0 畫面裡的 CLI 當 llm；`ext/eca-a2a.md` 0.4.0 畫面開著時把話投進 CLI 收件口；`ext/{goal,compact,tools-call,llm-self,aos-mcp,as-kernel}.md` 0.2.0／0.2.1／0.1.0／0.3.0／0.1.1／0.3.0；`agent-src.md` 0.5.0 範本夾；`webchat.md` 0.1.1、`wca.md` 0.3.0 網頁聊天頁當 llm；`home.md` 0.3.2 安裝佈局；`aos-cmd.md` 0.1.0 給人用的指令。「fsm」一詞規範條文裡沒有，只在 `map/` 兩處（`map/history/agent-本體v0.1.18起.md:55`、`map/wca.md:40`）。

## 1. namespace

- **規範**：`spec/aos/` 全夾（含 `map/`）grep namespace、bwrap、unshare：零筆。規範沒寫。原話段號（268、300～302、308、386、389、428、440）見 `03-cwd.md` 第 5 節，不重抄。
- **程式**：`proto9/` 只有 `experiments/maigpt-1209/maigpt.user.js` 一處無關命中。程式沒做。
- **12-09 bwrap 探路**（`wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md:9-17`，`a3a029e5b`）：
  - 可行〔實測〕：這台不用 root；bwrap 0.9.0、`unshare -Ur`、Landlock ABI 3；「全看不到」用 bwrap；原型在 bwrap 裡照跑，bwrap 裡再開 bwrap（kernel 底下的 kernel）也通；起一次約 10 ms。Landlock 只能 Permission denied、擋不了 unix socket。
  - 三個坑：① **unix socket 是後門**：隔離裡只要看得到上層 kernel 的 `K/.sock`（唯讀也算），就能叫外面的 kernel 起一隻沒隔離的 proc（實測成功）；tmux socket 同理；`--unshare-net` 擋不住（socket 走檔案路徑）。② kernel 用 SIGTERM 收 proc（kernel 3），bwrap 不轉給裡面，要墊轉訊號程式加 `--as-pid-1`。③ 清單漏東西時錯誤難認，cwd 不在清單裡默默變 `/`。
  - 設計時要他定的七件（`:151-159`）：隔離裡看不看得到別的 aos socket、清單放哪誰能改、tmux 畫面怎麼放、要不要 pid namespace、沒列處寫入怎樣、給 CLI 可寫設定夾＝讀得到憑證、網路先做到哪。
- **現在誰擋誰**
  - 誰能寄信給誰：**沒擋**。mail 1「收件人不驗寄件人」、4「"to" 不比對」、10「信不是授權："from" 不驗」；mail 規範沒有收件白名單。實物 `~/aos9/run/user/kernel/procs/main` 與 `agent/mail/.exec`、`.sock` 都是 `rwxr-xr-x lorkhan`（`stat`），同帳號誰都跑得動。
  - 董事長信箱「只有兩個窗口能寄」：靠**規矩與 prompt**，程式沒擋。出處：原話第 440 段（「剩下的就是要靠namespace或prompt讓他們別寄」）；`wf/workflows/common/rules-card.md:24`；`wf/company/README.md` 第 0 節「董事長的信箱」；`wf/ws/alt/notes.md:40`（「子 agent 不寄，派工時在 prompt 裡講明」）；main/main 的記錄是「namespace 還沒有做，現在只靠規矩與 prompt 擋」。
  - 誰能讀誰的根：沒擋。`read_file`、`list_dir` 範圍不限（`proto9/tool/README.md:52`）；「活樹不碰」是規矩卡硬規則 1 的文字。
  - 工具能寫哪裡：`write_file` **程式擋**只准 cwd 底下：`proto9/tool/lib/aostool/writefile.py:1-8`（說明）、`:22-66`（從 cwd 開 fd、每段 `O_NOFOLLOW`、`..` 與連結指出去都擋）、`:146-168`（`OutsideCwd`；也不寫進自己的本體夾）。只管這一支。eca 的 Claude Code 自己的 Bash、Write 不經 agent、不驗參數（eca 7），範本還用 `--dangerously-skip-permissions`（`proto9/install/install:134-136`），那邊沒有程式擋。
  - llm 金鑰：llm kernel 6～10 只擋失手，第 10 條「同一個 Linux 帳號的程式照樣讀得到…要擋住用執行環境」。

## 2. 資源上限與量法

- **規範**（grep limit、quota、nice、rlimit、budget、額度、上限）：
  - kernel、proc、agent：沒有 cpu、mem、額度上限。proc 13 的「上限」只指 `X/log` 超過 1 MiB 留最後 64 KiB，並註明「跑著的時候沒有上限」（`proc/02-log與歸proc.md:20-21`）。
  - 額度只記不擋：llm kernel 14「用了多少都照送」；12 流水帳 `L/llm/ledger/<日期>`（t、from、preset、model、in、out、sec、rc）；13 `llm tokens [--day]`；15～19 `before_call` hook 可擋（rc 5），18「要擋額度的，hook 裡自己叫 `L llm tokens`」。
  - 時間與次數：kill 等 5 秒（kernel 3）；hook 預設 60 秒（hook 8、9）；`agent ask -t` 預設 600 秒（`agent/01…:13`）；goal `-m` 總提醒次數、`-n` 連續無進展次數（`ext/goal.md:6`，沒設 `-m` 無上限）；llm kernel 4 同時送的有上限、排隊；webchat 8、9 排隊與字元 limit。工具與 llm 呼叫逾時：規範沒寫。
- **程式現有上限**：`proto9/experiments/agent-1207/agentbase.py:19` `LLM_TIMEOUT, TOOL_TIMEOUT, HOOK_TIMEOUT = 300, 300, 60`（註解「ours (no spec)」），`:21` `ASK_TIMEOUT = 600`；工具逾時 `agenttools.py:100,150,169`。測試整支上限：`run.sh:6` 900、`run-webchat.sh:6` 600、`real.sh:4` 300、`eca.sh:4` 1800、`aos/tests/shell.sh:3` 120、`tool/test.sh` 300（`tool/README.md`）；單呼叫 `tests/lib.sh:4` 20。品管帽（`wf/company/hats/qa.md:27-28,40`）每套 `timeout -k 10 1200`、全部 `nice -n 19`、`run.sh` 約 4 分鐘；其餘各套與整輪八套耗時沒記；**沒有 cpu、mem 欄**，回報只有 TOTAL 與 FAIL。
- **真 claude 一百次**：原話第 406 段（`proto9/spec/aos-原話/第395段起.md:26`，haiku、上限一百次）；記在 `wf/ws/eca-aos/公司與成本-過去找到的-1212.md:94`；計數在 `wf/ws/eca-aos/notes.md:49`（「10／100」）。程式沒擋。
- **量法**
  - `agent tokens`（agent 38～40）：last／total；沒帶 usage 寫 `-`。對 eca-claude 回 `(2 calls without usage)`（`wf/company/README.md:92`，實測）。agent 42：帳規範不定、agent 不自己記。
  - llm kernel 流水帳：只有走 llm kernel 的才有；eca 走 Claude Code 自己的帳號〔推論，依 eca 5〕。
  - `eca-usage`（`proto9/experiments/agent-1207/eca-usage`、`ecausage.py`）：對閒著的 Claude Code 畫面打 `/usage` 讀百分比（原話第 431 段）；沒裝進 `~/aos9/home`（`wf/company/hats/finance.md:36-48`）。`peek usage`（eca 4）規範有。
  - `~/aos9/persist/{main,alt}/repo-aos/ledger.json`：欄 task、account、start_pct、end_pct、used、quota_given、asks、collisions、report_chars、note；main 那份現 1 列（實測）。規則 `wf/company/README.md:75-100`（只記不擋；額度不換 token；百分比是整帳號的）。
  - `wf/workflows/resources.md`：`:49` 重運算一律 `nice -n 19`、「用到 80% 是上限不是目標」；`:58` CPU 不鎖、並行 build 別超過兩個；`:9` 純運算、跑測試不取鎖。記憶體上限只在 `wf/company/README.md:190`（「記憶體上限 6G」，出自 skyrim 對照，不是本 repo 定案）；`:69` 任務單「機器資源」欄沒寫就照現行。

## 3. prompt

- **規範**：agent 13 有 `agent system`、`system set`；agent-src 3、4 有 `S/agent/system`；llm 介面把 system 當 stdin 一欄。規範沒規定 system 寫什麼、分哪幾段。
- **程式怎麼交**：`proto9/experiments/agent-1207/ecalib.py:146-204` 把 system 變成 `--append-system-prompt`（Claude Code）或 `developer_instructions`（codex）；`eca-llm:84` 傳 `req['system']`。
- **eca-claude 範本**：來源 `proto9/install/eca-claude-system.md`，697 bytes、4 行；`proto9/install/install:125-148` `mkeca` 抄成 `agent/system.md`，有筆記路徑時接一行 `Your notes: $2 (from the folder you work in, unless absolute); read them first, keep them current.`（`:143`）並寫 `notes_path`。分段：①「You are an aos agent (an eca): this CLI is both your screen and your llm; your root is $AOS_AGENT_SELF.」②列十支 MCP 工具名、「write_file writes only under your cwd」③讀 `$AOS_HOME/doc/agent.md`④「Words put into your screen by aos (shown as "Message from @aos-notify" or @<another agent>) are your normal work…」⑤Your notes。實物：`~/aos9/home/src/eca-claude/agent/system.md` 816 B、`run/src/main` 813 B、`run/src-alt/main` 812 B。
- **其他範本 system**：`home/src/eca` 422 B 兩行；`home/src/alice`（假模型，fsm 型）29 B「You are alice, a test agent.」；沒有專屬的「fsm 預設 system」範本。
- **`$AOS_HOME/doc/agent.md`**：`~/aos9/home/doc/agent.md` 2254 B、44 行（＝`proto9/install/agent.md`）；段：Yourself、Mail、An agent under you、Tools。
- **三個範本夾**（`~/aos9/run/{src,src-alt,src-user}`）：`src/main` 與 `src-alt/main` 跟 `home/src/eca-claude` 比，只差兩處：Your notes 那行（`wf/ws/main/notes.md`／`wf/ws/alt/notes.md`；home 版是 `wf/ws/eca-aos/notes.md`）、llm 路徑與 11 個工具連結改成經 `~/aos9/home` 的絕對路徑；`src-alt` 與 `src` 的 system 只差筆記那行。`src-user/main`：system 154 B（"A human is behind this agent; there is no model. Talk to them by mail…"）、llm＝`human-llm --mode ack`、無工具、無 hook，抄自 `home/src/human`。另有 `src/repo-aos`（kernel 範本，只有 `.aosm`、`.exec`）。
- **職務 prompt（帽子任務書）**：`wf/company/hats/` 的「任務書」段約 qa 2.9 KB（第 11～46 行）、finance 1.5 KB（49～61）、release 1.3 KB（23～36）、steward 1.6 KB（43～55）；開頭「你戴〔帽〕帽子。先讀 rules-card.md」，之後可寫範圍、不碰 `~/aos9`、回報格式。這是貼給子 agent 的任務文字，不放進 `system.md`。
- **dispatch 配給包**（`wf/workflows/dispatch/kits/`，proto8 那一代派 fsm agent 用）：分層 `general.A.txt` 1671 B、`site.txt` 843 B、`site.gpt.txt` 126 B、`roles/{gather,review}.txt`、拼好的 `gather/system.txt` 3309 B、`gather/tools.json`（26 支）、`gather/llm.json`，說明 `kits/README.md`。proto9 對應物：沒查到（proto9 就是一個 `agent/system.md`＋`doc/agent.md`）。

## 4. 通用工具

- **`proto9/tool/`**：`base/` 十支、`lib/aostool/`、`p9ft/`（給人用的 FUSE 掛樹，不是工具）。參數 stdin 一個 JSON；錯誤一行 `<工具>: error: <代號> <原因>`、退 1（`tool/README.md`）。
  - `now` 現在時間（`local` 印本機）；`json_get` 取 `檔#/指標` 一格（太大印 `[too big]`，也讀 .md）；`json_ls` 列鍵；`index_view` 透過 `_index.json` 看；`mail_send` 寄信（`to` 或 `re`、`re_id`、`status`、`title`、`text`、`keep`；要 `AOS_AGENT_SELF`）；`mail_ls`（`new`、`all`、`n`）；`mail_show`（看完就沒、`keep` 留）；`read_file`（預設 20000、最多 200000 bytes，不開 fifo／裝置，15 秒逾時，範圍不限）；`list_dir`（`depth`≤10、`limit` 預設 200，15 秒，範圍不限）；`write_file`（`new`／`replace`／`append`，只准 cwd 底下）。
  - 不給跑指令的工具、一輪不設步數上限（原話第 359 段，`tool/README.md`「讀檔、列夾、寫檔三支」）。
  - 其他包是擴充不是工具夾：goal（`goal_done` 工具由 `goal set` 當場掛，`ext/goal.md:7-8`）、tools-call（外面經 `X agent tools call` 叫，返回碼 4＝工具失敗）、compact（`X agent compact`）、aos-mcp（程 `agent-1207/aos-mcp`）、llm-self。
- **eca 給 Claude Code 的清單**：＝該 agent 的 `tools ls -j`（aos-mcp 2 每次重問），範本就是上面十支。**與 fsm 的差**：fsm 把 tooldef 當 `tools` 欄送模型，agent 驗 inputSchema、跑工具、發 before_tool／tool（agent 17、19、22、24）；eca 是 CLI 自己叫工具、回覆不帶 calls（eca 5），經 aos-mcp 叫 aos 的工具；CLI 自己的 Bash、Write 不經 agent、不發 before_tool／tool（eca 7，要擋用 CLI 自己的 hook）。
- **怎麼加**：agent 17 `X agent tools add <絕對路徑> [--name][--desc]`（合 tooldef、跑得動，記路徑不複製），或連結放 `S/agent/tools/`（agent-src 4）；擴充用 `X agent ext add`（agent 61）。
- **agent 自己加**：規範沒有專條，也沒有「演化」一詞。能對它 say 的都能呼叫它的子指令（mail 10 同理），所以它用殼 `aos req "$AOS_AGENT_SELF" agent tools add <絕對路徑>` 加得進去（`doc/agent.md` Tools 段教這句）〔推論：規範沒禁也沒擋〕。

## 5. 溝通

- **mail**（`mail.md` 0.4.0，11 條）：欄位（2）必有 id、from、to、at、status、title，可有 text、re、reply_to；status 六種 REQUEST／PROGRESS／DONE／BLOCKED／NEEDS-USER／FAILED（3）；號碼 n（6）收寄同一串不重用，寄出信的 id＝它在寄件人信箱的號碼，`--re` 吃收到那封的 n，讀完不在了改 `--to` 加 JSON 的 `re`（7）；讀完就沒、`--keep` 才留，`ls` 不算讀（8）；寄給停著、睡著的：投遞程式 `R/agent/mail/.exec put` 檢查後先放好、R 起來才編號發 `new_mail`，信不叫醒對方（4、5；程 `mailspool.py`、`mail-exec`）。
- **通知**（9）：`new_mail` 事件，出廠 hook `mail_notify`（程 `agent-1207/builtin/mail_notify:11`，最多列 5 封）對 agent 自己 say `[mail] N new: #n STATUS from <from>: <標題>…`。eca 上這行經 a2a 投進畫面：畫面開著時 `eca-a2a` 把本輪的話投進 Claude Code 收件口，每則寫寄件人、沒有就寫 `aos-notify`（`ext/eca-a2a.md` 1、2；程 `ecaa2a.py` 檔頭、`eca-a2a-hook` 檔頭：SessionStart 記 session id 與收件 socket，UserPromptSubmit／Stop 寫回執到 `X/eca/a2a/events.jsonl`）。畫面關著時 eca-llm 跑 `claude -p`、一輪問一次（`wf/ws/eca-aos/原型下一輪-待辦清單.md:166`）。
- **規範沒有**：群發、轉寄、附檔、對話串（只有 `re` 指單封）、已讀回條、收件白名單、寄件人驗證。查對方狀態不在 mail 裡：用 kernel `ls -l`（20）、讀對方 `X/state`（kernel 21）、`agent status`（agent 8）。
- **say／listen**（agent 1～6）：say 交一句話進對話、收下就回 id；ask 等回答；`listen <id>` 拿那句的回答；chat 連續 say＋listen；對方要在跑；`--from` 自報不驗（35～37）。mail 檔頭：say／ask 是現在說、進對話；mail 是放著，停著睡著也收得到，有 status、有回信，「信不進對話」。
- **信以外的管道**：say／ask／chat；`emit`（agent 20）；對根基直接發請求或經 kernel `procs <id> <argv>`（kernel 13）；timer、hook 叫它；共用檔案（`persist/`、repo）；p9ft 唯讀樹 `~/aos9/mnt/agents/tree/…`（`wf/company/README.md` 第 0 節）。
- **12-12 不順**（一句＋行號）：`wf/ws/alt/notes.md:21` n 跟 id 不同（n=6 的 id 是 7）、回信 `re` 要 n；同行：一件調查拆成七封陸續補充、沒有對話串；同行：新信通知是畫面一行字、寄件人路徑被截斷（`…/procs/ma`）；同行：讀了就消失要記得 `keep`、不知道對方讀了沒、信裡指到的 commit 要自己對；`wf/ws/alt/notes.md:49`、`wf/ws/main/notes.md:21`：董事長信箱沒有模型、不提醒新信；`wf/ws/main/notes.md:17`：寄給 alt/main 的 REQUEST 一直等不到 DONE（對照 `alt/notes.md:32`：alt 12:50 已回）；`wf/ws/main/notes.md:34`：main 畫面沒有 aos MCP 工具、下次重起才有。「沒收到」「重寄」兩詞兩份筆記都沒命中。
- **未解的洞**（`wf/ws/eca-aos/原型下一輪-待辦清單.md:59,61`）：185 畫面的夾沒被 Claude Code 信任過就投不進去；186 T 秒過了才收到會答兩次；188 斜線開頭那輪卡住；199 第一次用 `--dangerously-skip-permissions` 可能跳確認畫面（`thinking/2026-12/09/洞191起-第十七輪.md:100-101`）；201 eca-a2a 2 要補「system 要告訴 CLI 投進來的話是它的工作」（現行 system 第 4 行已寫，規範沒補）。另 `:166-169`、`:190`：eca 用 `-p` 跑一半時沒有管道灌新話（第 376、420 段），還沒定。

## 6. hook

- **規範**：`hook.md` 0.2.0 共 13 條：掛法 `R D hook <事件> add [-b] [-t S] <絕對路徑>`、`rm`、`ls`、`ls -a`（4～7）；不加 `-b` 只通知、依序一個一個跑、不等（8）；加 `-b` 等它、非 0 或逾時或當掉就擋、只能掛在 `before_` 事件（9）；多支依序、一支擋就停（10）；擋時 stdout 當理由（11）；叫不起來就放行並印警告（12）；預設逾時 60 秒；env 有 `AOS_HOOK_EVENT`（1）。
- **事件名**：agent（agent 19）共 12：received、done、tool、llm_failed、status、cancelled、started、parked、llm、before_received、before_tool、before_llm；`emit`（20）可發自訂名但不能發這些與 before_ 開頭的；`new_mail`（mail 9，用 emit）、goal 三事件。llm kernel 只有 `before_call`（15）；webchat 有 `before_send`（`wcconv.py:124`）。**kernel、proc 沒有 hook**（`kernel*.md`、`proc*.md` grep hook 無條文）。`on_mail`、`on_stop`、`before_shell` 規範沒有（agent 19：能跑指令的工具由 `before_tool` 的 `-b` 擋）。
- **能做什麼**：擋（`-b`；擋工具時理由當結果回模型，擋收話時 say／ask 非 0，擋問模型時這輪停下回 idle）；改——只有 `before_tool` 的 `-b` 能改參數（agent 22），llm kernel 的只擋不改（16）；跑程式與加字＝notify hook 本來就是跑程式，`mail_notify` 對自己 say 就是加字；沒有專門往 prompt 加字的 hook 點。
- **程式實作**：`agent-1207/agentbase.py:9-10` `EVENTS` 就是上面 12 個，全有發：`fire` 在 `agentround.py:138,155,225,227`、`agenttalk.py:43`、`agenttools.py:107,163`、`agentusage.py:30`、`agentctl.py:122`、`agent.py:173,249`；可擋的 `gate` 在 `agenttalk.py:28`（before_received）、`agentround.py:111`、`agentcompact.py:67`（before_llm）、`agenthook.py:81-89`（before_tool）；`llm-kernel:117-120` before_call（rc 5）。只有規範沒程式：沒查到。
- **現在實際在用**：每隻 eca 範本掛 `agent/hooks/new_mail/notify/mail_notify`（實測，`src-user/main` 沒有）；Claude Code 畫面 hook `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main/eca/a2a/settings.json`（SessionStart、UserPromptSubmit、Stop 都叫 `~/aos9/home-20261212b/lib/agent-1207/eca-a2a-hook <根>`，用途記 session 與寫回執，另有 `crossSessionInbound`）；repo `.claude/settings.json` 只有 SessionStart（matcher compact）叫 `wf/tools/compact_reload.sh`（compact 後重讀使用者偏好與最新 HANDOFF，檔頭 `:1-8`）。規範 compact 8：自動壓要自己掛 hook 或 timer；現行範本沒掛。規範有、現有範本沒掛的：`before_tool` 擋指令（agent 23，「預設不掛」）、`llm` 事件記帳（agent 42）、`before_call` 擋額度（llm kernel 18），皆沒查到有掛。

## 沒查到的

- 整輪八套的總耗時與 cpu、mem 記錄。
- 真 claude 一百次上限的程式強制。
- 「namespace 七件事」（`wf/ws/eca-aos/notes.md:47`）的逐條清單是否就是探路報告那七件。
- 「沒收到」「重寄」在兩份筆記的命中。
- proto9 裡對應 dispatch kits 的分層 prompt 配給包。
- 規範對「agent 自己註冊自己的工具」的明確條文。
