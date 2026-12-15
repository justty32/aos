# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 15:10（公司 WSL）——`alt` compact 前交接

寫的人：`alt`（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable），子 agent 不交件、我用 `commit-request` 交。流水帳在 [`ws/eca-aos/notes.md`](ws/eca-aos/notes.md)。**他 17:10 下班；timer `wrapup` 16:30 叫我收尾。**

**授權與邊界**：本地多 80 筆沒推，**17:00 前推**（先 fetch、能 fast-forward 才推、不 force；只有 `main`）。換版他本人貼指令。真頁面每一回送話要他當場放行（今天三回都收尾了，再跑要重新放行）。`wcreload.py` 進 `$AOS_HOME` 他同意了。往 `$AOS_HOME` 加別的要先給他確認。那家網頁聊天服務的主機名、網址、公司名、對話內容不寫；環境變數與 conf 的值不印；只 kill 自己記下的 pid。

**今天下班前要做的（依序）**
1. 16:10 前 fable 交回「llm 介面三版」重排（下面第 5 條）→ 交件 → 派 opus 審（審不完就明天）。
2. 16:30 收尾：`wf/progress.json`、本檔、12-15 日索引、**本階段總結**（接在 `proto9/spec/aos-濃縮版原話/README.md` 最下面；他今天定的事與指令）→ 交件 → 17:00 前推。
3. **換版**：步驟單 [`reswitch-1215`](../thinking/2026-12/15/reswitch-1215/README.md)，他貼 `01-貼的指令.md` 那一段到**樹外的一般終端機**（會先試裝、失敗就不停樹）。換版會停掉我，**起來後要他叫我**才接著做 4。
4. 換版後我要做：(a) 套 `~/.aos/scratch/home-ref-1215/step1.patch`（15:07 `git apply --check` 還過）、交件、用正式 commit 重跑 A、C、E（[home-ref-1215](../thinking/2026-12/15/home-ref-1215/README.md)）；(b) 照 [`28a`](ws/cmain/p9-wca-1214/28a-起它與驗活.md) 起 `wca-maigpt`、驗活（不送話）、加四支工具 `mail_ls`、`mail_show`、`mail_send`、`now`（他：「給，四支都加」），第一句他自己問；(c) 再推一次要先問他（17:00 那次之後的不在常設裡）。

**各線現況**
- **wca**（`p9-wca-1215`，紀錄 `ws/cmain/p9-wca-1214/` 23～34）：0.4.2 交了（叫工具的說明、強制壓 `-k 0`、摘要最後才截）。真頁面第三、五回全過（Haiku 5.5、思考「低」、分頁在背景），第四回停在第 4 句已修。沒驗到：30 萬上限的真長對話、摘要很長要截信的中間、一輪只壓一次；每樣只跑一次。分頁腳本還是整份貼的 0.3.8。
- **`~/aos9` 改名**（`home-ref-1215`）：他定「走丙」（`run` 的 json 存 `$AOS_HOME/…`、讀檔解開、`.exec` 不動）。計畫審過、第 1 步在副本做完驗過，補丁沒套（今天換版後才交，免得帶進活樹）。真改名 10 步要他挑一天在座時下指令。K（真的 eca）沒驗。
- **fsm 試用與修**（`fsm-try-1215`、`fsm-fix-1215`）：9 條毛病修了 1、2、3、5、7 與 8 的一半（已交、會跟換版進活樹）；4（截斷標記）與 8 另一半要改規範，只有計畫，等跟第 5 條一起排；6、9 不修。
- **gpt 生圖→llm 介面三版**（`gpt-image-1215`，夾 [`thinking/2026-12/15/gpt-image-1215/`](../thinking/2026-12/15/gpt-image-1215/README.md)）：調查（能生圖）→ 計畫 01、審 02 → 三個等級 03、審 04 → **被他否決**（範本寫死模型名）→ 查實 05 → **fable 正在寫 `06-重排-介面三版*`**。起點是他的框架（原話第 714～718 段）：llm 呼叫是函數、規範是宣告，分三版（純文字 → 看圖 → 生圖）；每版兩條路——fsm 自己 exec 直接對接 OpenAI API 的（`model` 給真模型名）、走 `aos req` 找 llm kernel（`model` 給能力名如 `smart-good`，真名只寫在 llm kernel 一處，**硬要求**）；agent 本體一份、差別在範本；另加「llm kernel 規範新增列出可用模型的用法」。已知缺口：範本得寫死 llm kernel 的絕對位置（可能要問他）、agent 問不到某名字會不會看圖、ns 裡的 L 讀不到圖、L 自己打 URL 那條沒吃到 fsm-fix。**先前給他看的 `$AOS_HOME` 清單作廢**，重排審過再給。施工排在 home-ref 補丁之後，今天不動程式。
- **先放著的**（他說的）：maigpt 與網頁聊天程式搬私有 repo（計畫 [`maigpt搬私有repo-1215`](../thinking/2026-12/15/maigpt搬私有repo-1215/README.md)，11～13 沒送審）；昨天留下的特殊 sleep 第 1、3、4 步、開場必讀瘦身、p9ft 說明頁、教學頁（裡面的換版指令已過時）。家機還沒換版。公開／私有 repo 的方向只記著。

**今天學到的**
- 他排的框架別換成自己的：「三種」是規範的版，不是程式名；計畫別繞過體系已有的東西（llm kernel）。
- 計畫的後果別當「順便告知」丟給他，先想是不是違背他的框架。他不喜歡被擺選項。
- 修毛病交件前另派一隻審改動：今天擋下「誤擋正常圖」與「壓縮可能超過上限」。
- 舊測試腳本 12-14 晚已從 repo 刪，各線從 git 歷史抄到暫存區跑，不加回 repo。
- 原話只逐字記深聊（`quotes-put`，今天記到第 718 段）；決策與指令收工寫總結。

上一條（12-15 11:40，體系外的對話寫的）在 git 歷史。
