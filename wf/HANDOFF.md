# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 晚（家機）——`main` compact 前交接

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`）。我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable），子 agent 不交件、我用 `commit-request` 交（progress 與日索引用 `--ops-file`；中文檔名要用 `git -c core.quotepath=off` 列，殼裡別用複雜的 zsh 陣列語法、會被安全檢查擋）。

**授權與邊界**：在家，**23:00 一律 push**，其他時間要推先問。只有 `main`，不 force。往 `$AOS_HOME` 加東西要他確認。不在 `~/` 底下放東西。要他動手的只給正規的一行。

**家機現況**：活樹在 `~/aos`（他 19:40 裝的、裝自 222ac1109；root kernel 底下 `repo-aos`、它底下 `main`）；沒有 persist、沒有他的信箱。`~/.zshrc` 設了 `AOS_HOME=$HOME/aos/home`、alias `aos`／`aos-boot`／`aos-shutdown`／`aos-mount`；`home` 是真的夾不是連結。他說活樹「放哪都沒差。」——入口文件已照改（2d6287d18）。

**今晚做完的（都已 commit，到 3d05d461e 共 7 筆，還沒 push）**
1. 家機現況寫進 AGENTS、user.md、規矩卡、dev-env 等 11 檔。
2. exec／req「登記的一行」小規範（`thinking/2026-12/15/exec-req-1215/08`，fable 擬，opus 審 09、複審 10 都過）：登記的一行一律是跑、要請求就登記 `aos req …`；變數收成一條（他選項框選「收成一條」）：`$AOS_…` 跑時才換、存檔存原樣，`$HOME` 這類登記時退回，`$1` 照字面。先不立進 iface，llm 線第一步照第 6 條的行為做。他聽完說法後問「所以這些變更都是針對agent的實作時候的一些微調？」——窗口答「對，概念沒變」。第 4 條（工具、hook 帶 argv）施工那天再問。
3. iface 新資料夾結構（`thinking/2026-12/15/iface夾結構-1215/`，fable 擬，opus 審 05、複審 06 可過）：一份規範四塊——簡介 → 主線 → 支線 → 細項，小時同一檔四段、大了才搬出去，照 wf/STRUCTURE 用 README、INDEX；`.exec`／`.iface`／三位一體不動。他定的：「1,2.都按fable推薦」（支線＝主線以外的；map.md 拿掉、重寫時才刪）、「擴充這塊...你要把它當支線也是可以。比如agent/goal」（定成支線只算擴充、子領域不算）。舊「主線」（第 195 段起 25 處，指整個系列）重寫時換成「系列」。這份就是重寫 iface 的骨架。

**接著可以做的**
- iface 重寫：骨架有了，他說「之後找時間」，他提起再排。
- home-ref 補丁（只在公司那台暫存）：家機的阻礙已解（家機有設 `AOS_HOME`、home 是真的夾），回公司時照 progress 那條做。
- experiments 刪除補丁也只在公司那台。llm 設計仍等他確認 `$AOS_HOME` 清單。

**今晚學到的**
- 他聽不懂的詞（「登記」「變數收成一條」）就是名字取壞了：先用具體例子從頭講，別堆術語。
- 他問「X 在哪」時先找到設計與現行兩處，再白話講；他會直接挑出沒照他框架走的地方（map.md、沒模仿 STRUCTURE）。
