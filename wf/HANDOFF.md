# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 11:40 前後（公司 WSL）——體系外的 Claude Code 對話收工，交給 aos 體系裡接手

寫的人：公司 WSL 上一個**沒掛進 aos** 的 Claude Code 對話。使用者 11:20：「對了，你這邊弄一弄，整理收尾。然後我要回去用aos體系開了。」這個對話結束後它派的子 agent 都不在了，各線現況以各自的紀錄檔為準。

**授權與 push**：今天 49 筆以上 commit **都還沒 push**。公司這台下午五點下班前推（常設）；他另選了今天「照常 push」。`aos-maigpt`（還沒建）以後跟 aos 一起五點推，推前驗 PRIVATE、跑掃描。真頁面送話：他放行了第二回（「跑：Haiku 5.5，思考「低」」，之後「多去試試看」），那一回已收尾；**下一回要重新放行**。

**今天新立的規矩**（都已抄進 [user.md](workflows/common/user.md)）：
- 「AOS_HOME裡面不要塞太多東西，塞之前要給我確認。」
- 「不允許再出現"把分頁切到前景"這樣的要求。多去試試看。我管你這的那的，他媽的給我想辦法」→ 分頁在背景也要能跑；要他動手的事一次到位、先講總共幾步。
- 「換版的時候就自己注意一下，aos9/tool的這東西要注意小心。反正就rm的時候只rm home,run」→ `~/aos9` 底下換版最多只刪 `home`、`run`；現行流程只刪 `home`。

**今天做完、已交的**（細節在 `thinking/2026-12/15/` 各夾的施工紀錄）：換版流程換成 `aos-boot`／`aos-shutdown`；aos 指令分框；`aos-mount`；界面結構與 tooldef；`proto9/spec/aos` 改名 `proto9/iface`、裝成 `$AOS_HOME/iface/`（第一層是他確認的 8 項）；介面定義來源（`--view` 的名字從 `AOS_IFACE_DEFS` → `$AOS_HOME/iface/` 找，安裝佈局 0.6.0，**活樹還沒裝到**）。**這台活樹** 10:00 前後重裝過（`2e382179e`，裝自 `fe11907a4`），樹起著；九隻 eca 的系統提示換成新出廠版、「Your notes」行拿掉（`ad072c094`、`c6895d793`，舊提示備份在 `~/.aos/scratch/swap-1215/system-before/`）。

**沒做完、接手要接的（依序）**：
1. **wca／webchat 腳本線**（`p9-wca-1215`，紀錄 `wf/ws/cmain/p9-wca-1214/` 的 18～22）：**已收工、工作樹沒有未交檔**（最後一筆 `ea00550bc`）；完整交接在 `22-施工-耐摔與載入殼.md`、`22a-假分頁結果.md`，先讀那兩份。
   - **能用到哪**：分頁在背景，短對話的送話與讀回答可用（過了 5 次）。**模型叫工具還不行**（兩次模型說工具清單裡沒有 `mail_send`、沒寫程式碼框，不是腳本壞）。**長對話（壓縮、換段）還不行**（換段時長訊息從前面被切、指令掉了，wca 第11條的題）。第二回 9 句只過第 1 句，40 句用了 20。
   - **原因**：思考程度的鈕等不到不是因為分頁在背景，是新對話的模型已是要的那個時頁面不畫鈕；0.3.8 換走再換回來，真頁面每次都成。
   - **已交、沒上過真頁面**：腳本 0.3.9（耐摔、自己重載）、載入殼、`deploy`、W 的 `webchat reload-page`（計畫 20、審查 21）。
   - **他那邊**：Tampermonkey 是整份貼的 0.3.8；「允許存取檔案網址」已開；跑著的 W 是舊程式、conf 已還原、`idle`。
   - **下一步**：搬家（第 2 條）→ 第一次 `deploy` → 請他裝載入殼（**他只動手這 1 步**）→ 重新放行後照 18 號單重跑；重跑前先處理「切訊息掉指令」「模型不寫程式碼框」兩題。他問過「maigpt究竟啥時候可以用上？」，窗口答短對話可先給他一隻、長對話另修，**還沒起那隻給他**。
2. **maigpt 與整隻網頁聊天程式搬到私有 repo**（`maigpt-move-1215`，計畫 `thinking/2026-12/15/maigpt搬私有repo-1215/`，先讀它 README 的「現在的狀態」）。他定的（原話都逐字在計畫裡）：搬到 `~/repo/aos-maigpt`、複本在 `/mnt/c/code/mine/aos-maigpt`、建成 justty32 的 private repo；aos 裡原本的「搬走，從 aos 刪掉」；範圍擴大成「整隻網頁聊天程式」不再由 aos 的 install 裝，公司本機安裝腳本放 `~/aos9/tool/`；「agent 自己上版」；桌面那兩份帶主機名的腳本不留（主機名比對、殼裝好、殼驗過都過了，由窗口親手刪）。01～08、10 是 09 審過的（擴大前）；**11～13（擴大後）還沒送審、還沒動手**；還有幾件未定（搬到外面後 W 怎麼找 aos 的共用模組，沒試過）。動手前要先等第 1 條線把工作樹裡的全部交進 aos。webchat、wca 規範留在 aos，`iface/` 第一層不變。
3. **`~/aos9` 改名成 `~/aos`，併進搬家一起做**（他 11:30 前後：「要，寫進交接，併進搬家一起做」；起因是他以為公司這台已經是 `~/aos`）。現在不能直接 `mv`，他接著指出這是設計上的缺口（逐字）：「應該說，這是portable特性的一個重要部份。run裡面的連結指向home...竟然不是相對連結嗎...。然後run裡面那些檔案為何不能搬？信箱位址這塊不用管，搬家之後跟agent講一聲就好」。實查（只看鍵名）`run` 裡寫死 `~/aos9/home/...` 的：18 條 `.exec` 連結、3 份 kernel `registry.json` 登記的原始碼夾、9 份 agent `save.json` 的 `llm`／`tools.*`／`hooks.new_mail.mail_notify.target`（`mcp.json`、`settings.json` 會重寫，不算）。**窗口的建議（沒經他裁）**：先把「`run` 裡指向 home 的參照不寫死絕對路徑」當成 portable 的一條設計補上（怎麼寫——相對連結、還是存成相對 `$AOS_HOME` 的寫法由用的時候解開——是他的方向題，要擺選項給他），補完之後改名就真的只剩 `aos-shutdown` → `mv` → 改 rc 檔 → `aos-boot`；不先補就得寫一次性的換路徑程式。alias `aos9up`／`aos9down` 改不改名沒問過他。
4. **這台再換版一次**：帶進 `--view` 的新找法；排在搬家定案之後（網頁聊天程式之後不由 aos 的 install 裝，W 的 `.exec` 連結要先改好，不然換版後 W 起不來）。**刪 home 那行要先補防護**：`AOS_HOME` 設錯成 `~/aos9` 會連 `tool/` 一起刪（搬家計畫 12 有表）。
5. 家機還沒換版。
6. 他說的方向，只記著、沒排：「未來我會新開一個aos repo，用於公開展示，然後我們內部的開發我會用另一個private repo。」（`justty32/aos` 現在是 PUBLIC，他說不要緊。）

**邊界**同 AGENTS.md；那家網頁聊天服務的主機名、網址、公司名、對話內容不寫進任何檔（主機名只在他的 Tampermonkey 與桌面那兩份待刪的檔）；真頁面每一回送話要他放行。暫存在 `~/.aos/scratch/swap-1215/`、`~/.aos/scratch/wca-1215b/`。

上一條（12-15 09:25 同一個對話 compact 前）在 git 歷史。
