# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 午後（公司）——`alt`（窗口、派工）第二次 compact 前

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。回覆繁中、白話、短。

### 授權與分工

- **派工**：小修派 opus（effort high）；設計、大施工派 fable 指揮 opus（記憶 `small-tasks-opus`）。
- **push**：「push就等今天下班前」。下班前（17:00）推三處，只推 main、有衝突就停：
  - `~/repo/aos`：今天全部，領先 origin 約 38 個；
  - `~/repo/aos-comp-wsl`：`40fc4f5`、`8eabf01`；
  - `~/repo/llm_proxy`：`e772e70`。
- **刪 Windows 樹**：「關掉並刪掉」，指他 08:19 在 Windows 手動起、根在 `C:\code\aos\run`（pid 36076）的樹。已寄 comp-wsl #176 去做，要它刪前先看夾、別動 home，等它回 DONE。

### 今天午後裁的

- **call-abi-1218**：其餘 11 題「都按照建議。」；檢查程式做成 `aos decl --check X`（他選的）；`aos_call` 的欄位叫 `args`、`argv`、`names`；旗標值 `-` 開頭照舊組成 `--to -x`（「剛剛按錯了，都按照推薦吧」）。
- **aos-mount**：「這是可選的，沒給的話就mnt。然後如果mnt已經掛載了，那就報錯。」
- **llm 通知不開新對話**（「不開新對話」），維持現狀。

### 午後 commit（都在 main、沒 push）

- kernel 寫本體清單 `71743e883`；四支指令預設路徑 `8803e2191`；argon 備註小修 `ae03f0c11`；mount 已掛就報錯＋unmount 斷掉的掛載 `2bb8f490d`。
- call-abi 十一筆：`de3dab5b6` `8646cbd95` `ceaed8e06` `39bb97906` `1d2c84d65` `feff01547` `d994c0377` `593f0678d` `18c78fafd` `3343832df` `3e5825af4` `f9e20be1f`。施工紀錄在 `thinking/2026-12/18/call-abi-1218/11-施工紀錄.md`；剩下要做的（補型別等）記在 progress `call-abi-rest`。
- llm-carry：`c635e707f`（裁決）、`aa4844be6`（施工）、`eed8fd0be`（審查修正）。
- argon 已過：`71743e883`、`8803e2191`（必改在 `2bb8f490d`）、`ae03f0c11`、`2bb8f490d`、`d9167346a`、`13bf050f7`、`38abfa712`（必改在 `ae03f0c11`）、`de3dab5b6`、`8646cbd95`、`ceaed8e06`（必改在 `39bb97906`）、`39bb97906`、`1d2c84d65`、`feff01547`（必改在 `d994c0377`）、`d994c0377`。
- **argon 待回**：`593f0678d`、`18c78fafd`、`3343832df`、`3e5825af4`、`f9e20be1f`、`eed8fd0be`。有必改就派 opus 修。call-abi 的指揮已結束；要接著修就開新的 opus，看 11-施工紀錄。

### 在跑的

- comp-wsl：Windows aos-shutdown 做一半，掛載方案在查（之後會問他：ProjFS 要管理員一次，或裝 WinFsp）；預設路徑對齊成 `C:\code\aos\run\root`、`C:\code\aos\mnt`；外加刪 Windows 樹（#176）。
- 子 agent 都收了。

### 下一步

1. 收 argon 的回信，有必改就派 opus 修、交件、再送審。
2. 下班前推三處。
3. **重裝**（argon 都過後；先在暫存環境試、備份 home）：
   - 換掉 instance 裡 `lib/agent-1207` 的舊路徑，拿掉相容連結；
   - 照 `~/aos/scratch/bin-rename-live.txt` 換掉舊 bin 名，之後拿掉過渡舊名；
   - `.zshrc` 改成把 `$AOS_HOME/bin` 放進 PATH，拿掉那些 alias，`me()` 改叫 `aos-me`；
   - 重掛 p9ft；
   - 重起執事、接上 leave-ask timer，寄一封真的信驗；
   - 不重起 alt 和 repo-aos kernel。
   - 重裝後的變化：`aos call X eca …`、`aos call X/agent mail …` 會退 2，要明寫 exec 或 req；新起的 eca-claude、fsm 多 `aos_decl` 工具。
4. **llm-proxy 上線**（重裝後、他在座）：
   - llm-proxy 在自己 repo 放名單，對它跑 `llm-setup`；
   - 提示草稿定稿；
   - 三隻 fsm 的 llm 行換過去，`agent llm timeout` 設 600。
5. **小尾巴**：
   - `proto9/lib/base/req/layout-check:49` 還印舊名；
   - `base/cmd/main-detail.md` 英文剩 6 B，`base/readme.md` 剩 18 B，下次加字先拆；
   - `proto9/tool/README.md` 超過 8 KB；
   - lib 檔名 aos_xxx（不急）。
