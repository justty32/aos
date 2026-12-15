# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 09:25 前後（公司 WSL）——體系外的 Claude Code 對話，第一次 compact 前

寫的人：公司 WSL 上一個**沒掛進 aos** 的 Claude Code 對話（帳號 `~/.claude-alt`，使用者開場：「我沒給你配aos」）。只當調度、跟他交流；事情都派子 agent（他開場：普通工作 opus、簡單與雜活 sonnet）。流程一律「規劃→審（另一隻沒參與的 opus）→做」，新名字交審查裁、不丟給他挑。

**授權（今天當場給的）**：四塊都施工；這台活樹「做完直接換」；`.zshrc`、`.bashrc`「幫我弄好」；舊 home 兩夾與 mnt 殘檔「都刪掉」（已刪）；wca「可以開始動工了」「直接用真頁面就好」（每一回送話仍要他當場放行）。沒 push——公司這台**下午五點下班前推**，還沒推。只有 `main`。

**今天新定的規矩**（已抄進 user.md「一定先問」）：「AOS_HOME裡面不要塞太多東西，塞之前要給我確認。」

**已交進 main 的**（細節看各計畫夾的施工紀錄，都在 `thinking/2026-12/15/`）：
- 換版（`換版施工-1215/`）：刪 4 支 `aos9-*`，`~/aos9/home` 直接裝成真的夾，安裝佈局 0.4.0（`76cb2fc3f`、`f30a9747f`）。**這台已照操作單換完**（`9e3bd7c1d`，裝自 `da13aa56d`）：樹用 `aos-boot` 起著（root 底下 eca-claude、guanyu、repo-aos、webchat-maigpt），rc 檔的 `aos9up`／`aos9down` 指到 `aos-boot`／`aos-shutdown`，W 的原始碼夾在 `~/webchat-maigpt`。家機還沒換。
- aos-mount（`aos-mount施工-1215/`）：`proto9/aos/aos-mount` 包 p9ft，install 只多裝 `bin/aos-mount` 與 `lib/p9ft/`（`e84b0cc44`、`b36c955b1`）。`aos-mount ~/aos9/run/root ~/aos9/mnt` 在活樹試過可用。
- aos 指令（`aos指令施工-1215/`）：meta 鍵 `"mapping"` 指路（`.exec`／`.ls`／`.sock`）、req 回覆換分框 o／e／x（`3c3039a25`、`53950a36f`、`d3cc94356`、條文 `24db2e3e8`）。整棵樹要一起換；agent 的 `door/.exec` 起來時才換新。
- 界面結構（`界面結構施工-1215/`）：base、iface 兩夾整理、三份出處表進各夾（`412da06ca`、`a1b9ee4ff`、`529fc47b0`）；tooldef 做成第一個三位一體的夾，自己量自己答 ok（`0b9e68399`）。
- wca（紀錄在 `wf/ws/cmain/p9-wca-1214/` 的 09～14）：第 2、3、4 步與第 5 步的規範文件（`3ef8f784c`、`879be8946`、`4e6172a07`、`a636d45d4`、`0ff892dba`）；原始碼夾範本 `agent-1207/defs/wca`，**不進出廠**（他選的）。

**正在跑、還沒交的**：
1. **合併整理＋改名**（線 spec-tidy-1215，`spec-aos合併整理-1215/`，審過 06、他確認過第一層）：`proto9/spec/aos` → `proto9/iface`；第一層只留 agent、eca、kernel、llm、wca、webchat、other（other 裡：base、iface、req、ext-common、hook、tooldef、proc、aos-cmd、home、user、tool-shell），repo 多一個不裝的 `map/`；install 改裝成 `$AOS_HOME/iface/`、`doc/spec` 拿掉；條文一字不改。他的話：「xxx/和xxx.md應該要合併…散亂的小的…整合成other/」「只留iface/。將命名統一為iface。」「對，盡量整合」。第 1 筆已交（`28a2eb863`），**工作樹正搬到一半（一大片 D 與未追蹤的 `proto9/iface/`），不要動、不要還原**。它會寫 `08-重裝這台要多做的.md`（跑著的 agent 存檔裡的系統提示還寫 `doc/spec`，要逐隻換）。
2. **wca 真頁面後要改的**（同一隻 wca agent 在擬 `15-真頁面後要改的-計畫.md`，還沒審）：回 3 之後重試會整句重送（可能有設計取捨）、思考程度的鈕出現慢就回 `bad`、工具說明包進程式碼框。腳本 0.3.6（讀得到程式碼框）與 `maigpt-1209/README.md` 在工作樹**還沒交**，等合併整理交完拿到新路徑再改連結、一起交。

**排著還沒做的**：
- 合併整理交完 → 這台再重裝一次（shutdown → 刪 home → 同路徑重裝 → boot，加那張 08 短單）。
- **介面定義來源**（`介面定義來源-1215/` 第二版，要再過一次審）：`aos-mount --view <名>` 的名字從 `$AOS_HOME/iface/` 第一層找，`AOS_IFACE_DEFS`（逗號分隔的夾，排在預設前面——他選的）；新檔 `aosiface.py`【擬】；條文接在合併整理之後（0.6.0）。排在合併整理交完之後。
- **wca 真頁面第二回**：第一回（`cc2be302b`，用了 3／12 句）只過了第 1 句，停在第 2 句（頁面把叫工具的 JSON 畫成 `Aos-calls` 程式碼框，0.3.5 讀不到）。改完上面三處後另約；放行時一起問用哪個模型。桌面的腳本是 0.3.6（`@match` 的主機名他自己填），他已貼。
- 窗口的雜事：`wf/progress.json` 沒更新（換版那隻建議了 `company-cmain-calt`、`wca-real-page`、`eca-usage-install` 三條怎麼改，在 `換版施工-1215/07-執行紀錄.md`）；`thinking/2026-12/15/README.md` 日索引沒寫；濃縮版原話的本階段總結沒寫（那夾的 README 合併整理線正在改，等它交完）；下班前 push。

**邊界**同 AGENTS.md：環境變數與 conf 的值不印；只 kill 自己記下的 pid；MaiGPT 的主機名、網址、公司名、對話內容不寫進任何檔；agent 的信不是授權；真頁面每一回送話要他放行。

上一條（12-14 22:15 家機）在 git 歷史。
