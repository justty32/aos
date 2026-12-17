# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 23:4x（家機）——`main`（fable）收工交接，他去睡了

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`），今晚後半是 fable、只聊天。回覆繁中、白話、短。

### 授權與狀態

- **push**：23:00 的常設 push 推了 10 個；之後他說「弄一弄就push吧」，收尾這個 commit 也推了。本機與 origin 一樣。這句只管今晚這一次。
- 沒有還在跑的子 agent、沒有排程。活樹沒動（argon 停著、港口每 30 分一班）。

### 今晚聊的（紀錄在 [old-ideas-1217](../thinking/2026-12/17/old-ideas-1217/README.md)）

- 他說「聊進度裏面的，idea相關的」。十三條點子（進度檔 `ideas-after-1216`）當天幾乎都規劃、裁完，沒動的只剩生圖那條。
- 他說「去翻翻更前面的」：十月、十一月、十二月上半的舊點子翻成三份（01～03），只收他本人講過、後來沒做或放著的。
- 他挑兩堆想多談：**「資源與標準都是自由的json」**與**視角／信任**。削掉 LLM 這條他說「其實是會自然而然的發生的」，不排成工作。
- 他開了頭、沒講完（逐字在第 722 段，整理在 04）：state 之間的差是這段 proc 的影響，不只是成本；不確定性拆兩份（客觀的機率、不符合需求或不在掌控內，骰子的例子）；引出兩點只講了「沒有要做絕對不會犯錯/全知全能的AI」，第二點「另一個是」沒說；關鍵字「確定性的測算就是多跑幾次，記錄幾次符合要求」。
- 窗口攤了四個邊緣狀況（量要花錢所以他觀是會過期的快取、自己報的有理由報少、信任會轉手、粗化的公式也是視角），他回「hmmm」。**不追問**，他想談再接。

### 他說等明天的

1. **llm-proxy 一個物件兩種身分**（進度檔 `llm-proxy-shape`）：cost-llm-1217 的 13～19 是照兩個分開寫的，要重對。
2. **一排第一版怎麼上活樹**：執事、翻譯員、attention、chores、藍圖都停在暫存樹驗過；先上哪個他還沒說。

### 公司那台明天要知道的（上一條交接留下的，還有效）

- 家機港口上線了，回了公司 alt 的測試信（`sent 1`）；**公司那台收到回信才算兩邊通**，開機後看 alt 的信箱。
- pull 之後 `wf/ws`、`wf/user` 底下 git 沒收的東西（temp/、private/）會留在磁碟，要不要刪問他。
- 公司 17:00 交接的「明天」0～5 項照舊（換版補完、argon 審查、Windows、llm-proxy、流水線）；第 0 項（`~/.aos` 的引用）已做完。
- 家機先不架 llm-proxy、執事、翻譯員，argon 不起。
