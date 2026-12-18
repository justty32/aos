# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 午前（公司）——`alt`（窗口、派工）compact 前

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。回覆繁中、白話、短。

### 授權與分工（今天定的）

- **派工**：「小東西不用交給fable，讓opus去做就好，思考程度開高點」「fable就是作為規劃設計、統籌全局、指揮的高級長官。並且很貴」「比較大的施工，也就是fable指揮一個或多個opus動手做」。小修派 opus（effort high）；設計、草案、大施工派 fable 指揮。記在 alt 的記憶 `small-tasks-opus`。
- **push**：aos repo 今天**沒有**說推；本機領先 origin 17 個（`f7c819cd6`～`38abfa712`）。`aos-comp-wsl` 早上推過 `b80e0ee`，之後 `40fc4f5`（Windows 安裝）、`8eabf01`（argon 模型名）沒推，等他說；`~/repo/llm_proxy` 的 `e772e70`（乾淨環境）沒推。
- `~/.zshrc` 可以改（今天補了 `aos-unmount` 別名，備份 `~/aos/scratch/zshrc-backup-1218`）。
- 刪過：`peer-manjaro-old-1217`（`kernel rm --kill`）、scratch 舊東西 5.3G、測試留下的 6 份小對話檔。

### 今天裁的

- **面向（ext-facet-1218）**：十題全照推薦，已施工（`e3bf5cf9f`、`24533234c`、`41ee7ff41`、`217ce99e8`，argon pass）。「單獨跑的 kernel 節點？沒有這東西吧，所有正在跑的節點都是基於proc不是嗎？」→ kernel proc 也要寫本體清單（派 opus 中）。替身夾「隨意」→ 搬 `base/real.md`。
- **call-abi-1218**：第 6 題「exec和req不要混合…直接報錯」；「沒寫宣告、宣告過期，這些都是自己要承擔的風險」。其餘 11 題待裁（`d9167346a`）。今天的 `aos call` 兩邊都答會默默選一邊，草案 10「第零步」列了要改的。
- **llm-proxy-shape-1218**：四題都照推薦、開工（fable 指揮中）。
- **me leave**：「使用者設定了何時會關機離開」＋`me leave clear`（`9b0a02f32`）。
- **aos-shutdown**：選 1（只帶 `AOS_AGENT_SELF` 的不算樹下）；擋不住的「當作eca有這個特權」（`cd2836c84`、`13bf050f7`）。
- **bin 加 aos- 前綴**（`38abfa712`，舊名先留過渡連結）；lib 檔名不動，「aosxxx換成aos_xxx…不急」（進度 `lib-aos-underscore`）。
- **aos-boot/shutdown/mount/unmount 沒給路徑時預設 `~/aos/run/root`、`~/aos/mnt`**（選 3），`.zshrc` 改成把 `$AOS_HOME/bin` 放進 PATH。還沒派（等上面幾條線交完再派 opus）。
- 規範三句（timer cannot-be-called、peer 門牌、eca 沒畫面就拒絕）`398ad1142`。

### 還在跑

- fable 指揮 llm-carry-1218（agent 帶上 llm kernel、llm-proxy、流水線員工、`llm-setup`）：工作樹裡 `proto9/lib/agent/*`、`proto9/lib/llm/kernel/*` 的未交改動是它的；它還 claim 著 `proto9/lib/llm/kernel/README.md`（裡面那行 `bin/aos-llm-kernel` 是改名那條的，叫它一起交）。
- opus 做 kernel proc 寫本體清單＋記替身夾與 lib 進度（交件名 `kernel-list`）。
- comp-wsl：Windows 的 aos-shutdown、aos-mount/unmount（信 #126）。
- argon 待回：`d9167346a`、`13bf050f7`＋`38abfa712`。

### 下一步

1. 收上面幾條的交件 → commit → 送 argon（每件都送）。
2. 派 opus：四支指令預設路徑（選 3）；小修一批（argon 備註：`butlerleave.py:82-83` 切 "?"、`base/cmd/help.md` 提 meta.json、`aosaspect.py:14` 用詞、`p9ft/disk.py:133` 是否看 ext-original）。
3. **重裝**（先暫存試、備份 home）：上面全部＋`leave_set`；換掉 instance 裡 `lib/agent-1207` 舊路徑後拿掉相容連結；照 `~/aos/scratch/bin-rename-live.txt` 換舊 bin 名（`.zshrc` 的 `me`、webchats-maigpt/test 的 llm 行），之後拿掉過渡舊名連結；`.zshrc` 改 PATH；重掛 p9ft；重起執事接 leave-ask timer；用真的信驗執事。不重起 alt 與 repo-aos kernel。
4. Windows：使用者要設 `AOS_HOME=C:\code\aos\home`、PATH 加 `C:\code\aos\home\bin`；照 comp-wsl #122 的四行在 PowerShell 裝。
