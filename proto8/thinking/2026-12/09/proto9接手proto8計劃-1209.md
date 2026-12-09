這份是 AI 擬的計劃（不是決定）：裝一份真的 proto9、接手 proto8（`~/aos-home`）要做哪些事、照什麼順序做、哪幾題要使用者裁；只擬，沒有動手。

← [2026-12-09](README.md)｜底稿：[模仿proto8要做到哪-1208](../08/模仿proto8要做到哪-1208.md)｜方向：`proto9/spec/aos-原話.md` 第 225、226、238 段

12-09 早上（公司 WSL）調度者派的計劃線寫的（線 takeover-plan-1209）。讀了底稿、第十四輪任務書、安裝程式與原型的 README、12-08 晚的討論記錄、`wf/` 全部，並唯讀看了這台的 `~/aos-home`（只用 `ls` 和讀檔，沒有下任何 aos 指令）。

## 總結（半頁）

**準備就緒＝下面 13 項「一定要」全打勾。** 一句話版：第十四輪交件、工具包、aos mcp、eca 出廠原始碼夾、一頁給 agent 的短文件、起停指令、直接關機隔天接得上、兩個 Claude 帳號、兩隻 eca 互相寄信、wf 的壓縮重讀接上、殼設定保護、19 隻舊 eca 盤點完、試用 eca 跑滿一天加一夜。驗法寫在第一節。

**步驟（11 步；②③④⑥ 可以同時做；⑩ 不可逆）**
1. 使用者看這份、裁下面四題、點頭（閘一：開新工作）。
2. 最小工具包（opus，半天）。
3. aos mcp（opus，半天）。
4. 盤點 19 隻舊 eca（sonnet，1 小時，唯讀）。
5. 接起來：裝進安裝程式、eca 原始碼夾、短文件、起停指令（opus，半天；等第十四輪和 ②③）。
6. wf 這邊：壓縮重讀腳本加 proto9 那條路、入口文件的改稿先備好（opus，2 小時）。
7. 試裝到 `~/aos9`，試用 eca 跑一天，當天 17:00 真關機、隔天早上驗（sonnet 跑檢查＋使用者，跨一夜）。
8. 使用者看清單全勾，說「換」（閘二）。
9. 換的那天：舊 eca 寫交接 → 使用者停 proto8、改殼設定 → 起 proto9、起 eca → wf 入口文件交件（都還退得回去）。
10. 使用者自己拿掉 `~/aos-home`（**不可逆**；建議先打包留兩週）。
11. 家機照 7～10 再做一次（先查原型那 3 項紅）。

最快的時程：第十四輪今天（12-09）交件 → ②～⑥ 今明兩天 → ⑦ 跨 12-10 那一夜 → 12-11 早上換。

**要使用者裁的四題**（細節在第九節）
1. 舊對話怎麼帶過去？推薦：eca-aos 一家用「新對話＋交接檔」；別的專案那 15 隻沒有筆記檔，用「新 eca 接上舊的 Claude 對話 id」，試用期驗過接得上才這樣做。
2. 19 隻舊 eca 全部重建，還是只建最近兩週用過的？推薦：只建兩週內用過的，其餘把設定匯出留著。
3. 換的那天，誰對舊的 proto8 樹下指令（叫舊 eca 寫交接、停樹）？推薦：你當天一次授權 eca-aos 做這兩件；拿掉 `~/aos-home` 照舊是你自己。
4. `agent-1207` 要不要搬出 `experiments/`？推薦：換之前不搬；換完穩一週再搬到 `proto9/aos/`。

---

## 一、準備就緒清單

每項有驗法；全部是「做了、有證據」才打勾。驗法裡的指令都在暫存樹或 `~/aos9` 跑，不碰 `~/aos-home`。

### 一定要（13 項）

| # | 項目 | 驗法 |
|---|---|---|
| R1 | 第十四輪交件：eca（至少 Claude Code）、安裝程式接上 eca、洞 162 修好 | `./run.sh` 0 FAIL；`proto9/install/test.sh` 0 FAIL；`eca.sh` 的 Claude Code 那節全 PASS（codex、pi 可以 SKIP） |
| R2 | 最小工具包：proto8 現成的 `json_get`、`json_ls`、`index_view`、`peek_now_time`（改名 `now`）包成新規範的工具夾；另寫三支薄殼 `mail_send`、`mail_ls`、`mail_show`（讀 JSON、轉成 `$AOS_AGENT_SELF agent mail …`） | 裝出來的 `tool/` 每支過 `iface-check`（tooldef）；在一隻跑著的 agent 上 `tools call` 每支各一題、答案對；樹裡 `grep -r ~/repo` 沒東西（不靠 repo） |
| R3 | aos mcp（見第六節）：一支 `aos-mcp X`，列工具＝`X agent tools ls -j`、叫工具＝`X agent tools call` | 不連網的測試：用 JSON-RPC 打 initialize、tools/list（跟 `tools ls -j` 一樣）、tools/call（返回碼 0／4／其他對到 isError）、`tools add` 之後送 list_changed、取消會收掉那支工具；真 CLI：Claude Code（haiku）在對話裡叫到 `mcp__aos__now` 和 `mcp__aos__mail_send` |
| R4 | eca 出廠原始碼夾 `src/eca-claude`：短的 system、R2 那幾支工具、Claude Code 帶上 aos mcp、帳號照 env、能指定接上一個既有的 Claude 對話 id | 複製一份 → `kernel exec` → `open` → `tmux attach` 講一句 → 在畫面裡 `/mcp` 看得到 aos；關畫面後 `agent ask` 照樣答，而且是同一段對話 |
| R5 | 一頁給 agent 讀的短文件 `doc/agent.md`（怎麼看自己、寄信收信、派一隻下去、有哪幾支工具）＋ R4 的 system | 兩份加起來 ≤ 3 KB；一隻只讀過它們的全新 haiku eca，能寄信給另一隻、收到回信、說出回信內容 |
| R6 | 起停指令 `aos9-up`／`aos9-down`（安裝程式附的小腳本，不進規範）＋殼設定範例 | `aos9-up` 之後 `kernel ls -l` 每隻 running；`aos9-down` 之後 `pgrep -f ~/aos9` 沒東西、kernel 的名單每隻記 sleeping |
| R7 | **直接關機後隔天接得上**（見第三節） | 暫存樹 `kill -9` 整群後 `aos9-up`：每隻回到 running、Claude 對話 id 沒換、停機時寄來的信有收到、沒有殘留 sock 造成的錯；再加一次真的 17:00 關機、隔天早上同樣驗 |
| R8 | 兩個 Claude 帳號：照第 225 段第 5 題，起兩個 kernel（預設帳號一個、帶 `CLAUDE_CONFIG_DIR=~/.claude-alt` 一個） | 各起一隻 eca，只看那個值：`tr '\0' '\n' < /proc/<pid>/environ \| grep '^CLAUDE_CONFIG_DIR='`；alt 那隻的對話檔出現在 `~/.claude-alt/projects/` |
| R9 | 兩隻 eca 互相做事：寄信、收到信被叫起來、回信；跨兩個 kernel 也通 | 甲寄乙一題 → 乙的 `new_mail` 讓它答 → 甲收到回信；甲、乙分在兩個 kernel 再做一次 |
| R10 | wf 的壓縮重讀接上 proto9：`wf/tools/compact_reload.sh` 認得 proto9 的 agent、找得到它的筆記檔；它的測試跟著加 | 帶假的 `AOS_AGENT_SELF` 跑腳本，印出的筆記路徑對；`wf/tools/tests/test_compact_reload.sh` 全過；試用 eca 真的 `/compact` 一次，接回來第一句就讀了筆記 |
| R11 | 殼設定保護（試用期就要）：殼設定那段「不在 agent 的殼裡」的判斷加上 proto9 的 env（見第八節第 3 條） | 在試用 eca 的 Bash 裡 `echo "$AOS_HOME"` 是 proto9 那份、`AOS_AGENT_SELF` 有值 |
| R12 | 19 隻舊 eca 盤點完、設定匯出（見第二節） | 一張表 19 列（名字、工作夾、帳號、Claude 對話 id、筆記檔、最後動過）；照第 2 題要重建的那幾隻，system 與工具清單已抄到新的原始碼夾 |
| R13 | 試用 eca 在真的那份（`~/aos9`）上跑滿一個工作天＋一次 17:00 關機 | 試用記錄裡沒有「卡住、當天做不下去」的項目；有的都修了或使用者說可以先不管 |

### 可以之後補

| 項目 | 為什麼可以晚 |
|---|---|
| codex、pi 的 eca 原始碼夾與 aos mcp 接法 | 這台 19 隻舊 eca 全是 Claude Code；第十四輪會測到三家，接 mcp 的寫法第六節已列 |
| 派工的工具（`agent_exec`、`agent_say`、`agent_ls`） | 調度者現在派工靠 Claude Code 自己的 Agent 工具；先寫成短文件裡的幾行指令 |
| `json_set` 一族、`math` | 交件走 commit-request 的 `--op`，不靠它們；要的話照 R2 的做法加 |
| 使用者專區（`user-brain`、`aos-user`）與授權驗證 | 驗證還在「先放著的」（第 150 段）；試用期問題放 `wf/user`、授權回到他當面說 |
| llm kernel | 試用期不要不經 CLI 的 agent（第 225 段第 4 題），eca 不經過它 |
| 樹狀檢視（FUSE）、開機自動起、當掉自動再起、清理 | 規範還沒有或他說等有需要再做 |
| Claude Code 自己派的子 agent 只給唯讀工具（proto8 的 `tools_sub`） | 先記成邊緣狀況（第八節第 6 條） |
| `quiet`、`autoreply_tick` 這類 proto8 hook | proto8 的 hook 系統；要再照 hook介面重寫 |
| 家機 | 家機要另外做第 11 步；公司換好不用等家機 |

## 二、頂層（eca-aos）和使用者那些 eca 怎麼搬

**先講結論：aos 這邊的對話搬不過去，但 Claude Code 自己的對話檔不在 `~/aos-home` 裡，拿掉 `~/aos-home` 不會刪到它。** 這台實際看到：eca-aos 現在那段對話在 `~/.claude-alt/projects/-home-guanyu-repo-aos/<對話 id>.jsonl`（約 10 MB），`~/aos-home/.stack/…/eca-aos/claude/transcripts/` 只是連到它的連結；對話 id 記在 `…/claude/session.txt`。所以「接得上」有兩條路，是第 1 題。

**這台的舊 eca 一共 19 隻，全是 Claude Code**（12-09 唯讀看的）：

| 樹 | eca | 工作夾 | 帳號 | 有筆記檔 |
|---|---|---|---|---|
| repo-aos | eca-aos、eca-aos-core、eca-aos-kb、eca-aos-templates | `~/repo/aos` | alt | 有（`wf/ws/eca-aos/…/notes.md`） |
| （根） | eca_main | `~` | 預設 | 沒有 |
| guanyu | ops、ops-data、ops-field、smr、smr-dev、smr-main、smr-qa、mese、model-entry | `/mnt/c/code/guanyu/…` | 預設 | 沒有 |
| mine_arena | main | `/mnt/c/code/mine/arena_cheater` | 預設 | 沒有 |
| mine_skyrim | main、dev | `/mnt/c/code/mine/modding_skyrim` | alt | 沒有 |
| mine_paper | org-planner-fable | `/mnt/c/code/mine/paper_readings` | alt | 沒有 |
| mod_tome4 | main | `/mnt/c/code/mine/modding_tome4` | alt | 沒有 |

（不是 eca 的 agent-fsm 那批——`eca-aos-sol-3／4`、mine_* 底下的那些——照第 225 段第 4 題試用期不搬。）

**每隻要搬走的東西都在 `~/aos-home/.stack` 裡、拿掉就沒了**：它的 system 文字、工具清單、hook 設定、`notes_path`、對話 id。所以第 4 步先把這些抄出來：

- eca-aos 一家：新的原始碼夾放 repo 的 `wf/ws/<名>/def/`（跟著 git 走、兩台共用，跟 proto8 家機的 `wf/ws/main/def/` 同一種放法）。
- 別的專案那幾隻：放 `~/aos9/defs/<名>/`（不進這個 repo；那些專案是他私人的）。

**搬的流程（每隻一樣）**：舊的寫交接（或記下對話 id）→ 新原始碼夾 `kernel exec` 起成一隻（cwd 用原本的工作夾、帳號照原本的）→ 第一句叫它讀交接（或接上舊對話 id）→ 問一句「你在做什麼」確認接得上。

**eca-aos 自己**：照現在的習慣，換之前把 `wf/HANDOFF.md` 寫好；新的那隻起來，`compact_reload.sh` 那條路一樣會把 HANDOFF 印給它（R10）。舊 proto8 的 `mailbox_peek` 信箱裡沒讀的信，換之前要清空或抄進 HANDOFF，因為新的信箱是空的。

## 三、直接關機再開機，接不接得上

**現在的原型接不上**：kernel 被直接收掉（沒先停）時，名單上的 agent 還記著 running；kernel 再起時原型把它們改記成 **stopped**、寫一行 log，**不會自動叫醒**（`kernlib.py` 的 `load`）。規範允許這樣（kernel 第24條「沒來得及收就死了，自己處理」、第32條「再起時不另外掃」）。proto8 現在是整棵自動再起，所以要補：

- **做法（實作，不改規範）**：`aos9-up` 起 kernel 之後，把「這次開機被改成 stopped」的那幾隻 `start` 回來（kernel log 有那一行可以認；人自己 `kill` 的不會有這行，所以不會被誤叫起來）。也可以改成 kernel 自己把它們當 sleeping，這是實作選擇，交給第 5 步的人。
- **WSL 每天 17:00 關機當成直接收掉**：不要假設行程會收到 SIGTERM。

**要驗的（R7）**，在暫存樹先驗、再拿真的 17:00 驗一次：

1. 起兩個 kernel、各一隻 eca（一隻開著畫面、一隻在答題中），然後 `kill -9` 整群（含 tmux）。
2. 停著的時候寄一封信給其中一隻（應該進 spool）。
3. `aos9-up`：每隻回到 running；`open` 之後是同一個 Claude 對話 id；停機時寄來的信被收進來、`new_mail` 讓它答；log 沒有 Traceback；沒有「sock 檔還在、連不上」的錯（第32條說留下的照舊留著，要確認 kernel 與 agent 起來時處理得了舊 sock）。
4. 答題中被收掉的那一輪：照 agent 規範是擱著（`ctl retry` 叫得回），確認它不會一起來就重做一次、也不會整個不見。

## 四、`wf/` 裡寫死 proto8 的地方

12-09 用 `grep` 掃了 `AGENTS.md`、`.claude/`、`wf/`（不含 `session_logs`、`inbox/done`、各 `reports/`、`wf/user/`、生成物）：認的字是 `AOS_STACK`、`AOS_PARENT_STACK`、`AOS_WS`、`AOS_DAEMON`、`AOS_LLM_KERNEL`、`AOS_CLOCK`、`AOS_KERNEL`、`aos-home`、`notes_path`、`.stack`、`mailbox_peek／read／send`、`index_view`、`json_get`、`user_send`、`aos-user`、`aos-agent`、`aos-daemon-ctl`、`aos-mailbox` 等 `aos-*` 指令、`$AOS_HOME/knowledge`、`subagent`、`self_state`。一共 140 多個檔，分四類：

**甲、要改的程式（換之前改好，R10）**

| 檔 | 寫死了什麼 | 怎麼處理 |
|---|---|---|
| `wf/tools/compact_reload.sh` | `AOS_STACK/notes_path`、`AOS_WS`、`AOS_PARENT_STACK`（判斷是不是下屬） | 加 proto9 那條路：有 `AOS_AGENT_SELF` 就用它；筆記路徑放在 agent 原始碼夾的 `notes_path`（`aoscall $AOS_AGENT_SELF src` 找得到原始碼夾）；「是不是下屬」看 `AOS_KERNEL` 指的是不是一隻 agent（agent 也是 kernel）。proto8 那條路留到換完再拿 |
| `wf/tools/tests/test_compact_reload.sh` | 同上（31 處） | 跟著加 proto9 的測試 |
| `.claude/settings.json` | 只指到 `compact_reload.sh` | 不用改 |
| `wf/tools/quiet.py`、`quiet_hook.py`、`quiet_tick.py`、`autoreply_tick.py`（＋它們的測試） | `aos-agent hook`、`aos-mailbox`、`AOS_STACK` | proto8 的 hook；換完凍結，要用再照 hook介面重寫（之後補） |
| `wf/public/tools/waitdone/waitdone.py` | 預設 `~/aos-home/ws/.stack/procs` | 換完凍結 |
| `wf/public/tools/fsm-guard/`、`wf/workflows/dispatch/kits/`（gather 那包） | agent-fsm 用的 | 試用期沒有 agent-fsm；換完凍結 |
| `wf/tree/root/`（`.env`、`daemon.json`、`_entry`）、`wf/ws/main/def/`（家機 main 的定義） | proto8 樹的定義 | 換完不再用；留著當紀錄（刪要另外問） |
| `wf/tools/index_check.py`、`commit_queue.py`、`commit-request` | 前者用 repo 裡的 `proto8/py/aos/`，後者只用 `~/.cache` | **不受影響**（拿掉的是 `~/aos-home`，不是 repo 的 `proto8/`） |

**乙、agent 一開場就讀的入口文件（改稿第 6 步先備好、換的那天才交）**：
`AGENTS.md`（10 處：知識庫入口 `$AOS_HOME/knowledge/aos/_description.md`、開場三軸的 `mailbox_peek`、「開發環境」整段）、`wf/workflows/common/rules-card.md`（4：知識庫入口、`aos-user send`、活樹硬規則第 1 條的路徑）、`common/user.md`（2）、`user/01-說話授權與記憶.md`（3）、`user/03-討論紀錄與規劃.md`（2）、`wf/WORKFLOWS.md`（4）、`wf/workflows/inbox.json`（7）、`dispatch/aos-teams.md`（13）、`aos-teams/01`（3）、`02`（1）、`06-公司WSL活樹與任務書硬規則.md`（12）、`07-預設流程與agent-fsm.md`（9）、`dispatch/README.md`（1）、`dispatch/CLAIMS.md`（2）、`wf/workflows/dev-env.md`（8）、`dev-env/01`（3）、`dev-env/02`（1）、`dev-env/03-換機.md`（99）、`testing.md`（9）、`wf/org/README.md`（3）、`org/chore`（5）、`org/core`（1）、`org/frontend`（6）、`feature-dev/README.md`（3）、`planning.md`（1）、`resources.md`（2）、`team-model/context.md`（1）、`tidy/README.md`（1）、`TEMPLATE.handoff.md`、`TEMPLATE.workflow.md`（各 1）、`common/conventions/01`、`02`（各 1）、`wf/ws/README.md`（3）、`wf/ws/eca-aos/README.md`（1）。

- 做法：`dev-env/03-換機.md` 不逐句改，另開一份 proto9 的「每台怎麼設、怎麼起」（殼設定、`aos9-up`、兩個 kernel、核對），舊的那份頭上加一句「proto8 時期，凍結」。其他檔只改指路的那幾句（知識庫入口→`$AOS_HOME/doc/agent.md`；`mailbox_peek`→`mail_ls`；專區→`wf/user`）。
- `aos-teams/03-使用者原話.md`（5 處）是原話，不改。

**丙、參考用的文件（換完頭上加一句「proto8 時期」，用到再改）**：`wf/public/` 底下 20 份（`行程與環境`、`recipes`、`pitfalls`、`活樹旁邊`、`sol-crew`、`user-zone-mail`、`gate與鎖`、`patch-and-commit` 等）、`wf/advices/`。

**丁、不改的**：`wf/ws/eca-aos/notes*`、`temp/`、各 `reports/`、`inbox/done/`、`session_logs/`（歷史）；`wf/user/`（使用者的地盤）；`wf/knowledge/code-map*`、`_index.json`、`index_gen_desc.json`（生成物或描述，跟著程式走）；`wf/HANDOFF.md`、`progress.json`（活狀態，照常寫）。

另外兩樣不在 `wf/` 但會壞：

- **殼設定**：`AOS_HOME` 現在指 `~/repo/aos/proto8`，proto9 也用 `AOS_HOME` 這個名字（指裝出來的那一份）；`AOS_KERNEL` 在 proto8 是權限站、在 proto9 是 kernel 的根。換的那天殼設定整段換掉，proto8 的 `bin/` 也從 `PATH` 拿掉（不然在 proto9 的 agent 裡打 proto8 的指令，會把 `AOS_KERNEL` 當成權限站）。
- **鐵律 2 提到的 `eca_main`、使用者專區回信授權**：proto9 沒有 `aos-user verify`，專區回信那條授權用不上；`eca_main` 換成新的一隻後，這條要寫成「他的中心 eca（新位置）」。這兩句是規矩，改之前要他說（見第八節第 15 條）。

## 五、`agent-1207` 要不要搬出 `experiments/`

裝出來的樹裡它叫 `lib/agent-1207/`，agent 平常看不到 repo 的位置，所以**換不換位置不影響接手**。搬的代價：安裝程式、`run.sh`、README、洞檔與 thinking 裡幾十處連結要改（凍結的文件不改就會指不到）；第十四輪使用者還說了「夾名不改、不搬」。所以推薦**換之前不搬，換完穩一週再搬到 `proto9/aos/`**（裝出來的 `lib/` 跟著改名）。這是第 4 題。

## 六、aos mcp

**先講結論**：照抄 proto8 自己的 `aos-mcp`（只用 Python 標準庫、已經在三家 CLI 上實跑過），把後面接的 `aos-tools` 換成 proto9 的 `X agent tools ls -j`／`X agent tools call`；不另外引入現成的套件。排在「準備就緒」的第 3 項，跟工具包同時做；接進 eca 原始碼夾在第 5 步。**規範不用改**：eca 第5條已經說 CLI 經 `X agent tools call` 叫工具，怎麼讓 CLI 看到是實作。

**它做什麼**：`aos-mcp X`（X＝這隻 agent 的根），stdio。

| MCP | 對到 proto9 |
|---|---|
| `tools/list` | `aoscall X agent tools ls -j` 原樣轉（tooldef 的 name、description、inputSchema 跟 MCP 一樣） |
| `tools/call` | `aoscall X agent tools call <名>`，參數走 stdin；返回碼 0→結果、4→isError（工具跑了但失敗）、其他→isError（沒跑，附英文原因）。會經過 before_tool hook（擴充 tools-call 第1條） |
| `notifications/cancelled` | 把那次連線整個關掉＝收掉那支工具（擴充 tools-call 第4條） |
| `notifications/tools/list_changed` | 每次叫完再列一次，跟上次不一樣就送（`tools add` 之後同一輪就叫得到；proto8 已實測） |
| 同時叫好幾支 | 一則一條執行緒（照抄 proto8 的 `serve.py`）；擴充 tools-call 第3條本來就准同時叫 |

**最小要有的工具**＝R2 那 7 支：`mail_send`、`mail_ls`、`mail_show`、`json_get`、`json_ls`、`index_view`、`now`。出哪幾支由 eca 原始碼夾的 `agent/tools/` 決定（每隻可以不同），不是橋決定。第 238 段說工具太多 agent 會亂，所以先只放這 7 支，其他寫進短文件讓它自己跑 shell。

**跟三家 CLI 怎麼接**（proto8 `proto8/py/aos/agentlib/cli_mcp.py`、`cli_pi.py` 都實跑過，照搬）：

| CLI | 接法 | 要注意 |
|---|---|---|
| Claude Code（這台 2.1.340） | 起 CLI 時帶 `--mcp-config <這隻的小格>/mcp.json`，內容 `{"mcpServers":{"aos":{"command":"$AOS_HOME/bin/aos-mcp","args":["X"]}}}`；`--allowedTools` 放行 `mcp__aos__*`。畫面（`open`）與 llm 那條路帶同一份 | 不要加 `--strict-mcp-config`，不然他自己設的 MCP 會不見（proto8 11-24 的教訓） |
| codex（0.172.0） | `-c mcp_servers.aos.command=…`、`-c mcp_servers.aos.args=[…]`，**`env` 要明寫**（`AOS_HOME`、`AOS_AGENT_SELF`、`PATH`） | codex 起 MCP server 不帶父行程的 env（proto8 11-11 實測） |
| pi（1.5.2） | 每次起時寫一支一行的外掛 `pi-aos-mcp.mjs`：`pi.registerMcpServer("aos", {...})`，用 `-e` 帶進去 | 綁 pi 的外掛 API，pi 一更新可能就壞；新版 pi 有內建 MCP、也有社群的 pi-mcp-adapter（授權沒查），壞了再換 |

**網路上查到的現成輪子**（12-09）：

| 輪子 | 授權 | 為什麼不選 |
|---|---|---|
| 官方 MCP Python SDK（PyPI `mcp`，含 FastMCP） | MIT | 能用，但要 pip 裝一串相依；原型與安裝程式現在只用標準庫、裝完不靠外面。協定改版、我們自己寫的跟不上時再換它 |
| avelino/mcp（Go，反向模式把任何 CLI 變成 MCP server） | MIT | 工具清單寫死在設定檔，沒有「每隻 agent 自己的清單、中途會變」 |
| cli-as-mcp（Python，`command_template` 設定） | MIT | 同上，靜態清單 |
| mcp-commands（Go，把腳本變工具） | MIT | 同上；多一支 Go 執行檔 |
| cli2mcp、CLImax | 沒查到 | 看 `--help` 猜參數，跟 tooldef 已經有的 inputSchema 重複 |
| click-to-mcp | Apache 2.0 | 只認 Click／Typer 寫的 CLI |

proto8 的 `aos-mcp`（`proto8/py/aos/apps/mcp/main.py` 380 行＋`serve.py` 100 行）就是我們自己的現成輪子，而且已經處理過清單中途變、同時叫、取消、失敗附 stderr 尾巴這些坑；proto9 那份預計 200 行上下。

**邊緣狀況**：X 停了但畫面還開著（例如 kernel 被收掉）時每一支都叫不到，錯誤要寫明「X is not running」；Claude Code 自己的 MCP 逾時跟工具的逾時（agent 第17條）不一樣長，等很久的工具會被 CLI 先放棄；Claude Code 自己派的子 agent 也看得到這些工具、會用父的身分寄信（第八節第 6 條）。

## 七、動手的順序

| 步 | 做什麼 | 誰 | 多大 | 跟誰同時 | 要先點頭／不可逆 |
|---|---|---|---|---|---|
| 0 | （已在跑，別人做）第十四輪剩下的、基礎通用規範・呼叫第9條。這份只請調度者在第十四輪的 eca 轉接加兩樣：能指定接上一個既有的 Claude 對話 id、起 CLI 時有地方掛 mcp 設定（做不進第十四輪就放第 5 步） | opus | — | — | — |
| 1 | 使用者看這份、裁四題 | 使用者 | — | — | **閘一**（開新工作、在 `~/aos9` 裝真的） |
| 2 | 最小工具包（R2）：放新夾 `proto9/tool/`（不碰原型夾），從 proto8 抄 `aos` 套件裡用到的幾個模組 | opus | 半天 | 3、4、6 | — |
| 3 | aos mcp（R3）：新夾 `proto9/aos-mcp/`，不連網的測試；真 CLI 那節加進 `eca.sh` 的方式第 5 步再接 | opus | 半天 | 2、4、6 | — |
| 4 | 盤點 19 隻舊 eca（R12），唯讀；照第 2 題抄出 system、工具清單 | sonnet | 1 小時 | 2、3、6 | 讀 `~/aos-home` 只准 `ls`、讀檔 |
| 5 | 接起來：安裝程式裝進 2、3；`src/eca-claude`（R4）、`doc/agent.md`（R5）、`aos9-up／down`＋殼設定範例（R6）、直接關機後叫回來（第三節）；暫存樹裡先跑 R7、R9 | opus | 半天 | 等第十四輪、2、3 交件 | 同時只有它在改原型夾與安裝程式 |
| 6 | wf：`compact_reload.sh`＋測試（R10，加一條路、不拿舊的，可以先交）；入口文件改稿放 `wf/ws/eca-aos/` 等第 9 步交 | opus | 2 小時 | 2、3、4 | — |
| 7 | 試裝到 `~/aos9`（公司 WSL）：兩個 kernel、一隻全新的試用 eca＋一隻給它派的；跑 R7～R11、R13；當天 17:00 真關機、隔天早上驗 | sonnet 跑檢查＋使用者用 | 跨一夜 | — | 閘一已含；殼設定 R11 那行由使用者改（或叫了才代改） |
| 8 | 使用者看清單全勾，說「換」 | 使用者 | — | — | **閘二** |
| 9 | 換：a 舊 eca 寫交接／記對話 id（第 3 題誰做）→ b 停 proto8 樹 → c 殼設定換成 proto9 的 → d `aos9-up`、照第 2 題起各隻 eca、各問一句接不接得上 → e 入口文件交件 → f 新 eca-aos 讀 HANDOFF 開工。**早上開始，15:00 之後不開始**（17:00 關機） | 使用者＋eca-aos | 半天 | — | 退得回去：重起 proto8、殼設定改回來 |
| 10 | 拿掉 `~/aos-home`。建議先 `tar` 打包 `.stack`（322 MB）或改名留兩週；最早在 proto9 上跑滿一個工作天＋一次關機之後 | **使用者自己** | 5 分鐘 | — | **不可逆** |
| 11 | 家機：pull、裝、先查原型 3 項紅（第八節第 11 條）、照 7～10 再做一次（main 那一組） | sonnet 查＋opus 修＋使用者 | 一天 | — | 同 1、8、10 |

步 2、3、5 都會讓 `proto9/` 多東西，交件照舊走 `commit-request`，訊息中文、註線名。

## 八、邊緣狀況

1. **直接關機不會自動叫醒**（第三節）：原型把收不到的改記 stopped；`aos9-up` 要補叫，而且要分得出是「被關機收掉」還是「人 kill 的」。
2. **畫面（tmux）關機就沒了**：隔天要重 `open`，必須接上同一個對話 id；Claude Code 認對話是照 cwd 分夾的，工作夾在 `/mnt/c/…` 的那幾隻，cwd 字串要跟原本一模一樣（連結與真實路徑算不同）。
3. **殼設定會把 proto9 agent 的 env 清掉**：現在那段只看 `AOS_STACK` 有沒有值；proto9 的 agent 沒有 `AOS_STACK`，Claude Code 的 Bash 讀殼設定時會走進去、`source proto8/env.sh` 把 `AOS_*` 全清、把 `AOS_HOME` 改回 proto8。試用期一開始就要把判斷改成「`AOS_STACK`、`AOS_AGENT_SELF`、`AOS_PROC_SELF` 都沒有」（R11）。
4. **同名的 env 意思不同**：`AOS_HOME`（proto8 原始碼 vs proto9 裝出來的）、`AOS_KERNEL`（權限站 vs kernel 的根）。試用期兩邊同時跑，proto9 的 agent 裡不要有 proto8 的 `bin/`。
5. **每隻舊 eca 的設定只在 `~/aos-home/.stack`**：system 文字、工具清單、hook、筆記路徑、對話 id。拿掉之前沒抄出來就沒了（第 4 步）。Claude Code 的對話檔在 `~/.claude*/projects/`，不受影響。
6. **Claude Code 自己派的子 agent 也看得到 aos 的工具**，叫的時候用的是父那隻的身分（`AOS_AGENT_SELF`）：子 agent 可以用父的名義寄信。proto8 用 `tools_sub` 只給唯讀那幾支；試用期先記著，要擋再做。
7. **工具清單中途變**：`tools add` 之後 Claude Code 收 list_changed 會重拿；codex、pi 收不收要實測，不收就要重開那隻。
8. **等很久的工具**：Claude Code 的 MCP 呼叫有自己的逾時；agent 的工具逾時（第17條）不一樣長，先到的那邊會放棄、另一邊還在跑。
9. **半途中斷（換的那天）**：b 之後、e 之前出事，退法是重起 proto8 的樹、殼設定改回來；所以 `~/aos-home` 一定最後才拿（第 10 步），入口文件也最後才交。
10. **兩台輪流用**：裝出來的那份與跑起來的樹每台各一份、不跟 git 走；原始碼夾在 repo 裡（eca-aos 一家）或各台自己的 `~/aos9/defs/`。pull 到新的原型之後，兩台各自要重裝：**跑著的 kernel 用的是舊的 `lib/`**，所以建議裝到帶日期的夾、`~/aos9/home` 是連到它的連結，換的時候 `aos9-down` → 換連結 → `aos9-up`（佈局第12條准整棵換掉；安裝程式現在不收非空的夾，這樣剛好）。兩台的 Claude 對話各在各台，跨台照舊靠 HANDOFF。
11. **家機原型 3 項紅**：看了測試內容，14.8 與 17.1 都是拿 `ls -A` 的輸出跟 `.sock kernel log state` 這種固定順序比，`run.sh` 沒設 `LC_ALL`。家機若不是 `C` 語系，排序會忽略開頭的點、把 `.sock` 排到中間——**比較像語系問題，不像 Python 3.14**（這台是 `C.UTF-8`、沒裝別的語系，沒辦法重現，只是推的）。家機開工先 `LC_ALL=C ./run.sh` 重跑一次就知道；13.3（log 有 Traceback）要看那份 log，這個才可能跟 3.14 有關。
12. **這台現在 load average 常在 20 以上**（proto8 那批 eca 在輪詢）：試用期兩邊一起跑，測試會更慢、更常紅一兩項；換完應該明顯降。建議第 7 步與第 9 步之後各記一次閒著時的 load average，當成「效能有沒有變好」的證據（他換的理由就是 proto8 太慢）。
13. **蒐集交 agent-fsm 的規矩做不到**：試用期不要不經 CLI 的 agent，`eca-aos-sol-3／4` 不搬；user.md 那條「蒐集先給 fsm gpt、掛不起來才由 sonnet 補位」換完之後實際上都是 sonnet 補位。這條規矩要不要改寫，換完再問他。
14. **舊信箱裡沒讀的信**：新的信箱是空的；換之前各隻的未讀信要讀完或抄進交接。
15. **授權來源**：proto9 沒有 `aos-user verify`，「專區回信算授權」暫時沒有；`eca_main` 換成新的一隻後名字與位置都變。換完到他補規矩之前，授權只認他當面說的話；題目放 `wf/user`（他 11-23 說過沒有專區就放那裡）。
16. **`/mnt/c` 的工作夾**：Windows 那邊的檔，關機與 WSL 重起不影響；但 Claude Code 在那裡跑 git、讀大量小檔比較慢，跟 aos 無關，不要誤算成 proto9 的效能。
17. **17:00 關機的時間窗**：第 7 步要跨一夜；第 9 步一定早上開始。背景的子 agent 要在 16:30 前交件（`/tmp` 的暫存關機就沒了）。

## 九、要使用者裁的題目

### 第 1 題：舊對話怎麼帶過去？

- **甲：全部開新對話＋交接檔。** 換之前叫每隻舊 eca 把手上的事寫進一份交接（eca-aos 一家寫進原本的筆記檔），新的第一句讀它。後果：乾淨，新對話裡沒有 proto8 的工具名與習慣；但沒有筆記檔的那 15 隻要當天現寫交接，寫得好不好看它們自己。
- **乙：新 eca 接上舊的 Claude 對話 id。** 對話檔在 `~/.claude*/projects/` 不會被刪，新 eca 照原本的 cwd、帳號接上同一個 id。後果：記得全部的事；但舊對話裡滿是 proto8 的工具名（`mcp__aos__mailbox_peek` 這些），它可能照舊去叫、叫不到才改；eca-aos 那段約 10 MB，接上後很快就要壓縮。
- **推薦：分開。** eca-aos 一家用甲（HANDOFF 與筆記的習慣本來就在）；另外 15 隻用乙，再在第一句告訴它「工具換了，看 `doc/agent.md`」。
- **判準**：第 7 步拿一隻不重要的舊 eca 的對話 id 試接——新 eca 答得出「你上一件在做什麼」、而且叫新工具前不會連續叫錯兩次以上舊工具名，就用乙；做不到就全部甲。

### 第 2 題：19 隻舊 eca 全部重建，還是只建最近用過的？

- **甲：全部 19 隻。** 後果：什麼都不丟；第 4、9 步要多花一兩個小時，有些建了也不會用。
- **乙：只建兩週內有人跟它講過話的，其餘匯出設定留著。** 後果：換的那天快；沒建的要用時從匯出的設定一行 `kernel exec` 就起得來（對話照第 1 題乙還接得上）。
- **推薦：乙。**
- **判準**：Claude 對話檔（`~/.claude*/projects/<cwd>/<id>.jsonl`）最後修改在 14 天內的才建；第 4 步的盤點表會列出每隻的日期給你看一眼。

### 第 3 題：換的那天，誰對舊的 proto8 樹下指令？

規矩是 agent 不碰 `~/aos-home`、不對跑著的東西下指令。換的那天有兩件事一定得對它做：叫舊 eca 寫交接（第 1 題甲），以及停整棵樹。

- **甲：你自己做。** 各畫面打一句，再打 `aos-daemon-ctl -d ~/aos-home/.stack shutdown`。後果：規矩不用破例；要開十幾個畫面。
- **乙：你當天一次授權 eca-aos 做這兩件**（只准寄那一封交接請求、等回、停樹；不刪任何東西）。後果：快；授權範圍要你當場講清楚。
- **推薦：乙。** 拿掉 `~/aos-home` 不管哪個選項都是你自己做。
- **判準**：要叫寫交接的超過 5 隻就選乙（照第 2 題乙大概是 10 隻左右）。

### 第 4 題：`agent-1207` 要不要搬出 `experiments/`？

- **甲：換之前不搬，換完穩一週再搬到 `proto9/aos/`。** 後果：準備就緒的期間路徑不動，第十四輪與第 2～5 步不會互撞；之後搬一次，連結一起修。
- **乙：現在就搬。** 後果：裝出來的 `lib/` 名字一開始就對；但要跟第十四輪錯開，第 2～5 步得等它，換的日子大概晚一天。
- **丙：不搬。** 後果：「真的那一份」一直叫實驗夾，以後的人會看不懂。
- **推薦：甲。**
- **判準**：換完一週內沒有因為原型出事而回頭改大結構，就搬。
