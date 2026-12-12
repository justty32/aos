這是 alt-dept-1212 線給「thinking 部門」題目蒐集的事實與數字（只蒐集、不建議；12-12 唯讀查 repo 與 ~/aos9/persist 帳檔；〔推論〕為蒐集員自己推的）。

來源題目：原話第 443、444 段（`proto9/spec/aos-原話/第423段起.md` 第 44、46 行）。第 444 段：thinking 部門＝窗口後援團＋四個開發部門（通用／kernel／agent／其他）的支援者；分「記錄與查詢（笨模型、大量腳本／工具）」「整理（中等模型）」「以後才有的調查思考團／智庫」；流程＝窗口跟董事長談完 → thinking 歸檔 → 開發部門查詢。

## 1. 「記錄」現在怎麼做

### 1.1 原話檔
- 入口 `proto9/spec/aos-原話.md`：5614 bytes、53 行，內容＝前言＋分件表（分件／段號／日期）＋「新段寫在哪」五點＋「先放著的」表。（`wc`）
- 分件夾 `proto9/spec/aos-原話/`：25 個檔（23 份「第N段起」＋先放著的-1、-2＋舊檔裡的原話；第 216 段起另有最新的第423段起），合計 260540 bytes；入口＋分件約 266 KB。（`wc -c`）
- 現有 230 行「- 第 N 段」（`grep -c '^- 第 [0-9]* 段'` 全分件加總），段號 216～444；215 段以前在凍結的 `proto9/user-advice/20261207-aos呼叫格式.md`。
- 一段的格式（第423段起.md）：`- 第 N 段（日期 時間，地點，情境一句，括號裡有當時 AI 說了什麼。他說：）「原話逐字」`，下一行縮排 `  - → <粗體：這句讓規範夾哪個檔哪一條怎麼改了／沒改／頂層的讀法>`。閒聊段標「非裁決」。段內時間是「12:45 前後」「13:0x」這類約數。
- 分件規則（入口「新段寫在哪」）：新段接在最後一份尾巴；`wc -c` 超過 10240 bytes 就新開 `第<段號>段起.md`；開新檔順手改三處（入口表加列、上一列「還在寫」改實數、上一份導航補下一份）；別處引原話寫「使用者第 N 段」連 `aos-原話.md`。
- 現況與規則不符：最後一份 `第423段起.md` 26604 bytes（47 行、22 段），超過 10240 規則的 2.6 倍；其他分件 8～11.7 KB。（`wc -c`）〔推論〕12-12 一天寫了 17 段、沒切檔。
- 誰寫：`git log --format=%an -- proto9/spec/aos-原話` 170 筆全是 `justty32`（共用 git 身分），沒有「誰」的欄位；線名要看 commit 訊息：`線 eca-aos-1209` 75、`eca-aos-1210` 39、`eca-aos-1211` 37、`eca-aos-1212` 8、`main-main-1212` 7（`git log --format=%s | grep -o '線 [a-z0-9-]*'`）。12-12 起是 main/main 這個窗口寫。
- 多久寫一次：碰原話檔的 commit 數，按日：12-08 25、12-09 117、12-10 39、12-11 37、12-12（到 13:10）16。（`git log --format=%ad --date=short -- proto9/spec/aos-原話 proto9/spec/aos-原話.md`）
- 從他說話到 commit（第 428～444 段，段內時間 vs `git log --format=%h %ad -- 第423段起.md`）：428 說 10:10→commit 10:14；429 10:20→10:20；430 10:25→10:23；431 10:35→10:33；432 10:36→10:38；433 10:47→10:49；434 10:52→10:53；435～437（11:05／11:08／11:20）→一起 11:14；438 11:35→11:26；439 11:33、440 11:55 前後→11:35 與 11:53 的 commit 含；441 12:2x、442 12:3x→12:34；443、444（12:45 前後／13:0x）→12:49。能估的：commit 時間與段內時間差約 −10～+4 分，多數 0～4 分內；段內時間是約數，有 commit 早於段內標時（430、438、437、444），〔推論〕標時是事後估的，延遲量不出來。
- 「先逐字記再做」規矩的出處：沒查到一條明文寫「先記再做」的規矩。找到的只有：`wf/ws/eca-aos/notes.md:20`「使用者的話逐字記；時間跑 `date` 看」；`wf/workflows/tidy/content-trim.md:50`「使用者原文逐字保留…錯字、標點都不改」；`wf/workflows/common/user/03-討論紀錄與規劃.md:3`；`proto9/spec/aos/README.md:13、118`（原話只放原話檔、規範只寫段號）；原話檔頭三行（「使用者的字逐字、照時間」）。`AGENTS.md`、規矩卡、`user.md` 對「逐字」沒有條文（grep 無）。commit 訊息慣例：每個 commit 寫依據的原話段號（`proto9/spec/aos/README.md:10`）。

### 1.2 thinking/
- 結構：`thinking/<年-月>/<日>/<子項>.md` 或 `<子項>/README.md`＋`NN-段名.md`（`thinking/README.md`「存放路徑」，11-04 使用者定）。層級：`thinking/README.md`（月索引的索引，3 列）→ `<月>/README.md`（一天一列）→ `<日>/README.md`（日索引，一份一列一句）。
- 總量：2364 個檔、25.5 MB（`du -sb`）；.md 約 20.5 MB。10 月 297 檔／1.18 MB／19 天；11 月 1888 檔／21.0 MB／28 天；12 月 178 檔／3.29 MB／11 天。README 共 299 個、`_index.json` 36 個。
- 日索引缺漏：只有 `thinking/2026-11/17/` 沒有 README.md（有 `_index.json` 與子夾）。12-12 今天還沒有日夾（`ls thinking/2026-12` 到 11）。月索引：12 月表 10 列（12-01～12-11 有 10 天列出）、11 月 27 列、10 月 19 列，與日夾數（11、28、19）比，12 月差 1、11 月差 1（11-17 缺）。
- 最近 14 天（11-28～12-11）每天現存檔數與大小（按日夾，`find -type f`／`du -sb`；git 加檔數不準：12-09 的 `git log --diff-filter=A` 含 2352 檔，是整夾從 proto8/thinking 搬來，所以改用日夾現況）：
  檔數／KB：11-28 3／75；11-29 3／116；11-30 2／28；12-01 6／69；12-02 3／62；12-03 5／124；12-04 20／458；12-05 7／145；12-06 12／287；12-07 61／1321；12-08 25／371；12-09 32／259；12-10 4／101；12-11 2／5。
  量級：中位數約 6 檔／120 KB；最高 61 檔／1.3 MB（12-07）。12-10、12-11 很少（原話改記到原話檔）。
- 「討論紀錄只留原文、決定、結論」出處：`wf/workflows/common/user/03-討論紀錄與規劃.md:3～8`（2026-10-12 夜；原文「thinking 這塊，應該說，只留下我的原文整理後的版本，還有一些決策後的結果，或是跟 AI 討論後的結論」）；`thinking/README.md:5`；整份 AI 產出就整份刪。
- 日索引怎麼補：`thinking/README.md`「新增一份討論＝在那天的 README 加一列；那天的第一份順便在月份表加一列」；實務上交件走 `commit-request --op`：`day_upsert`（date,name,link,summary）、`month_bump`、`month_set`（`wf/tools/commit_queue_ops.py:21`；規矩卡「交件」節、`aos-teams/07:55`）。就是交件的線自己補，沒有專人。

### 1.3 proto9/user-advice/
- 3 個檔，426415 bytes：`20261207-aos呼叫格式.md` 411024、`20261206-aos核心規範.md` 12581、`20261206-aos規範.md` 2810。（`ls -la`）
- 是什麼：UA＝使用者意見稿，AI 照口述擬的草稿，12-08 凍結（記到第 215 段）；現行全文在 `proto9/spec/aos/`；215 段以前的原話在 UA 裡，216 段起在 `aos-原話/`（檔頭第 1～3 行、`proto9/spec/README.md:8`）。原話檔＝UA 凍結後的接續。

### 1.4 各 agent 筆記、進度、交接
- `wf/ws/main/notes.md`（63851 B）：main/main 的活狀態與開著的事，新的寫上面（README 第 1 行）；`wf/ws/alt/notes.md`（10649 B）：alt/main 的任務流水（含成本、做到哪）；`wf/ws/eca-aos/notes.md`（19465 B）：公司那台頂層的現況＋當天流水帳，前一天的搬 `notes/<日期>.md`（`notes.md:15～21`）。
- `wf/progress.json`（13606 B）：只放「還沒完成」的事，一條一鍵，status 分 open／等使用者／暫停／凍結；完成就刪；改法走 `progress_upsert／progress_delete` op（檔頭 `_description`；steward.md）。今天 15 個 commit 碰過它（12-01 起）。
- `wf/HANDOFF.md`：只留最新一條（compact 前寫：session 內授權、討論中的設計、當晚新定規範編號、還在跑的子 agent）；compact 後由 `wf/tools/compact_reload.sh`（`.claude/settings.json` SessionStart matcher=compact）讀回第一個二級標題那條；目前最上面是 2026-12-11 16:40 版（`HANDOFF.md:12`）。管家帽子文裡寫它 53 KB（`steward.md`，未重量）。

## 2. 「查詢」現在有哪些工具

### 2.1 aos 工具（給 agent 叫的；proto9 版）
都在 `proto9/tool/base/<名>/`，已裝進 `~/aos9/home/tool/base/`（`ls` 確認），參數是 stdin 一個 JSON 物件，結果 stdout，錯誤一行 `<工具>: error: <代號> <原因>`（`proto9/tool/README.md`）。
- `index_view`：透過 `_index.json`（或 md index）看一個夾／一格，一行「鍵 TAB 說明」。
- `json_get`：`檔#/指標` 那格的值一行 JSON；也讀 .md（標題當鍵）；太大印 `[too big]`。
- `json_ls`：列 `檔#/指標` 底下的鍵或索引；`long`、`depth` 參數。
- 其餘 7 支：now、mail_send／ls／show、read_file、list_dir、write_file（見第 7 節）。
- 使用：有在用（12-10 起裝進 home；proto9 測試 test.sh 跑）。〔推論〕「有在用」只看到裝與測試，沒統計 agent 實際呼叫次數，沒查到。
- proto8 版另有 `grep`（PATH:LINE:TEXT）、`glob`、`json_search`（找 key／value）、`shell`、`ls`、`read` 等 29 支（`proto8/py/tools/base/`）；proto9 沒有搬。

### 2.2 wf/tools/（repo 內給人／AI 的腳本；`wf/tools/_index.json` 一句話；「參考檔數」是 grep 檔名在 md/sh/json 出現的檔數，粗估）
- `commit-request`（薄殼）＋`commit_queue*.py`（5 支）：多線共用工作樹的 commit 排隊（claim／submit／doctor；op 檔）；每個交件都用，參考 323 檔，最近 12-09 改。
- `index_gen.py`（＋`index_gen.json`、`index_gen_desc.json` 155 KB）：從各檔檔頭一句話替資料夾生成 `_index.json`；`--apply` 才寫；排隊跑，238 檔參考。
- `index_check.py`：查 `_index.json` 形狀與連結對不對；83。
- `check_anchors.py`：查 md 連結的 `#錨` 存不存在；63（非必跑）。
- `tabledb.py`（＋`_fmt`、`_fmt_vars`、`_links`）：.json／.csv 列表資料檔的 CRUD；讀子命令 `FILE`／`get I`／`find k=v`／`grep REGEX`／`--slice A B`／`columns`／`links`／`check`／`open`／`resolve`／`fmt`，輸出 JSON；規矩卡鐵律 6 指定用它；48 檔參考。
- `compact_reload.sh`：compact 後的 SessionStart hook，印 HANDOFF 第一條＋`user.md`；`.claude/settings.json` 已設，在用。
- `find_big_lists.py`：找 md 裡超過門檻的條列區塊（25）；`fix_moved_links.py`／`_fmt.py`：搬檔後重寫連結（最後改 09-01／11-13）；`kb_md.py`／`kb_md_shape.py`：知識庫頁轉 `.md`／驗證；`metainfo_migrate.py`：一次性遷移；`json_text.py`／`_cli.py`：git textconv，把 json 展開成逐行文字；`codemap_deps.py`／`codemap_lib.py`：code map 的認法（給 index_gen 用，無命令列）。
- `quiet.py`／`quiet_hook.py`／`quiet_tick.py`、`autoreply_tick.py`：proto8 agent 的清淨時段與自動回信 hook（11-14、11-21 後沒改）。

### 2.3 知識庫與導航
- `wf/knowledge/code-map.json`＋`code-map/{proto8/py.json,cpp.json,bin.json 等,deps/}`：程式碼結構導航圖，開頭「要改程式碼先讀這份」，用 `json_get` 讀逐檔表、用 `tabledb.py find／grep` 查三張依賴表；245 KB。
- `proto8/knowledge/`（英文，給 agent 讀；入口 `aos/_description.md`，`_index.json` 說每頁一句話）580739 B；`proto8/knowledge-zh-md/` 中文版 665529 B；兩夾共 336 檔。
- `proto9/spec/aos/`：現行規範全文 458816 B；`proto9/spec/aos/map/`：每一條的出處（出自 UA 哪版或原話第幾段）219638 B。README 有「檔案一覽」表、tag 表（`spec-1208`、`spec-1209`；`git tag` 只有 1 個 `spec-1208`）。
- 沒有的（grep 該找的字串 `embedding|bm25|sqlite|fts5|向量` 於 wf/tools、proto9/tool、proto8/py/tools 只命中 guard 與 box_check 測試，不是檢索）：全文檢索索引、向量檢索、「依段號取一段」的工具、「這個主題他說過什麼」的主題索引——沒查到現成的；現況＝grep（Claude Code 自帶，或 proto8 的 grep 工具）。
- 原話索引表（`aos-原話.md`）的粒度：分件→段號範圍＋日期＋一句主題（例：「12-11 午後（給圖、信任提示…熱更新）」），到分件為止，不到段；第423段起那列一句話涵蓋到 427 段。查某段要自己 `grep '^- 第 N 段'` 或開分件。段內「→」行是規範夾哪個檔哪一條的反向指標；規範→原話靠 `map/` 出處表（段號）。

## 3. 「整理」現在怎麼做
- 原話→規範：規範線（eca-aos）收到他的話，逐字記進原話檔，加「→」讀法，改 `proto9/spec/aos/<系列>.md`，同一 commit 升檔頭版號（分件系列版號在入口）；條號不重排、拿掉留空號；`map/` 加一列出處（只記段號，不抄原話）；commit 訊息寫依據段號；tag（`spec-1208`）指某刻整組版本（`proto9/spec/aos/README.md:9～13、120～`）。
- tidy 工作流（`wf/workflows/tidy/README.md`）：把文件層收乾淨——封存過時、分類雜亂、抽資料檔、檔內過往記錄刪掉只留結論；一輪＝盤點 → 交接書 → 派工 → 核驗；11-17 起整理報告寫進當天 thinking（規矩卡）。
- 管家帽（`wf/company/hats/steward.md`）：把散在各處的待辦收進 `wf/progress.json`（ops 檔＋`commit-request --dry-run`）、核對文件與現況對不對得上；第一次實跑（12-12）：對過彙總第 6 節 13 件＋HANDOFF＋待辦清單＋三份筆記，進度檔補八條（`0b0e880af`），報告在 `wf/ws/main/temp/steward-1212.md`（不進 git）；token／花費沒記（兩份成本帳 `ledger.json` 都寫「算不出」「沒量」）；後續一條線改六處過時文件（`7643caace`）。
- thinking 日索引誰補：見 1.2，交件的線用 `day_upsert`；11-17 的日索引缺。

## 4. 過去類似「智庫」的做法
- 正規流程（`aos-teams.md:17`）：sol 蒐集 → opus 匯總 → fable 設計 → opus 細化成計劃 → Argon 審 → 採納表 → 施工；需求不清先發想。
- 產出位置：`thinking/<月>/<日>/<線>/`，檔 `README.md`＋`00-使用者原話.md`＋`01-對照表`～`05-發想`＋`06-使用者裁定`。
  - `thinking/2026-11/19/aos-gdb-1119/`：15 檔，約 175 KB：README、00-使用者原話、01-對照表、02-aos現況（＋續）、03-別人怎麼做（＋續、續二）、04-邊緣狀況、05-發想（＋續）、06-使用者回應、07-怎麼把它停下來、08-Argon審與採納、08-Argon原文（30 KB，最大）。
  - `thinking/2026-11/18/linux-as-hw-1118/`：8 檔，約 65 KB：README、00-使用者原話（2.3 KB）、01-對照表、02-aos現況、03-別人怎麼做、04-邊緣狀況、05-發想（14 KB）、06-使用者裁定（0.8 KB）。
- Argon＝agy 的 `Orchestrator (Argon)`（Gemini 系）當第二意見：審規劃／設計（A 審查、B 提案），不施工不決策；額度少、頂層統一叫、每輪一兩次；使用者說「argon也可以提出意見，不只是審查，他也是參與者」（`aos-teams/05-同機session與Argon.md:13～17`、`aos-teams.md:22`）。
- 12-12 的一次：alt/main 第一件任務（線 `alt-company-1212`）：5 sonnet 蒐集＋1 opus 彙總＋fable 帶隊，產出 `wf/ws/alt/調查-1212/` 01～05、06-彙總、提案；子 agent 合計約 65 萬 token（`wf/ws/alt/notes.md:42`）。

## 5. 開發時實際「查」了什麼（需求量）
數法：把夾內 `.md` 串起來，數「第 NNN 段」不同段號、「第N條」次數、`thinking/…md`／`spec/aos/…md` 的路徑字串（`grep -o`）；粗估，設計檔裡的連結寫法不統一。
| 線 | 夾內檔數／總大小 | 蒐集員檔 | 引用原話段（不同段號／次） | 規範條（第N條次數） | thinking 路徑 | spec 路徑 |
|---|---|---|---|---|---|---|
| p9-extrm-1211（補 ext rm） | 8檔／79 KB | 3 | 27／73 | 156 | 0 | 0 |
| p9-media-1211（給圖） | 14檔／153 KB | 8 | 38／90 | 119 | 0 | 4 |
| p9-root-1211（root kernel） | 18檔／478 KB | 12 | 23／117 | 438 | 5 | 13 |
- 備料的樣子：蒐集員（sonnet）先整理「原話與裁決」（extrm 蒐集/03，14 KB，格式【他】逐字／【頂層】讀法，用原話檔簡寫 300、316…指出處；它寫「找過原話檔 288～343 與 `notes/2026-12-09.md:99`，都只記『先不做』，沒有原因」＝靠 grep 找）；另有「規範現況」「程式現況」「實作現況」「安裝」等。再 opus 匯總（10～31 KB）→ fable 設計 → 實作計劃 → fable 審查（extrm 審 2 輪、media、root 另有審查紀錄 4.3／14 KB）。這三線的蒐集員實際花的 token／時間：沒查到（夾內沒記）。
- 「這條線要查的原話」的來源：蒐集員 03 檔＝從原話檔分件手翻（用分件簡寫），沒有工具。

## 6. 模型與花費的既有數字
- 分級表（`wf/workflows/team-model/grades.md`，使用者定的總分）：S＝Fable（唯一）；A＝Opus（軟工）、gpt-sol（`gpt-5.6-sol`，軟工算 B+）、`gpt-6.1-sol`、`gpt-6-astra`（只派圖像創意，價約 sol 3 倍）；B＝Opus（非軟工）、`gpt-6-sol`；C＝Sonnet、gpt-terra、`gpt-reserve`、`gpt-5.5`；D＝Haiku、gpt-luna（`gpt-5.6-luna`、`gpt-6-luna`）；E、F 預留。消耗速度：Claude 與聰明度成正比；GPT 整體往下移兩級（sol＝A 腦 C 價，「性價比之神」；terra／luna 便宜到掉出表）；Haiku 聰明度 D、消耗 D。現用 Fable 5.2／Opus 5.5／Sonnet 5.5。
- 用途（`rules-card.md`、`team-model.md`）：子 agent 普通工作 opus、簡單與雜活 sonnet、高難度規劃 fable；改寫使用者概念／規範條文不派 sonnet；gpt（sol）11-23 起只打雜（蒐集、雜活、機械式施工）；11-14「不要走 codex」「不要 terra」。
- 第 355 段（12-10，`第352段起.md:14`）：「我開好了。對了，只有gpt luna能用。因為gpt訂閱到期了我沒續訂，現在是免費版。」→ 讀法：真模型實測一律指名 luna，不用 sol、astra。
- 第 406 段（12-11 12:09，`第395段起.md:26`）：「我把現在正在用的aos9停掉了，可以隨意更新。可以隨意叫真claude，只要使用haiku就好，那個消耗很小，上限就給你設一百次吧」→ 讀法：從那句起累計、各線共用，一次＝起一次 claude 問一件事，指不到 haiku 就不跑。
- 本日 alt/main 三件任務子 agent token（`wf/ws/alt/notes.md`）：第一件（公司提案）5 sonnet＋1 opus＋fable，子 agent 合計約 65 萬 token（第 42 行）；第二件（修 27.6、`50beed97b9`）：只寫品管帽 sonnet 一隻、八套全過，token 沒記；第三件（本調查）：派 sonnet 三條（01、03、本檔）＋opus 一條（02）等，進行中、token 沒記。額度百分比三件都「沒量」。
- 帳檔：`~/aos9/persist/alt/repo-aos/ledger.json` 44 行（2 筆資料列，`used` 都寫「算不出」）；`~/aos9/persist/main/repo-aos/ledger.json` 33 行（1 筆資料列：開公司第一天，週 89%、Fable 84%，「開工沒量」）；欄位：task、account、start_pct、end_pct、used、quota_given、asks、collisions、report_chars、note。`wf/company/README.md:100`：人讀回報要多久「量不到」，先記字數。
- 「笨模型」可能指誰（只列他講過的話，不判斷）：分級表裡 D 級是 gpt-luna、Haiku；第 355 段「只有gpt luna能用」；第 406 段「只要使用haiku就好，那個消耗很小」；第 444 段本身只寫「笨模型，大量腳本/工具輔助」，沒指名。sol 在 11-23 後是「打雜工」（`team-model.md`），但 12-10 起 sol 不可用（第 355 段）。

## 7. fsm agent 現在能掛的工具包
- proto9 的「包」只有一個：`proto9/tool/base/` 十支，一行一個：`index_view`、`json_get`、`json_ls`、`list_dir`、`mail_ls`、`mail_send`、`mail_show`、`now`、`read_file`、`write_file`（`ls ~/aos9/home/tool/base` 與 `proto9/tool/README.md` 一致）。另 `~/aos9/home/tool/demo/` 有 add、echo、fail、notool、sleep（測試用）。掛法：`aos req X agent tools add "$(realpath …/read_file)"`，或原始碼設定（`proto9/tool/README.md`「怎麼加進一隻 agent」）。
- 有寫檔：`write_file`（只准寫 cwd 底下，mode new／replace／append，缺夾自建）；有查 json：`json_get`、`json_ls`、`index_view`；有 grep 類：**沒有**（proto9 沒有 grep／glob／json_search／shell；原話第 359 段「不給跑指令的工具、不設步數上限」，`tool/README.md`）；沒有檔案內容搜尋、沒有 git、沒有 tabledb。
- 真模型：fsm agent 接 LiteLLM proxy `llm/litellm`，`--model chatgpt-gpt-6-luna`（只准 gpt／chatgpt 系；`agent-1207/README.md:68、73`）。〔推論〕「笨模型＋腳本」的記錄員在 proto9 現況可掛：讀（read_file、list_dir、json_*）、寫（write_file，cwd 內）、寄信（mail_*）；不能自己 grep、不能叫 repo 裡的 `wf/tools/` 腳本（沒有 shell 類工具）；要用 `wf/tools` 或 grep，需另做成工具夾（沒查到有人做）。

## 沒查到的
- 「先逐字記再做」的明文規矩出處。
- 他說話到記進檔的實際延遲（段內時間是約數）。
- aos 工具與 wf/tools 腳本的實際呼叫次數；三個 p9 線蒐集員的 token／時間；管家第一次實跑的 token（帳檔「算不出」）；alt 第二、三件任務的 token。
- 全文／向量檢索、段號查詢、主題查詢工具：沒有。
