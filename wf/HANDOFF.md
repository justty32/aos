# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 16:35（公司 WSL，頂層，Fable 5.2，**aos 體系裡的 `eca-claude` session**，跑在 `~/aos9` 的 `home-20261209d`）——他第三次 compact；**一條線在跑**（`p9-ext-switch-1209` 第三筆；`p9-fuse-tree-1209` 第三版 16:34 已交）；**16:45～17:00 要 push**

**16:58 收工（他 16:57 說「我會關機下班」；兩條線都叫停了，沒有線在跑；接手先讀這段，再讀下面 16:56 那段的定案）**
- **push**：16:40、16:56、16:57 各推一次，遠端到 `ed1b3ef16`（之後只剩這份交接的 commit，見 `git log origin/main..main`）。
- **程式線 `p9-ext-switch-1209`（agentId `a64676ef220ed28fa`，關機後這個 id 不能續，要重派新的）**：第三筆 `f9c43f258` 已交。**第四筆沒交**（`X/meta.json`、eca 才寫、四個鍵、子領域收成一處登記）：只在暫存複本 `~/.aos/scratch/p9ex4/b`，不在 repo 工作樹；第一輪 `run.sh` 1817/5（五個紅都是第 33 節測試自己寫錯、已改），重跑到第 21 節被叫停，`install/test.sh`、`tool/test.sh` 還沒跑；回報草稿 `~/.aos/scratch/p9ex4/report4.md`。**第五件沒動程式**（各級 `.aosm`、最上層清單寫全、原始碼夾全改新寫法、不做舊相容、連第三筆的 save.json 搬家也拿掉、有沒有領域以實際為準）：打算怎麼做寫在 `wf/ws/eca-aos/p9-ext-switch-1209/for-dispatcher.md` 最上面「12-09 下班時的現況」（`ed1b3ef16`）。下一步：在 `b` 重跑三套 → 全綠就搬進工作樹交第四筆 → 從那個 HEAD 開乾淨複本做第五件、另交。**`~/.aos/scratch/p9ex4/` 只在公司這台**，家裡接不了第四筆，只能等回公司或從頭重做。
- **規範線 `p9-shell-spec-1209`（agentId `af0dec2e42892cff1`，同上不能續）**：交到 `c4b3e09f8`（擴充通用規範 0.7.0 新第7條「清單是登記」、eca 0.14.0；洞 241、249 已裁，新洞 251＝頂層對第 340 段的讀法）。沒做完：agent・原始碼第7條還是舊措辭（把最上層清單讀成「這一級有哪些領域」，沒改成「起來時要帶哪些／清單是登記」）；`map/ext-common.md` 拿不準那節洞與洞之間有多的空行。程式線交了之後要再叫規範線照程式對一遍。
- **等他回**：要不要裝 `home-20261209i`（建議等第四、五筆交了再裝；沒答不裝）；洞 242、243、244、250、251。

**16:56 更新（先讀這段；下面 16:35 寫的「還在跑」「要 push」以這段為準）**
- **push**：16:40 推過一次（到 `a2ef3573f`）；他 16:54 說「現在4:54PM」，下班前再推一次（見本段最後一行寫的 commit）。之後兩條線才交的留到晚上 23:00 或明天。
- **FUSE 樹已搬進 `proto9/tool/p9ft/`**（第 331、332 段；`a2ef3573f`，66 項過；原夾只剩 `for-dispatcher.md`）。他要打的改成 `P=~/repo/aos/proto9/tool/p9ft`，其餘指令不變。測試不併進 `proto9/tool/test.sh` 的 113。`proto9/install/install` 只抄 `proto9/tool` 的 `base/` 與 `lib/aostool/`，裝新版不會帶 p9ft。
- **ext 清單這一塊他連改了八句（第 333～340 段，原話在 `proto9/spec/aos-原話/第333段起.md`，接手先讀）**，現在的定案：
  - 本體 meta.json 四個鍵 `ext`（現在有的全部）、`ext-original`、`ext-added`、`ext-deleted`（335）；X 這一級放 `X/meta.json`（333）；那一級在才寫那一級的檔，不是 eca 的沒有 `eca/` 夾（335）。
  - 子領域以後會更多，程式不可以寫死（336）。
  - 「原始碼夾有 `S/agent/` 就算有 agent 領域」收回（337）。一級的 meta.json 只寫自己底下那一層；最上層清單寫全部領域（agent、eca、kernel 都寫）；`.aosm` 只指這一層的 meta，每一級自己一個，鍵 `"meta"`；原始碼夾與本體同一個樣子（338、339）。
  - 舊寫法不做相容，當作沒有舊的（340）。**meta.json 是登記的結果，不是有沒有某個領域的定義**；物件可以有領域卻沒登記；程式靠它要自己承擔風險（340）。
  - 頂層的讀法、他還沒確認的：起來時以 `ext` 為準、另外三個是記錄；原始碼夾的清單＝起來時要帶哪些、本體的清單＝登記；先帶上成功了才登記。
- **還在跑兩條（通知會回來；不輪詢）**：
  - 程式線 `p9-ext-switch-1209`（opus，agentId `a64676ef220ed28fa`）：第三筆已交 `f9c43f258`（三級 meta.json，1802/0、136/0、113/0）。現在做第四筆起：`X/meta.json`、eca 才寫、四個鍵、子領域收成一處登記（驗收：測試裡登記一個假的第三個子領域不改別處就能用）、各級 `.aosm`、最上層清單寫全、repo 裡原始碼夾全改新寫法、**不做任何舊相容（連第三筆的 save.json 搬家也拿掉）**、問「現在有沒有這個領域」以實際為準不讀 meta.json。交了：自己對 commit 在、程式檔 ≤300 行、三套數字 → 報他「替使用者定的事」→ 叫規範線照程式再對一遍。
  - 規範線 `p9-shell-spec-1209`（opus，agentId `af0dec2e42892cff1`）：已交到 `85f9350f3`（擴充通用規範 0.6.0、eca 0.13.0、agent・原始碼 0.4.0；第 333～339 段都進了）。現在在寫第 340 段（meta.json 是登記那條原則、理順 338／339 的措辭、洞 241、249 標已裁）。它提醒：eca 第9條把「看 llm」那條認法拿掉是照頂層的讀法，洞 250（清單寫了 eca 但 llm 不是 CLI 轉接或反過來）開著。
- **等他回**：要不要裝 `home-20261209i`（頂層建議等程式線這幾筆交了再裝；他沒答就不裝）；洞 242（meta.json 寫壞時 `add` 的只在記憶裡）、243（單純 kernel 要不要也有 `.aosm`＋meta.json）、244、250。
- 做事方式補一條：**他說現在是初期、不要替舊格式做相容**，任務書不要再自己加「相容舊的」。
- 原話檔寫到第 340 段，在 `第333段起.md`（約 7 KB；下一段寫前先 `wc -c`）。

**一句話**：他 13:44 在 aos 體系裡開這個 session（「事情盡量交給agent做(大部分時候你就直接用claude task subagent)，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。」）。第二次 compact（15:55）之後：`src/human`、ext 領域、ext 規範、拆檔、`home-20261209g`／`h` 都交了；他新開了 FUSE 樹原型並連改幾次選項（第 316～330 段）。今天 13:40 之後的都沒 push（16:33 時領先 `origin/main` 93 筆）。

**還在跑的（通知會回來；不輪詢；兩條都交代了 16:42～17:00 不 claim 不 submit）**
- `p9-ext-switch-1209` **第三筆**（opus，agentId `a64676ef220ed28fa`）：ext 的清單不存 `save.json`，改存**本體自己的 meta.json**，一個檔三個鍵 `ext`（一開始有的，第一次起來從原始碼夾抄進來）／`ext-added`（後來 add 的）／`ext-deleted`（被移除的；`rm` 仍不做，所以只是認得、手寫會生效）；三級各一份；只搬 ext 的清單，對話、goal、信箱照舊留 `save.json`；舊本體要相容；加「停掉後手改本體 meta.json 再起要生效」的測試。它從拆檔前的 HEAD 起步，交件前要對齊新 HEAD（`32ac3485f` 之後）重跑三套。**交了之後**：①自己對「程式檔 ≤300 行」（`agent.py` 299）與三套數字 → 報他；②叫規範線（opus，agentId `af0dec2e42892cff1`，線 `p9-shell-spec-1209`）把洞 237（本體 meta.json 三級各放哪、有沒有 `.aosm`、單純 kernel 怎麼辦）照程式線做的對一遍、仍記成洞不自己裁；③**問他要不要再裝一版 `home-20261209i`**（h 不含這一筆；他只同意過 h）。
- `p9-fuse-tree-1209` **第三版——16:34 已交 `e97dbe0d4`、已報他**（66 項過；新檔 `ctl.py`，控制 socket 在 `<掛載點>.ctl`；不准拿掉最後一個夾；`p9ft.sh view` 不帶參數列出現有的夾；當場改全域 have／nohave 沒做、做得到。這條線已結束，要再改用 SendMessage 續 agentId `a0fbb32c9644e7bac`）。內容：加甲＝掛著時當場換／加／拿掉頂層夾的規則（`p9ft.sh view agents=kernel`、`p9ft.sh view tmp=eca`、`p9ft.sh unview tmp`，順手加列出現有夾的打法）；加乙＝規則寫在路徑裡的夾，隨打隨有、`ls mnt/` 不列（`cd mnt/have=agent,eca/`）；合寫照他給的 `have=a;nohave=b`（**殼裡不加引號會被 `;` 切開**，已告訴他），另收一種不用引號的別名（頂層建議 `have=a,nohave=b`，**別名是頂層加的、他還沒說要不要**）。16:40 前沒全綠就 17:00 後交。交了報他新的範例指令與它替他定的事。

**FUSE 樹原型現況（他說「晚一點我再去試試看」）**
- 在 `wf/ws/eca-aos/p9-fuse-tree-1209/`（`p9ft`、`fuselow.py`、`tree.py`、`p9ft.sh`、`test.sh`、`for-dispatcher.md`）；純 Python 標準庫講 `/dev/fuse` 協定、經 `fusermount3` 掛，沒裝東西。已交：`f077531de`、`0411a443d`（第一版）、`f7b3d077b`（`--have a,b`＝同時符合才留、`--nohave q,k`＝符合任一個就排除、`--view p1,p2,p3=x`＝頂層夾清單，`=x` 是那個夾再只留符合 x 的；預設 `normals,agents=agent`；47 項過）。
- 他要打的：`P=~/repo/aos/wf/ws/eca-aos/p9-fuse-tree-1209; $P/p9ft.sh up [選項]`（掛 `~/aos9/run/main` 到 `~/.aos/scratch/p9ft/mnt`）→ `cd ~/.aos/scratch/p9ft/mnt/normals` → 節點夾裡 `aoscall . agent say "…"`、`cd @real` 到真位置 → `$P/p9ft.sh down`；卡住 `fusermount3 -u ~/.aos/scratch/p9ft/mnt`（有殼站在裡面加 `-z`）。已掛著時 `up` 不重掛。
- 原型自己定的（他試了再改）：符合介面只看同名的夾（`X/kernel/procs`、`X/agent`）；被篩掉的中間節點底下符合的往上提、撞名叫 `名字@上一層名字`；光打 `say` 做不到、要 `aoscall . agent say`。`~/aos9/run/main` 現在只有 `eca-claude` 一隻，逛起來很空。規範等他試過再寫。

**他 15:55 之後裁的（原話檔 `proto9/spec/aos-原話/第316段起.md`，第 316～330 段，約 9.5 KB——下一段寫前先 `wc -c`，超過 10240 就開 `第<段號>段起.md`，改入口表與上一份導航）**
- 316：別人 ask `human` 時回固定的話（現況）；舊的超長檔要拆、沒在用的封存；tmux socket 不清；ext 規範交了裝 h。
- 317～320、324～330：FUSE 樹——樹只有一種（照 kernel 排，`normals/aaa/bbb`，`aaa` 要符合 kernel 介面），用選項篩；選項定成 `--have`／`--nohave`／`--view`（326「對，先這樣」）；途中換規則用甲、乙也要、共存；合寫 `have=a;nohave=b`。
- 321～323：`X/eca ext` 不做（`aoscall` 叫得到就好）；ext 清單集中到 meta.json、選乙（本體一份、`ext`／`ext-added`／`ext-deleted`）。〔頂層的讀法、他沒反對：`ext-deleted` 在改選乙後照樣算數；鍵名 `ext-added` 是頂層舉的；`rm` 仍不做；只搬 ext 清單〕
- 沒記成段、但要記得：他問過 ext 的理解，我答「meta.json 是一開始帶哪些；現在帶哪些看 `ext ls`；**可以帶哪些目前沒有指令能列**，要不要加他沒答」。

**15:55 之後交的（都報過他）**
- 程式：`652b3ae96`、`d43e37cae`（`src/human`：`defs/human`、`human-llm`、`hu` 放 `lib/agent-1207/`、`install/test-human.sh`、指南第 11 節；修了 `mail ls` 在管線下回 134 的坑）；`3bb726339`（ext 三級：新 `extdom.py`，`X ext add kernel` 不重起，as-kernel 搬到最上層改名 `kernel`，修 25.7 偶發紅）；`32ac3485f`（拆檔：`aoslib.py`→12 行轉名字＋七個 `aos*.py`、`llm-kernel`＋四個 `llmk*.py`、`timerproc`＋`timercmds.py`、`agentmail.py`＋`mailspool.py`、測試 15／16 各拆兩半；沒有可封存的，`kernold.py` 還在用；`proto9/tool/`、`proto9/py/` 沒掃）。三套最後數字：`run.sh` 1776／0、`install/test.sh` 136／0、`tool/test.sh` 113／0。
- 規範（`p9-shell-spec-1209`，共十筆）：`f98d65587`（新 `ext-common.md` 擴充通用規範 0.1.0、as-kernel 0.2.0、agent 本體 0.6.0 第61條、eca 0.11.0、agent・原始碼 0.3.1；洞 215、222 已裁；新洞 224～233）、`b94537ce7`（ext-common 0.2.0 第6條「本體裡的清單」；洞 228、231 已裁；新洞 234～237）。**洞 232 要哪天提給他**：as-kernel 已不算 agent 的擴充，檔名與放在 `ext/` 夾要不要改。
- 各線回報：`wf/ws/eca-aos/p9-human-src-1209/`、`p9-ext-switch-1209/`（「第二筆」一節）、`p9-split-1209/`、`p9-fuse-tree-1209/`、`p9-shell-spec-1209/` 的 `for-dispatcher.md`。

**`~/aos9` 現況（他正在用、我們跑在裡面；只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`。已裝沒換：`e`（`8d926b7fc`）、`f`（`43a472fe3`）、`g`（`652b3ae96`，多 `src/human`）、`h`（`f98d65587`，ext 三級；不含拆檔與 ext 第三筆）。
- 換版要打（報過他，他自己打，會把這個 session 一起停掉）：`aos9-down`（**一定先用舊版**）→ `ln -sfn home-20261209<版> ~/aos9/home` → `aos9-up` → `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open -a`（離開畫面 Ctrl-] d）。
- **沒驗過的**：真的 Claude Code 在 e～h 的新行為下（停就關畫面、Ctrl-]、擴充開關、`eca-claude` 不是 kernel、`ext add kernel`）還沒跑過；eca-a2a 當場帶上後已開的畫面要關掉重開才投得進去（照程式推的）；`human` 在 `~/aos9/run/main` 上沒實跑、跟著 down／up 睡醒沒測。當人的指令：`K=~/aos9/run/main; aoscall $K kernel exec $AOS_HOME/src/human`，`X=$K/kernel/procs/human`，`aoscall $X agent mail ls --new`／`show --keep 1`／`send --re 1 --status DONE 標題`；`hu mode park` 切成擱著等他答。

**等他回的（不急、不追問）**：要不要加列「可以帶哪些擴充」的指令；FUSE 路徑合寫的逗號別名要不要留；洞 232；namespace 的七件事（`wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md`）；洞 204、205、209～214、216～221、223～227、229、230、233～237；舊小題（as-kernel 第1條末尾 pause 那句、`aoscall`→`aosexec`、MaiGPT 的 `__pycache__/` 與腳本安裝、Windows 收件匣的信、月索引 12-09 摘要、家機 `LC_ALL=C` 重跑、12-08 晚記錄檔還沒拆）。**明天（12-10）**：iface／iface-check 重做，他說開始才開。

**這個 session 怎麼做事**
- 子 agent 用 Claude Code 的 Agent 工具（背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet；任務書開頭叫它讀 `wf/workflows/common/rules-card.md`、`proto9/README.md`、`proto9/spec/aos/README.md`。中途改任務用 SendMessage 續同一隻（已結束的也會被叫醒；SendMessage 要先 `ToolSearch("select:SendMessage")` 載入）。**同一個工作樹不同時放兩條改同一批程式的線**；要並行就叫它在 scratch 複本做、全綠才搬進來、搬之前對齊 HEAD。
- 任務書必寫：`~/aos9` 只准唯讀；清 `AOS_*` 才跑；`git archive` 的乾淨複本上測、暫存夾短名字（`~/.aos/scratch/<短名>/`）；不叫真模型；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行（`agent.py` 299、`agenteca.py` 300、`agentcalls.py` 295、`install/test.sh` 293）；不准 pkill／killall、也不要 `pgrep -f` 加 kill；交件時限。子 agent 的回報我自己再對一遍關鍵的（commit 在不在、行數、`readlink ~/aos9/home`）。opus 線的 commit 署名寫 Opus 5.5 是照實，不用改。
- `commit-request`：`claim --line <線> <路徑…>`（位置參數）→ `submit --line <線> --files <路徑…> --msg-file <檔>`。**zsh 不拆變數裡的空白：路徑一個個寫**。頂層線名 `eca-aos-1209`。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單。寫時間前跑 `date`（今天有幾段的時刻是事後補成「前後」的）。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答就先記原話、再派。「等等」＝要插話、常常是改口（今天 ext 甲→乙、FUSE 選項改三次），**每句都記成一段、最後一句為準**。他講結構的話時先用實際指令的樣子跟他對，不要自己補完。講原理時分清「規範定的」還是「原型自己定的」。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；子 agent 不准用 pkill／killall；打與推 tag 先跟他講（tag `spec-1209` 只在本機、沒推）；`/tmp/tmux-1000/` 裡留下的 socket 檔不清（第 316 段）；不碰不是自己開的 tmux。

**push**：今天 13:40 上一個 session 推過；之後全沒推。**16:45～17:00 照常設例外推一次 `main`**：先確認 `commit-request claims` 是空的、沒有線正在交件（工作樹裡 FUSE 線改到一半沒交的檔不影響 push）→ `git fetch` → 能 fast-forward 才 `git push origin main`，不 force；推了幾筆告訴他。推完之後兩條線才交的那幾筆留到晚上或明天的常設時間。
