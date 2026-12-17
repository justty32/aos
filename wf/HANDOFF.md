# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 16:30（公司）——`alt` 第五次 compact 前交接

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。只調度、跟他交流；事情、小毛病、施工、規劃都可以派 agent（「小毛病都可以派出去做。施工這塊也可以派出去，都可以派。」「有要讓fable規劃的也可以」）。回覆繁中、白話、短。

### session 內授權與規矩

- **push：他 17:20 下班，「五點十五要推」。** 本 session 有 17:08 一次性提醒（cron `baec460c`）：先提交跑完的交件，**推之前跟他確認一次**；aos-comp-wsl（`2b5119a`、`b80e0ee` 與 win-kernel 修改）寄信請 comp-wsl 自己推，也先問他。只有 `main`。
- 審查：**argon 回來了**（auto compact 有掛），每份交件寄信給它審（`/home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/argon`，標題「審 <commit>」，它回信到我信箱）。
- 交件：`~/.aos/scratch/<名>.files`＋`.msg`，bash 陣列送 `commit-request`；**`--rm` 只能給一次、後面接全部路徑**（給多次只有最後一個生效，今天 `c0df6195e` 漏刪五檔、`1bf1cc7c2` 補）。`wf/progress.json` 不能當檔交，要 `progress_upsert` op（`{"op":"progress_upsert","key":…,"entry":{…}}`）。日索引 `day_upsert`。
- 語言：agent 之間、agent 自己做事、**`wf/` 文件**都可以用英文；他在 user 看的、跟他說的仍是中文。規矩文字（common/user.md 語言列、rules-card 等）要改的表在 butler 15/17、attention 20/22，**還沒改，改前給他看**。
- 不寫 `~/repo/llm_proxy`、`~/repo/aos-comp-wsl`（寄信給各自的 agent）；裝 home 先問他（他會開一個 aos 體系外的 Claude session 配合）；改 `~/.zshrc`、他的 PowerShell 設定與環境變數歸他。

### 今天下午到現在做完的（都審過）

- 執事＋attention 計畫：五輪全裁、沒有待裁（翻譯員常駐 eca、sonnet、`translator`／`eca-translator`、auto compact 用預設；ask 先抄執事、代回後 listen 回 `proxied`）。最後 `4bc53a559`。
- link-sandbox（港口）全裁：四小題照推薦，模型可一個指令延後或暫停整班船，名字 `hold`／`go`（他「等等，改hold/go」）。win-root 全答：他每天自己 PowerShell `aos-boot`、WSL `aos-boot`、下班 `aos-shutdown`，不常駐；Windows 三信箱與三 app 的登記刪；不做 comp-win 港口；PowerShell 的字他自己弄。最後 `6c4e85abe`。
- **Windows 已動手做完**：三 app（Claude Desktop、Claude Code `.claude.json`、Codex `config.toml`）的 `aos` 登記拿掉（備份 `~/.aos/scratch/win-backup-1217/`）；`C:\Users\WG-Guanyu\aosmail\` 刪；comp-wsl 拿掉 `win-mail` 定時器；`C:\code\aos` 建好、權限收成只有他（另有帳號 WG-amy）；暫存根試開關正常。等他開 app 看有沒有報錯、他第一次開真的根。comp-wsl 在改 win-kernel（裝到 Windows 要他一句）。
- 藍圖：程式搬 `proto9/tool/blueprint/`、範例 `proto9/blueprints/example/`，argon 必改修完（`314a5e4e9`、`ca92d7341`）。活樹 home 還沒裝 lib 修（721dd45ee），藍圖在活樹會偶爾撞。
- `proto9/experiments` 刪光（maigpt 搬到 aos-comp-wsl `maigpt-page/`，`b80e0ee`；Tampermonkey 舊殼要他重貼）；程式碼慣例那條 experiments 規矩拿掉、archive 死連結清（「都清掉拿掉」）。`.work` 刪。
- **llm-proxy 換節點做完**：舊節點刪（「舊節點直接刪掉」），新 `llm-proxy` 是 eca claude（cwd `~/repo/llm_proxy`），帳號 5 小時額度用完、**18:40 才會讀信**（信 82–85、89）。他的分工：「sol fsm的llm…丟給這個proxy節點，這個proxy節點將請求擋下，或翻譯成openai api格式交給localhost:4000…」「他其實也可以幫忙開litellm proxy」；關／重開跑著的 proxy 歸他。`start_litellm.sh` 不乾淨（會帶起它的殼的 AOS_* 變數、擋 rename），修它是新節點第一件事（那 repo 提交要他同意）。計畫 cost-llm 13（`e9bdeac49`）。proxy 他已重開。
- 小毛病 `24a8e48b2`（41 檔；**install、agentext.py、agenthelp.py 三檔跟執事施工同檔，等那邊交件一起交**）；progress `50888afc6`（eca-sleep「不急著做」）。

### 還在跑的（compact 後收通知照做：提交→寄 argon 審→列給他）

1. fable `a6d3d7102b1abe6ed` 港口施工（spec/other/peer、tool/peer，暫存樹＋本機 bare repo 當 aos-hub），交 `peer-build`。另順手改 link-sandbox 10 第 1 行。
2. fable `a987846489134470f` 執事＋attention 施工（暫存樹，不碰活的 user），交 `butler-build`；含 argon 兩條小修（attention 19:62、butler 16:45,73）。交了之後把小毛病留下的三檔（`~/.aos/scratch/fixes-1217.shared.patch`／`fixes-1217/only/`）一起處理。
3. fable `aee2fd2d03f087b5b` 規劃「llm-proxy 的 agent 像可偷懶的流水線員工」（看隊、停線、降併發、丟、挪前；鼓勵自己寫 hook 當機器；不逐件叫醒，但積壓太多或出狀況要通知），交 `cost-worker`，在 cost-llm-1217 加檔；完了把待裁列給他。
4. argon 在審 `24a8e48b2`（小毛病）。

### 換版（他配合時）

累積：轉正、手冊、unmount、ext-register 第 1 批、lib 修、藍圖、小毛病。scratch 試裝、備份、裝；重起兩隻 alt（alt 自己最後）；關開 comp-wsl、ops、model-entry-se、control_sender 的 eca 畫面。家機換版前：pull、換 save.json、改 aos-private/argon、重開 eca、再掃。

### 記著沒做的

ext-register 第 0、2 批起（after-promote 第 6 條）；規範 timer/main-detail.md 補 cannot-be-called 一句；fake-llm --help traceback；tool/ 底下舊條號與超 4 KB 的 README；eca-sleep（不急）；llm limit 沒程式；webchat s1 forget；ns 擋路；chores 警報。
