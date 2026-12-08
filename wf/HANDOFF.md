# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 中午 12:40（公司 WSL，eca-aos，Fable 5.2）——主線重整做完、tag spec-1208 在本機；使用者午休中，原型第十一輪與 mail 0.2.1 在背景跑；17:00 push（main＋tag）

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；規劃派 fable。看時間跑 `date`（我筆記裡的時間標常標錯）。**今天還沒 push**：公司下午五點下班前 push，使用者已同意 tag `spec-1208` 一起推（`git push origin main`、`git push origin spec-1208`；push 前看 `git status`、`git log origin/main..`）。

**背景在跑（compact 後會收到完成通知；沒收到就看 `git log` 有沒有它們的 commit）**
- **辛**：mail 0.2.0→0.2.1（第 9 條「壞檔不算。」→「讀不懂而被刪掉的（第5條）不算。」；第 11 條「只寫號碼、檔名與對方」→「只寫號碼與對方」）＋把第 216 段記進 `proto9/spec/aos-原話.md`＋README 版號。只改 `proto9/spec/aos/` 與原話檔。
- **壬**：原型第十一輪（底層補齊），只改 `proto9/experiments/agent-1207/`，洞從 100 起寫到 `proto8/thinking/2026-12/08/洞100起-第十一輪.md`。範圍：`base.md` 呼叫第 3、6 條後加的、`kernel.md`、`proc.md`（log）、`hook.md`、`agent.md`（擱著與重跑、`--from`、多帶的鍵、重試、被停時回 3、三份清單）、`agent-src.md`、`ext/tools-call.md`；不做用量、timer、mail、compact、llm kernel、使用者專區、eca、安裝。

**使用者午休前定的（逐字「都按照推薦」，交給辛記成第 216 段）**：原型照誰靠誰分四輪**連著派、不用每輪等他點頭**，每輪回來我重跑測試、把洞收起來集中問他——十一 底層；十二 timer、mail（投遞用 put）、用量、擴充 compact；十三 llm kernel、使用者專區；十四 eca 第一版＋擴充 llm-self、安裝佈局與安裝程式。照舊在 `agent-1207` 夾做、README 改寫成照 `spec-1208`、新測試引新條號。mail 0.2.1 照上面兩句改。他說「我去午休了，麻煩你了。我先幫你compact，然後你再繼續？」

**compact 後我要做的**
1. 壬回來：自己重跑 `proto9/experiments/agent-1207/run.sh`、`real.sh` 驗（第十輪是 716／21；確認沒留行程）；記筆記；把洞讀過、整理成要問他的題目（等他午休回來，不追邊緣狀況）；**接著派第十二輪**（timer、mail〔照 mail 0.2.1〕、用量、擴充 compact；任務書照第十一輪那份的寫法：先讀什麼、範圍、規範是對的那邊、洞接著編號、測試引新條號、不能做的、交件與回報），再十三、十四。
2. 辛回來：看一眼改的兩句、記筆記。mail 0.2.1 在 tag 之後，不另打 tag（除非他說）。
3. 17:00 前 push main＋tag `spec-1208`（常設授權＋他同意）。
4. 他回來時報：每輪結果、洞的題目；順便可以講的小事——`proto9/spec/aos/base.md` 分隔線以下 AI 的說明有 4 句過時（他修時處理）；新原話檔「先放著的」有三項判成已結沒抄（12 題、自動壓的 hook 腳本、版號新用法）。

**規範現在在哪（12-08 起）**
- `proto9/spec/aos/`：`base.md`（基礎通用規範 0.1.0）＋15 份主線（kernel、proc、agent-src、agent、timer、mail、tooldef、hook、llm、eca、user、llm-kernel、iface 0.3.0、iface-check、home；hook介面、llm介面 0.1.0，其餘 0.2.0，mail 正在升 0.2.1）＋`ext/`（goal、compact、tools-call、llm-self，各 0.1.0）＋`map/`（對照表；`refs.md` 是跨檔引用總表）＋`README.md`。
- 規矩：每個檔只放現在的全文；**tag 已打，之後改內容就要連檔頭版號一起升**；條號不重排；版號規則在 `base.md`「三、通則：版本號」。
- **原話記在 `proto9/spec/aos-原話.md`，從第 216 段起**（每段後面一行「→」記改了哪個檔哪一條；檔尾有「先放著的」清單）。**UA（`proto9/user-advice/20261207-aos呼叫格式.md`）與 `proto8/thinking/2026-12/07/agent介面-1207.md` 已凍結在第 215 段，不再動。**
- 今天的過程：提案與檢查報告在 `proto8/thinking/2026-12/08/主線重整-1208/`（README、01～04、05a～05d）；我的筆記 `wf/ws/eca-aos/notes.md`。

**他說先記著／先不管的**：清單在 `proto9/spec/aos-原話.md` 檔尾（今天新加：多頻道 hook介面規範）。`proto9/home` 退場只記了決定，拿掉連結算刪檔，第十四輪做安裝程式時動手前當場問他。`proto9/spec/` 舊的五個檔沒動。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型他已同意連著派）；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；arknights 凍結到至少 2026-12-14。
