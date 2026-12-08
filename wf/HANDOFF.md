# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 上午 11:15（公司 WSL，eca-aos，Fable 5.2）——規範已搬成 proto9/spec/aos/（15 份主線＋4 份擴充），hook介面、llm介面切出來了，佔位換完；三個檢查者在逐條對，等報告

**怎麼做事（照舊）**：我只調度。規範條文派 opus（走 `commit-request --line call-format-1207`，用 bash、檔名加引號；同時只跑一個會改規範夾或 UA 的，只寫自己新檔的可並行）；規劃派 fable。看時間跑 `date`（我筆記裡的時間標常標錯）。**今天還沒 push**（公司下午五點下班前 push，使用者已說 tag 一起推）。

**背景在跑**：三個檢查者（opus，只讀規範夾、各寫一份報告到 `proto8/thinking/2026-12/08/主線重整-1208/`）：`05a-檢查報告-kernel等七份.md`、`05b-檢查報告-agent與hook與llm.md`、`05c-檢查報告-timer等四份與引用.md`。共用任務書在 scratchpad（`/tmp/claude-1000/s/312499143990/scratchpad/檢查-共用任務書.md`、`搬檔-共用任務書.md`；重開機會不見）。同夾 `README.md` 的分檔表還沒補這三份。

**今天已交（都沒 push）**
- 早上：三份草擬答完進條文（eca v0.1.1、mail 改丙、安裝佈局 v0.1.1、洞 83～99）、主線重整提案（fable）、基礎通用規範一整份 `proto9/user-advice/20261208-aos基礎通用規範.md`。
- 搬檔四組：`7f1f05bb9`（kernel 33 條、proc 18、home 13）、`8c4f3e70d`（agent-src 6、agent 60、ext/goal 3、compact 12、tools-call 8）、`b2344ffd7`＋`a3bb089c4`（timer 10、mail 11、eca 8、user 7、ext/llm-self 2、夾的 README）、`a25d00cef`（tooldef 2、llm-kernel 19、iface 5〔0.3.0〕、iface-check 12）。
- 切 hook介面 `6f5e4e7d1`（`hook.md` 12 條）、切 llm介面 `011cab179`（`llm.md` 7 條）；agent.md、llm-kernel.md 條號都沒變、版號照舊 0.2.0。
- 換佔位 `af3de69df`（122 個，總表 `proto9/spec/aos/map/refs.md`）。
- 原話記到第 212 段（UA 與 `agent介面-1207.md`），沒有欠記的。

**使用者今天定的（compact 後；原話第 207～212 段）**
- 樣本 OK、可以派；eca 檔頭要列 goal、compact（全列）。
- 大檔凍結後整份不再動，原話另開一份檔放 `proto9/spec/aos/` 旁邊、段號接著編（`agent介面-1207.md` 的原話也停在同一段——這句是我定的、已講給他）。
- 「把hook這塊獨立成一套新介面規範。」；「呼叫 llm 的格式」也獨立成 llm介面；兩個切法他都說「好，就照這個切法」。
- 四題都按推薦：基礎通用規範打第一個 tag 前搬成 `proto9/spec/aos/base.md`（內容一字不動；搬檔他已點頭）；tag 叫 `spec-1208`、跟 17:00 的 push 一起推；他點頭前只看檢查報告＋`hook.md`＋`agent.md`（我建議加看 `llm.md`），其他份我摘「字動了哪些」唸給他聽。
- 我定的小事（已講給他）：llm kernel 檔頭不列 agent（剩下的都是舉例）。

**下一步**
1. 三份檢查報告回來 → 補主線重整夾 README 的分檔表 → 把「一定要修的」派一個 opus 修（改規範夾，連對照表）→「要使用者決定的」整理成題目問他。
2. 已知要處理的（換佔位的人標的）：`agent.md` 第 28 條最後一行「（那句舉的agent例子不適用）」落空（建議拿掉）；`agent.md` 第 27 條「也合kernel規範」換成一長串條號、不含 kernel 後來加的條（建議改成整份 kernel 規範，等於擴大範圍，**要他點頭**）；各檔頭「需要」沒列到實際引用的系列（timer 引 hook介面；iface-check 引 kernel、agent 本體；compact、tools-call、mail 引 proc、kernel、timer、使用者專區）；`ext/llm-self.md` 檔頭多空格。
3. 要唸給他聽的自己接的字：`hook.md` 第 2 條整條新寫、第 9 條後半；`--name` 與「只通知的排成一列」算進共通後 llm kernel 多了這兩樣；`llm.md` 第 2 條整條新寫、第 6 條併成通則；eca 新加那句編成第 8 條；各組「拿不準的」在各份 `map/*.md`。
4. 他看過點頭 → 派一個 opus：UA 檔頭標凍結＋新開原話檔（段號從第 213 段接；位置檔名它擬）＋基礎通用規範 `git mv` 成 `proto9/spec/aos/base.md`（各處連結跟著改）＋README 補 tag 一節 → 打 tag `spec-1208`（打 tag 我自己下 `git tag`，不 push）。
5. 17:00 前 push（main＋tag）。
6. 之後：原型第十一輪（先講打算、他點頭才派）。

**他說先記著／先不管的**：`--from` 拉到基礎通用規範那層；before_timer_exec；kernel 的 timer；`after_stop` hook；停的時間；aos-user；基礎通用規範裡 `.exec` 兩種說法、第 9 條過時那句（他自己修）。`proto9/home` 退場只記了決定，拿掉連結算刪檔，做安裝程式時動手前當場問。`proto9/spec/` 舊的五個檔與 `proto9/spec/iface.md` 第 2 節以後的細則沒動、沒搬。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；arknights 凍結到至少 2026-12-14。
