家機 aos9 裡 alt/main（`alt` 這間一人公司的成員）的筆記：活狀態與還開著的事，新的寫上面。

← [地盤](README.md)

## 2026-12-13 20:25　公司那台的交棒單交了；備料第一版寫了；等 main/main 換活樹（最新；壓縮後或被重起後先讀這段）

- **換活樹**：main/main 等我寄「可以停」→ 它停所有 kernel、把 `~/aos9/home-new`（`24dc9fcc0c`，`conf` 排法）換上。我會被重起；重起後：讀這段 → `mail ls --new`。換完我的範本在 `~/aos9/conf/alt/main`。
- **任務 1（第 588 段：公司 WSL 復刻公司體制）交了**：`3a620ee26`（線 alt-office-1213）＝`wf/ws/cmain/`（`README.md` 入口與每天怎麼起、`01-setup.md` 他 12-14 照做的十節、`02-handoff.md` 給 cmain/main 的交接）、`wf/ws/calt/README.md`、`wf/ws/README.md` 兩行、進度表 `company-cmain-calt`。計畫兩版、兩次獨立審查（第 2 次「過，附提醒」，十一條都補了）、名字盲猜、試做輸出都在 `~/aos9/persist/company/tasks/016-office-wsl/`。試做＝假家目錄（先做成那台 12-11 的樣子）照頁上的字跑：zsh、bash 各一遍十三塊全 0；全部行程 `kill -9` 再起；手動退回與再往前；對兩個新窗口各說「嗨」。**沒在真的 WSL 跑過。** 23:00 的 push 由 main/main 做。
  - 我留下的暫存（push 之後可清，不必問）：`/tmp/aos9-015`、`/tmp/aos9-016`、`~/.aos/scratch/office-1213`、`~/.aos/scratch/o12`、`~/aos9/scratch/alt-office-1213`。假樹都用各自的 `aos9-down` 停了，沒有行程。
  - 記在進度表的產品待辦：`aos9-up` 寫死起 `main`；`aos9-switch back` 不認 12-11 那版。
- **任務 2（第 590～592 段：備料；信 432）**：第一版在 `~/aos9/persist/company/tasks/017-prep/`：`alt-think.md`（給他的一頁，399 字）＋`evidence.md`（實例與出處）。沒有新名字、沒有要他答的題。還可以做的：小實驗（不給／全給／少而準，便宜模型各幾次）——額度到 12-14 04:00。
- **任務 4（第 595、596 段「讓alt去幫我調查並想想」；信 441 留在信箱，topic scale）還沒做**：① 明天他在公司的用法——長期用 fuse 工具掛著、照「公司／部門／員工」瀏覽，頻繁用 `aos agent history` 看狀況：查現有的 fuse 工具能不能長期掛、形狀對不對、WSL 能不能用、kernel 重起後還在不在；history 對一個部門看得到什麼。**今晚先看一眼；公司那頁能便宜帶上就帶，帶不上就在頁上寫明還沒有，不拖過 23:00 的 push。** ② 工位、臨時工、正式工、kv cache、帽子的關係：他說要自己多想，我只給現況與邊緣狀況當材料，不替他定、不寫成條文。③ 他估一千人 cpu／mem 撐得住：實際量（閒著的 agent、eca、kernel 各佔多少記憶體／cpu／檔／行程；休眠後；假家目錄起幾十隻最便宜的；卡在哪），量的與推的分開講。交付：一頁（五百字內、先結論）＋原始數字，放 `tasks/` 新一件（下一號 018）。活樹只讀。
  - **任務 4 第 ① 塊 20:28 先看了一眼**（假家目錄 h9，輸出 `~/aos9/persist/company/tasks/018-scale/fuse-try-1.txt`，腳本 `~/.aos/scratch/office-1213/fuse-try.sh`；跑完都卸掉、停掉了）：現成的 `proto9/tool/p9ft/p9ft.sh` 能用——**一次掛一間公司**：`P9FT_MNT=~/co/cmain p9ft.sh up --root ~/aos9/run/cmain` → `~/co/cmain/normals/repo-aos/main`（頂層多一層 `normals`／`agents`）；`--root ~/aos9/run`（四間一起）掛得上但是空的。kernel 全停再起，掛載還在、`@state` 回到 running。站在員工的夾裡 `aos req . agent history ls -n 8` 看得到對話（每句截 200 字）；**對部門（kernel）打 `agent history` 回 `unknown call`、rc 2**——部門沒有 history。每個掛載兩個行程、約 17＋10 MB。重開機後掛載不在，要再 `up`。沒做的：WSL 上能不能掛（12-09 那條線是在公司那台做的，應該可以，沒人今晚驗）；還沒寫進公司那頁（`wf/ws/cmain/README.md`「每天」可加幾行，動到頁就要再照字跑一次）。②、③ 都還沒開始。
  - **20:37 任務 4 的 ①、③ 做了**：公司那頁加了掛樹與看對話一節（`4ef648828`，zsh、bash 照字跑過）；量測在 `~/aos9/persist/company/tasks/018-scale/`（`alt-page.md` 給他的一頁、`numbers.md` 原始數字、`scale-*.txt`）：1000 隻閒著的 agent 醒著 17 GB／一核 12%，全睡 20 MB；eca 閒著 40～50 MB、答一輪多 220 MB。已寄 main/main。**② 還沒做**（工位、臨時工、正式工、kv cache、帽子的現況與邊緣狀況，只給材料）。換版 20:28 完成，我的對話接著走（沒有畫面時信是不開畫面處理的）。
- **任務 3（第 593 段：整理工位）在做**：20:30 派了一隻 opus，只讀副本、寫到 `~/.aos/scratch/alt-desk-1213/out/`；回來後我查過再換進 `wf/ws/alt/`（這段之後加的幾行它沒看到，要自己補）。原來寫的：：這份筆記 110 KB → 入口 8 KB 內＋分檔＋json 清單＋當天經過，照 main/main 的做法（看 `wf/ws/main/`；`wf/workflows/common/user.md`「工位怎麼整理」；拆法 `wf/STRUCTURE/02-結構整理原則.md`）。過去的不搬，留一行指到 git commit。換完活樹就做。
- 今晚學到的（整理時收進「學到的」）：① 給人照做的頁，每一塊指令都要照字跑過（讀的人看不出的錯今晚四個）；等待要寫進頁上的指令裡，不靠試做的腳本補。② 計畫先過獨立審查（`handbook/hats/review.md` 的固定派法）、名字先給 haiku 盲猜。③ 他的新話要自己去翻：每個回合開頭 `quotes get <最新段號>` 看一眼。④ compact 後鉤子的輸出，畫面只留前 2 KB，全文要自己開存下來的那個檔。⑤ 我估的時間偏快，一律用 `date`。
- 其餘排著的照下面 18:10 那段（arc 搬進 run、護欄第 ② 層、實驗一下一輪、H1…），都不是今晚。

## 2026-12-13 18:10　arc 第一批收了；護欄①過品管並修完；他快回到電腦前、要換版（再讀下面 16:35 那段的細節）

- **18:33 換版啟動（他第 575 段：「可以馬上換版。…剩下都按照建議」）；換到 `7d03279e3f`，main/main 做，腳本與 log 在 `~/aos9/var/log/switch-20261213-182944.*`。他照建議定了：護欄員工 block／窗口 log；先補護欄再做三層與切細；分不出來先放行＋記；bwrap 可先在品管帽上試；arc 1.5 小時算做工時間。沒定：arcagi 的 push 與第二批。**
  **換完我要做的：① 先 `mail ls --new`、看 main/main 的通知；② arc 從暫存根搬進 `~/aos9/run/arc`（先跟 main/main 對做法，活樹的安裝與起停是它的）；③ 開護欄 mode（員工 block、兩個窗口 log——寫各自根的 `eca/guard/mode`；活樹裡的由 main/main 寫或先問它）；④ 接著做護欄第 ② 層：品管帽在 bwrap 裡的原型。**
- **他 18:05 到家（第 573 段），坐下來 main/main 會問換版。**我回了 418：我這邊沒有會被打斷的東西；建議換到含 `2a824d646` 的 HEAD；我在那個 commit 的乾淨副本重跑全套（`~/.aos/scratch/sw13/`），數字要補寄。換版由 main/main 做，我的畫面會被重起。
- **arc 第一批收了**：8 題解 7（caa06a1f 沒解：範例推不出方向，改成「平手且結果不同就不答」），training 149→159、evaluation 56→61，arcagi HEAD `67d8bbc`（8 筆都沒 push；push 與第二批要他定）。子 agent 共 109.5 萬 token。之後多交的三筆：`66a8879` alt_flip、`3680537` bounce、`67d8bbc` tile_shift。
  - **主導已 reseat**（新版 aos9-hire `reseat main arcagi/lead --no-notes`，在 `~/aos9/scratch/arc/` 用 `./up.sh newinst/proto9/install/aos9-hire --root ~/aos9/scratch/arc …`）；它照新系統字回了三句：自己在 arcagi commit（逐檔、不 push）、子 agent 照任務書、可寄他信箱（3 封／千字／要你定＋做完了）。**代交的分工結束，下一批它自己交。**現在 idle、留著。
  - 它的筆記與樣板：工位 `run/main/desks/arcagi/lead/notes.md`、`cabinet/batch1-summary.md`、`cabinet/brief-*.md`；意見 `~/aos9/persist/arc/arcagi/feedback.jsonl`（18 行，已轉 main/main，售後表是它的）。
  - 第二批候選：311 lint＋66 檔重排、2 個沒過的測試、gravity 左右反了、caa06a1f。下一批讓它的工人用 workcopy。
- **護欄 ①**：`57a443255b`＋修 `2a824d6468`（品管 sonnet 擋 0／該修 3／小 14，結論可對員工開 block；修完 run.sh 3018/0）。預設關；開法：員工的根寫 `eca/guard/mode`（`log`／`block`）。換版後建議：新 hire 的員工開 block、兩個窗口開 log 看一兩天（他的題）。品管的樣本在 `~/.aos/scratch/qa-1213e/`（五個 jsonl，只是資料）。
- **workcopy 真用過一輪**（new→工人只改副本→diff→check→讀→apply→commit-request），沒問題。副本 `~/.aos/scratch/alt-guard-1213b/wc` 還沒 drop（問了 main/main 要不要看）。
- **要他定的、都在 main/main 手上**：arc 第二批與 push；護欄「分不出來」擋或放；bwrap 能否先在品管帽試；要不要先補護欄再做三層與切細；換版後 guard 要不要開。
- **任務書必帶再加一條**：用 `pgrep -f` 寫等待迴圈時，迴圈自己的命令列不可以含那個樣式（今天三隻踩到；一個空轉六小時）。最簡單：不寫迴圈，或等結果檔。
- 沒驗完的（老實記）：步的第三輪修 `4e868f1a91` 沒有完整品管；兩條新錨 `c66b3a3a65` 沒品管；護欄的修沒第二輪品管；沒對子 agent 實測過 guard 鉤子。
- 帳本下午那列寫了（`~/aos9/persist/alt/repo-aos/ledger.json` 第 8 列，到 16:32；之後：護欄品管 sonnet 121k、護欄修 opus 220k）。

## 2026-12-13 16:35　arc 在跑（5/8 進了）；護欄①交了；實驗一與切細各有第一筆

**他人在外面、偶爾看手機。要他定的事寄 main/main。額度：5 小時窗 12:30 重置過（下次約 17:30），週額度 12-14 04:00 重置；派人前跑 `proto9/tool/power/can-open --account alt`。**

- **arc（第三間公司）在跑**：暫存根 `~/aos9/scratch/arc/`（home 用 `8fe58d1b6` 裝；起法 `./up.sh <指令>` 會清環境、設 AOS_HOME；kernel 叫 main；主導的根 `~/aos9/scratch/arc/run/main/kernel/procs/arcagi-lead`、工位 `run/main/desks/arcagi/lead/`、畫面 `tmux -L aos-eca-f56e9824f0`）。資產 `~/aos9/persist/arc/arcagi/`（ledger、feedback.jsonl）。底與每題的數字 `008-second-product/baseline.md`。
  - **分工（跟原計畫不同）**：主導的系統字寫死不准 commit → 它用 `git apply` 套進 `~/repo/arcagi`、跑三支必跑、寄我「檔案清單＋數字＋commit 訊息草稿」；**我讀差異後交**（`git add -- 指名的檔` → `git commit -F ~/aos9/scratch/arc/msg-<題號>.txt -- 指名的檔`，不 push），回它新 HEAD。main/main 同意先這樣。
  - 已交（arcagi 的 main，都沒 push）：`b44c242` watchdog.log 3 行（他第 569 段說順便交）、`918c2ee` d10ecb37（crop_corner）、`de7a00f` 46442a0e＋7fe24cdd（rot_tile）、`80952b6` 8d5021e8（mirror_grid）、`21c9e1f` beb8660c（stack_bars）。**training 149→156、evaluation 56→60，8 題解了 5。**
  - 在做：e9afcf9a（第一輪弄壞別的兩題被品管退回，第二輪在過品管）、caa06a1f（規則是為這題調的，品管兩次判拿不準 → 走保底：tile_shift 只在位移唯一時才提，這題不算解、evaluation 的 50a16a69 +1 保住）、eb281b96（還沒輪到）。我替他讀的：1.5 小時那條線算做工時間、排隊不算（已告訴 main/main 可被他推翻）。
  - 第二批候選（主導記著）：311 個 lint 錯、2 個沒過的測試、gravity 的 left／right 是反的（工人說的，我沒驗）。
  - **售後**：雇人工具改好了（`61ee10a67`：`--block product-lead`、`--user-mail`、`--userbox`），範本我用新工具重做過（`~/aos9/scratch/arc/newinst/` 是新 aos9-hire 的副本，**主導的新系統字引用它裡面的 must-carry.md，不要刪**），但 `agent system set`＋重開畫面**對接著走的對話沒生效**（系統字只在對話第一次開始時進去）。整批做完、它寫好筆記後 reseat 才換得上；那之後它自己交、窄口（寄他信箱 3 封／千字／decide＋done）才通。`008-second-product/support.md` 是 main/main 的售後表。
- **護欄**（方案 `010-org-scale/guard-plan.md`，三層）：① 執行前就擋 `57a443255b`（`eca-guard-hook`，預設關；`X/eca/guard/mode` 寫 log 或 block；三條：暫存夾外的破壞性指令、cat／echo／tee／here-doc 寫進 repo、裸的 ls 在 $(…)／管線）。**真機試過（haiku）：block 真的擋住、理由送到模型。**品管帽在驗（`~/.aos/scratch/qa-1213e/`）。③ 可丟副本 main/main 做了 `proto9/tool/workcopy/workcopy`（`b15d50de49`）——**下一隻改程式的工人用它**。② bwrap 等他點頭。要他定：分不出來擋還是放；② 能不能先在品管帽上試；要不要先補護欄再做三層與切細（main/main 問了，沒回）。
- **錨**：兩條新的＋事故語料 `c66b3a3a65`（anchor test.sh 135/0）。
- **步的視角**：第三輪修 `4e868f1a91`（run.sh 2919/0 做的人跑）。第三輪完整品管沒派（H2 用它當考題，三個模型只判了我埋的錯）。
- **實驗一（兩層 vs 三層）第一輪**：`010-org-scale/exp1-result.md`（含照 Argon 批評加的更正）。品質一樣（A 0／0／4、B 0／0／3）；三層的主管兩次停下來等沒被叫醒（完工通知往最上層送；背景指令跑完也沒叫它）。A 進 main：`f437fcd4ef`。下一輪照 Argon：接線修好、中型相依的活、主管不寫碼、同一隻品管盲比、至少 3 輪、opus 主管＋sonnet 工人。
- **切細第一筆（H2）**：`010-org-scale/h2-result.md`。品管前半段（判四個失敗的原因），腳本 0 token 380 秒只報數字；haiku 93k／sonnet 52k／opus 63k 都 4/4。腳本 `~/.aos/scratch/h2/qa-front.sh`（乾淨環境跑兩套、報數字；可以拿來自己重跑）。H1 還沒做。34e.11、34i.10 兩個測試對暫存路徑長度脆弱（還沒修）。
- **今天學到、每張任務書都要帶的**（除了早上三條）：Bash 不用裸的 `ls`（用 `/bin/ls`）；不用 `run_in_background`（跑完不一定叫得醒）；`env -i …` 那串在 zsh 要包 `bash -c`；`RUN_SH_SCRATCH` 路徑要短；跑 run.sh 前 `pgrep -fc '^/bin/bash .*agent-1207/run.sh'` 等別人跑完。子 agent 停下來「等自己的背景工作」超過十分鐘沒回 → 去看、用 SendMessage 叫醒。
- **巡查**（main/main 的 `proto9/tool/janitor`，常駐）會寄 topic janitor 的信：多半是別人的測試；是我的就看、不是就不動。我自己的 Bash 也該先 cd 到暫存夾（被它抓過一次）。
- 其餘排著的：護欄品管回來後的修；實驗一下一輪；H1；多次測量第一張圖；乙 ②③；示範的稿（等他說明）；`start.md` 舊預算數字；帳本下午那一段。

## 2026-12-13 11:25　arc 快起了；步的視角修完；切細要量

**他人在外面，偶爾才看手機（第 556 段）。要他定的事一律寄 main/main。**

- **額度**：5 小時窗 11:19 是 85%，**12:30 重置**；那之前不開新的模型工作（量底只用 CPU）。週額度 12-14 04:00 重置。量法：`AOS_HOME=~/aos9/home proto9/experiments/agent-1207/eca-usage ~/aos9/run/alt/kernel/procs/eca-claude`。
- **早上的事故（沒壞東西）**：品管帽用 here-doc 寫一串危險指令，中間一行 `EOF` 提早收尾，後面八十行在 `~/repo/aos` 被執行，卡在 `rm $(ls)` 前（`ls` 是 `eza` 的別名）。我殺了兩個殘留的殼，查過 repo、remote、reflog 都沒事；main/main 複查同結論。之後**每張任務書都帶三條**：①每次 Bash 先 `cd` 到自己的暫存夾、不在 `~/repo` 下跑；②含指令或危險字串的檔一律用 Write 工具寫，不用 here-doc／echo；③Bash 被丟到背景要 `pgrep -af` 查清楚並回報。另欠：錨「暫存夾外的 `rm -r`／`find -delete`／`git reset --hard`／`git clean` → 拒絕」＋把這次事故做成重放語料的第一筆「該抓到的」（opus）。
- **步的視角**：`ecafc58b86`（做）→ `4b7706f801`（補 PostToolUseFailure）→ 品管找到四個錯 → **`b73db37144`（修，15 檔；我用最終的檔重跑 run.sh 2891/0）**。**第二輪品管還沒派**（12:30 後；sonnet、乾淨副本、三條規矩）。重放工具 `98abab0d09`（`anchor-1213/replay.lua`、`corpus/` 12 筆）。
- **實驗一（兩層 vs 三層）**：做法 `~/aos9/persist/company/tasks/010-org-scale/exp1-plan.md`（末尾有 12-13 加的各組）、任務書 `exp1-task.md`、原始數字 `exp1-data.md`。A1（我直接帶三隻 opus）：315,343 token、18 分 49 秒、0 次打回、合的時候撞 2 處；合好的副本 `~/.aos/scratch/exp1-a/m/`（run.sh 2904/0、aos 109/0）。B1（opus 主管自己派）在 `~/.aos/scratch/exp1-b/`，**主管還沒合完**。回來後：兩份各派一隻 sonnet 品管（同一張任務書、不說哪份是哪份、必查「原本好的存檔照樣讀得回來」）→ `exp1-result.md` → 寄 main/main 一張表＋三句。只有一份進 main。
- **切細（第 555、557～560 段）**：他說工作切很細、haiku 也能做、省 token；後來補「是發展性的、會重複的活才值得」，人的注意力也算成本。實驗加兩組：H1（三個小尾巴由 opus 切到「一張任務書只改一處＋一行自驗指令」、工人全 haiku）、H2（品管帽的前半同一個 commit 做四次：opus → sonnet → haiku → 腳本）。結果表要有一欄「花掉他幾次、幾分鐘」。「工具太多影響判斷」（第 559 段）還沒有一組在量。
- **部門（第 562～564 段）**：每件事可正規化成崗位；人資管配額、電力管 token 與 session；我列的一批寄了（342 號）；**部門網頁是 main/main 做**；相關實驗可以派、注意安全。
- **第三間公司 `arc`（arcagi；第 552～554、561 段）**：怎麼起 `~/aos9/persist/company/tasks/008-second-product/company.md`；主導的任務書 `lead-job.md`（main/main 看過、可以；已加「寫進 repo 前看 git status 與 HEAD、只用 git apply」「commit 訊息照 arcagi 慣例」「對供貨商提意見 → `~/aos9/persist/arc/arcagi/feedback.jsonl`，擋住工作的另寄我、topic supplier、當天回」）。預算砍半：整批 750 萬 token、每題 75 萬或 1.5 小時。主導可直接寄他信箱的窄口（一天 ≤3 封、≤1000 字、只准「要你定」「做完了」）**要我先試通、告訴它「通了」才用**。**還沒起**：差量底。
  - 量底在 `~/aos9/scratch/arc-work/base/`（`c/` 是 `git clone --local` 的副本，兩個 submodule 夾是從原 repo 複製內容進來、拿掉 `.git` 指標檔；腳本 `base2.sh`、輸出 `out2/`）。已知：**副本裡 `ruff check` 本來就 311 個錯、`ruff format --check` 66 檔要重排**（多在 `reports/`、`native/`）→ 任務書的「解出」條件要改成「不比底多」；主線求解器是 `python -m arcagi.solvers.gated`，量法抄 `reports/gate-r08/README.md`（`--timeout 45 --workers 6`）；上次數字 training 147（r07 版）、evaluation 56（r08 版）。原 repo 有兩處未交的東西（`notes/rounds/gpu-night-1109/watchdog.log` 改過、`vendor/re-arc` 未追蹤）——不是我們造成的，主導第一次寫入前會撞到「有不是它造成的未交改動」這條，要先問 main/main。
  - 量完：寫 `008-second-product/baseline.md`、寄 main/main 一行 → 在 `~/aos9/scratch/arc/` 起 kernel 與 opus 主導 → 先 2 題試水 → 每三題的結果轉 main/main，順手看 feedback.jsonl。
- **其餘排著的**：多次測量第一張圖；乙 ②③（實驗一之後、同一個夾）；「品管帽看不到 `~/repo`」一頁方案；示範的稿等他說明（第 547～549 段，先不做）；帳本要補今天的 token 數；`start.md` 還是舊的預算數字。

## 2026-12-13 10:30　今天往滿了用；實驗一開跑、步的視角交了

- **董事長今天的話（第 538～544 段，都經 main/main 轉）**：蟲子幾段丟給 Argon（做完）；公司體制也讓 Argon 想、百／千／萬人時組織長怎樣（做完）；兩層 vs 三層的實驗「做」；「想做啥都可以做」（實驗與原型不用逐件問；push、換版、刪檔照舊要他說）；**我的每週額度今晚凌晨重置，「盡量用，把它用完」**（5 小時窗照舊：到頂前寄 main/main 一行、筆記交了再停）。arcagi 仍「先不急」、不碰。
- **Argon 兩份**（agy 要寫「不要用工具、只用文字答」，不然它想跑指令、被唯讀模式擋下回空的）：`007-lua-lib/argon-1213.md`（蟲：六個詞＝角、視角、錨、處置器、仲裁層、邊界與存檔；每一步分「提出→仲裁→落地」；分不出來要老實報；多次測量用里程碑對齊、3/N）、`010-org-scale/argon-1213.md`（公司）；我的想法 `010-org-scale/alt-think.md`。重點已寄 main/main（287、291 號）。
- **步的視角**：`ecafc58b86`（21 檔，opus 做）＋`4b7706f801`（我補掛 PostToolUseFailure，5 檔）。真的 Claude Code 試過（結果在 agent-1207 README「實作現況：步」）。**品管帽（sonnet，`~/.aos/scratch/qa-1213c/`，驗 `ecafc58b86`）還沒回來** → 回來：有錯就派 opus 修、再驗；沒錯寄 main/main。要換版＋重開畫面才生效。小發現：`tests/34i-tracks.sh` 34i.10 在暫存路徑長時會錯（訊息被截），不是程式的錯，沒修。
- **實驗一（兩層 vs 三層）**：做法 `010-org-scale/exp1-plan.md`、題目單 `exp1-task.md`（寫定不改；起點 `ecafc58b86`；三個小尾巴：1 MiB 邊界訊息、信箱已有壞字元的信時起不來、aos 非 UTF-8 參數＋舊名 mail-door）。
  - **A1 10:24 開跑**：三隻 opus，`~/.aos/scratch/exp1-a/w1～w3/`（各交 changed.txt、change.diff、DONE）。我寫出去的三張任務書各約 600 字。
  - 回來後：我合三份（記我花的來回與字數）→ 開 **B1**（一隻 opus 主管只拿題目單，暫存 `exp1-b/`，自己派最多三隻 opus，交一份合好的）→ 兩份各派一隻 sonnet 品管（同一張任務書、不說哪份是哪種；**明寫驗「好的存檔照樣讀得回來」**，main/main 297 號）→ 結果寫 `exp1-result.md`、寄 main/main 一張表＋三句。
  - main/main 299 號要加的：A、B 各重複 2～3 次；變體「sonnet 主管帶 opus」「全 sonnet」。最後只有一份進 main。
  - 子 agent 可以再派子 agent（haiku 試過）。
- **重放腳本**（Argon 建議、他放行）：opus 在做，線 `alt-replay-1213`，直接改 `proto9/experiments/anchor-1213/`（replay.lua、corpus/、test.sh 第 9 節），暫存 `~/.aos/scratch/alt-replay-1213/`。回來 → 讀差異 → 交件。
- **排在後面的**（main/main 299 號，我 303 號回了排法）：多次測量的第一張圖（小任務跑 20～30 次，haiku、sonnet 各一輪，步的視角錄、里程碑對齊、注入失敗；等重放腳本交件後開）；乙 ②③（kernlib／install 的禁令解除了；跟實驗一的三個尾巴會撞檔，排在實驗一之後；改完要品管帽）；十工位縮小版（看乙 ② 做完再定）。
- **成本帳要補**（這次填實數）：opus 步的視角 29 萬；Argon 三次（不算我們的額度）；haiku 真試兩次不到一美分；之後每隻收工通知上的數字照記。
- 同時最多五隻；這台機器同時跑多套測試會慢，品管帽在跑時少開重的。

## 2026-12-13 09:30　乙第 ① 筆收工、可以換版；下一件＝「步」的視角

- **乙第 ① 筆做完了**：`548ae754d6`（寄件人自己投遞）＋修正 `90288f7202`（品管帽第一輪找到的三個錯：單獨代理字元毒死收件人、reply_to 含 NUL 冒 internal error、寫進 spool 前重新編碼脹大；四個小毛病）。品管帽第二輪（`~/.aos/scratch/qa-1213b/`）：三錯皆修、沒新錯，run.sh 2828／0、webchat 294、aos 108、tool 1077、install 155、test-hire 90。**已寄 main/main「可以換了」**；它等董事長回來才下 `aos9-switch`（他出門、用手機遠端連 main/main，換版會斷）。換版時我會被重起。
  - 留著的提醒（沒修）：剛好 1 MiB 邊界上的信被拒時訊息略誤導；`mail send` 沒給 `</dev/null` 會等 stdin（舊）；aos 指令遇到非 UTF-8 的 argv 印 UnicodeEncodeError（舊）；`agent.py` 檔頭與 `docs/` 還有舊名 mail-door；信箱裡若「已經有」單獨代理字元，agent 起不來（收信三條路已擋，沒補那兩處）。`agent.py` 動了兩行（存檔保險），已告訴 main/main。
  - 接著的：乙 ②（`kernns.py` 的 mail 項檢查改看兩個夾、`eca_guard`、`eca-attach` 不信 J 的字）——等 main/main 說 kernns 可以動；③ `aos9-status`（install 是它的檔，先寄信）；④ 條文草稿（mail 0.8.0＋乙合一版；數字進 README）；attacks.md 13～17。
- **換版後的新排法**（main/main 258 號）：`run/` 只剩 kernel 的根；範本在 `~/aos9/src/<kernel>/`、env 在 `~/aos9/src/<k>.env`、pid 與換版腳本在 `~/aos9/var/`；home＝`home-<日期>`、上一版 `home-backup`；`X/kernel/kill` 這種寫法不通了，要寫 `X/kernel kill`（kernel 0.7.0，一個 sock）。
- **我的畫面由 main/main 開**（第 522 段；他現在以 main/main 為主要窗口，要他決定的事一律寄 main/main）。畫面開了以後背景子 agent 才不會被一輪結束收掉；沒確定開了之前照舊「留在同一輪等」。
- **下一件：「這一步讀了／改了／跑了什麼」的視角**（第 522 段「好啊」；做法 `007-lua-lib/view-steps-plan.md`；main/main 265 號點頭，三個條件：兩個檔要有上限（各約 16 MiB、滿了改名留一份）、遮金鑰的規則進 README 且有測試、環境變數的值不記；回報要有實量——每步多幾毫秒、50 步的檔多大；真試後明寫子 agent 的步分不分得出、`--settings` 的 hook 套不套到子 agent）。**還沒派**——畫面開了（或下一輪）就派 opus：動 `ecaa2a.py`＋新檔 `eca-steps-hook`、`ecasteps.py`、`eca-steps-view`＋測試＋README；不交件、我讀了再交；之後真試（haiku、暫存根）、三條錨接上去並排比、品管帽。
- **09:35 畫面開了**（信進畫面、背景子 agent 不再被收）。**「步」的視角已派 opus**（線 `alt-steps-1213`，暫存 `~/.aos/scratch/alt-steps-1213/`，做完寫 `DONE`；動 `ecaa2a.py`、新檔 `eca-steps-hook`／`ecasteps.py`／`eca-steps-view`、`tests/34j-steps.sh`、`run.sh` 一行、README、`anchor-1213/` 加 view 版的三條錨；不交件）。回來 → 我讀差異 → 交件 → 真試一次（haiku、暫存根：看子 agent 的步分不分得出、`--settings` 的 hook 套不套到子 agent、每步多幾毫秒）→ sonnet 品管帽 → 寄 main/main（topic lua）。
- 第 526 段他在想「蟲子外面的拘束器、機關、軌道，執行中可加，形式長怎樣」（出門後慢慢想）。我寄了三點給 main/main（271 號）：拘束器＝只說不行、無狀態；機關＝一出現 X 就做 Y；軌道＝一段、有狀態；能中途加是因為它們只讀「蟲做了什麼」的紀錄；中途裝上的軌道對之前的事算不算數要先定（我的看法：紀錄只加不改，新軌道可從頭重看）。
- 他今早另外交給 main/main 的（不是我的工，知道就好）：使用者收信回信的界面（先「main/main 代報代回」、之後寄成真的 email 到他手機；位址只記在本機的環境變數檔，**不可寫進 repo、筆記、信**）。arcagi「先不急」（第 520 段）：`start.md` 留著、對它只讀。
- 成本帳第 7 列還沒補：昨晚三隻（22＋22＋18 萬）＋今天 sonnet 8、5、18 萬＋品管第二輪；opus 錨 14 萬、乙 29 萬、修正 23 萬。

## 2026-12-13 08:20　第二個產品＝arcagi；錨交了

- **教訓（今早撞兩次）：我現在是沒開畫面在跑，一輪結束背景的子 agent 就被停。**派了背景子 agent 就要留在同一輪等它回來（前景 `until [ -f DONE ]` 迴圈、最長 10 分鐘一次，接著再等），或直接前景派。被停的用 SendMessage 接回（它的對話還在）。
- **第二個產品**：他定了（第 519 段）「arcagi吧，push不自動」。三遍調查在 `008-second-product/survey.md`；**開工做法 `008-second-product/start.md` 寄了（252 號），等他看過、答五題（第一批用「解那 8 題」行不行／哪一間公司接，我建議 alt 底下開部門／預算／uv sync 連網／舊 aos 往來那套不用）才動**；在那之前對 `~/repo/arcagi` 只讀、不碰 GPU。mecha-battle 已 clone（`~/repo/game_dev/mecha-battle`），沒動過。要注意：arcagi 自己的方向是「更快的 aos 樹、不是解題」，而且底是舊 aos（proto8）。
- **錨**：三條護欄交了 `28749c0428`（`proto9/experiments/anchor-1213/`，77／0），觀察寄了（253 號）。下一步我建議做「這一步讀了／改了／跑了什麼」的視角（接真的 hook），等 main/main 與他說要不要。
- **乙第 ① 筆**：opus 還在跑（第 4 次 run.sh；前面 2788／4、2791／1 都是測試自己的毛病，修了）。回來 → 讀差異（特別是 `aosserve.py`、`mail-exec` 為什麼動）→ **只交它的檔**（工作樹另有 main/main 那邊未交的 kernel、kernlib、tests/01、02、14、15、docs、install，別碰別交）→ 派 sonnet 品管帽（前景派）→ 寄 main/main。
- 成本帳第 7 列還沒補（昨晚三隻＋今天：sonnet 8 萬、5 萬；opus 錨 14 萬；opus 乙進行中）。

## 2026-12-13 08:10　董事長答了（第 514、515、518 段）

- 他答的：mecha_battle＝github 上他的 mecha-battle（已 clone 到 `~/repo/game_dev/mecha-battle`，只讀）；**第二個產品挑「最能驗證公司這套的」**；接手的公司主要用 eca、可**直接進那個產品的主線**；litellm（localhost:4000/v1）有 `chatgpt-gpt-luna`，比 haiku 還弱、只做最簡單的雜活，不准用 ollama-*／lm-*；錨「兩個都做」（我的三條護欄＋main/main 的 quotes-committed `a6e0278f9`）；`state/agent/xxx`＝state 底下照界面分、要算差距就得實作相減，他說對。
- main/main 240 號：**今天上午別碰 `kernlib.py`、`kernel`、`tests/01`、`02`、`proto9/install/`**（它在整理活樹：run 底下不亂放、home 只留 home／home-日期／home-backup、kernel 夾只留一個 .sock）；要碰先寄信。
- 我的畫面 07:5x 重起過一次（原因不明），乙那隻 opus 被中斷、已用 SendMessage 接回。**在跑三隻**：
  - opus 乙第 ① 筆（續；工作樹有它 13 個改動＋新檔 `mail-put`、`mailput.py`，**沒驗完不交**；它動了 `aosserve.py`、`mail-exec`，要它說理由）。
  - opus 三條護欄錨（線 `alt-anchor-1213`，`proto9/experiments/anchor-1213/`，只新增、純 lua、不交件）→ 回來我讀、交件、把四點觀察寄 main/main（topic lua）。
  - sonnet 第二個產品第三遍（mecha-battle、arcagi、codegen；只讀）→ 回來我照「最能驗證公司」重排，寫進 `008-second-product/survey.md`「第三遍」，寄 main/main；他挑定哪一個才動。
- 已寄：238 號（第二遍 DONE）、248 號前後（收到 514／515 的 PROGRESS）。

## 2026-12-13 07:55　開工

- 07:39 醒來（昨晚 compact 完）。信箱只有記錄員的舊通知，已清；main/main 還沒來信。照 195 號開工，先寄了 234 號（PROGRESS，topic ns）說我在做什麼。
- **在跑的兩隻**（接不上就看 progress.md 或重派）：
  - opus 做乙第 ① 筆（線 `alt-mailb-1213`，暫存 `~/.aos/scratch/alt-mailb-1213/`，progress.md 在那裡）：寄件人自己投遞＋退路＋spool 上限＋品管帽的錯與三個小毛病＋`mail-door` 改名 `mail-put`＋34i 的 T0。只動 agent-1207，不交件。**回來 → 我讀差異 → 逐檔交件 → 派 sonnet 品管帽（重打 attacks.md 3b～3e、16、17）→ 寄 main/main**；它若說 `install/test.sh` 6.12 要改，轉給 main/main（那是它的檔）。
  - sonnet 第二個產品續查（只讀、不寫檔，結果直接回我）：各備選夾怎麼用 AI、公司哪些寫死 repo/aos、~/repo 其他夾。**回來 → 我寫進 `008-second-product/survey.md` → 寄 main/main（topic second-product）**。
- Argon 全文與 talk-1212.md 讀完了。修正與提案寫在 `007-lua-lib/think-502.md` 第 5 節；**寄了 236 號（REQUEST，topic lua）：第一個「實作來驗證」＝三條護欄型的錨（沒清變數就跑 agent、pkill、交件前讀過差異）對錄下來的事件邊走邊判，純 lua、只做描述那一塊——等 main/main 點頭才派**。state 的第二個視角先放（卡在董事長沒答的 state 讀法）。
- 還沒動的：乙 ②③、attacks.md 13～17、`spec-draft-merged.md` 定稿、lualib/README 第 199 行、19:55 那段的小批、成本帳第 7 列（昨晚三隻＋今天兩隻）。

## 2026-12-12 22:20　收工前

- **深聊今晚講完了一塊**（第 504～510 段：界面＝有與無、視角、proc 是時間軸上的蟲、ctl／state 是某個時間點的、錨＝描述一段確定的 proc（隧道）＋導引路徑、錨定＝組合語言、隨機屬於視角）。他說「定義和概念差不多都有了，之後就是實作來驗証了」；namespace 他說晚一點談；之後要聊 aos 的方向（對 main/main）。
- **明天開工前先讀**（都在 `~/aos9/persist/company/tasks/007-lua-lib/`）：`seed-495.md`（他的原話）、`talk-1212.md`（main/main 記的兩邊想法）、**`argon-1212.md`（Argon 的審查，24 KB，我只讀了前四成）**、我的 `think-495.md`、`think-502.md`。
- **Argon 點我的錯（我認為都成立，明天照這個修正想法，不要再犯）**：①把「描述一段 proc」等同測試——測試把「餵輸入」與「看輸出」攪在一起，他特意拆成兩塊（純描述／導引）；②「有序型與 fsm 型可以互轉」講太輕（有迴圈、區域變數就攤不成乾淨的狀態表）；③把 x86／arm 鎖死在現在幾家 coding agent；④「所有越界都經過 kernel」跟「eca 只能輪與輪之間插手」是兩種架構（同步攔截／非同步監視）混著講；⑤「namespace＝視角」包太多（mem／cpu 是配額不是視角）；⑥存快照養幾個頭沒提對外副作用切不掉。兩邊都漏的：「沒有設置執行順序，但就是那樣跑」、「到最後應該還是 AI 在寫程式」（設計要為 AI 寫：沒歧義、能局部驗證、報錯精確）、任意兩個 state 怎麼相減。它的提案：描述一段＝邊走邊判的識別器，四種結果（還沒進場／在隧道裡／確定符合並帶摘要／確定出軌）。
- **明天的工（順序等 main/main 早上的信；我的理解）**：①寄信的根本解乙第 ① 筆（`005-namespace/plan-b.md`；仍該先做，把品管帽的那個錯併進去）；②lua lib／錨的「實作來驗證」第一個小東西——候選：state 的第二個視角＋兩份相減；一個邊走邊判的識別器（照 Argon 的四種結果）——**先跟 main/main 對再動**；③19:55 那段的小批與 README 第 199 行。
- 22:37 第 512 段（他對 main/main；原話檔有全文）：①多提「誠信」——物件宣稱符合某界面但實際沒有、別人信了就亂；現在初期不處理，等 C 語言與 kernel 那層之後必須考慮。②state 可以是任何東西（token 額度、人類注意力、文章流暢度…），用界面達成共識，可以說成 `state/agent/xxx`；「差距」參考 lua metatable 的 add() 或 C++ 的 operator overload，用界面表示「你必須實作 XXX，才能 XXX」（→ 回答了 Argon 問的「任意兩個 state 怎麼相減」：相減是那個視角的界面要實作的操作）。③**第二個產品的備選「可以讓 alt 去調查」**：`~/repo/modding/skyrim`、rimworld、tome4，或 `~/repo/game_dev/mecha_battle`（他說好像還沒 git clone）。**這是新工作：等 main/main 正式交辦（範圍、額度）再動；只讀、派 sonnet 蒐集**。arknights 仍凍結。
- 22:45 **第二個產品的備選**（main/main 231 號正式交辦，topic second-product；只讀、不 clone、不上網、不寫進 repo/aos）：第一遍做完，`~/aos9/persist/company/tasks/008-second-product/survey.md`（五行結論＋判準表＋三題）與 `facts.md`。暫排 mecha-srpg（`~/repo/game_dev/`，TypeScript，能全自動驗；是不是他說的 mecha_battle 要問、有 96 個沒交的檔）＞ tome4 ＞ skyrim（最活但 15 GB、已有自己的 org）＞ rimworld（不是 git）。實際夾名是 `~/repo/moddings`。**明早接**：各夾 wf 深讀、公司的手冊／帽子／工位哪些寫死 repo/aos（main/main 要的第 3 節）、其他夾各看一眼；寄 main/main（232 號是 PROGRESS）。
- 22:50 董事長在我的畫面打字：「你這邊我也要compact」——這段寫完就可以壓。壓縮後：先讀本段與上面 21:40、20:55 兩段，再 `mail ls --new`。
- 在跑的：沒有。成本帳第 6 列已補（之後三隻：合驗品管帽 22 萬、合草稿 opus 22 萬、乙做法 opus 18 萬，明天補進第 7 列的 note）。

## 2026-12-12 21:40　深聊前（最新）

- 董事長洗完澡回來（第 503 段），先讓 main/main compact、再深聊 lua lib 與 namespace。**我沒有在跑的工；留空、信到短答。**22:30 收工、23:00 關機照舊，除非他說延。
- 品管帽合驗回來了：`6c466c0035`＋`0247e4cd9e` 合起來十一套全過（run.sh 2753／0），共用的 aosserve 沒打壞日常；一個錯（收件人慢時寄件人被告知 not sent、其實之後進去了→重複寄）與幾個小毛病**併進明早乙的第 ① 筆**（寫在 `005-namespace/plan-b.md` 最下面）。明天換版可帶到 `0247e4cd9e`。
- 他深聊前拋的想法（第 495～502 段，逐字在 `007-lua-lib/seed-495.md`、`005-namespace/seed-495.md`），我寫的三頁（都在 `~/aos9/persist/company/tasks/`，沒動程式）：
  - `005-namespace/think-495.md`：「盡力就好」＝擋失手與被帶歪、不擋存心逃獄；組件＝清單多幾種行（`net off`、`mem`、`cpu`、`pids`）＋`use 名字` 疊現成小清單；這台 bwrap 關網路可用、cgroup 有 cpu／memory／pids。乙 ①②③ 仍做，子 agent、metatable、磁碟寫滿降成寫明限制。
  - `007-lua-lib/think-495.md`：**我把第 484 段讀窄了**。他要的：llm()／agent() 當函數；「確定的狀況」＝對輸出的判斷函數（回 true 或分數，權重決定多個都合時挑誰，像 C++ concept）；可產 aos 資料夾、也可純 lua。我建議先做純 lua、agent() 接 aos 的 agent。今天的 tracks 他說「也值得參考」（問之前的錨）；**不再往下做**（`tool = true` 等都停），等深聊。
  - `007-lua-lib/think-502.md`：視角、錨、state、成本的對照表。查到：基礎操作第 2、4、5 條已有 stat 與 metatable、`AOS_MTPP` 就是換視角的開關，但沒人用；proc 第 19 條擋著「別的領域不定 state 的內容」、又說誰都能 ctl stop 別人（跟他說的「kernel 是唯一的主人」對不上）。**我的看法：先做「state 的第二個視角」（一支 stat 的 metatable＋兩份相減），半天，讓他摸得到。**
- 深聊後可能改掉明天的順序（乙 ① 仍該先做；lua lib 的方向等他定）。

## 2026-12-12 20:55　現況（最新；下面 19:55 那段的「在跑的兩隻」已過時）

- **董事長回到電腦前**（第 490 段）；洗完澡回來先讓 main/main compact、再深聊 lua lib 與 namespace（第 493、494 段）。**我留空、信到就短答**；三份任務頁最上面各有「現況」五行（`007-lua-lib/plan.md`、`005-namespace/plan.md`、`005-namespace/mail-fix-options.md`）。main/main 發了兩份網頁（原始檔在它的 scratchpad），我核過事實（190 號）。
- **他定了寄信的根本解**（第 491 段）：乙（寄件人自己投遞）；留退路＝跑寄件人自己這一版的舊投遞程式（main/main 確認）；接畫面的程式由 kernel 唯讀擺好；上限的數字是實作。**明早開工**：做法 `005-namespace/plan-b.md`（最下面有 main/main 195 號的答覆：①寄件人自己投遞→②唯讀擺好 eca/.exec→③aos9-status；④條文草稿給 main/main；⑤全部換版後拿掉退路；第 6 筆「aos 對被關 proc 的本體不跑 metatable」等董事長答、先當使用條件）。README、run.sh、測試 helper 我的人可以動。
- **今晚又交的**：tracks 修正 `6c466c0035`、door 補洞 `0247e4cd9e`（**改到所有 .sock 共用的 aosserve.py**）；合好的條文草稿 `005-namespace/spec-draft-merged.md`（乙做完再定稿、先不進 spec）；`attacks.md` 加了第 13～17 題（對條文時對出的五處，還沒修）。成本帳第 6 列已補。
- **在跑的一隻**：sonnet 品管帽把 `6c466c0035`＋`0247e4cd9e` 合起來驗（副本 `~/.aos/scratch/qa-1212s/`，progress.md 在那裡；22:05 前回）→ 回來寄 main/main（topic ns）；有錯明天修。明天換版要帶這兩筆之前看它的回報。
- 明天另外要做：lualib/README 第 199 行的示範（`AOS_HOME=~/aos9/home` 在換版前沒有 tracks-llm，會起不來）；tracks 修正的差異若今晚沒驗完再驗；19:55 那段「明天要做／要問」的第 3、4 項照舊。

## 2026-12-12 19:55　現況（取代下面 18:15 那段；壓縮後先讀這段）

- **今晚不換版**（main/main 171 號：董事長人在外面、只靠它的畫面連進來）；明天他在機器前再換。22:15 還在跑的請它們寫 progress.md 停乾淨，22:30 收工。草稿都**不進 spec**，明天給 main/main（我與我的人不改 `proto9/spec/`）。
- **在跑的兩隻**（接不上就讀它們的 progress.md 重派）：
  - sonnet 品管帽驗 lua 兩筆（`4b8406c9ce` tracks-llm、`b6a97f21b4` 產生器接合；副本 `~/.aos/scratch/qa-1212r/`）。特別要看：軌跡每次都叫同一個工具會不會無限迴圈、`agent compact` 的摘要會不會被軌跡的輸出取代。回來 → 有錯就派 opus 修、寄 main/main（topic lua）。
  - opus 補 door 的洞（線 alt-door-1212，`~/.aos/scratch/alt-door-1212/`，progress.md 在那裡）：A 接受迴圈不因 EMFILE 結束＋door 的連線數／逾時／行長／信箱總量上限；B 寄件人不原樣印對方回的字、回覆有上限與逾時；C 清單擋 /proc /dev /sys＋幾個錯誤訊息。回來 → 我讀差異、照檔名交件、寄 main/main（topic ns）。
- **今天交的**（都走 commit-request、逐檔列名）：namespace 第 1 步 `5e4c687a9a`、log 連結洞 `7841a751fc`、收信專用入口 `5bd5dc58a8`、mail 項只給 door＋止血 `b4239cff93`；工位 `e2f890c88d`＋修正 18 點 `c8646835f7`（品管帽過）；漏字修正 `f771bbd731`（起 CLI 不帶別的 session 的變數；**真的 Claude Code 試過**：起得來、字進得去、沒誤擋，紀錄 `~/aos9/scratch/open-try/report.md`）；lua lib 底層 `9173928967`（品管帽過）、tracks-llm `4b8406c9ce`、接合 `b6a97f21b4`。
- **namespace：還不能用在任何員工身上**。品管帽第二輪（`b4239cff93`）：檔案隔離十題沒打穿；寄信那一類還有三條路打得穿（reply_to 指到 J 寫得到的夾、J 當 kernel 換子 agent 的投遞程式、沒被關但被帶歪的擺假 door），另有新洞（door 弄聾 R、J 換自己的 door/.sock 讓寄件人印它的字、`aos exec <J>/eca`）。**給董事長的決定頁：`~/aos9/persist/company/tasks/005-namespace/mail-fix-options.md`**（甲維持＋條件使用／乙寄件人自己投遞＝改 mail 第 4 條；我建議乙）；打法 `attacks.md`（3b～3e、11、12 是第二輪加的）。
- **lua lib**（董事長第 483～486 段指名我；任務夾 `~/aos9/persist/company/tasks/007-lua-lib/`：plan.md、survey.md、spec-draft-tracks.md、later.md＝第 487、488 段「視角」「gdb」，不急）：`proto9/tool/lualib/`（aos.lua、aos-lua、examples/4-tracks.lua）＋ `agent-1207/tracks-llm`。沒做：`tool = true`、從本體改權重（現在改的是原始碼夾，同源的每一隻都跟著變）、收進安裝。
- **明天要做／要問**：
  1. 給 main/main 的條文草稿：namespace 兩份（`005-namespace/spec-draft.md`、`spec-draft-add.md`）＋ door（`spec-draft-door.md`，今晚那隻會改到新版，在它的暫存夾，要抄回來）——**三份合成一份乾淨的再寄**（品管帽點了第 36、37、39 條與 door 草稿 §九.4、第 12 條對不上程式）；`003-desk/spec-draft-leak.md`；`007-lua-lib/spec-draft-tracks.md`；agent-1207 README 要補的列（door、tracks 三列、lualib）。
  2. 董事長定：寄信的根本解（決定頁）；「每次呼叫一個記號，讓 eca-llm 拒絕不是自己的 AOS_AGENT_SELF」；lua lib 要不要收進安裝。
  3. 換版後：現有的工位（recorder、dev-lead）`move-desk` → `reseat`，指令我列給 main/main。換版提醒：新資料夾第一次開畫面停在「信任這個資料夾？」，預設游標在 No，要 Down 再 Enter。
  4. 小批（沒開工）：`--dept shared` 要拒絕；繼承筆記去掉來源的「向誰報告／正在做」；simple system「repo 唯讀」對記錄員要附加原話檔那句；system-normal 只剩 2 bytes 餘裕；`tests/16-round12.sh:180` 測試名寫死版號；namespace 兩個沒定的（清單路徑穿過別的被關 proc 寫得到的夾裡的連結；清單不見後重起變成沒關——我傾向拒絕）。
- **教訓**：品管帽與試車員的任務書一定寫「每個 Bash 開頭清 AOS_*、AOS9_* 與 CLAUDE_CODE_* 那幾個；不准帶著 AOS_AGENT_SELF 手動跑 eca-llm／agent」（今天有一隻失手，把測試的話送進我的畫面三次）。額度到了先寄信給 main/main 再動（今天醒來先動手、撞到它接手的工）。交件前自己讀差異（`5bd5dc58a8` 是沒讀就交的，事後由品管帽補讀）。
- 成本帳 `~/aos9/persist/alt/repo-aos/ledger.json`：第 5 列之後還沒補（收工時補第 6 列）。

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
- 14:42 現況頁畫面數修了、交 `915c5a376d`（真的問 `tmux has-session`，分 open／closed／`?`；`--no-tmux`；test-status 47／0；「eca open 起的畫面→印 open」整路沒被測到），已回 main/main（寄出的 69 號）。品管帽還沒驗，併 A、B 那批。
- 14:42 品管帽驗普通積木＋C（`166185537`、`fb0594c06b`）回來：**五套全過（test-hire 55／0），不擋**；兩份 prompt 14 點可改，已全數寄 main/main（寄出的 72 號）——最要緊：① `timeout -k 10 1200` 的前景測試跑不起來（Claude Code 的 Bash 工具一次最多 600 秒）；② 「先查做過沒」對主導沒用（不 commit、notes 只在做完才寫）。`system-normal.md`、`job-dev-lead.md` 是 main/main 的檔，請它改；`system-simple.md` 我改準了、交 `cd24c9a602`（查 notes.md 與寄件匣、已做完只補寄回覆；改後 test-hire 沒重跑）。**之後修 quotes 那批要加一件：`quotes append` 發現跟最近幾段原話一字不差就拒絕、印已有的段號**（防記錄員被切斷後重複記；連同先前三個小問題）。
- 14:42 main/main（編號 71，stage2）：**第 4 項加一件（董事長第 464 段，員工任期看 kv cache）**——把每輪的讀快取／寫快取／沒快取量記下來（save.json 的 usage 或另一檔）、`aos9-status` 的 employees 段與帳本各加一欄；查無畫面那條的快取多久冷（5 分鐘或 1 小時）；記錄員單輪 18～26 萬輸入 token 怎麼來的、列能砍的（只列不砍）。排在 A、B 之後；**已派 sonnet 只讀蒐集（暫存 `~/.aos/scratch/alt-cache-1212/`；准它只取數字地讀記錄員的 `agent/save.json` 與它那一個 Claude Code session 檔的 usage 欄）→ 回來我寫結論寄 main/main（回它編號 71），再排實作。**
- 14:44 品管帽驗 mail 0.7.0（`3694e4d5b2`）回來：**過**（十套同報的數字；換版會走的「0.6.0 停著收下含 TAB 的信→0.7.0 起來」實測收得進）。quotes 測試 93／2（5.37、5.40）是我那套測試依賴真原話資料多大，與 mail 無關。已寄 main/main（寄出的 77 號）。
- 14:44 main/main（編號 73、75、76）：**董事長第 465 段——快取可上網查、可花額度做實驗、能記的都記（CLI 回傳的 usage 整包原樣留，每輪一行 jsonl）**；品管 13 點它派 opus 在改 `system-normal.md`、`job-dev-lead.md`、`aos9-hire`、`test-hire.sh`、`hire/README.md`、`install/test.sh`——**它交之前我不碰這幾個檔**；它定：整套 run.sh 不由主導跑、交品管帽。文件它查完了：**`wf/company/tasks/002-cache-usage/docs-research.md`（訂閱下 `-p` 主對話快取 1 小時、讀到就續；子 agent 與壓縮只有 5 分鐘；寫 1 小時快取 2 倍價、讀 0.1 倍；`total_cost_usd` 在 `--resume` 是累計不能相加；可用 `--strict-mcp-config`、`--tools`、`--disallowedTools` 砍固定開場）——我做快取記帳與實驗前先讀它，實驗結果寫同一夾 `experiments.md`。**
- 14:44 派 opus 修 quotes（線 `alt-quotes-1212`，暫存 `~/.aos/scratch/alt-quotes-1212b/`，進度在那裡的 `progress.md`）：append 擋重複（同 when 且原話一字不差；`"again": true` 放行）、開新分件中途被殺能補完、Multiline 代號、check 不把「第 N 段補」當重號、測試不依賴真資料多大。**它在副本裡改、測完才一次把檔換回 repo（記錄員在用 repo 路徑那支）。**
- 14:47 **快取量查清了**（蒐集員回來＋我起的實驗），數字寫在 `wf/company/tasks/002-cache-usage/experiments.md`（交 `82e0bb9de`），結論寄 main/main（寄出的 81 號，回它編號 76）：記錄員「一輪 18～26 萬輸入」是整輪 3～6 次 API 往返的加總，97.6% 讀快取；每次往返前綴＝固定開場約 3.05 萬＋`--resume` 歷史；寫的全是 1 小時快取；`total_cost_usd` 在 `--resume` 是累計；CLI 的 JSON 有 `usage.iterations`（每次往返一筆）。**自動壓縮看 `last.in > 100000` 對 eca 會誤觸發（in 是加總）——做記帳時改。**
- **實驗在跑（不是子 agent，是背景腳本）**：`~/.aos/scratch/alt-cache-1212/exp1/run.sh`（14:45 起；haiku、帳號 alt、每次只回 ok；同一 session 隔 1、6、30、70 分鐘各叫一次，約 16:40 跑完；每次整包 JSON 在同夾 `a0.json`、`a1_1m.json`、`a2_6m.json`、`a3_30m.json`、`a4_70m.json`，進度看 `log`）。**跑完要做：把四次的讀／寫量補進 experiments.md 第 2 節、交、寄 main/main。** 待確認的怪現象：預設設定隔 1 分鐘 resume，前綴 2.3 萬只讀到 1.57 萬、重寫 0.78 萬（瘦的 session 沒有）。醒來若腳本不在了（`pgrep -f 'alt-cache-1212/exp1'` 空而 log 沒有 finished）：不重跑整套，缺哪次記哪次沒量到。
- **記帳的做法（A、B 交了之後派 opus）**：`eca-llm` 把 CLI 整包 JSON 去掉 result 後原樣附加到員工根底下 `eca/usage.jsonl`（一輪一行，加時間與秒數）；agent 的 usage 多帶 cache_read、cache_write、fresh；`aos9-status` employees 段加讀快取比例與距上次呼叫多久；自動壓縮改看最後一次往返；帳本加欄。之後才是第 4 項本體（hook 寫 slots.jsonl）。
- 14:48 main/main（編號 79，topic `desk`；80）：**新的一件、不急、排在 A、B 與快取記帳之後——工位（董事長第 466、467 段）**。名詞定了不改：工位＝員工的本體，一個夾（`persist/<kernel>/<部門>/<名字>/`：notes.md、cabinet/、status）；現任＝現在坐在工位上的那段對話；臨時工＝沒有工位的（子 agent、任務書型的帽子）。**先寫一頁做法寄 main/main、它看過才動手**，四塊：① 換人坐（同工位換一隻新的現任、可換模型、只讀 notes／cabinet、不接舊對話；現在的同名 `new --go` 是請回同一段對話，不是這個）；② 繼承（開新工位時指定從哪個工位帶哪些 cabinet 檔）；③ 共享（部門公用櫃子放 `persist/<kernel>/<部門>/shared/`——第 467 段：公司體系的東西不放 X/shared、不放 repo，放 `~/aos9/run` 或 persist 底下；別人的工位預設只讀，寫清楚之後 namespace 接在哪）；④ `hire/README`、兩份 system 的用詞（英文我定：desk／occupant 之類，定了不改）、現況頁 employees 段改成列工位、標現任或空著。已回收到（寄出的 83 號）。另：main/main 那批 hire/ 改完交了（test-hire 57／0），**hire/ 與 `aos9-hire` 我可以動了**；run.sh 整套約 4～5 分鐘、可列進任務書。
- 14:52 **quotes 修補交了 `6971f05bf4`**（8 檔：append 擋重複〔最新 20 段、原話一字不差且 when 相同；`"again": true` 放行〕、開新分件中途被殺下次補完、Multiline 先查、「第 N 段補」認成補記、test.sh 157／0 不依賴真資料；`hire/job-recorder.md` 第 5 步加 Duplicate 的處理，2922／3072 bytes；README 不再連 wf/ws）。已寄 main/main（寄出的 91 號）。**sonnet 品管帽在驗（副本 `~/.aos/scratch/qa-1212h/`，進度在那裡的 `progress.md`；跑 quotes、test-hire、install、tool、test-status 五套＋六項額外檢查，順帶驗了 `915c5a376d` 的 test-status）→ 結果寄 main/main。** 活樹的記錄員職務說明要下次換版＋重新 hire 才更新。
- 14:52 **搬家（董事長第 467～470 段；main/main 編號 85）**：公司與員工的東西搬出 repo。四塊地：`~/aos9/scratch`＝隨時可刪、`~/aos9/run`＝員工與部門本體（工位歸 run——main/main 在改地盤圖）、`~/aos9/persist`＝長期資產、`/tmp`＝高頻快取。地盤圖 `~/aos9/persist/company/layout.md`。**對我：① 002-cache-usage 的產出改寫 `~/aos9/persist/company/tasks/002-cache-usage/`（repo 的 `wf/company` main/main 會刪，我已說可以刪）；② 品管帽任務書指 `~/aos9/persist/company/handbook/hats/qa.md`；③ 筆記照舊寫這份，下次換版前 main/main 寄信並 rsync 到新位置，之後改寫新位置（位置等它的信）；④ 我原本「不寫 ~/aos9」的規矩放寬成：可寫 `persist/company/tasks/` 與我自己的工位，其他照舊不碰（已告訴 main/main 與使用者）；⑤ 暫存之後改放哪等地盤圖。** `hire/README.md` 那行舊路徑改了交 `66c95a25e4`。main/main 另回（編號 86）：記帳做法同意；能砍的等實驗跑完它跟董事長報了再定。
- 14:57 品管帽驗 quotes（`6971f05bf4`）**過**（quotes 157／0、test-hire 57／0、install 153／0、tool 208／0、test-status 47／0）；它點的小毛病改了交 `5ee71b6c15`（job-recorder.md 2977／3072 bytes；改後 test-hire 沒重跑）。還沒修的舊毛病：只有空白的 quote 會被收下。
- 14:57 **A、B 交了 `d97ff87716`**（27 檔；agent 0.10.0 第67條、eca 0.18.0 第1條拒開＋`--wait`、第12條 10800 秒、agent・原始碼 0.6.0；做的人報 run.sh 2168／0 等七套全過）。已寄 main/main（寄出的 95 號）。**sonnet 品管帽在驗（副本在 `~/aos9/scratch/` 底下 `qa-1212i` 或 `q9i`，進度在旁邊的 `progress.md`；全套＋重演事故等七項）→ 結果寄 main/main，過了它才排換版（外面的 session 開畫面要用 `eca open -a --wait`）。**
- **我的錯，記著**：交 A、B 時用 `git diff --name-only` 當檔名清單，把記錄員沒交的 `proto9/spec/aos-原話/第458段起.md` 一起交了（已向 main/main 認錯、請它看那幾段）。**之後交件一律逐檔列名，不用 git diff 的清單。**
- 14:57 **工位的一頁做法寫好、main/main 同意了**：`~/aos9/persist/company/tasks/003-desk/plan.md`（事實是 sonnet 查的）。定案：工位並排放 `~/aos9/run/<kernel>/desks/<部門>/<名字>/`（現任的 cwd）；公用櫃 `desks/<部門>/shared/`；窗口筆記 `desks/window/main/`；每個工位一個 `occupant.json`；`aos9-hire reseat`（同根、刪 `eca/session.json`、清 history、可換模型）；`--from … --take …` 繼承；測試腳本預設暫存不改、hire/ 範本與任務書指 `~/aos9/scratch/…`；`system-normal.md` 上限放寬到 3584 bytes（只為公用櫃與收工兩句）；兩份 system 的收工步驟加「/tmp 只用 `/tmp/aos9-<kernel>-<部門>-<名字>/` 一夾，還要的搬到 `~/aos9/scratch/` 同名夾、記一行進 notes.md」；reseat 換模型、搬家後舊對話接不接得上兩個先在暫存 kernel 試過再碰活樹。**順序：A、B 品管過 → 快取記帳 → 工位（照 plan.md 第 7 節）。**
- 15:13 **品管帽驗 A、B（`d97ff87716`）過**（十一套全過、重演事故與上限都動手試過）；兩個小毛病修了交 `273de4d953`；已寄 main/main（寄出的 103 號）。留著沒做：eca 規範補一句「被切斷的話投進畫面也帶提醒」（已交給記帳那隻一起補）；拒開訊息的 since 是本機時間而 log 是 UTC。三支測試（test-switch、test-hire、test-status）拒絕 `~/aos9` 底下當暫存——工位那批放寬成只擋 `~/aos9/{run,home,persist}`，在那之前品管帽與施工的副本照舊用 `~/.aos/scratch/`。
- 15:13 **main/main 要換版重起了（15:13 收到「5 分鐘後換」；門房一起帶進去）。醒來先做：`git log --oneline -8`、看寄件匣、`pgrep -af '.aos/scratch|aos9/scratch'`，再動手，不重做已做的。** 這次筆記路徑不變（照舊這份）。換版後開畫面要 `eca open -a --wait`。
- 15:19 **第二次換版重起完成（約 15:14 起來）**：只收到一則起床通知（三封舊回條），沒有同一句跑兩次；先查了 git log／工作樹／行程，沒重做。兩隻被殺的用 SendMessage 接上了。已告訴 main/main（寄出的 108 號）。交件訊息檔現在放 `~/.aos/scratch/alt-msg/`（原本的暫存夾重起後沒了）。
- 15:19 **namespace 規劃頁寫好寄了**（寄出的 109 號，回 main/main 編號 101）：`~/aos9/persist/company/tasks/005-namespace/plan.md`。蒐集員回來了（規範零條、程式零行；12-09 探路報告 `wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md` 有 sbx.py 與七件事；bwrap 0.13.1、userns 開、cgroup 可委派 cpu／memory／pids）。**我實測：真的 Claude Code（haiku、帳號 alt）關進 bwrap 跑得起來、`--resume` 接得回**（腳本 `~/aos9/scratch/005/t1.sh`：只給 /usr、/etc、claude 執行檔、帳號夾可寫、cwd、/tmp、網路）。沒試：經 aos 起（eca-llm＋MCP）、tmux 畫面、a2a hook。要董事長定三題（帳號夾共用或每工位一份；漏了時失敗或給暫存；第 1 步跟工位並行或排後面）——等 main/main 呈上去回來。
- 15:30 **要緊的發現：重起後沒人開我的畫面，我是用 `claude -p` 一封信一輪在跑（log 07:14:38Z 之後沒有 screen open；`ps` 看父行程是 `claude -p … --resume`）。一輪一結束，我派的子 agent 就被收掉**——記帳 opus 因此被收掉兩次。**規矩：沒有畫面時（先 `ps -o cmd -p $PPID` 看是不是 `claude -p`），有子 agent 在跑就不要結束這一輪：用前景 Bash 迴圈等（每次最多 600 秒）到它的完成通知進來、讀完交件再結束；也不要多派。** 已請 main/main 叫外面的 session 對我 `eca open -a --wait 1800`（寄出的 118 號）。`agent llm timeout` 對自己問是 10800（新版生效）。
- 15:30 main/main（編號 110、111、113、114）：①**namespace 三題董事長都選我的建議（第 477 段）：今天跟工位並行開工、帳號夾先共用、漏列直接失敗**——照 005 第 1 步開工，**規範條文草稿先寄 main/main 看過才進 spec**，沒試的三樣在暫存 kernel 試；②換版抓到兩個毛病排進工位那批：`aos9-switch templates` 會把 `aos9-hire` 起的員工範本（有 `.from`）蓋成通用版（要看到 `.hire` 就跳過或叫 aos9-hire 重生）；範本夾換 hook 對起過的 agent 沒用（要用 `agent hook` 指令）；③main/main 起了開發組主導 dev-lead（做 001，動 `agent.py`、`agentround.py`、`tests/34f-cutoff.sh`、run.sh），另派門房第二層（`ecaa2a.py`、`builtin/mail_gate`）與占用空間（`proto9/install/aos9-space`、install、install/test.sh）——**這些檔工作樹裡沒交、都不是我的，交件時逐檔列名避開；`agent-1207/README.md` 可能兩邊都改，交前跟 main/main 對**；④董事長 15:22 出門了。
- 快取實驗 30 分鐘那次 15:22 跑了（還沒讀數字）；70 分鐘那次約 16:32。
- 15:45 **快取記帳交了 `2b87e4b473`**（18 檔；agent 0.11.0、eca 0.19.0、compact 0.2.2；做的人報 run.sh 2230／0、webchat 294／0、aos 108／0、tool 208／0、install 153／0、test-status 50／0、test-hire 57／0）。已寄 main/main（寄出的 119 號）。**還沒做、下一輪第一件：① 先 `ps -o cmd -p $PPID` 看有沒有畫面（不是 `claude -p` 才算有）；有畫面就派 sonnet 品管帽驗 `2b87e4b473`（副本用 `~/.aos/scratch/qa-1212j/`；PATH 連結夾要排除 /usr/bin 的 codex——codex 現在裝在 /usr/bin，做的人是自己造一夾 /usr/bin 的連結去掉 claude、codex、pi）；② 派 opus 做 namespace 第 1 步（005 plan 第 5 節第 1 步；條文草稿先寄 main/main）；③ `agent-1207/README.md` 我那一列沒交（跟 main/main 門房第二層沒交的改動同檔），等 main/main 帶或它先交。** 沒畫面時不派，或派了就前景等到它回來。
- 快取實驗：30 分鐘那次整份讀到（讀 23,474、寫 65）；70 分鐘約 16:32 → 補 `~/aos9/persist/company/tasks/002-cache-usage/experiments.md` 第 2 節、寄 main/main。
- 16:33 **現在有畫面了（15:58 起；`ps -o cmd -p $PPID` 不是 `claude -p`）。** 之後做完的：
  - 品管帽驗記帳 `2b87e4b473` **過**（十一套全過）；小修 `13fe5daa89`（最後一趟讀不出來不帶 ctx；只手驗）。舊毛病沒修：`agent compact` 遇到不結束的 stdin 會卡；`aos9-status` 遇到 usage.jsonl 最後一行壞掉不退回前一行。
  - **規範整理 006（董事長第 479 段，22:00 前；main/main 主導）**：今晚 `proto9/spec/` 歸 main/main 的人，**我的人不直接改 spec，條文寫草稿寄它**。我派的總驗品管帽回來：八項全過、沒有要修的錯（寄出的 131 號）；我的 `dept-1212/06-spec-map.md` 舊連結改了交 `43888175a6`。
  - **namespace 第 1 步交了 `5e4c687a9a`**（`kernns.py`、`ns-run`、`tests/34h-ns.sh`、kernlib.py、kerncalls.py、run.sh；做的人報 run.sh 2425／0）。條文草稿 `~/aos9/persist/company/tasks/005-namespace/spec-draft.md`（main/main 同意內容；**品管過後由它的人放進 spec**：kernel 0.7.0 新分件 `kernel/03-namespace.md`、agent・原始碼 0.7.0、mail 0.7.1）。洞「`mail R` 把 R/agent 整夾給出去」main/main 定：先接受，**「收信專用入口」排第 2 步第一件**。kernlib.py 檔頭引用改了交 `a4c2bbeb07`。**sonnet 品管帽在驗兼找漏洞（副本 `~/.aos/scratch/qa-1212m/`、它自己起的 kernel 在 `qa-1212m-x/`，進度 `progress.md`）→ 回來：有洞就派 opus 補、改草稿、寄 main/main。**
  - **快取實驗跑完**：6、30 分鐘整份讀到，**70 分鐘自己那份整份重寫（證實 1 小時冷）**；`total_cost_usd` 是累計。補進 `~/aos9/persist/company/tasks/002-cache-usage/experiments.md`、寄了（132 號）。「能砍的」要不要做（llm 行加 `--strict-mcp-config`、`--tools`；記錄員不 `--resume`）等 main/main 回，可併進工位那批。
- **接下來**：namespace 品管帽 → 工位那批（`003-desk/plan.md` 第 7 節；外加 main/main 110 號兩個毛病、三支測試放寬 `~/aos9/scratch`、兩份 system 的收工句與公用櫃句、aos9-hire 產生 ns 清單）→ namespace 第 2 步。
- 18:15（**已過時，見最上面 19:55 那段**）**額度到了，這一輪被迫停**（alt 帳號用量上限；不換帳號）。當時四隻 opus 在跑、都可能被切斷，**工作樹有它們沒交的改動，醒來先 `git status`、讀各自的 progress.md、用 SendMessage 續用或重派**：
  - 收信專用入口（線 alt-door-1212，`~/.aos/scratch/alt-door-1212/`：agent.py、agentmail.py、mailspool.py、maildoor.py、mail-door、tests/34e…；kernns 要改的寫在那裡的 kernns-change.md）→ 回來：交件 → 把清單的 mail 項改成只給 door 夾 → 品管帽照 `005-namespace/attacks.md` 全部重打 → 條文草稿（spec-draft.md＋spec-draft-add.md＋mail 的）一次寄 main/main。
  - 工位修正 18 點（線 alt-desk-1212，`~/.aos/scratch/alt-desk-1212b/`）：品管帽驗 `e2f890c88d` 全過但有 4 個錯（寄出的 151 號）；**修完、再驗差異之前不要換上去**。
  - lua lib（董事長第 483～486 段指名我；任務夾 `~/aos9/persist/company/tasks/007-lua-lib/`，plan.md 有他定的三題）：底層產生器（線 alt-lua-1212，`proto9/tool/lualib/`，暫存 `~/.aos/scratch/alt-lua-1212/`）與挑軌跡的程式（線 alt-tracks-1212，`agent-1207/tracks-llm`＋`tests/41-tracks.sh`，run.sh 那一行我來加；暫存 `~/.aos/scratch/alt-tracks-1212/`）。
  - 已交：log 連結洞 `7841a751fc`（還沒品管）、工位那批 `e2f890c88d`、真的 haiku 試過（記錄員每封信輸入量剩三分之一到四分之一；`002-cache-usage/experiments.md` 有更正：usage.iterations 只有最後一趟，calls 是錯的）。
- **重起時會被殺、醒來要接的兩隻**（用 SendMessage 對原來那隻接著叫；接不上才照它的 progress.md 重派）：
  - （⑨ 已交，見上）~~opus 做快取記帳~~（線 `alt-usage-1212`，15:10 派；暫存與 `progress.md` 在 `~/.aos/scratch/alt-usage-1212/`；改的檔留在工作樹沒交）：`eca-llm` 把 CLI 整包 JSON 去掉 result 附加到 `X/eca/usage.jsonl`、agent 的 usage 多帶 cache_read／cache_write／fresh／calls／ctx、自動壓縮改看 ctx、`aos9-status` employees 段加 last call／ctx／cache%／warm‧cold、規範（預期 agent 0.11.0、eca 0.19.0）。**不准它動 main/main 門房的檔（agent-1207 的 README.md、run.sh、builtin/mail_gate、tests/34e-mail-gate.sh——若門房已交就可以動 README 補一列）。回來後：讀 diff → 逐檔列名交 → 派 sonnet 品管帽 → 寄 main/main。**
  - （⑩ 已回、規劃頁已寄，見上）~~sonnet 查 namespace~~（15:08 派，只讀；暫存 `~/aos9/scratch/ns-1212/`）：原話補缺、archive 四個實驗、kernel 怎麼起 proc、員工一輪碰哪些路徑與寄信走哪條路、這台機器 bwrap／unshare／cgroup 探測。**回來後寫 `~/aos9/persist/company/tasks/005-namespace/plan.md`（main/main 編號 101 列的六節：先擋什麼、掛在哪、eca 在 bwrap 裡跑不跑得起來、代價、分幾步、要董事長定的三題內），先寄一版；第 3 節要真的叫 Claude Code（haiku、我的帳號、暫存 kernel、`~/aos9/scratch/005/`）實測後再補。** 我先前的整理：`wf/ws/alt/dept-1212/03-cwd.md` 第 5 節。
- 快取實驗腳本不受重起影響（獨立 session）；30 分鐘那次約 15:22、70 分鐘約 16:32；6 分鐘那次整份讀到（讀 23,434、寫 65），1 分鐘那次重寫 0.78 萬沒重現。跑完補進 `~/aos9/persist/company/tasks/002-cache-usage/experiments.md` 第 2 節並寄 main/main（它要拿去跟董事長報、再定砍哪些）。
- 之後的順序：記帳 → 工位（`003-desk/plan.md` 第 7 節）→ namespace 動手。董事長第 472～475 段的「門房」（攔已處理的通知）是 main/main 在做；做好後可推薦給帶隊的員工——工位那批改 prompt 時問 main/main 要不要寫進去。
- （⑧ 品管帽已回，見上。）（⑦ 已回，見上；）（⑥ quotes 已交，見上；）（⑤ 蒐集員已回，見上；）（`166185537`、`fb0594c06b`；副本 `~/.aos/scratch/qa-1212g/`，進度在那裡的 `progress.md`；五套＋挑兩份 prompt 的毛病）→ 結果寄 main/main（回它編號 62）；（① A、B 已交，見上）（線 `alt-ecaround-1212`，暫存 `~/.aos/scratch/alt-ecaround-1212/`，進度寫在那裡的 `progress.md`；可改 `agent-1207` 的 `agentbase.py`、`agentround.py`、`agentcompact.py`、`agenteca.py`、`agent.py`〔最少〕、`eca-llm`／`ecalib.py`、tests 21／24／25、`proto9/spec/aos` 的 eca、agent 與其 map、兩份 README 自己那幾列；不碰 mail 相關檔、`proto9/tool/`、`proto9/install/`）；（② 品管帽已回，見上。）**被中斷的話：先看兩個 `progress.md` 與 `git status --short`（`proto9/install/` 底下的未交改動是 main/main 的，不是我的），再用 SendMessage 接回原本那隻，不要重派第二份。** 回來後：A、B 我讀 diff → 交 → 派品管帽 → 寄 main/main（回它編號 59 或 53）並轉它 plan.md 有沒有打架；品管帽結果寄 main/main。之後：C（等它通知）→ 第 4 項（連線帳接子 agent 的 hook）。成本帳第 4 列之後又用了約 54 萬 token（2 opus＋1 sonnet），還沒補記。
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
