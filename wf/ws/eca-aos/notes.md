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
- [2026-12-10](notes/2026-12-10.md)（15 KB；含 12-09 晚家機那段）
- [2026-12-11](notes/2026-12-11.md)（11 KB）

## 現況（2026-12-12 10:45，家機 Manjaro；細節以 `wf/HANDOFF.md` 最上面為準）

- 我是 `~/aos9` 裡 kernel `main` 的 `eca-claude`（工作夾 `~/repo/aos`）。**12-12 起我和 kernel `alt` 的 `eca-claude` 是公司外的保險**（原話第 428 段）；更外一層是 aos 體系外的 claude session（跨 session 訊息找得到，自稱 aos9-f3，cwd `~/aos9`）。上面「我是誰、在哪」是公司那台 11-23 寫的，家機不適用。
- **公司**（原話第 428～433 段，`proto9/spec/aos-原話/第423段起.md`）：第 433 段他改了——`co-main`、`co-alt` 拿掉（已停、已刪）；kernel `main` 底下掛了 kernel `repo-aos`（專門處理 `~/repo/aos`），它底下掛 eca `main`（根 `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main`，cwd `~/repo/aos`，筆記 `wf/ws/main/notes.md`，畫面還沒開過）。範本在 `~/aos9/run/src/{repo-aos,main}`（`main` 的 `agent/`、`eca/` 是從 `home-20261212b` 抄的，換版要重抄）。alt 那邊 10:53 也掛了（第 434 段）：`~/aos9/run/alt/kernel/procs/repo-aos/kernel/procs/alt`，帳號 `~/.claude-alt`，筆記 `wf/ws/alt/notes.md`，範本 `~/aos9/run/src/alt`。手冊正本 `wf/company/README.md` 第 0 節是現況。公司那台的 `cmain`、`calt` 還沒開。`~/aos9/home` → `home-20261212b`。
- **在跑**：沒有。量額度工具交了：`proto9/experiments/agent-1207/eca-usage [-t S] X`（X＝畫面開著且閒著的 Claude Code eca；印一行 JSON：各窗標題、已用百分比、重置時間；忙就拒絕、不送鍵）。真機對 `co-main` 那隻驗過（88%／83%）。**還沒裝進 `~/aos9/home`**（現在要從 repo 路徑跑，帶 `AOS_HOME=~/aos9/home`）；裝要重起，等他說。他 10:42 說我這邊差不多就停手、他去跟 alt 說話——**不開新工作**。
- 同題的檔（都在 `wf/ws/eca-aos/`）：`公司repo副本-調查-1212.md`、`skyrim成本與體制-調查-1212.md`、`公司與成本-過去找到的-1212.md`、`一人公司手冊-草稿-1212.md`。
- 還沒實測：`/clear` 後新 hook 有沒有把新 session id 寫回 `~/aos9/run/main/kernel/procs/eca-claude/eca/session.json`（壓縮不換 id，10:04 看過一致）。
- 家機跑 `proto9/experiments/agent-1207/run.sh` 的兩個坑（沒修）：`/usr/bin/codex` 讓 `tests/nocli.sh` 拒跑（繞法：全是 `/usr/bin/*` 連結、少了 codex 的夾當 PATH）；要 `LC_ALL=C`。27.6 原本就錯。
- 交件一律走 `wf/tools/commit-request submit --line <線> --files … --msg-file …`。時間標一律先跑 `date` 再寫（今天猜錯好幾次）。
- 等他談（不追問）：公司問他走哪條管道（他說之後再說）、公司成員用什麼模型、中途插話、tooldef、`~/aos9/run` cleanup hook、第 420 段幾件、namespace 七件事、洞那幾批題目。
- 12-14（一）在公司：重貼 Tampermonkey 0.3.4、手動刪那段測試對話、重起 41319 的 W 看 log（起之前先跟他講）；`cmain`、`calt` 要不要開等他說。
- 帳：真 claude（haiku）10／100；`~/.claude` 每週額度 10:35 量到 88%（Fable 83%），今天 16:00 重置。push：每晚 23:00 常設；其餘先問。

## 2026-12-12 的流水帳（家機，aos 體系裡的 `eca-claude`）

- 07:51　他 `/clear` 後：「早上好，新的一天，這是在家裏。來看看有啥要做的」。沒有信、`wf/inbox` 空、本機與 `origin/main` 同步、沒有線在跑。我列了可開的（`ext rm`）、要他一句話的、等他談的；建議先開 `ext rm`。
- 07:58　他：「開吧。」→ 派線 `p9-extrm-impl-1212`（opus 帶隊）。同時把 12-09 晚～12-11 的流水帳搬進 `notes/2026-12-10.md`、`notes/2026-12-11.md`，現況一節改寫。
- 08:05　他：「都做。對了，幫我掛一個eca-claude-alt」。① `ecalib.py` 交 `a98e523df`；`pack-1129/` 沒交——裡面只剩兩個編出來的執行檔（`drop`、`gate`），原始碼 12-09 已搬 `proto9/archive/experiments/pack-1129/`、那邊的 `.gitignore` 本來就忽略這兩個，建議刪、等他說。② 原話第 424～427 段＋`thinking/2026-12/11/程式即機率編譯器-閒聊-1211.md`（sonnet 線 `p9-words-1212`，`dda79e128`）。③ 家機 `~/.aos/scratch` 實際只有 296M（不是 9.1G）、`~/aos-home.old-1122` 不存在；刪了 11-21、12-05、12-06、12-10 的舊夾，留 `install`、`agent-1207`、今天實作線的兩夾；`top-1121-ownerplan/…/L1/letter.json` 刪不掉（權限）。④ alt：寫 `~/aos9/run/alt.env`（`CLAUDE_CONFIG_DIR=~/.claude-alt`）後 `AOS9_CWD=~/repo/aos aos9-up` → kernel `alt` 與 `~/aos9/run/alt/kernel/procs/eca-claude` 起來了；問一句回「login reached its time limit」——`.claude-alt` 登入過期，要他自己 `claude auth login`；測試那句已 `ctl cancel`。
- 08:25　`ext rm` 線 `p9-extrm-impl-1212` 交完（`fa38ff163`、`53f00253c`、`96d7fb07e`；它報 run.sh 2030／1〔27.6 改動前就有〕、其餘五套 0 失敗；一次性 agent 走不到 ext、不影響設計）。alt 那隻他登入後問答通了。他：「裝，並更新」「直接重啓」→ 裝 `~/aos9/home-20261212`（從 `96d7fb07e`），用分離的腳本做 aos9-down → 連結改指 `home-20261212` → aos9-up（紀錄 `~/aos9/run/switch-1212.log`）；這會關掉我自己的畫面，重起後他要 `aos exec ~/aos9/run/main/kernel/procs/eca-claude/eca open -a` 再進來。**壓縮或重起後先看那份 log 確認兩個 kernel 都起來了**；退回：`aos9-down; ln -sfn home-20261211b ~/aos9/home; aos9-up`。還等他：`pack-1129/` 刪不刪。
- 08:30　重起後他 `/clear`：「看一下剛剛做到哪」→ 看了 `switch-1212.log`（兩個 kernel、兩隻 `eca-claude` 都 running）、回了現況。他：「刪。對了，我發現我剛剛對你aos exec eca open -a，開的session是舊的。然後tmux -L xxxx，這個xxx，所謂的server，好像沒有把舊的清掉」。① `proto9/experiments/pack-1129/` 刪了（沒進版控、不用交）。② 查到的：`eca/session.json` 還是 12-11 21:52 寫的 `3fb229d0…`（昨晚閒聊那段）；他在畫面裡 `/clear` 之後 Claude Code 換了新 id（今早那段是 `f6a0d44b…`、現在這段是 `2f722112…`），沒有人把新 id 寫回去，所以重起後 `--resume` 回到昨晚那段。`eca/a2a/events.jsonl` 的 SessionStart 列其實已經記到新 id 與 `source: clear`，只是 `eca-a2a-hook` 沒呼叫 `write_session`。③ tmux server 有清：`aos9-down` 的 log 寫兩個畫面都關了、現在兩個 server 行程是 08:28 新起的；`-L` 後面的名字是 agent 路徑的 sha1 前 10 碼（`ecalib.screen_name`），同一個路徑永遠同名，所以看起來像舊的。修法（hook 在 SessionStart 把 id 寫回 `session.json`；沒開 eca-a2a 的 eca 沒掛 hook、要不要也掛）等他說。
- 08:45　他：「修」。→ `437a49fbb`：`eca-a2a-hook` 在 SessionStart 把 Claude Code 當下的 session id 寫回 `X/eca/session.json`；沒開 eca-a2a 的 Claude Code 畫面也掛這一個 hook（`X/eca/screen-settings.json`，`eca-a2a-hook X session`），CLI 旗標自帶 `--settings` 的不掛（洞 197）。測試 21.1b、21.9b，22.7 一項跟著改；`run.sh` 2038 過、1 錯（27.6，原本就有）。家機跑 `run.sh` 的兩個坑：`/usr/bin/codex` 在，`nocli.sh` 會把整個 `/usr/bin` 拿掉而拒跑（我用一個全是連結、少了 codex 的夾當 PATH）；`LANG=en_US.UTF-8` 下 14.8、17.1 兩項 `ls -A` 排序會錯，要 `LC_ALL=C`。還沒裝：跑著的 `home-20261212` 沒有這個修正，所以先手動把 main 這隻的 `eca/session.json` 改成現在這段（`2f722112…`）；alt 那隻沒動。裝新 home 並重起等他說。
- 08:50　他：「好」→ 裝 `~/aos9/home-20261212b`（從 `437a49fbb`），分離的腳本 `~/aos9/run/switch-1212b.sh` 做 aos9-down → 連結改指 `home-20261212b` → aos9-up（紀錄 `~/aos9/run/switch-1212b.log`）。**重起後先看那份 log**；main 這隻應該接回 `2f722112…` 這段對話。退回：`aos9-down; ln -sfn home-20261212 ~/aos9/home; aos9-up`。
- 10:00　他：「好了」（重起是 09:01）。看 `~/aos9/run/switch-1212b.log`：兩個 kernel、兩隻 `eca-claude` 都 running；`~/aos9/home` → `home-20261212b`；main 的畫面是 `--resume 2f722112…` 開的（接回重起前那段），掛的是新版 hook。他：「整理一下，我要compact」→ 現況一節改寫。
- 10:04　他 compact 完。看了：`session.json` 仍是 `2f722112…`，等於 `events.jsonl` 最後一列 start（`source: compact`）的 session——壓縮不換 id，新 hook 有跑、不用寫。**換 id 的情形（`/clear`）在真的 Claude Code 上還沒驗到**，下次他 `/clear` 後再看。
- 10:10　他講開發架構（四間公司 main／alt／cmain／calt、本體／資產庫／工作地方、先定成本、每間公司各一份 repo 副本交 alt 調查、我與 alt 是公司外的保險）——原話照字記在 `proto9/spec/aos-原話/第423段起.md` 第 428 段。我做的：① 讀了 `aos9-up`／`aos9-down`，答他兩間都管。② 10:15 寄信給 alt 的 `eca-claude`（`~/aos9/run/alt/kernel/procs/eca-claude`）請它調查 repo 副本，只調查不動手，報告寫 `wf/ws/eca-aos/公司repo副本-調查-1212.md`、我來交。**等 alt 回信（DONE／NEEDS-USER）。** ③ 成本那塊他說參考 `~/repo/moddings/skyrim`，還沒看。
- 10:15　alt 回信（PROGRESS）：使用者在它畫面上說「這個repo是你和他正一同存取的，我希望你在做任何事之前都先詢問對方的意見」「以配合他爲主」。它問兩件，我回：不動我的筆記、可派唯讀子 agent、可在它的 scratchpad 實測 clone（worktree 不實測）、調查檔直接寫。skyrim 那邊看過 `wf/org/README.md`：沒有一份成本表，成本是散在裁示裡的幾條（哪種工作用哪個模型、同時幾隻的上限、每線子 agent 上限且往下不倍增、對使用者只經窗口、要他親手做的記一張單）。
- 10:17　他：「啊，竟然還沒嗎？那可以去翻翻過去的thinking，找找相關的」→ 派唯讀子 agent 翻 `thinking/`、`wf/org/`、`user.md`、原話，分六題（公司架構／預算額度／機器資源／人的成本／本體資產庫工作地方與副本／備援），**等它回報**。alt 的調查 10:19 交回（DONE）：[公司repo副本-調查-1212](公司repo副本-調查-1212.md)，我交件；它實測的 clone 留在它的 scratchpad。要他拍板四件寫在那份檔尾。
- 10:20　他：「一開始應該會是一人公司，然後才慢慢去擴充團隊。基本上四間公司的體制應該會差不多，但細節之處不同。然後我會盡量讓大家輪流改repo，不然同時改，公司間的交流也要成本。」→ 記成原話第 429 段。
- 10:21　翻 thinking 的子 agent 回報，存成 [公司與成本-過去找到的-1212](公司與成本-過去找到的-1212.md)。重點：四間公司／本體資產庫工作地方／保險 agent 以前沒談過；最近的前身是 11-22「公司體制」發想（他 11-23「公司體制這塊放著，我就是拿來看看，當參考。」七題沒答）；額度的既有定案是 11-22「額度就是使用者自己心裏有數就好，等以後規模大了才需要另外設計」與 12-07 第 160 段「額度這塊先只記不擋…要擋的話自己設」；人的注意力只有 11-14 發想與回話規矩，沒有量法。
- 10:23　我問要不要擬一人公司手冊草稿，他：「好啊。然後額度的話，不用換算成token或金額，我到時候就是說：這次這個任務交給你這個公司，給你的額度就是這個~/.claude的五小時/每週額度的60%，大概這樣。撞檔的話就是公司先自己看能不能解決，不能的話就要來詢問人類。這是成本」→ 原話第 430 段。派線擬草稿（`wf/ws/eca-aos/一人公司手冊-草稿-1212.md`），**等它回報**。
- 10:24　他（我派線途中）：「對了，讓alt去調查~/repo/modding/skyrim吧，我記得那邊應該有...」→ 寄信給 alt（REQUEST）：唯讀調查 `~/repo/moddings/skyrim` 的成本／人的成本／體制與交接／三塊地方，報告寫 `wf/ws/eca-aos/skyrim成本與體制-調查-1212.md`，**等它 DONE**；回來後拿去對手冊草稿。
- 10:29　alt 的 skyrim 調查交回（DONE）：[skyrim成本與體制-調查-1212](skyrim成本與體制-調查-1212.md)，我交件。重點：他記得的多半是 `agentctl/docs/team-model.md`（模型 token 消耗分級＋六項選人判準），是「哪種模型貴、派誰」，不是預算表；Claude 五小時／每週額度那邊沒有規矩；有數字的上限（子 agent 數、sol 6 隻、CPU 八成、記憶體 6G、一封信最多 7 題、一頁 8 KB）都是他親口給的；兩地照星期輪流、`sites.md`「只寫差別」、回家單。手冊草稿那條線還在跑，回來後拿這份去對。
- 10:30　手冊草稿那條線交回：[一人公司手冊-草稿-1212](一人公司手冊-草稿-1212.md)（八節＋九題待他拍板）。我改了 Q9（原稿推薦寄 proto8 專區，跟第 251 段「沒有使用者專區了…把人類當普通agent」不合）、加第 9 節（skyrim 可對照的）。「已用額度百分之幾」現在量不到：`/usage` 只有人看得到、兩個帳號都沒設 status line、`agent tokens` 看不到 Claude Code 用量。**等他看草稿、答九題。**
- 10:33　他：「都按照推薦。公司問我這塊等之後慢慢說...一開始就是有一個窗口eca，我就open，然後就跟他說話。然後已用額度這塊，通常是開一個空的eca，啥都不做，就是想量的時候給他下/usage，這塊可以做，就是弄一個，然後吃他的stdout，解析額度這個。」→ 原話第 431 段。九題照推薦（Q2 推薦有條件、Q5 沒推薦，這兩題仍開著；Q4 照他講的 `/usage` 路、不設 status line）。開工：做「空 eca＋`/usage`＋解析」的量額度工具。
- 10:38　試過：獨立 tmux 裡開空的 `claude`、送 `/usage`，畫面有「Current week (all models) … 88% used／Resets Dec 12, 4pm」「Current week (Fable) … 83% used」（`~/.claude` 帳號；這次沒出現五小時那窗）。派 opus 線做工具（放 `proto9/experiments/agent-1207/`，替身測、不碰真 CLI、不交件），**等它回報**；真機驗證我做。手冊草稿第 8 節補上他答的狀態表。
- 10:37　他：「成員和保險確實要放不同kernel。repo副本這塊就隨意。好了，開公司吧，先弄一人公司，兩間。可以重啓...我開了個aos體系外的claude session，你應該可以用claude message的方式聯絡到他。」→ 原話第 432 段。
- 10:38　開了兩間：kernel `co-main`（`~/aos9/run/co-main.env` 空檔、帳號 `~/.claude`）、`co-alt`（`co-alt.env`：`CLAUDE_CONFIG_DIR=~/.claude-alt`），各一隻 `eca-claude`，cwd 是各自的 `~/aos9/run/<名>/office`（裡面我放了 `CLAUDE.md`、`ledger.md`、`wf/ws/eca-aos/notes.md`）。沒停 `main`、`alt`（一次只放一個 `.env`、帶 `AOS9_CWD` 跑 `aos9-up`，所以不用重起）。手冊正本 `wf/company/README.md`，交棒單地盤 `wf/ws/co-main/`、`wf/ws/co-alt/`。repo 副本我選先不開。**還要他做**：兩間的畫面第一次開會停在 Claude Code 的信任那一問，要他各 `open` 一次回答。體系外備援 session（跨 session 訊息，名字「多 Claude session 協作」，它自稱 aos9-f3，cwd `~/aos9`）已告知現況、待命。收掉公司：`rm ~/aos9/run/co-*.env` 之前先 `aos req ~/aos9/run/co-main ctl stop`（刪東西要他說）。
- 10:42　他：「都好了。對了，那你這邊等差不多了，我就要讓你停手，然後跑去跟alt說話了。」體系外備援回報四個 kernel 都 running、cwd 與帳號設定都對。現況一節改寫。
- 10:45　量額度工具那條線交回：`eca-usage`、`ecausage.py`、`tests/22b-usage.sh`（35 項），整套 `run.sh` 它報 2073 過、1 錯（27.6 原本就有）。我對真的 `co-main` 畫面跑一次：rc 0，讀到「Current week (all models) 88%」「Current week (Fable) 83%」，面板有關掉。交件。
- 10:47　他：「Hmmm，不對，co-main/co-alt都拿掉吧。main/alt就夠了。然後你在main掛一個kernel，這個kernel就是專門處理repo/aos的。然後在這個kernel底下再去掛一個main。對了，告訴我那個fuse腳本怎麽用。」→ 原話第 433 段。`co-*` 兩個 kernel `ctl stop` 後連 `.env`、夾一起刪；repo 裡 `wf/ws/co-main/`、`wf/ws/co-alt/` 刪掉。10:49 掛 `repo-aos`（kernel）與它底下的 `main`（eca），都 running；`wf/ws/main/notes.md` 最上面替它寫了一段開場。fuse 腳本＝`proto9/tool/p9ft/p9ft.sh`，用法回給他了。
- 10:52　他：「alt那邊也掛。」→ 原話第 434 段；10:53 掛好，兩層都 running，eca 行程帶著 `CLAUDE_CONFIG_DIR=~/.claude-alt`。兩隻成員的畫面都還沒開過。
