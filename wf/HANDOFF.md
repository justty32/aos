# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 16:15（公司）——`alt`（窗口、派工）下班前

寫的人：公司的 `alt`。回覆繁中，白話、短。下一個讀這條的，多半是**家機**的窗口（12-19、12-20 他在家），或下週一公司的 alt。

### 今天收的尾

- **llm kernel preset 一串模型**：審七輪，停在第七審（他同意只剩邊緣就停）；剩兩個邊緣記在 progress `llm-kernel-tails`。最後一筆 `25acec573`。
- **eca 預設覆寫**：A `4c47e67e1`（claude 擴充預設開、關 auto memory）、D `97b57760d`（guard 畫面外）、C `0b3775f0f`（agy 續接系統提示）。astra #251 回了兩項必改（都要特定設定組合才觸發），記在 `thinking/2026-12/18/eca-override-1218/STATUS.md` 末尾；astra 其餘續審的回信可能還會來。
- **B 段（歷史與取消對齊）與 fable 列的細部決定**：他說「應該都會是明後天假日在家裡做」。全部在 `thinking/2026-12/18/eca-override-1218/`（patch、派工書、筆記、兩份審查、STATUS）。
- **llm_proxy**：Claude 訂閱那條拿掉了（他說不合 Claude 規定），只留 API key；preset `claude-chore/work/review/see` 指 `anthropic-*`；README 有「另一台只用 API key」一節。家機要另放一把 key（`./api_key_update.py anthropic`），效期開長。家機 ChatGPT 那條也有。
- **wca**：分頁腳本 0.3.10 重貼後仍不 poll；它與「Windows 跑 agent（總管、wca）」都等下週（progress `user-to-win`）。
- **公開 aos**：progress `aos-public`，等他看合約、問公司。他想開乾淨新 repo；窗口說清乾淨不解決權利歸屬。
- **自動記憶**搬進 `wf/workflows/common/user.md`「從窗口自動記憶搬來的」一節（`7606505bc`）。

### 重裝（16:12 做完）

- 他關樹後跑了 `~/aos/scratch/reinstall-1218.sh`：裝的是 `d034dccaf`，舊的在 `~/aos/scratch/home-bak-1218-1612`，樹已開回來，六個 proc 都在。
- 腳本的毛病：最後的 `aos-peer-setup` 要樹在跑，關樹時跑會停在那步（暫存夾沒清）。16:14 alt 手動重跑：港口 `.exec` 已指 `~/aos/home/lib/peer/peer`，`peer sync` 試過正常。下次重裝前把 peer-setup 移到開樹後。
- 起來後各 Claude Code eca 帶 claude 擴充、auto memory 關（alt 自己已是）；記憶已搬進 `wf/workflows/common/user.md`。

### 授權

- push：今天 17:00 那次由 alt 在他關樹前推（只推 main，不 force）。家機照每晚 23:00。
- 額度：這個 Claude 帳號 12-19 16:00 重置。
