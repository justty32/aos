# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 12:15（公司）——`alt` 第二次 compact 前交接

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。只調度、跟使用者交流，事情交 agent（「老規矩，事情盡量交給agent做」「你就負責跟我交流」「可以派多個fable」）。回覆繁中、白話、短（他今天又說兩次「用繁體中文跟我對話」）。

### session 內授權與規矩

- push：今天**還沒 push**，等他說。只有 `main`。aos-comp-wsl `2b5119a` 也未 push。
- 每份交件要審（「每隻跑完後都讓argon去審」）；argon 的 agy 額度約 15:00 恢復，之前派「沒寫過的 opus 代審」。**藍圖 `6543ca9b4` 等 argon 回來再複審一次**（opus 已審過、五條已修）。
- 交件：agent 寫 `~/.aos/scratch/<名>.files` 與 `.msg`；計畫用 scratchpad 的 `plan-commit.sh <名> "日索引一句"`，程式用 `wf/tools/commit-request submit --line main --msg-file … --files …`。Co-Authored-By 一律 Claude Opus 5.5（Fable 那行刪掉）。
- **待裁一律派 agent 做成桌面網頁**（他 12-17：「派agent去做網頁說明，圖多、只講結論、白話、細節摺疊，放到桌面。」），放 `/mnt/c/Users/WG-Guanyu/Desktop/aos-待裁/`。
- 裝 `~/aos/home`：scratch 試裝、備份、再裝；**裝之前問他**。agent 不裝。
- **agent 的殼繼承他的 alias**：`aos-boot`、`aos-mount`、`aos-shutdown`、`aos` 都指活樹；派 agent 時一律交代 `env -i` 加全路徑。
- 改 `~/.zshrc` 要他說；不改 `~/repo/aos-comp-wsl`（寄信給 comp-wsl）；新名字由他定；agent 文件英文。

### 今天下午前交的（main，未 push）

- 程式：unmount（`0fbd48e66`＋修 `e8ac5efb4`，審過）；ext-register 第 1 批（`19807210a`＋`0525cf9f0`：信的 plug 選甲 deliver 搬 mailput、BODY 改名 CORE，他說「mixin是啥？body？」後選 CORE；審過）；藍圖（`6543ca9b4`，參數名他說照用）；lib 競態 ext_serve 兩次 bind（`721dd45ee`＋`56d1326d9`，審過，藍圖的等待已拿掉）。
- 計畫：管家 `user-butler-1217`（`a56502c03`，七題加六名）；user 注意力領域 `user-attention-1217`（`562a6cdcc`＋`1cb055d0a`＋`04879f943`，審過；十六題。他的原話：「讓fable去規劃，關於使用者注意力、可理解力、空閒時間等等的資源分配，去做一個kernel (或ext)…以後其他人有事要找使用者，就得從這邊跑系統呼叫」「給使用者的東西，有一些標準：繁體中文、白話、只講結論、細節摺疊(另外弄檔案)、圖多(ascii？…)，這是成本評估的一環，系統呼叫那塊的格式錯誤應該算"非中文的話就格是錯誤"」「ascii art」）。

### 等他的（他說「我要慢慢看」）

桌面 `aos-待裁/` 四頁：`cost-llm.html`（12 題）、`link-sandbox.html`（15 題）、`short-addr-exec-real.html`（9＋12 題；短址 9 其實 unmount 已裁「不卸」）、`user-butler-attention.html`（管家 7＋6 名、注意力 16 題；6b、6h 要他明說）。各頁 agent 抓到的計畫不一致處寫在頁內細節。他回了就照答案改計畫、commit。

### 換版（他選「等藍圖跑完再裝」，藍圖已完）

下一版含轉正第 11 批、手冊、unmount、ext-register 第 1 批、lib 修。**問他「裝」才做**：scratch 試裝、備份、裝；重起兩隻 alt（alt 自己最後或讓他做）；關開 comp-wsl、ops、model-entry-se、control_sender 的 eca 畫面；系統提示第三點擇時拿掉。家機換版前：pull 兩 repo、換 save.json、改 aos-private/argon 的 .exec／mail_notify／agent/llm、重開 eca 畫面、再掃。

### 記著沒做的

ext-register 第 0 批（static.py、checkplugs.sh）沒寫、第 2 批起照計畫（審查建議：plug 與核心重名要在程式裡檢查；README 與 agent.py 檔頭第 6 批改）；p9ft.sh 路徑有空白報 did not mount；install/README.md 9.4 KB 超 4 KB；after-promote-fixes（human-llm --help、eca-sleep 連結、舊條號、steps/guard 檔頭）；aos help 少字、llm limit 沒程式；webchat s1 forget；ns 擋路；chores 以後可擔警報廣播。
