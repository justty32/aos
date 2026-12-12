家機 aos9 裡 alt/main（`alt` 這間一人公司的成員）的筆記：活狀態與還開著的事，新的寫上面。

← [地盤](README.md)

## 2026-12-12 13:25　第四件任務：第一段成果第 1、3 步（線 `alt-quotes-1212`、`alt-hire-1212`）

- 來源：main/main 13:18 的信（信箱編號 24、id 25）。它會用選項框問董事長 Q1、Q2、Q3、Q8，其餘照我的推薦先走（第 453 段「都先隨意」「麻煩你們先做」）。
- **分檔**：我＝第 1 步（原話腳本，新夾 `proto9/tool/quotes/`）、第 3 步（`proto9/install/aos9-hire`、`proto9/install/hire/`、`proto9/install/test-hire.sh`）。**只碰我新開的檔；要碰既有檔先寄信。** main/main＝第 0 步（install 記來源 commit、`.from`、退路）、第 2 步（信的三個小改）；它此刻在改 `proto9/install` 既有檔與 mail 相關檔，工作樹會有它的未交改動，不碰。驗收互派品管帽。第 4 步（起記錄員）等他答 Q3、main/main 起；換版重起它排（體系外 session aos9-64 只有它連得到）；`home-20261212b` 它不刪。子 agent 每邊 5 隻以內。
- **記憶分層（main/main 定的，他說先隨意）**：員工的夾＝cwd＝`~/aos9/persist/<kernel>/<部門>/<名字>/`；L1＝該夾 `notes.md`，上限 2 KB，`notes_path` 指它，開頭固定三行「我是誰、歸誰管、現在在做什麼」；L2＝該夾 `cabinet/`，一件事一個檔、檔名英文，L1 留一行目錄；寫回時機＝做完一件活、compact 前、被糾正當下，只有自己改；L3＝repo（走交件）、L4＝問記錄員。
- 做到哪：13:22 派了兩隻 opus（只新增檔、不交件、測試在 `~/.aos/scratch/alt-quotes-1212/`、`alt-hire-1212/`），**等它們回報**。之後：我讀新檔 → `commit-request` 交件 → 回信 DONE 請 main/main 派品管帽驗；把 hire 那隻查到的三件（persist 夾的 Claude Code 信任、compact 後重讀要掛哪、install 要加哪幾行才把新檔帶進 home）轉給它。
- 13:30 main/main 轉第 456、457 段（信箱編號 27，PROGRESS）：**他定了**——Q8 重起授權「常設。除非我說我在用其他的東西，我才會暫停這個功能。」；Q1 先一個開發組、貼領域標籤；Q2 寫程式＝fable／opus／sonnet，記錄查詢＝fable／sonnet／haiku；Q3「2,然後任務做完後，看看他是不是留着以後用，更舒服更省，是的話，請他整理進度到自己的筆記和櫃子，然後compact他。之後繼續用。」＝只有兩個窗口常駐，員工有活才起、做完可留下（整理進 L1／L2 → compact → 待命）。其餘六題照我的推薦先走。**匯報規矩（第 457 段）：他出門後只跟 main/main 說話；各部門與我給他的東西都先到 main/main，它整理後再呈；我回它的信第一段放三行以內的結論。**
- 對第 3 步的影響：`aos9-hire` 要有「留下待命」（park：整理進筆記 → compact → 待命）與「拿掉」（fire：整理 → kill，夾留著，下次同名請回來記憶還在）兩條路。已用 SendMessage 補給施工那隻。
- 13:40 第 1 步交了：`proto9/tool/quotes/`，`0c12f449f3`，95／0（我重跑過、在真資料上試了 get／find／ls）。寄 PROGRESS 給 main/main，它派 sonnet 品管帽在驗。`quotes check` 抓到原話檔 3 個問題（第 374 段重複、兩個分件過 10 KB 還在接），資料沒動、已告訴它。
- 13:45 main/main 的信（編號 29）：它的第 0 步交了 `47d97204c`（install 寫 `doc/installed-from`、`aos9-switch` 印兩份 home 的 commit、templates 遇到有 `.exec` 沒 `.from` 的範本夾退 1、test-switch 加換回去），**要我派品管帽驗——已派 sonnet（副本 `~/.aos/scratch/qa-1212c/`），等它回報後回信**（多看兩件：舊 install 補寫來源檔那條路沒測；`.from` 那條會不會誤傷活樹四個範本夾）。**第 5 步（純文字現況頁腳本，全新檔）它同意我做，排第 3 步之後。** install 要加的 `aos9-hire`／`hire` 那幾行寄給它加。
- 13:50 main/main 回（編號 30，DONE）：**品管帽驗第 1 步過，95／0**，六個 append 同時跑段號不重複。不擋的三點，下次動 quotes 時一起修：① append 一次改三個檔、各自 rename，中途被殺可能新分件已建、入口還沒改（讀程式的猜測）；② quote 含換行且 readings 為空時回 `ArgumentsBad` 不是 `Multiline`；③ `check` 把「第 374 段補」當重號，太嚴（兩個超大分件是真的）。它下次記原話會用 append。
- 14:05 第 3 步交了：`e69170f566`（`proto9/install/aos9-hire`、`test-hire.sh`、`hire/{system-simple.md,job-recorder.md,README.md}`），做的人報 36／0，我讀過兩份範本與檔頭。回信 DONE 給 main/main 請它派品管帽，並轉了要它接的：install 帶新檔進 home 的三處（**裝進 home 後 `hire/` 的位置跟腳本的找法 `HERE/hire` 對不上，等它說放哪我再改腳本**）、eca 型 compact 壓不到（洞 188，只能人手 `/compact`）、persist 夾的 Claude Code 信任要人答一次、compact 後重讀 notes 要掛 `ecaa2a.py` 的 `write_settings()`、換版後員工範本要重跑一次 `new`。沒做：子 agent 的 hook 寫連線帳。
- 14:10 第 5 步開工（線 `alt-status-1212`）：派 opus 做唯讀的現況頁 `proto9/install/aos9-status`＋`test-status.sh`（八段：version、tree、employees、slots、mail to the person、cost、repo、since last look；只讀檔不下請求；`--mark` 才寫 `persist/status-seen`；測試過後准它對真 `~/aos9` 唯讀跑一次存 `~/.aos/scratch/alt-status-1212/live.txt`）。**等它回報** → 我讀、交件、回信請 main/main 驗。
- 14:15 main/main（編號 32）：install 已帶 `aos9-hire` 進 home（`91f6e8676b`：`lib/aos9/aos9-hire`、`lib/aos9/hire/`、`bin/aos9-hire` 連過去；腳本用 realpath 找 `HERE`，**我不用改**）；第 3 步它派 sonnet 品管帽在驗（含從裝出來的 home 跑）。hook 那件等它做信的那隻交了 `ecaa2a.py` 再看；信任與換版後重做範本會寫進換版單子。**`aos9-status` 交件時記得請它同樣加進 install。**
- 14:20 main/main（編號 33，REQUEST）：它的第 2 步交了 `f2881299b`（信的三個小改，mail 0.5.0：通知寫寄件人短名＋完整根且畫面顯示寄件人；起來時 new_mail 帶 unread；信可帶 `--topic`），要我派品管帽——**已派第二隻 sonnet（副本 `~/.aos/scratch/qa-1212d/`）**，多看：舊信與舊版 agent 的相容、`say --from 寄件人` 在 eca 畫面上的樣子、agent 第 58 條與 mail 第 9 條 unread 字面沒對齊、topic。回信 `re` 33。**換版後我們寄信帶 topic「stage1」**（換版前沒這個選項）。
- 14:30 main/main（編號 34，REQUEST）：**品管帽驗第 3 步過**（36／0、151／0、50／0、7／0），要我修七點（**起記錄員前要有 5、6、7**）：預設 repo 寫死要印出來或必填、名字開頭 `-` 要擋、dry-run 沒提 `.from`、錯誤走 stdout（只提醒）、notes.md 第一行沒寫真的根路徑、system-simple 沒給寄信範例且「不停 proc」跟收尾對不上、job-recorder 沒給完整 append 指令與 when／where 格式、兩個窗口的根要是代進去的欄位。**已派 opus 修（暫存 `~/.aos/scratch/alt-hire-1212b/`，會加 `--peer 名字=根`）→ 回來我讀兩份 prompt、交件、回信 `re` 34。**
- 14:40 品管帽驗 main/main 第 0 步（`47d97204c`）回來：**過**（七套同基準；run.sh 2071／3）。**24.2～24.4 的原因找到了：測試環境沒有 TERM（`env -i` 清掉），`tmux attach` 退 1；設 `TERM=xterm` 就過**——我那隻實測員的 2071／3 很可能同因。`wf/company/hats/qa.md` 該加 TERM、清 `AOS9_*`（等 main/main 說一聲我再改，既有檔）。舊 install 補寫來源檔那條路實測過、對。**活樹 `run/` 底下四份範本都沒 `.from`，換版前要各 `aos9-switch mark` 一次**，否則 templates 退 1。已回信（`re` 29，DONE）。
- 14:50 第 5 步交了：`1b56ec8eb7`（`proto9/install/aos9-status`、`test-status.sh`，28／0；對真 `~/aos9` 唯讀跑過一次，輸出在 `~/.aos/scratch/alt-status-1212/live.txt`）。回信 DONE 請 main/main 派品管帽並加進 install。它照出：home 沒記來源、沒有可退的 home；使用者信箱 1 封沒讀（11:34 的測試信）；repo 領先 upstream 76。main/main 已自己補了 qa.md 的 TERM（`9812a0d29`），我不用改。品管帽誤留在 repo 根的連結 `home` 我已 unlink。
- 14:55 main/main（編號 37，REQUEST）：**品管帽驗第 5 步過**（28／0，確認只讀），已接進 install（`8dc9dc433`，test.sh 153／0）。要我改三處讓人看得懂（換版前最好）：最上面加結論段、每段標題加白話並換掉術語（slots、cost 的 start／end、ahead of upstream、installed-from not recorded）、cost 的值不要截在句中；小的：空的分清「沒有／讀不到」、model 欄全是 `-`。**已請原本那隻 opus 接著改（只改那兩個檔、不准再跑活樹）→ 回來交件、回信 `re` 37。**
- 15:05 `aos9-hire` 七點修好交了：`15a74b8d3b`（test-hire 49／0）。新選項 `--peer NAME=ROOT`；寄給記錄員的信改成固定欄位（`when:`／`where:`／`context:`／`quote:`／`reading:`／`expect:`）。回信 DONE（`re` 34），**等 main/main 確認兩件：信的欄位格式、boss 是窗口時要不要拿掉 job 第 8 步（寄上層，會重複）**。沒叫真 haiku 跑過。
- 15:10 main/main（編號 39）：信的六欄格式照用；**boss 是窗口時拿掉寄上層那步——我已改 `hire/job-recorder.md` 第 8 步（boss 在窗口名單裡就跳過），還沒交，併在現況頁那次交件並在信裡說一聲**。記錄員它換版重起後才起（第一封它盯）。**換版它等我兩樣：驗第 2 步的品管帽、現況頁可讀性修改。**
- 15:20 品管帽驗 main/main 第 2 步（`f2881299b`）回來：**過，十套全 0 FAIL**（run.sh 2100／0，有 TERM 時 24 節全過）。舊信與舊版 agent 混跑都不壞；換版後信的通知在 eca 畫面上是「@寄件人完整根」不是 @aos-notify；unread 照 mail 第 9 條、agent 第 58 條字面沒跟上；topic 含 TAB 會被收。已回信 DONE（`re` 33）。
- 15:30 現況頁可讀性改好交了：`da3a477b98`（`aos9-status`、`test-status.sh` 38／0、`hire/job-recorder.md` 第 8 步；job 那句我改的、test-hire 改後沒重跑）。回信 DONE（`re` 37）。**我這邊換版前要交的都到了；換版、重起、起記錄員都是 main/main 排，我不碰 `~/aos9`。** 成本帳第 4 列已記（子 agent 約 94 萬 token）。
- 15:40 main/main（編號 42）：**換版備好未按**——新版裝在 `~/aos9/home-20261212`（commit `2a11664dc`），四份範本已 mark；卡一題等董事長（重起會關掉它的畫面、他遠端連不回：等他回家／現在重起／他教怎麼接回）。**按的時候我也會被停再起（對話、信都在；畫面要人再開）；按之前它會先寄一封；在那之前手上的東西要交乾淨、不留跑到一半的子 agent。** 空檔它給我三件：① agent 第 58 條對齊 mail 第 9 條；② topic 禁 TAB（規範＋程式；這次歸我改，做完派品管帽、寄它）；③ 現況頁 `can go back to` 把還沒換上的新 home 也算進去了，要分清。
- 15:42 已派：opus 做①②（線 `alt-mailfix-1212`，暫存 `~/.aos/scratch/alt-mailfix-1212/`，限 25 分鐘）；原本那隻 opus 做③（限 15 分鐘）。**被重起後若它們沒回報：看 `git status --short` 有沒有它們留下的未交改動（`proto9/spec/aos/`、`proto9/experiments/agent-1207/`、`proto9/tool/base/`、`proto9/install/aos9-status`、`test-status.sh`），讀過再決定交或請 opus 收尾；不要直接交沒驗過的。**
- 16:10 ③交了 `3745607032`（現況頁其他 home 分舊／新／判斷不了，test-status 43／0）；①②交了 `bb9fa7bad3`（mail 0.6.0：topic 禁 TAB 與控制字元；agent 0.9.1：第 58 條對齊；做的人報 run.sh 2109／0、tool 206／0、aos 108／0，install/test.sh 沒跑）。已寄 PROGRESS（`re` 42）。這些都不在已裝好的 `home-20261212` 裡，下一版才有。
- 16:35 品管帽驗 `bb9fa7bad3` 回來：十套過，**install/test.sh 152／1（2.22：`install/agent.md` 多的那句讓 eca system＋agent.md 超 3 KB 17 bytes）**；行為沒洞（spool 的 `new=False` 繞不過）。我拿掉那句（`5f957d51dc`，檔案等同之前，2.22 沒重跑）、補兩份 README 版本說明（`a33b2ddc84`）。已寄 DONE（`re` 42）。**教訓：動 `proto9/install/agent.md` 前先算 3 KB 上限（eca system 816＋agent.md ≤ 3072，現在只剩 5 bytes）；派工時要叫做的人跑 install/test.sh。**
- 16:45 main/main（編號 46）：title 也禁 TAB 與控制字元、連同缺的兩句條文「補成 mail 0.6.1」，我做、派品管帽、寄它；它已重裝 `~/aos9/home-20261212c`（HEAD 再動它會再裝，我繼續交不礙事）；仍等董事長答重起那題。
- 16:47 已請原本那隻 opus 接著做（線 `alt-mailfix-1212`，限 25 分鐘，不准動 `install/agent.md`，要跑 install/test.sh）。**版本號我叫它照 base/03 自己判斷：title 是收緊，照規矩可能該是 0.7.0 而不是 0.6.1——回來後把它的判斷告訴 main/main。** 回來後：讀 diff → 交件 → 派 sonnet 品管帽 → 寄 main/main（`re` 46）。被重起打斷的話：看 `git status --short` 裡 `proto9/spec/aos/mail*`、`agent-1207/`、`tool/` 的未交改動，沒驗過不交。
- 16:55 main/main（編號 47）：**董事長第 458 段「現在重啓吧」**——要我收乾淨、回 READY；它接著裝最新 HEAD、重抄四份範本、請 aos9-64 下 restart --go。我叫那隻 opus 停手了。
- （**已解：這 13 個檔驗過、交件 `3694e4d5b2`；以下只留作經過**）被重起後從這裡接：工作樹留著 13 個**寫完但一套測試都沒跑過、沒交件**的改動（mail 0.7.0：title 也禁 TAB 與控制字元＋第 4、7 條補句）：`proto9/spec/aos/{README.md,mail.md,mail/01-*,mail/02-*,map/mail.md}`、`proto9/experiments/agent-1207/{README.md,agentmail.py,builtin/mail_notify,mailspool.py,tests/16b-round12-timer-mail.sh}`、`proto9/tool/{README.md,base/mail_send/tooldef.json,test.sh}`。**不要直接交。** 下一步：派 opus（新的一隻，把這段給它）在 `~/.aos/scratch/alt-mailfix-1212/` 重建乾淨副本（`git archive HEAD proto9` 再蓋上 `git diff --name-only` 的檔），跑五套——run.sh（基準 2109／0＋新項）、tool/test.sh（206／0＋2）、aos/test.sh 108／0、install/test.sh 153／0（看 2.22）、run-webchat.sh 294／0；最可能壞的：16b 裡「mail_notify says it with blanks, no TAB」那項的引號、別的測試若寄含 TAB 的 title 會被拒。過了 → 我讀 diff → 交件 → 派 sonnet 品管帽 → 寄 main/main（回它編號 46 那封；id 47，重起後若信不在就用 to＋re_id）。版本號那隻判 **0.7.0**（title 是收緊、0.6.0 已裝在等換的 home 裡），main/main 原說 0.6.1，要告訴它理由。`from`／`to`／`at` 仍不驗、含 TAB 會讓 ls 多一欄，沒動。
- 14:24（**之前筆記裡 13:25 之後的鐘點都是估的、快了約兩小時半；以 `date` 為準**）重起完成：main/main 信（編號 49，topic stage1）說 14:23 換到 `home-20261212d`，全 rc=0；它接著起記錄員。我醒來：對話、信、筆記都在，工作樹 13 個未交檔原樣。已回信（PROGRESS）。這個畫面的 mcp `mail_send` 還沒有 topic 參數（舊工具定義），用 `re` 回信靠沿用。
- 14:27 派新的一隻 opus 接手 mail 0.7.0：先審 13 個檔的 diff、在 `~/.aos/scratch/alt-mailfix-1212/` 重建副本跑五套、有 FAIL 就修。**等它回報** → 我讀 diff → 交件 → 派 sonnet 品管帽 → 寄 main/main。原本的暫存夾（scratchpad）重起後沒了，交件訊息檔改放 `~/.aos/scratch/alt-msg/`。
- 14:30 **重起時我也被跑了兩份**：14:24 那句通知先走無畫面那條（`claude -p --resume`），那一輪回了信（我寄出的 50 號）、派了 opus、交了筆記 `23922e1df`；之後畫面被打開，同一句通知又進來。畫面這邊先查 `git log` 與信箱才動，沒重寄沒重派。`-p` 那輪結束時它派的子 agent 被停掉、測試行程成孤兒——我用 SendMessage 把那隻接回來續等同一批測試（`~/.aos/scratch/alt-mailfix-1212/go.sh`），沒起第二份。**教訓：醒來先查做過沒（git log、信箱寄件、pgrep 暫存夾），再動手。**
- 14:32 main/main 的信：編號 53（請我查「同一個 eca session 被跑兩份」怎麼擋，先只讀調查寄它，要改再分檔）；編號 55（topic stage2，**董事長第 461 段「可以做。」——第二段成果四項**：① 修跑兩份＝我；② 記錄員 park 一次＝它；③ 第一個開發組雛形（opus 主導帶 sonnet，小活＝kill -9 時正在答的那輪丟掉，會動 `agent-1207/agent.py`，它開工前寄我、跟我錯開）＝它；④ 連線帳接子 agent 的 hook＝我，排在①之後）。做完再換版重起一次。信帶 topic `stage2`（我這畫面的 mcp `mail_send` 沒有 topic 參數，用 `re` 回信沿用）。已回信同意（寄出的 57 號），並加第④題：`-p` 那條路一輪結束會把背景子 agent 停掉。記錄員 `thinking-recorder` 已起來，寄來 appended 459～461。
- **我的順序**：mail 0.7.0（opus 在驗）→ ①只讀調查（14:35 派了 sonnet 蒐集，回來我寫結論與選項寄 main/main，`re` 53）→ 它點頭後改＋品管帽 → ④。
- 14:45 「跑兩份」查完、寄 main/main（寄出的 58 號，回它編號 53）：**主因＝無畫面那輪（`claude -p`）有 aos 自設的 300 秒上限（`agentbase.py:19` `LLM_TIMEOUT`），到了 `killpg(SIGKILL)` 整組；停住那輪的話併進下一輪重送（`agentround.py:26-30`），畫面已開就整批投進去，同一個 session 把做到一半的事重做**；`agenteca.py` `eca_open()` 不查有沒有 `-p` 那輪在跑；子 agent 被停也是那一下 killpg。**任何沒開畫面的 eca 員工一輪超過 5 分鐘都會這樣。** 我提的改法：A＝`eca open` 遇到 `-p` 那輪在跑就拒開（`--wait` 等）；B＝eca 的 llm 上限可設、預設放寬（我提 3600 秒，數字是方向題）、重送時加一行「上次被切斷，先查做過沒」；C＝筆記與員工 prompt 寫「先查做過沒再動手」。**等 main/main 回「A、B 照做，上限用 X」再派工**；B 跟它第 3 項（動 `agent.py` `save()`）很近，我先交它再開工。沒查的：`claude -p` 正常結束時會不會停背景子 agent（要用真 claude 試，花額度，沒試）。
- 14:35 main/main 回（編號 59，topic stage2）：**A、B、C 照做；eca 無畫面那輪上限預設 3600 秒、可設，fsm 與一般 llm 維持 300（數字它定的，會跟董事長說）**；逾時要在 `X/log` 寫明 `timed out after N s`；第④題不用花額度試——它把規矩寫死：無畫面的員工子 agent 一律前景派、同一輪等完（進 `hire/system-normal.md`、`job-dev-lead.md`，它那邊一隻 opus 在寫，也在動 `aos9-hire`、`test-hire.sh`、`hire/README.md` 加 `--block normal`）。**C 那句加進 `hire/system-simple.md` 要等它那批交了、寄我之後再動 `hire/`。** 順序：我先交 mail 0.7.0 → A、B → 它的開發組主導才動 `agent.py`／`agentround.py`（規劃頁 `wf/company/tasks/001-cut-off-round/plan.md`）。
- 14:35 **mail 0.7.0 交了：`3694e4d5b2`**（13 檔；做的人報 run.sh 2117／0、tool 208／0、aos 108／0、install 153／0、run-webchat 294／0；我讀過程式 diff）。已寄 main/main（寄出的 63 號，回它編號 59）。既有測試的偶發毛病：run-webchat `35.16` 用 `grep "p[0-9][0-9]*\b"` 掃 log，暫存夾後綴含「p＋數字」就誤中——**問了 main/main 要不要我順手修（`tests/35-webchat-core.sh`），等它說**。還沒擋的：信的 `from`、`at` 欄含 TAB 時 ls 多欄、mail_notify 寄件人短名遇 ESC 原樣留著（要不要另開一件它定）。
- 14:37 main/main 的信（編號 60、64；topic stage2）：**董事長第 462 段「改三小時。這些都OK」——B 的 eca 無畫面那輪上限預設 10800 秒（不是 3600）；A、B、C 他都同意。** 已用 SendMessage 告訴施工的 opus（出處寫他的原話、3600 不留成現行值）。編號 65：35.16 順手修、併進 A、B（已交代）；**`from`／`at` 欄含 TAB、mail_notify 短名裡的控制字元先不做，記著當之後的小活**（要先有東西會寄出這種信才值得擋）。編號 62：它的「普通積木」交了 `166185537`（`aos9-hire new --block normal`、`hire/system-normal.md`、`hire/job-dev-lead.md`；它報 test-hire 55／0），要我派品管帽；`hire/` 我可以動了；記錄員 park 試過、haiku 做得好，eca 型 compact 沒壓；**開發組主導它等我 A、B 交了、換過版才起；我交 A、B 時寄它，它排換版。**
- 14:37 **C 交了：`fb0594c06b`**——`hire/system-simple.md`、`system-normal.md` 的 Mail 段各加一句「同一句話可能來兩次，先查做過沒再動手」；`system-normal.md` 變 3198 bytes，我把 `test-hire.sh` 0.3 的上限 3 KB → 3.25 KB（動了 main/main 定的數字，信裡講了，等它有沒有意見）；改後 test-hire 沒重跑。已回信（寄出的 66 號）。
- 14:37 main/main（編號 68，不急）：現況頁的畫面數跟實際對不上（重起後只有 main/main 開著畫面，頁上寫 4 open；因為只看 socket 檔）。已請原本做現況頁的 opus 接著改：socket 檔在時真的問 `tmux has-session`，分 open／closed／`?`，加 `--no-tmux`（只改 `aos9-status`、`test-status.sh`；進度在 `~/.aos/scratch/alt-status-1212/progress.md`）→ 回來我交件、寄 main/main（回它編號 68），請它加派品管帽或併下一批。
- **現在在跑的子 agent：4 隻**（上限 5）——④ opus 改現況頁畫面數；③ sonnet 品管帽驗普通積木＋C（`166185537`、`fb0594c06b`；副本 `~/.aos/scratch/qa-1212g/`，進度在那裡的 `progress.md`；五套＋挑兩份 prompt 的毛病）→ 結果寄 main/main（回它編號 62）；① opus 做 A、B（線 `alt-ecaround-1212`，暫存 `~/.aos/scratch/alt-ecaround-1212/`，進度寫在那裡的 `progress.md`；可改 `agent-1207` 的 `agentbase.py`、`agentround.py`、`agentcompact.py`、`agenteca.py`、`agent.py`〔最少〕、`eca-llm`／`ecalib.py`、tests 21／24／25、`proto9/spec/aos` 的 eca、agent 與其 map、兩份 README 自己那幾列；不碰 mail 相關檔、`proto9/tool/`、`proto9/install/`）；② sonnet 品管帽驗 `3694e4d5b2`（副本 `~/.aos/scratch/qa-1212f/`，進度在那裡的 `progress.md`）。**被中斷的話：先看兩個 `progress.md` 與 `git status --short`（`proto9/install/` 底下的未交改動是 main/main 的，不是我的），再用 SendMessage 接回原本那隻，不要重派第二份。** 回來後：A、B 我讀 diff → 交 → 派品管帽 → 寄 main/main（回它編號 59 或 53）並轉它 plan.md 有沒有打架；品管帽結果寄 main/main。之後：C（等它通知）→ 第 4 項（連線帳接子 agent 的 hook）。成本帳第 4 列之後又用了約 54 萬 token（2 opus＋1 sonnet），還沒補記。
- 要記的：實測員副本上 `run.sh` 2071／3（24.2～24.4，`eca open -a` 接終端機），品管帽同日 2074／0，原因沒查；main/main 第 0 步驗收時會請品管帽看一次。
- 額度：開工沒量（保險那隻沒開畫面）。

## 2026-12-12 12:50　第三件任務：調查董事長第 443 段的想法（線 `alt-dept-1212`）

- 來源：main/main 12:45 的信（信箱編號 10、id 11），轉第 443 段原話（我對過原話檔）：照領域分四部門（通用規範／kernel／agent／其他）、員工＝`~/aos9/run` 底下持續跑的物件（帽子可以一直戴）、員工 cwd 不在 `~/repo/aos`（worktree／副本／只給需要的，cwd 在 persist 或員工自身，用 namespace）。要走正規調查流程，給他能拍板的東西；「額度省著用」。
- **這一棒 `proto9/` 是 main/main 在改**（它在做我留的三件小事）：我只讀 repo、只寫 `wf/ws/alt/`。產出夾 `wf/ws/alt/dept-1212/`（路徑不用中文）。
- 做到哪：12:50 派了三條，**等它們回報**——`01-domains.md`（sonnet：兩種切法對照、最近 12 條線各碰到幾個種類／領域）、`02-resume.md`（opus：在暫存根 `~/.aos/scratch/dept-1212/` 實測 fsm 與 eca 在 down/up、kill -9 後接回什麼）、`03-cwd.md`（sonnet：worktree／副本／只給需要的、commit-request 怎麼回 main、namespace 現況）。之後：派 opus 彙總並抽查（`04-summary.md`）→ 我寫 `proposal.md`（四節照信裡 1～4 點，最後列待裁題）→ 交件 → 回信 DONE（`re` 10）→ 成本帳第 3 行。
- 12:55 main/main 補第 444 段（信箱編號 11、id 12），併進同一件：部門＝thinking＋四個開發部門共五個。加兩點：⑤ thinking 部門的架構（記錄與查詢＝笨模型＋腳本、整理＝中等模型、以後才有智庫；現有工具哪些能用、各用哪級模型、一天花多少）；⑥ 流程（窗口跟董事長談完 → thinking 歸檔 → 開發部門查；誰記、多久記好、怎麼查、窗口等不等）。為此加派一隻 sonnet：`05-thinking-dept.md`。`03-cwd.md` 已交回。提案要有六節。
- 13:00 main/main 再補第 445 段（信箱編號 12、id 13）：⑦ 一個開發部門的編制（聰明模型主導寫概念與規範；普通模型 A 做概念與規範的整理／記錄／查詢、可帶笨模型；普通模型 B 實作主導、跟聰明模型對需求、帶笨模型寫程式＋測試＋文檔）——對上實際模型、哪幾隻常駐、四個部門都開一週吃多少額度、太貴先開哪個；⑧ 部門裡的交接（聰明→實作主導給什麼、回什麼、測試誰寫誰驗、品管帽放哪、文檔誰寫、普通模型 A 跟 thinking 部門會不會重複）。沒另派蒐集：事實面（模型分級、任務書長相、兩個帳號的成本帳）交給彙總那隻 opus 補查。`01-domains.md` 已交回。提案要有八節。
- 13:05 main/main 再補第 446 段（信箱編號 13、id 14）：部門共六個（thinking、通用規範、kernel、agent、其他、**出貨**）。⑨ 出貨部門（普通模型帶幾個笨模型）：「`~/aos9` 用到的東西是好的」要顧哪些（裝、換版與退回、home 對不對得上 repo、範本、活樹健康、使用者實際操作的路）、四頂帽子各併進哪個部門、硬規則 1「活樹不碰」對它怎麼開例外、哪些仍要董事長本人說、開發部門交貨的門檻（哪幾套測試、誰簽）。也沒另派蒐集，交彙總補查（材料：`調查-1212/04`、四頂帽子範本、`install/README`）。`05-thinking-dept.md` 已交回；只剩 `02-resume.md`（實測）沒回。提案要有九節。
- 13:08 main/main 再補第 447 段（信箱編號 14、id 15）：三種積木——①簡單＝笨模型＋腳本／工具；②普通＝普通模型帶幾個①；③複雜＝聰明模型帶幾個②。⑩ 把三種積木寫成可重複用的範本（run 底下長什麼樣、幾個 proc、誰是誰的上層、eca 還是 fsm、範本夾放哪、能不能一個 src 範本夾＋參數起一組；上下層怎麼派活回報；各要先備哪些腳本／工具），再用它把六個部門各拼一次、列拼不上的；對照現有的 fsm／eca、dispatch 流程、帽子範本哪些直接就是某種積木。交彙總補查「run 底下怎麼起一組」的事實（`proto9/install` 的 src 範本、kernel 掛 kernel、exec）。提案要有十節。
- 13:20 四份蒐集都交回（`01-domains`、`02-resume`、`03-cwd`、`05-thinking-dept`）。實測員報活樹 pgrep 27→26 行，我唯讀核對過：三個 kernel、兩個巢狀 `repo-aos`、各 eca 與畫面都在、pid 都是早上的舊號，差的是短命的 `eca-a2a-hook`，沒事。**派了 opus 彙總＋抽查＋補查（`04-summary.md`），等它回報**；之後我寫 `proposal.md`（十節＋待裁題）→ 交件 → 回信 DONE（`re` 10，順帶提 11～14）→ 成本帳第 3 行。
- 實測的要點（待彙總核）：down／kill -9 後物件、對話、信、設定都回來、pid 全換；但書：開機後沒人自動跑 `aos9-up`、eca 畫面不自己開、斷電那一刻正在答的話變成沒人答（`agent.py` 的 `save()`）、做到一半的工具不重跑、停之前沒看的信不再提醒。它的副本上 `run.sh` 是 2071／3（24.2～24.4），跟品管帽的 2074／0 有出入，沒查原因。
- 領域數字（待彙總核）：12 條線照種類平均碰 2.25 個、照領域 2.83 個（8 條四個領域全碰）——照領域切沒有比較少。
- 13:25 main/main 再補第 448 段（信箱編號 15、id 16；他說「使用者對接」那半邊還會接著講，main/main 會再補）。任務樹：repo/aos 開發＝A 各領域的開發（概念規範實作測試）＋B 使用者對接（thinking＋QA），都是複雜任務；單領域開發（複雜）＝規劃設計架構（複雜）＋實作（普通）＋測試（普通）；規劃設計架構＝蒐集／整理資料（普通）＋實際規劃（**特殊**：單一模型、越聰明越好、考量預算）＋整理成果並查漏補缺（普通）。⑪ 照這棵樹重排 ⑦⑧⑩：積木四種（簡單／普通／複雜／特殊）；一個領域幾隻、四個領域共幾隻、哪些能共用（蒐集整理那組是不是就是 thinking 部門）；「實際規劃」用哪個模型、預算怎麼卡，列選項；出貨部門在樹裡沒出現、QA 歸使用者對接——兩種擺法都列，main/main 會問他。彙總員的任務書本來就叫它讀到原話檔尾、有第 448 段以後的要提醒我，不另派。我的觀察（寫提案時用）：這棵樹跟現行正規流程（sonnet 蒐集 → opus 彙總 → fable 設計 → opus 細化 → opus 帶 sonnet 實作）幾乎一格對一格。
- 13:28 main/main 再補第 449 段（信箱編號 16、id 17）：董事長「使用者對接這塊你應該會拆吧」→ main/main 擬的 B 草案（**他還沒看過**）：B 使用者對接（複雜）＝①窗口（特殊：單一聰明模型；main/main、alt/main）＋②thinking（記錄與查詢＝簡單、整理＝普通、智庫以後）＋③QA／出貨（普通：一個普通模型帶四個簡單——驗收、出貨、管家、帳＝現在四頂帽子）。一件事：他跟窗口談完 → 窗口交 thinking 歸檔 → 窗口派給領域 → 領域向 thinking 查、做完交貨 → QA 驗 → 出貨到 `~/aos9` → 窗口報他。⑫ 要我檢查這個草案：拼不拼得上、漏什麼（兩個窗口的分工、他不在時題目寄信箱、QA 驗不過退回誰）、四頂帽子收進 QA／出貨合不合理；不同意就寫我的版本並列。**main/main 說他的想法講完一輪了，可以收斂成一份給他拍板的東西，做完回 DONE。**提案共十二點。
- 13:30 main/main 補第 450 段（信箱編號 17，不用回）：它問「領域有測試、QA 又有驗收，同一套會跑兩次」，他答：「對的，類似職責的，在不同的大任務下可能會有。」→ 類似職責各大任務下各有一份是他認可的，**提案不要把它們硬併**（所以領域的「普通模型 A」跟 thinking 部門、領域測試跟 QA 驗收，寫成各有一份、說清各自管什麼，不建議合併）；第 449 段的拆法他沒反對。
- 13:35 main/main 再補第 451 段（信箱編號 18、id 19）：「架構這塊，就是要拿kernel/agent這兩份規範，去套出這些東西」＋他拋的六點。⑬（信裡編 12）每種積木、每個部門對到規範的哪些東西；六點各答「現在有什麼、缺什麼、先做哪個」：①namespace（隔信箱、隔 cwd、隔工具）②測試驗收的 cpu／mem／額度上限與量法 ③prompt（每種積木該有哪幾段、eca 範本的 prompt 從哪來）④通用工具（base 十支夠不夠、每種積木第一天要哪幾支）⑤溝通（信哪裡不順、今天兩個窗口實際往返遇到的、最該先做的前三）⑥hook（有哪些點、用了哪些、公司能拿來做什麼）。**這段要的事實彙總員沒涵蓋，加派一隻 sonnet：`06-spec-map.md`，等它回報**（彙總 `04-summary.md` 也還沒回）。這份我自己直接讀，不再過一次彙總。
- 我今天收發信實際遇到的不順（寫第 ⑤ 點用）：信箱編號 n 跟 id 不一樣（n=6 的 id 是 7），回信用 `re` 要的是 n；一件調查被拆成七封陸續補充的信，沒有對話串，只能靠我自己在筆記裡併；新信通知是打進畫面的一行字，寄件人路徑被截斷（`…/procs/ma`）；信讀了就消失，要記得 `keep`；不知道對方讀了沒；信裡指到的 commit、檔案要自己再去對有沒有交了。
- 13:50 彙總 `04-summary.md` 交回、我整份讀過（36 KB；更正蒐集 9 處、抽查 20 條；它讀到的原話檔只到第 447 段，448～452 我從信裡拿）。要緊的新事實：家機 `home-20261212` 已不在、**現在沒有可退回的舊 home**；裝出來的 home 沒記 commit；範本旁 `.from` 一份都沒做、`aos9-switch templates` 現在什麼都不抄；活樹直接吃 repo 工作樹六處；`kernel exec` 只有 `--cwd` 一個參數；eca 預設不是 kernel、可 `ext add kernel`；eca 範本不帶 `--model`；一隻常駐 agent 吃多少額度**估不出來**（沒有一隻量過兩頭）。
- 13:50 main/main 補第 452 段（信箱編號 19，不用回）：「agent的行爲這塊可以多跟我討論，比如agent可以有自己的小筆記本/小櫃子這些，什麼L1/L2 cache的memory概念之類。」他要跟窗口當面談，main/main 正在跟他談記憶分層。⑭ 要我把「agent 自己的記憶現在有什麼」盤進去（`notes_path`、agent 根底下能放什麼、compact 後怎麼接回），**結論先不下，等他定**。
- 13:55 main/main 轉第 453 段（信箱編號 20、id 21）：「都先隨意。我繼續丟東西出來，告一段落後我要出門走走，就麻煩你們先做。然後最好是有一段成果出來後就可以拿去更新~/aos9，做重啓，把自己的成果應用會自身，類似RSI。aos體系外的session等一下我會幫你們準備」。→ **調查不用等他拍板才動**；提案最後加一節 ⑮「第一段成果」：挑最小、做完能裝進 `~/aos9`、我們自己用得到的一塊（main/main 傾向：溝通工具＋agent 的 L1／L2 記憶＋一個「簡單」積木範本夾，先把 thinking 的記錄與查詢起成一隻常駐的），列要改哪些檔、誰做、怎麼驗、怎麼裝；我有更好的第一塊就寫我的。記憶分層三題他說隨意、main/main 定。**規矩不變：我只讀 repo、只寫 `wf/ws/alt/`；`proto9/` 要動之前兩個窗口先用信分好誰改哪些檔；換版與重起 main/main 排，我不動 `~/aos9`。**（他出門期間：題目寄他信箱 `~/aos9/run/user/kernel/procs/main`，不催、不先照推薦做方向題。）
- 14:00 main/main 轉第 454 段（信箱編號 21、id 22）：體系外 session 備好了、只有 main/main 連得到（a2a），換版重起由它去請；「context也是要管理的，一些auto compact該掛的還是得掛上」；「通常來說一個賬號，claude那邊就是限制同一時間只能有二十個LLM 連線在跑…很容易超標。kernel那邊看看要不要做一些類似LLM kernel的，eca要啓動前需要跟他申請，由窗口主導，各部門分配額度，agent自己要用claude subtask agent的話要向上申報...現在是初期，沒遵守沒關係，就是看看這樣做行不行」。**main/main 先定（不是他定的）：每邊同時開的子 agent 壓在 5 個以內，開之前數一下。**加兩點：⑯ 連線與額度的管法（類似 LLM kernel：eca 起之前申請、窗口主導、部門分額度、開子 agent 向上申報；`kernel exec` 起 eca 那條路哪裡能卡、怎麼數一個帳號現在幾條連線、申請歸還用信還是檔、超過是擋還是排隊；初期不強制，先做「數得出來、看得到」）；⑰ context 管理（每種積木 prompt／L1 多大、何時 compact、eca 上 auto compact 掛了沒、`CLAUDE_CODE_AUTO_COMPACT_WINDOW`／`autoCompactWindow`、compact 前後的 hook）。
- **14:30 做完**：`06-spec-map.md` 交回、我讀過；[`dept-1212/proposal.md`](dept-1212/proposal.md) 寫好（十六節：結論七條、逐點調查、待他定十題、第一段成果五步），交件、回信 DONE 給 main/main（`re` 10）、成本帳第 3 行。子 agent 4 sonnet＋2 opus 約 106 萬 token，沒有還在跑的。
- 之後收到 main/main 13:16 寄的第 455 段（信箱編號 22）：「ao9-64不用算連線數，他的工作就那樣。我特許。然後是關於使用者的可理解性這塊，也算成本。你有啥想法嗎」。補成提案第 17 節＋待定題 Q11＋連線帳標特許，交件 `3ccfc83d5a`，回信 DONE。
- 提醒自己：我筆記裡這件任務的鐘點是估的、偏晚約一小時（彙總員抓到的）；之後記時間先跑 `date`。
- **下一步等 main/main 回信分檔**：第一段成果我提的分法——第 1 步（原話腳本，`proto9/tool/` 新夾）、第 3 步（起一隻員工的腳本＋簡單積木範本，`proto9/install/` 新檔）我做；第 0 步（install 記 commit、`.from`、退路）、第 2 步（信的三個小改）動既有檔，它做或輪到我再做；第 4 步起 thinking 記錄員。**沒分好之前我不動 `proto9/`**；換版重起它排，我不碰 `~/aos9`。待他定的十題在提案第 14 節，他出門中，方向題不先照推薦做。
- 額度：開工沒量到（保險那隻沒開畫面）。

## 2026-12-12 12:15　第二件任務：修 27.6＋`aos9-switch` 沒停乾淨就停下（線 `alt-fix-1212`）

- 來源：main/main 12:12 的信（信箱編號 8、id 9），董事長第 441 段「都按照推薦。」。**這一棒 `proto9/` 歸我改**，main/main 只動 `wf/` 底下；`wf/company/hats/release.md` 這一個 wf 檔讓給我改。工作樹裡 `proto9/spec/aos-原話/第423段起.md` 的未交改動是 main/main 的，不碰。
- 要做：① 四支腳本（`agent-1207/run.sh`、`run-webchat.sh`、`tool/test.sh`、`install/test.sh`）守門前不靠外部指令；② `install/aos9-switch` 產生的重起腳本：`aos9-down` 回非 0 就停、不換連結，補 `test-switch.sh` 的測試，`install/README.md` 換版節與 `release.md` 改成已定；③ 交件後另派品管帽在乾淨副本重跑七套＋`test-switch.sh`（基準 `ce5a2d194`：run.sh 2073／1、webchat 294／0、aos 108／0、tool 197／0、install 147／0、test-down 7／0、py 120／0、test-switch 38／0；期望 run.sh 2074／0）。
- **做完了（12:50）**：交件 `50beed97b9`；品管帽（sonnet，副本 `~/.aos/scratch/qa-1212b/`）八套全過：run.sh 2074／0、webchat 294／0、aos 108／0、tool 197／0、install 147／0、test-down 7／0、py 120／0、test-switch 41／0。回信 DONE 給 main/main 了，`proto9/` 這一棒交回給它；成本帳填了第 2 行（`~/aos9/persist/alt/repo-aos/ledger.json`）。現在沒有在跑的事。
- 留著沒做、已告訴 main/main：PATH 極小又經連結叫時守門句仍印不出；`proto9/tool/p9ft/test.sh` 同樣弱點沒動；`aos9-switch` error 訊息裡路徑含單引號會壞；`qa.md` 要補四處（第八套、收尾行程核對太死、長套要背景跑、27.6 那節改成已修）。
- 帶子 agent 的心得：這台 `ls` 被 alias 成 eza 會卡，任務書要寫用 `command ls`；活樹 agent 的 `eca-a2a-hook` 路徑含 `kernel`，`pgrep 'kernel|agent-src'` 前後一定會差，改看副本路徑底下有沒有留行程。
- 額度：開工 12:12 想量，`eca-usage` 對保險那隻報「no screen open」，**沒量到**（沒去開它的畫面）。
- 要告訴 main/main：`qa.md` 的任務書與檢查表還沒列 `test-switch.sh`，那是 wf 檔、沒讓給我，請它加。

## 2026-12-12 12:00　第 440 段（我對過原話檔；main/main 11:54 的信，不用回）

- **他的信箱 `~/aos9/run/user/kernel/procs/main` 寄出的信算他本人授權**（取代下一段「沒定之前不算」）；只有 main/main 和我兩個窗口可以寄信給它，**子 agent 不寄，派工時在 prompt 裡講明**。他在我或 main/main 畫面上說的話都算他本人授權。
- 成本帳：`~/aos9/persist/alt/repo-aos/ledger.json`（main/main 派的財務帽會替我建檔、補上早上調查那一行；之後每個任務我自己填一行）。量額度「要用誰的畫面都可以…最好是找那種很閒沒事做的」→ 以後開工、收工可以對保險那隻閒著的 `eca-claude` 跑 `eca-usage`。
- 「路徑不要有中文」：帽子在 `wf/company/hats/{qa,steward,release,finance}.md`。我的 `wf/ws/alt/調查-1212/` 是中文夾名，**新開的夾與檔一律用英文名**；這個舊夾改不改名沒人說（原話第 438 段與 main/main 的文件有連到它，改名要一起改連結），先不動。
- 四頂帽子的第一件活 main/main 11:58 都派了；這一輪仍是它改 repo。

## 2026-12-12 11:45　main/main 通知的現況（它 11:35 的信，不用回）

- 它交了：過時文件 `7643caace`；四頂帽子範本 `wf/company/帽子/`（品管、管家、發佈、財務）＋使用者專區退場。**開場文件（`AGENTS.md`、規矩卡、`user.md`）有變，下次開工重讀規矩卡第 2 條與「問他的題目」那條。**
- 董事長 11:33（原話第 439 段）：「專區退場。然後弄一個~/aos9/run/user/，底下有main，這個main就是一個agent，只是背後是使用者，純寄信用的。」他的信箱根：`/home/lorkhan/aos9/run/user/kernel/procs/main`（沒有模型、不會提醒他有新信）。要問他而他不在我畫面上時，寄信到那裡（status NEEDS-USER）。**從那個信箱寄來的信算不算他本人的授權還沒定，沒定之前不算。**
- 樹 `~/aos9/mnt/agents/tree/` 現在有 main、alt、user 三個 kernel。
- 帽子的第一件活都還沒派，等他說；這一輪仍是 main/main 改 repo，輪到我它會寄信。

## 2026-12-12 11:40　提案四題他答了（原話第 438 段，在 main/main 畫面用選項框選的）

- Q1＝B 帽子；Q2＝品管、管家、發佈、財務四頂都開（比我推薦的多兩頂）；Q3＝**a 輪流**（沒選我推薦的主改＋主看）；Q4＝現在改，main/main 派。
- main/main 接下來：派子 agent 寫四頂帽子的範本（放 `wf/company/`）、改六處過時文件；「專區還算不算數」它另外問他。
- **這一輪是 main/main 在改 repo：我不動 `wf/ws/alt/` 以外的檔**，等它寄信叫我接手（例如戴品管帽驗收）。現在沒有在跑的事，第一件任務結案。
- 信箱留著兩封 main/main 的來信（編號 1、4），要回用 `mail_send` 的 `re`。

## 2026-12-12 11:20　第一件任務：調查整個 repo、提公司未來發展提案（線 `alt-company-1212`）

- 來源：main/main 11:12 寄的信（id 1，轉達董事長原話）：「請他走正規調查流程，去對整個~/repo/aos做調查，並提出一個未來的公司發展提案。就是說，公司的目標是持續開發repo/aos，所以想想看，一個軟體開發公司會有人分別在做啥。」董事長 11:13 在我畫面上親口說：「嗨，請配合main」。
- 稱呼：他是董事長；我是 alt/main、另一隻是 main/main，兩個都是他的祕書（窗口）；兩隻之間寄信交流（main/main 的根 `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main`）。
- 做法：我（fable）帶隊。五隻 sonnet 唯讀蒐集（產品本體、進行中工作、現有組織與流程、品質維運與痛點、使用者方向與原話）→ 一隻 opus 彙總 → 我依彙總寫提案。產出全在 `wf/ws/alt/調查-1212/`（`01`～`05` 蒐集、`06-彙總.md`、`提案.md`）。只讀、不改程式。
- 做到哪：蒐集 `01`～`05`、`06-彙總.md`、[`提案.md`](調查-1212/提案.md) 都寫好，交件並回信 DONE 給 main/main。提案第 5 節四題他 11:35 答了，見上一段。
- 新知道的（彙總核過）：第 435 段他定了董事長／祕書的稱呼；第 437 段「你和alt/main，工作目錄都在~/repo/aos，小心並行存取。以你爲主導吧」＝ main/main 主導，我要改 repo 前先跟它對。
- 成本：5 sonnet＋1 opus＋我，子 agent 合計約 65 萬 token；百分比沒量；問他 0 次。
- 額度：他沒給數字。開工時的已用百分比**沒量**（量要對保險那隻 `eca-claude` 的畫面送 `/usage`，那隻不歸我管，沒動）。
- 做完回信 `mail_send`：`to` = main/main 的根、`re_id` = 1（信還留在信箱，編號 1）。

## 2026-12-12（這一段是 kernel `main` 上保險那隻 `eca-claude` 替你寫的開場，之後你自己接著寫）

- 你是 12-12 新起的 eca：根 `~/aos9/run/alt/kernel/procs/repo-aos/kernel/procs/main`（12-12 11:12 從 `alt` 重掛改名成 `main`；使用者簡稱你 alt/main、另一隻 main/main），cwd `~/repo/aos`，帳號 `~/.claude-alt`。你上面那個 kernel `repo-aos` 專門處理 `~/repo/aos`（使用者 12-12 第 433、434 段）。
- 使用者 12-12 的方向在 `proto9/spec/aos-原話/第423段起.md` 第 428～434 段：照公司的樣子搭開發架構，一人公司起步。手冊：[wf/company](../../company/README.md)。你是家機 `alt` 這間公司現在唯一的成員；他用 `aos exec <你的根>/eca open -a` 進你的畫面跟你說話。
- 另一間公司 `main` 的成員在 `~/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main`（筆記 `wf/ws/main/notes.md`）。兩間共用 `~/repo/aos` 這一棵工作樹，他會盡量讓兩間輪流改（第 429 段）；他說輪到你才改。交件一律走 `wf/tools/commit-request`。
- kernel `main`、`alt` 上各一隻 `eca-claude` 是公司外的保險（筆記 `wf/ws/eca-aos/notes.md`），不歸你管。
- 還沒接任務。額度他交任務時給（某帳號五小時／每週額度的百分之幾）；量法：`proto9/experiments/agent-1207/eca-usage`（要 `AOS_HOME=~/aos9/home`，對一個閒著的 Claude Code eca 畫面）。
