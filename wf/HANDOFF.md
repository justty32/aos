# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 下午（公司 WSL，eca-aos，Opus 5.5）——第四次 compact 前：題單頁問完、error 換成收尾（呼叫格式 v0.0.9）、總題目頁問到第 12 題；搬移調查已回來待問

**狀態（14:18）**：原話記到第 97 段（[agent介面-1207](../proto8/thinking/2026-12/07/agent介面-1207.md)，「定了的」表每條附出處）；定了的都在 [proto9/user-advice/20261207-aos呼叫格式.md](../proto9/user-advice/20261207-aos呼叫格式.md) 正文（檔尾結論、AI 自己加的、先放著的、原話）。工作樹除本條交接外乾淨；本機領先 origin 約 100 個 commit，**16:50 照例 push**（16:45～17:00 不交件）。

**session 內授權**：照舊——他的話逐字記進 thinking（續記第 98 段起）與 user-advice 原話區；大題一次一題、甲乙表＋推薦；小細節 AI 定、標「AI 取的」；交件走 `wf/tools/commit-request submit --line call-format-1207`；只准 gpt／chatgpt 系模型（本機 LiteLLM proxy 他開著）；「允許直接動我的原文」（第 63 段，限規範條文）。

**下午定的（第 67～97 段）**
- 找檔規則碰到 `.sock`／`.in`／`.out` 看檔案種類（69）；tooldef 只認 `tooldef.json`（70）；介面答案 stdout 第一行 `ok`／`error:`／其他（71）；入口拿掉 `.aos/`、先 `.iface` 再 `.exec`（72）；`.aosm` 的 description 留（73）；題單頁 12 題全問完（A5 丙以後另一版、A3 甲、A6 乙；77「依格式自動配程式」以後另一版）。
- 原型洞題目頁（[holes-1207](../proto9/docs/pages/holes-1207/holes.html)）第 1～5 題（81、82：goal 改乙＝用過工具也催、`goal set -m M` 預設無上限）。
- **error 換掉**（83～88）：另開**呼叫格式 v0.0.9**（只換第 6 條：交給對方執行的回覆最後附收尾 `\0exit N`，沒收尾算失敗 125），kernel／proc／agent／tooldef 依 v0.0.9；第一行 `error:` 與豁免清單拿掉；agent 返回碼 3＝已收下不要重送（ask、`ctl pause -t`）；proc v0.1.1 可選 `X/log`；不加 `.err`。已寫進條文（commit 650424675）。
- 89：log 以後**專門出一版規範**（怕濫用、混淆）。
- 總題目頁（[decide-1207pm](../proto9/docs/pages/decide-1207pm/decide.html)，桌面 `aos-待拍板-1207下午.html`）第 1～5 題＝上面 error 五題；第 6 題 chat 不乾等乙（91）；第 7～11 題全甲（92～96：schema-check 物件不在回 1、合時印 ok＋提醒排答案後、檢查器那格名字仍要在、stdout 空時 0 合 2 判不了其他不合、一般資料夾程式當介面照現況）；第 12 題甲（97：先看 `/`，以 `/` 開頭一律絕對路徑）。**91～97 的條文還沒寫進**（user-advice 結論與 thinking 表已記，標「條文還沒寫進」）。

**下一步（compact 後）**
1. 問總題目頁剩的**第 13 題**（target 一起來就死看不到原因、log 放哪；推薦甲：kernel 把 target 輸出接進 `BODY/log`、失敗附最後幾行——注意第 89 段 log 要另出規範，問時要提）與**第 14 題**（cancel 一次丟別人的話、不發事件；推薦甲：照全丟但發事件）。
2. 派一條子 agent 把第 91～97 段（加 13、14 的答案）寫進條文：user-advice 正文、thinking「定了的」正文、`proto9/spec/iface.md`（§3、§4.4、§4.5、§10、§11；另補 v0.0.9 漏改：L5、L28、L157、「依 v0.0.8」幾處）、`proto9/py`（schema-check 回 1、印 ok、提醒；iface-check 空＋2＝判不了）。
3. 再派**原型第八輪**（`proto9/experiments/agent-1207/`）：v0.0.9 收尾（aoslib 收發、125、kernel procs 換收尾、127）、拿掉第一行 error: 寫法、返回碼 3、`ctl pause -t`、`X/log`、goal `-m M`、chat 不乾等、unix 路徑先看 `/`、一次性 ask 原因一行、13／14 的答案。驗收：`./run.sh`、`./real.sh` 全過、pgrep 無殘留。
4. **搬移調查已回來、已交件**（第 79 段；[README](../proto8/thinking/2026-12/07/proto8搬proto9調查-1207/README.md)）：缺 12 個介面（P0：I1 停了再起、I2 工作夾、I3 出廠佈局與工具逾時、I4 `tools call`、I6 proc 找 kernel）；新領域只有 timer、user、llm 管理面。**拍板題 7 題還沒問**（1 先搬哪條、2 停掉的 proc 留不留、3 subagent 叫哪個 kernel、4 工作夾放哪層、5 出廠工具包放哪、6 使用者專區與信、7 計時），排在第 13、14 題之後，一題一題問。
5. 筆記 [wf/ws/eca-aos/notes.md](ws/eca-aos/notes.md) 記到 14:18。

**以後另出一版的（先放著）**：before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式、log 規範；`quad-1206` 照新規範改（先不用派）；proto8 安裝與公司五項（「別管proto8了」擱著）。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗。
