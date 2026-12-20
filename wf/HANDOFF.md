# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-20 傍晚 17:50（家機）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論。他要「事情盡量交給 agent 做，你就負責跟我交流」：每件派 opus 帶隊、sonnet 做事；fable 只給架構。別問照慣例能定的事；要他裁的用選項框（他說「跳選項吧」）。

### 今晚 20:00 換版（他說的）
- 20:00 給他正規那一行（他在一般終端機打）：`aos-shutdown && rm -rf "$AOS_HOME" && ~/repo/aos/proto9/install/install "$AOS_HOME" && aos-boot`。換版是拿 repo 工作區裝，**換前確認 `git status` 除 thinking/2026-12/20/alt-audit-1220/ 外乾淨**（17:50 時乾淨；HEAD 上全套 proto9/test 2241 過 0 敗）。換版前不派會改 proto9 的線。
- 換完照 `wf/tools/progress-view next-reinstall` 的 next 逐項做（窗口自己）：套 ~/aos/scratch/main/aos-private-mail-v2.patch 到 ~/repo/aos-private（不 commit）；chores 的 timer_failed hook 重掛、拿掉 --status；eca-kernel 上限 claude code 10、agy 3，各 eca 的 llm 行加 `--eca-kernel <活樹 eca-kernel>`；六隻 agent 的 llm 行拿掉 --from；**他授權**：aos-private 的 spec-translator、butler、opus 的 .exec 絕對連結刪掉改 meta.json mapping；刪舊 X/.decl；看 peek a2a、收信、timer、peer 收發、webchat 分頁腳本、hooks.json 讀不了會不起。換版後舊 agent 第一次 `src diff` 全列 conflict 是正常的，別 merge。
- alt 的任務信叫它用 --status 回信，換版後會退 2：改叫它照新格式（標題開頭 DONE:）。

### 今天下午交的（都在 repo，未 push；家機 23:00 例行 push）
timer 寫進 src、大小規矩（人看的 README 4 KB／其他 8 KB，thinking/ 的 README 算 8 KB；人不看的三倍）、進度格式自由＋progress-view、llm 那行不用 --from、中文 spec 頁出 repo（要時 `wf/tools/spec-zh sync`）、decl 第一波七條全交、fix-mismatch、newcomer K1–K10、wave1-tails、portable（proc/portable）、portable-tails、updatable（proc/updatable，新字 `src diff`／`src merge` 他認了）、alt 稽核三條修正（sec、core、misc）。llm-proxy 自己設了 limits.json（他說由它設），limits-live 已收。

### 他傍晚的裁決（已記進度 audit-tails）
eca guard 判斷不了的刪除維持放行；guard 預設仍手動開（窗口照前例）；webchat 自動產生 0600 token 檔；json_get／index_view 設大小上限；eca 回合與 compact 排隊；llm kernel 壞 tools 退 2；proto9/example/ 守 portable。**換版後派一條線做這五件**。

### 狀況
- 16:30 左右窗口的 Claude Code 記憶體爆掉，五條線全停；接回時改成**同時最多兩條線、每條一次一個 sonnet、交件前只跑一次全套測試**。往後照這個量派。
- 共用任務書在 /tmp/claude-1000/s/532139953046/scratchpad/common.md（含「暫存檔只放 scratchpad/<線>/」與 19:30 截止那條，下次派要拿掉截止那條）。
- alt（活樹 eca、~/.claude-alt）還在跑稽核，寫 thinking/2026-12/20/alt-audit-1220/，已交到第六批。

### 換版後接著派（兩條兩條來）
1. audit-tails 五件裁決＋小尾巴（見 progress-view audit-tails）。
2. chores 搬進 aos-private/chores-home src 夾（timer-src-1220/chores.md 的提案）。
3. 新人第二輪（haiku，驗 K1、K7 不靠提示一次過）。
4. decl 第二波（會改動物件的檢查放 test/；各 decl 線 README 列了候選）。
5. aosargs、ext-register 往上 import；aos_xxx 改名最後。
還沒談：#13 Windows（下週）；「找回 proc」要不要像 systemd unit 由 proc 自己記（窗口照前例定靠 kernel 名單，沒問他）。
