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

## 現況（2026-12-10 09:10，公司 WSL）

- 這個 session 是使用者直接開的 Claude Code（Fable 5.2，設定夾 `~/.claude-alt`），**不是 `~/aos9` 裡的 `eca-claude`**；`AOS_HOME` 指到 `~/aos9/home`（那裡沒有 `knowledge/`，知識庫入口讀 repo 的 `proto8/knowledge/aos/`，規矩檔已補備援句 `ea215c940`）。子 agent 用 Claude Code 自己的（普通 opus、簡單與雜活 sonnet、設計 fable），交件 `commit-request`，頂層線名 `eca-aos-1210`。
- `~/aos9`：`home` → `home-20261209d`（他還沒換）；kernel 與 `eca-claude` 07:52 起來，畫面 `aos-eca-107aa3c2f0` 08:03 我替他開的（d 版、預設 tmux 伺服器、續昨天那段對話），他說「畫面那個先不用」。已裝沒換：`home-20261210`（`499453fd9`）、`home-20261210b`（`12afc2391`，含 ext 四五筆、llm kernel 收狀態檔、iface 重做）。換版指令：先 d 版的 `aos9-down` → `ln -sfn home-20261210b ~/aos9/home` → `aos9-up` → `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open -a`（離開 Ctrl-] d）。**`-a` 是 e 版起才有**，d 版要打不帶 `-a` 的再 `tmux attach -t <名字>`。
- 原話記到第 349 段（`proto9/spec/aos-原話/第343段起.md`，約 7.5 KB，下一段寫前先 `wc -c`）。
- 今天交完的線：`p9-ext-switch-1209`（第四筆 `1e6c88634`、第五筆 `499453fd9`）、`p9-shell-spec-1209`（到 `b99c52c77`；擴充通用規範 0.8.0、eca 0.14.2、agent・原始碼 0.4.2、kernel 0.5.1、llm kernel 0.3.3、介面檢查程式 0.3.0、安裝佈局 0.3.1）、`p9-iface-redo-1210`（`59c4e7524`、`7b6cb2455`、`4d8656f1e`、`8803a19c6`）、`p9-holes-1210`（`63d1d0f38`，35 題）、`p9-split-tool-1210`（`7862555b1`）、`p9-tails-1210`（`9034fa7c1`、`e5352b622`、`aa8de186e`、`47c44bfc1`）、`chores-1210`（`85d6cbe33`、`f0086543a`）、`kb-path-1210`（`ea215c940`）。
- 在跑：`p9-wca-1210` 第三站（fable 設計；第一站 `572d38351`、第二站 `5ec224120`）。設計出來先給他看，他點頭才進第四站細化與實作。
- 等他：洞那一頁還有 30 題沒答（`wf/ws/eca-aos/p9-holes-1210/題目.md`；他只答了 1、2、3、5、17）；新洞 253、255～260；namespace 七件事與「可以帶哪些擴充」的指令、洞 232（他說等一下討論）；換到 `home-20261210b` 後拿真的 Claude Code 驗 e 版以後的新行為；eca 當 kernel（他昨晚在家做了些東西沒 push，放著）。
- push：公司 17:00 前推一次（常設）；09:07 時領先 `origin/main` 34 筆。**家裡那台有沒推的 commit**，晚上要先拉再推。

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
- 做事上要記的：寫時刻前一定跑 `date`（第 346 段我沒看鐘寫錯過一次）；`chores-1210` 用 `--ops-file` 交件後留了一個沒放掉的 claim，我手動 `release` 了。
