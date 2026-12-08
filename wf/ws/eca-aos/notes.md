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

## 現況（2026-12-08 15:30）

- 交接看 [`wf/HANDOFF.md`](../../HANDOFF.md) 14:45 那條（背景在跑什麼、回來要做什麼都在那裡）。
- 規範在 `proto9/spec/aos/`（tag `spec-1208` 在本機；之後改到 kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、compact 0.1.1）；原話記在 `proto9/spec/aos-原話.md`（記到第 221 段）。
- 原型四輪：十一、十二驗過（1103／31）；原型拆檔做完驗過（627f2c870，數字一樣）；**第十三輪 15:30 派出、在背景跑**（任務書在 scratchpad）；十四的條件（真的 CLI 三個、預設帳號最便宜模型、裝 agent-1207 那套、proto9/home 連結可拿）都定了。
- 文件 tidy 三路做完。今天還沒 push；17:00 前 push main＋tag `spec-1208`。

## 2026-12-08 下午的流水帳（13:14 之前的在 [notes/2026-12-08.md](notes/2026-12-08.md)）

- 13:14（date 實測）compact 後。使用者：「我午休完了」。壬還在跑最後一次 real.sh，洞檔已寫（100～114）。我把洞整理成五題問他（100 一起來就結束的 PROC 不留、多久由 kernel 定；101 頂層 kernel 也是 proc；103 停時沒答完的再起後一律跟下一句一起送；104 ctl cancel 不給 id＝全丟；108 答過沒拿的答案也存），其餘 10 個（102、105～107、109～114）說照原型、規範不改。他回（逐字，**交給 opus 記成第 217 段**）：「都按推薦。」→ 五題都照推薦，原型本來就是這樣做的、不用改程式。派 opus 癸（只改規範夾＋原話檔）：kernel 第27、29條各補一句（kernel 0.2.0→0.3.0，我定的：第 101 題給 kernel 加了要做的事）、agent 第26、32、34條各補一句（agent 0.2.0→0.2.1，補洞）、map/kernel、map/agent、README 版號、原話第 217 段、先放著的加「答過的存檔什麼時候清」。背景：壬（原型第十一輪）、癸（規範五句）。
- 13:3x 壬回來：b0f646164（沒 push）原型第十一輪，它報 run.sh 882 PASS、real.sh 27 PASS、沒留行程（**我正在自己重跑驗**；要在原型夾裡用 `./run.sh` 跑，`bash run.sh` 會 rc=127）。以前能用這輪改掉的：X ctl pause 回 2、kernel log 搬到 K/log、log 行首改「時間 領域:」、X log 只印最後一段、一起來就結束的不留、kernel start 收 sleeping、停時正在跑的那一輪留著、內建事件 12 個。給十二輪的提醒：llm 事件／用量／存檔一起做；save.json 答過的 id 不修剪；kernel start 回 0 時 .sock 可能還沒開；run.sh 跑的時候不能改它。
- 13:3x 癸回來：9f9cc83c5（沒 push）kernel 0.3.0（第27條「多久內結束算一起來就結束，由kernel自己定；不算起來的，它的本體（X，連同裡面的X/log）不留。」、第29條「最上層的kernel（沒有人起它的）也是一個proc，答proc的必答呼叫（proc 第1、2、4條：ctl stop、state（status）、log）。」）、agent 0.2.1（第26、32、34條各補一句）、map 兩份、README 版號、原話第 217 段、先放著的加「答過的存檔什麼時候清」。**原話記到第 217 段。** 它拿不準的（可以之後問）：有一輪正在跑時沒辦法「丟正在跑的、留某一輪擱著的」（ctl cancel <id> 只丟停著的）；start 再起時一起來就結束照第19條記 stopped、條文沒明講。第十二輪任務書寫在 scratchpad/原型第十二輪-任務書.md（洞從 115 起、洞檔 洞115起-第十二輪.md）；等我驗完第十一輪就派。
- 13:27（date 實測）我自己重跑驗第十一輪：run.sh 882 PASS／0 FAIL（301 秒）、real.sh 27 PASS／0 FAIL（29 秒，chatgpt-gpt-6-sol），兩支結尾都沒留行程。**派 opus 子（原型第十二輪）**：timer、mail 0.2.1（put）、用量＋llm 事件、擴充 compact；只改原型夾＋洞檔 `proto8/thinking/2026-12/08/洞115起-第十二輪.md`（洞從 115 起）；任務書 scratchpad/原型第十二輪-任務書.md。背景只有子在跑。它回來：我重跑 run.sh／real.sh 驗 → 洞整理成題目問他 → 派第十三輪（llm kernel、使用者專區；任務書照第十二輪那份改）。17:00 前 push main＋tag spec-1208。
- 13:3x 我問兩個小地方（1 有一輪正在跑時沒辦法只丟正在跑的、留擱著的：推薦先不管；2 kernel start 再起時一起來就結束照記 stopped：推薦照原型、規範不改）。使用者（逐字）：「都按推薦」→ 兩題都不改規範；我親手記成原話檔第 218 段，先放著的加一項「只丟正在跑的那一輪、留下擱著的」。**原話記到第 218 段。**
- 13:4x 使用者：「有問題要問我的可以先問」→ 我問四題（eca 測試用哪個 CLI／proto9/home 兩條連結能不能拿／要不要再打 tag／四輪之後接什麼）。他回（逐字，我親手記成第 219 段）：「1.乙，加上codex,pi。剩下都按照推薦。」→ **1 第十四輪 eca 的測試只用真的 CLI：Claude Code＋codex＋pi，不做假的 CLI**（每跑一次都花額度、較慢較不穩，他知道）；**2 proto9/home 的 bin、iface 兩條連結第十四輪可以拿掉（已當場確認）——安裝程式做好、測過能裝出同樣的東西之後才拿，README 留著改寫成「已退場，改用安裝程式」**；3 新 tag 等四輪做完、洞都定了再打，用日期取名（同一天第二個加序號），今天不另打，原型 README 中間寫「照 spec-1208 加上之後改的」；4 四輪之後的方向：用安裝程式裝一份真的出來、他實際用 eca 和使用者專區跑幾天、收不順的成下一批改動——收尾時先派人擬計劃給他看，**他說了才動手**。**原話記到第 219 段。**
- 13:5x 使用者（逐字）：「啊，感覺我們累積了這麼多東西，有點亂，看看要不要走wf/規矩，進行重構拆檔+tidy」→ 我量了六處（原型夾 run.sh 2136 行／agent.py 2104 行／README 119 KB；我的筆記 389 KB；proto8/thinking/2026-12/07 3.7 MB、24 項；proto9/spec 舊五檔；wf/progress.json 55 KB；proto9/experiments 21 夾），講打算＋三題（原型什麼時候拆／文件範圍／舊原型夾）。他回（逐字）：「好，都按推薦」→ **1 原型在第十二輪回來後拆一輪「只拆檔、行為不變」（agent.py 照領域拆、run.sh 照節拆成幾支、README 收歷史只留現在的樣子；驗收＝拆完測試項數跟拆之前一樣、全過），拆完才派第十三輪；2 文件五處都盤點（12-07 thinking 夾、proto9/spec 舊五檔、wf/progress.json、舊原型夾、我的筆記），清單給他看、他點頭才動；3 舊原型夾 20 個這次只盤點、列誰還引用，不搬不封存。** 不動的：UA、他親手寫的核心規範、proto9/spec/aos/。
- 14:0x 派 opus 丑（tidy 盤點，只讀、只寫報告到 `wf/workflows/tidy/reports/`：四處各一張清單＋要他定的題目＋動手的交接書草稿）。我自己把這份筆記照日期拆成 `notes/<日期>.md` 十檔（照原字；原檔裡兩個 NUL 位元組換成字面的 `\0`），主檔只留現況與今天下午的。背景：子（原型第十二輪）、丑（tidy 盤點）。
- 14:1x opus 丑（tidy 盤點）回來：37e719ca7（沒 push）。報告入口 `wf/workflows/tidy/reports/2026-12-08-規範線盤點.md`＋同名夾 8 份（01～04 四處清單、05 題目、06～08 三份交接書草稿）。**我指定的位置跟規矩不合**（tidy README：11-17 起報告寫進當天 thinking、reports/ 凍結）——它照我的指定放了、入口寫了原因；我打算不搬，跟使用者講一聲。結論：① 12-07 thinking 3.45 MB，三分之二（15 個調查夾 94 檔 2.1 MB）是 AI 的中間稿，建議刪（要他說）、補日索引 16 列、不分子夾（UA 寫死檔名 49 處）；② 舊 proto9/spec 五檔原地留、檔頭改指路句（被 117 檔連著；README 第 26～43 條、concept 8 條、obey、iface §2～13、tool §2～4 只有那裡有）；③ progress.json 32 條：1 條已結（proto9-iface-v01）、28 條 proto8 尾巴（11-25 前）、3 條真的開著（arknights-kb、org-1123、workspace-stack-alloc），建議 28 條收成一條＋留底；④ 舊原型 20 夾只列現況（沒有一夾被 spec/aos 引用；proto9/README.md 漏列 agent-sock-1202、iface-spec-1205、quad-1206）。**要他定四題**：中間稿刪不刪／舊 README 26～43 與 concept 算什麼／obey 還算不算／progress 28 條怎麼收。背景只剩子（原型第十二輪）。
- 14:2x 我問 tidy 四題（都附推薦），並講報告位置我指定錯、打算不搬。使用者（逐字）：「都按照推薦。」→ **題 1 刪 12-07 調查夾 AI 中間稿 94 檔＋根層 2 份（刪檔已當場確認）；題 2 舊 README 第 26～43 條、concept 8 條標「沒搬進 aos/、不算現行也不算作廢」；題 3 obey 當成被新 kernel 規範蓋過；題 4 progress 28 條收成一條＋留底、刪 wf/progress/ 6 份與已結 1 條（已當場確認）**；報告留在 reports/ 不搬。我親手記成原話檔第 220 段（含「重構拆檔+tidy」那句與「好，都按推薦」），先放著的加一項「舊規範沒搬進 aos/ 的」。**原話記到第 220 段。** 同時派三個（互不碰檔；都走 --line call-format-1207；都不碰 12-08 thinking 的 README，免得跟第十二輪撞）：寅＝opus `tidy-1207day`（交接書 06；丟棄物放 scratchpad/tidy-1207day-trash/；刪前先對數字與原話保險檢查；--rm 被擋就回報由我上交）；卯＝opus `tidy-spec-old`（交接書 07；另補 proto9/README.md 漏列的三夾）；辰＝sonnet `tidy-progress`（交接書 08；留底 `proto8/thinking/2026-12/08/progress-proto8尾巴留底.md`，**日索引那一列我之後補**；先比對原文都在才刪）。背景：子（原型第十二輪）、寅、卯、辰。
- 14:2x 辰（tidy-progress，sonnet）回來：6d20f3f4d（沒 push）。progress.json 32 條 54832 bytes → 4 條 6334 bytes（留 arknights-kb、org-1123、workspace-stack-alloc＋新的 proto8-tails）；留底 proto8/thinking/2026-12/08/progress-proto8尾巴留底.md（80 KB，28 節逐字）；wf/progress/ 6 份 --rm 交掉、只剩 README。我自己看過數字都對。**12-08 日索引那一列等第十二輪交件後我補。**
- 14:2x 卯（tidy-spec-old，opus）回來：9c9354e52（沒 push）。舊五檔只加檔頭指路句（README 標題改「（12-01～12-06 版；現行在 aos/）」、開頭四段收成一段、寫明第 26～43 條沒搬不算現行也不算作廢；concept、iface、obey、tool 第一行各接一句），條文沒動、4 條驗收都過；proto9/README.md 補 iface-spec-1205、quad-1206、agent-sock-1202 三列。小事：concept.md 標題沒改、改成在標題前加一行（交接書兩條互相衝突）。背景：子（第十二輪）、寅（12-07 thinking）。
- 14:3x 寅（tidy-1207day，opus）回來：68afaf5e6（日索引補 16 列、月索引 23）、66ff69973（刪 93 檔、改 117 條連結成純文字；沒 push）。12-07 那天 3.46 MB → 1.35 MB；連結檢查 BAD 0；刪前原話保險檢查沒有一份要留。**少刪 3 檔**（刪了會讓不能改的檔出現死連結）：規範草稿-v008-1207.md（呼叫格式-1207.md 第 29、35 行連著）、題單篩-1207.md（agent介面-1207.md 第 483 行）、檢查時呼叫調查-1207/04-細化.md（依格式自動配調查-1207/04-細化.md 第 13 行）。我打算就留著、跟使用者講一聲。丟棄夾在 scratchpad/tidy-1207day-trash/。14:3x 我另外問了三題（安裝程式裝哪一套／agent-1207 夾名改不改／eca 測試用哪個帳號與模型），**等他答**。背景只剩子（第十二輪）。
- 14:33（date 實測）子（原型第十二輪）回來：d1c1c8426（沒 push）。**我自己重跑驗過：run.sh 1103 PASS／0 FAIL（466 秒，離 600 秒上限剩不多）、real.sh 31 PASS／0 FAIL（47 秒），沒留行程。** 做了用量（agent 第 38～42 條、`X agent tokens`、llm 事件真的發）、擴充 compact（出廠 builtin/compact_auto 預設不掛）、timer（timerproc，不登記在 kernel）、mail 0.2.1（agentmail.py、mail-exec、mail_notify 預設掛在 alice）。洞 115～133 在 `proto8/thinking/2026-12/08/洞115起-第十二輪.md`。我把洞整理成 6 題問了使用者（117 只叫一次的何時拿掉／121 跑著時 .exec 交給 X／127 一封發一次／122 put 多查標題／123 -j 裡的 to、status、re／129 compact 回 3 不發 llm_failed），其餘 13 個說了打算（116、118、128、130、133 規範各補一句；115、119、120、124～126、131、132 照原型不改），版號打算 timer 0.2.1、mail 0.2.2、agent 0.2.2、compact 0.1.1。**等他答**（連同前面三題：安裝程式裝哪套／夾名／eca 帳號模型）。給十三輪的提醒：run.sh 已 450 秒以上，再加要拉高上限；run.sh 執行中另開等待迴圈時指令裡不要寫原型夾的絕對路徑（13.2 會當成留下的行程）。**接著派 opus 午（原型拆檔，行為不變）**，任務書 scratchpad/原型拆檔-任務書.md；拆完我重跑驗（項數要一樣 1103／31）才派第十三輪。12-08 日索引補了 progress 留底那一列。
- 14:4x 使用者（逐字，交給 opus 記成第 221 段）：「全都按照推薦。」→ 兩批都照推薦。**第一批三題**：① 第十四輪安裝程式裝 agent-1207 那一套，檢查器（schema-check、iface-check、iface-ls、iface-test）沿用 proto9/py 的；proto9/py 舊的 kernel、agent 不裝也不刪、README 寫明已被取代；② agent-1207 夾名四輪期間不改，四輪做完擬「裝一份真的」計劃時一起決定要不要搬出 experiments；③ eca 測試 Claude Code 用預設帳號（~/.claude）、最便宜的模型（haiku；codex、pi 各挑最小的），獨立成一支腳本、要跑才跑。**第二批第十二輪的洞**：117、121、127、122、123、129 照推薦寫進規範；116、118、128、130、133 規範各補一句；115、119、120、124～126、131、132 照原型不改；版號 timer 0.2.1、mail 0.2.2、agent 0.2.2、compact 0.1.1。原型不用改。派 opus 未（只改規範夾四份＋map＋README＋原話檔第 221 段；先放著的加「信箱存檔會一直長」「agent-1207 要不要搬出 experiments」）。背景：午（原型拆檔）、未（規範 11 句）。
- 14:5x 未（規範 11 句）回來：c1f688996（沒 push）。timer 0.2.1（第4條改字「叫出去那一下就從名單拿掉…」、第5條條尾）、mail 0.2.2（第4、7、9條）、agent 0.2.2（第41、54、57、58條）、擴充 compact 0.1.1（第6條兩句）；map 三份、README 與 ext/README 版號、原話第 221 段、先放著的加兩項。秒數沒寫進條文。**原話記到第 221 段。** 第十三輪任務書寫好了：scratchpad/原型第十三輪-任務書.md（洞從 134 起、run.sh 上限要調高、先讀拆檔報告）。背景只剩午（原型拆檔）。
- 14:45 使用者跑 /context（57%）：「整理一下，我要compact」→ HANDOFF 換成 14:45 那條、這份的「現況」改寫。背景只剩午（原型拆檔）。compact 後先讀 HANDOFF 與這份。
- 15:14（date 實測）compact 後。午（原型拆檔）回來：d67028077（agent.py → 13 個 agent*.py mixin，最大 294 行）、525b7fb09（run.sh 46 行＋tests/：lib.sh、fixtures.sh、每節一檔）、627f2c870（README 128 KB → 14 KB，舊字搬到 docs/ 四檔；報告 proto8/thinking/2026-12/08/原型拆檔-1208.md）；沒 push。它報 1103／0（394 秒）、31／0（35 秒）、名單 diff 空。中間紅過兩次各 1 項重跑就過（14.9 子 agent 的 .sock 還沒開就被叫；13.2 抓到它自己的等待迴圈）。沒拆的：aoslib.py（865 行）、kernlib.py、timerproc、real.sh；「只跑某幾節」做不到。凍結檔裡錨點連結 0 處、文字指到舊 README 的 7 處沒改。**我正在自己重跑驗**（輸出 scratchpad/split-verify-run.txt）。第十三輪任務書補了兩點（14.9 順手修成先等 .sock；拆檔後新東西放哪）。
- 15:16（date 實測）我重跑驗拆檔時 5.3 紅 2 項（兩句 say 被併成同一輪；load average 約 24／8 核，佔 CPU 的是舊 aos（proto8）那批 eca agent 的輪詢，使用者的東西我沒碰）。跟使用者講了、問要不要停幾隻。使用者（逐字）：「不停，你就多重跑幾次。有要問我的可以問」→ **那批 eca agent 不停；測試紅了就多重跑幾次**（同一項一再紅才當成壞的去查）。查過：claude、codex、pi 三個 CLI 這台都裝了、預設帳號的登入檔都在（沒看內容）。我接著問三題：下班前洞來不及答時第十四輪要不要先派／他下班後我要不要繼續跑／base.md 分隔線下 AI 說明過時的幾處何時更新。
- 15:30（date 實測）拆檔我自己重跑驗完：第一次 run.sh 1101／2（419 秒；紅的是 5.3 兩項，兩句 say 連著送、機器忙時被併成同一輪，是測試的時間差）、real.sh 31／0（70 秒）、第二次 run.sh **1103／0（484 秒）**，沒留行程。**拆檔驗過。派 opus 申（原型第十三輪：llm kernel、使用者專區）**，任務書 scratchpad/原型第十三輪-任務書.md（補了：14.9、5.3 順手改穩；機器 load 20 以上，新測試等條件不靠 sleep；新測試 tests/17-round13.sh；洞從 134 起、洞檔 洞134起-第十三輪.md）。背景只有申。等使用者答三題（第十四輪要不要先派／下班後繼續跑／base.md AI 說明何時更新）。17:00 前 push main＋tag spec-1208（正在跑的那輪沒交的留本機）。
- 15:3x 使用者（逐字，我親手記成原話檔第 222 段，連同「不停，你就多重跑幾次。有要問我的可以問」）：「我五點會關機下班。剩下都按推薦」→ **① 五點關機，我不繼續跑；② 第十四輪不用等第十三輪的洞答完就可以派（洞先照原型的做法走，他答了再改）——可是五點關機，今天第十三輪回來後剩的時間不夠第十四輪跑完，所以第十四輪明天一開工就派，不在四點多派出去讓它被關機打斷；③ base.md 分隔線以下的 AI 說明等四輪做完、打新 tag 之前一起更新，分隔線上面不動。** **原話記到第 222 段。** scratchpad 在 /tmp、關機就沒了：任務書搬一份到 wf/ws/eca-aos/（第十三輪的留底、第十四輪的先擬）。16:40 前後不管第十三輪回來沒，都先 push（main＋tag spec-1208）、寫 HANDOFF。
- 15:4x 任務書放進地盤（關機不會沒）：`wf/ws/eca-aos/原型第十三輪-任務書.md`（派出去那份的留底）、`wf/ws/eca-aos/原型第十四輪-任務書.md`（先擬的草稿，第 6 節「現況」派工前補：HEAD、數字、第十三輪的提醒、洞答了沒）。背景：申（第十三輪）＋一個 16:38 的提醒（到點先 push、寫 HANDOFF）。
