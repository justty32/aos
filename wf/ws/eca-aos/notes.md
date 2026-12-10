頂層 agent `eca-aos` 自己的筆記：正在做什麼、還開著什麼、決定了什麼；壓縮後先讀這份。

# eca-aos 筆記

← [地盤 README](README.md)｜規矩：[wf/ws](../README.md)、[AGENTS.md](../../../AGENTS.md)

## 我是誰、在哪

- `eca-aos`：範本 `proto8/templates/eca-claude`，工作區 `~/repo/aos`，stack `~/repo/aos/.stack/procs/eca-aos`，掛在子 daemon `repo-aos` 底下；用第二帳號（`CLAUDE_CONFIG_DIR=~/.claude-alt`）。
- 這台是公司 WSL（Ubuntu）。樹：根 `~/aos-home/.stack`（`_clock`、`_sweeper`、`llm`、`repo-aos`、`eca_main`），底下 `~/repo/aos/.stack`（`_clock`、`_sweeper`、`eca-aos`）。
- aos 工具只有 json、index、mailbox、math、peek、self_state、self_tools 這幾包；檔案與指令用 Claude Code 自己的。
- 這台沒有 `~/.aos/user/`（使用者專區沒建）：要問使用者的題目放 `wf/user`（使用者 11-23「沒有~/.aos/user，那就放wf/user。」，已抄進 `common/user.md` 與規矩卡）。
- 根 daemon 上的 `eca_main`（工作區 `~`）、`mine_arena`（子 daemon，工作區 `/mnt/c/code/mine/arena_cheater`，底下 agent `main`）是使用者自己開的，不是我的東西，不碰。
- （12-08 補）上面是 11-23 寫的；stack 11-24 起搬到 `~/aos-home/.stack/procs/repo-aos`（`AGENTS.md`「開發環境」），以它為準。

## 怎麼記（12-08 起）

- 這份只放：現況（下面一節，隨時改寫）＋今天的流水帳。
- 每天開工時把前一天的流水帳搬到 `notes/<日期>.md`（一天一檔、照原字、搬過去就不再改），這裡只留一列連結。
- 使用者的話逐字記；時間跑 `date` 看（以前的時間標常標錯）。

## 以前的（一天一檔）

- [2026-11-23](notes/2026-11-23.md)（61 KB）
- [2026-11-24](notes/2026-11-24.md)（34 KB）
- [2026-11-25](notes/2026-11-25.md)（60 KB）
- [2026-11-26](notes/2026-11-26.md)（33 KB）
- [2026-12-01](notes/2026-12-01.md)（12 KB）
- [2026-12-02](notes/2026-12-02.md)（35 KB）
- [2026-12-03](notes/2026-12-03.md)（9 KB）
- [2026-12-04](notes/2026-12-04.md)（39 KB）
- [2026-12-07](notes/2026-12-07.md)（50 KB）
- [2026-12-08](notes/2026-12-08.md)（42 KB）
- [2026-12-09](notes/2026-12-09.md)（41 KB）

## 現況（2026-12-10 10:30，公司 WSL）

- 這個 session 是使用者直接開的 Claude Code（Fable 5.2，設定夾 `~/.claude-alt`），**不是 `~/aos9` 裡的 `eca-claude`**；`AOS_HOME` 指到 `~/aos9/home`（那裡沒有 `knowledge/`，知識庫入口讀 repo 的 `proto8/knowledge/aos/`，規矩檔已補備援句 `ea215c940`）。子 agent 用 Claude Code 自己的（普通 opus、簡單與雜活 sonnet、設計 fable），交件 `commit-request`，頂層線名 `eca-aos-1210`。
- `~/aos9`：`home` → `home-20261209d`（他還沒換）；kernel 與 `eca-claude` 07:52 起來，畫面 `aos-eca-107aa3c2f0` 08:03 我替他開的（d 版、預設 tmux 伺服器、續昨天那段對話），他說「畫面那個先不用」。已裝沒換：`home-20261210`（`499453fd9`）、`home-20261210b`（`12afc2391`，含 ext 四五筆、llm kernel 收狀態檔、iface 重做）。換版指令：先 d 版的 `aos9-down` → `ln -sfn home-20261210b ~/aos9/home` → `aos9-up` → `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open -a`（離開 Ctrl-] d）。**`-a` 是 e 版起才有**，d 版要打不帶 `-a` 的再 `tmux attach -t <名字>`。
- 原話記到第 355 段（`proto9/spec/aos-原話/第352段起.md`，約 4 KB，下一段寫前先 `wc -c`）。
- 今天交完的線（09:10 之前的見下面流水帳）：`p9-wca-1210` 第三站 fable 設計 `1e1d1aa39`、第四站細化 `d3e7bbab6`；`p9-wca-spec-1210`（兩份規範進規範夾 `3773c5f31`、洞 258 `0b2a96ec2`；webchat介面 0.1.0、wca agent 0.1.0、eca 0.14.3、llm介面 0.1.2、agent 0.6.1；新洞 261～288）；`p9-fuse-fix-1210`（`88eb746b5`，p9ft 九項，`p9ft/test.sh` 107／0）。
- 在跑：`p9-wca-1210` 第五站（opus 隊長帶 sonnet；步 1 `d1b058973`、步 2 `8bf3966c6`、步 4 `633a797be` 已交，步 5、6 進行中）。步 5 交了它會回我，我把 U1～U5（換油猴腳本、確認 Chrome 連得到 WSL、開專用分頁）轉給使用者；**他說準備好了才准做步 R（真頁面）**，界線在原話第 352 段與 `04c` 第五節。刪 `maigpt-1209/bridge`、`maigpt-llm`、`fake-script` 他准了（第 353 段），只准刪這三個。`chores-1210b`（sonnet）：用 `chatgpt-gpt-6-luna` 重跑 `real.sh`、改 `proto9/tool/README.md` 講 p9ft 那一節。
- LiteLLM proxy 10:20 起開著（`localhost:4000`，不用金鑰）；**gpt 系只有 luna 能用**（訂閱到期、免費版，第 355 段）。「另起一棵測試樹、掛一隻 gpt 的 fsm agent 當打雜工」他還沒點頭，沒開。
- 等他：打雜工那件開不開；FUSE 樹他自己試（指令在 `proto9/tool/p9ft/README.md`，試過才寫規範）；洞那一頁還有 30 題（`wf/ws/eca-aos/p9-holes-1210/題目.md`）；新洞 253、255～288；namespace 七件事與「可以帶哪些擴充」的指令、洞 232；換到 `home-20261210b`（或 wca 交完後再裝的新版）拿真的 Claude Code 驗；eca 當 kernel 等他把家裡的推上來。
- push：公司 16:45～17:00 推一次（常設）。**家裡那台有沒推的 commit**，晚上要先拉再推。
- `wf/HANDOFF.md` 還是 12-09 16:58 的舊版，收工前要換。

## 2026-12-10 的流水帳（公司 WSL，頂層；Claude Code 自己的子 agent）

- 07:55　開工。他：「早上好，咱們繼續。老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。」讀 HANDOFF；昨天的全推了、`~/.aos/scratch/p9ex4/b` 還在。重派程式線（ext 第四、五筆）與規範線（補第 340 段沒寫完的兩件）。
- 07:58　規範線交 `08583b12e`（agent・原始碼 0.4.1）。它回報 `$AOS_HOME` 底下沒有知識庫入口。他：「啊shit，總之都把他搞定。」→ 規範線收三件小事（`dde20a1e5`），sonnet 補備援句（`ea215c940`）。
- 08:00　他問 `~/aos9` 已經 `aos9-up`、`eca-claude` 為什麼起不來。唯讀查：kernel 與 agent 都活著，只是畫面沒開。他：「甲。然後幫我試試看eca open -a」（甲＝第 341 段，README「改既有的條不動 map/」改成可加列，`d358c1129`）。打 `eca open -a` 回「attaches only when you run it yourself」，改打不帶 `-a` 的開了。**我當時說交接寫錯，後來 `p9-tails-1210` 查明 `-a` 是 e 版才有、交接沒錯，已向他更正。**他：「我就留在這邊，畫面那個先不用」。
- 08:10 前後　他：「開始iface／iface-check重做」「總之能開始的就開始」→ 開 `p9-iface-redo-1210`（先盤點、不用問的直接做）。他問還有啥能做，我列九項，他：「1、2、3都開。78等弄好後就坐。9.昨晚我在家裡弄了一些東西但忘記push了，所以放著。4,6等一下來討論」→ 開洞那一頁、雜活、`proto9/tool` 拆檔。
- 08:25　程式線兩筆交了（1844／0、136／0、113／0）。照他說的接著開 7（`p9-tails-1210`）與 8（裝 `home-20261210`）。規範線照程式對一遍（`d31a92c72`，新洞 252～254）。
- 08:28　第 342 段：iface 四題「2.丙。4.丙。剩下都按照推薦。340段那個也按推薦。」
- 08:34　第 343 段：洞那一頁建議先答的五題「都按推薦。」（我只算他看到全文的五題）→ 規範線寫進條文（`b21141e70`），`p9-tails-1210` 加一件 llm kernel 停時收狀態檔（`e5352b622`）。
- 08:42　第 344 段：看 `wf/inbox`（空的）；派正規流程設計 wca（website chat agent，基於 MaiGPT、符合 agent 規範、不是 eca；先聊天頁面的接口、再 agent 規範）。開 `p9-wca-1210` 第一站。
- 08:52～09:02　第 345 段「甲」（納入通用函數呼叫介面＝寫一份新的領域介面）；第 346、347 段（不要每次開新對話整段貼；wca 續頁面上同一段對話、只送新句，他答「對」）；第 348 段「乙」（history 對不上時開新對話整段貼一次）；第 349 段「舊的不留。超過上限就強制讓他compact。要是連送給maigpt做compact的都超出上限，那就強制截斷前面的」。第二站交 `5ec224120`，第三站（fable）09:00 前後派出。
- 08:55 前後　iface 線交完三筆；它沒問就把 `iface/tool`、`iface/tools-cases` 搬進 archive、`aos-directive` 不再裝（已報他，他沒反對）。規範線對 iface（`b99c52c77`，新洞 255～260）。裝 `home-20261210b`。
- 09:10～09:35　wca 第三站 fable 設計交 `1e1d1aa39`。第 350 段：「改叫webchat吧。剩下都按推薦。轉接用webchat-llm，領域是webchat。wca是webchat agent。eca是external coding agent。」第 351 段「可以去做了，上吧」→ 第四站細化（`d3e7bbab6`，施工十一步 S、1～9、R）。第 352 段「可以連真的」（界線是我的讀法，已告訴他，他沒糾正）。
- 09:40　派第五站（opus 隊長）與規範搬家（`p9-wca-spec-1210`）。第 353 段「甲」：三個舊檔併進新的之後刪掉。
- 09:50　他問 `proto9/tool/` 的 fuse 程式還有沒有要改的 → 派 opus 唯讀檢視，回來九項該改的＋五題。10:01 第 354 段「都按推薦。」→ 開 `p9-fuse-fix-1210`，10:24 交 `88eb746b5`（107／0；認領域先看登記再看夾；`@state` 唯讀；快取 1 秒）。
- 09:55 前後　規範搬家交 `3773c5f31`（洞 261～288）；第五站步 1、步 4 交了，規範線跟上洞 258（`0b2a96ec2`）。
- 10:05～10:26　他問還有啥、提傳統 fsm agent、開了 LiteLLM proxy，說只有 gpt luna 能用（第 355 段）。派 `chores-1210b`。
- 10:28　他要 compact：HANDOFF 換成 10:28 版（`c9c257c5b`）。
- 10:30～10:35　第 356 段：瀏覽器那幾步可以寄信請公司 Windows 的 Claude session（claude-win）代做——信放 `/mnt/c/code/mine/simple_tools/aos/wf/inbox/`，回信也在同一個夾（那份 repo 停在 12-09，新腳本要另外複製一份放信旁邊）。寄了 `20261210T1034-eca-aos-wsl-REQUEST.md`。`chores-1210b` 回來：`real.sh` 用 luna 沒綠，proxy 的 ChatGPT 權杖過期（401 `token_expired`），等他重新登入再重跑；「可以開real.sh」我讀成打雜工探路選甲（綠了才開）。
- 10:52　他說「收信」：claude-win 三封——它的外掛進不了 `chrome://` 與擴充功能頁，U2、U4 是使用者手動做的，它事後確認到位；它指出腳本 `choicePanel` 是 null、但 12-09 看過反問面板 `.ask-tray`；這台 WSL 是 mirrored 網路。都轉給第五站隊長。隊長回：47319 落在 WSL 臨時埠範圍 44620–48715，建議換埠。
- 10:53　第 357 段「Tampermonkey 存檔時沒有紅字。甲。」→ 出廠埠改 41319，跟 `.ask-tray` 修正併成腳本 0.3.1（隊長做，交了要請他重貼一次）。第五站步 3、6、7 已交（`353caa87f`、`98df44faa`、`092a0c043`），步 8 在測。之後 U3 改成請 claude-win 用 Chrome 開 `http://127.0.0.1:41319/status`。
- 做事上要記的：寫時刻前一定跑 `date`（第 346 段我沒看鐘寫錯過一次）；`chores-1210` 用 `--ops-file` 交件後留了一個沒放掉的 claim，我手動 `release` 了。
