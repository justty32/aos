# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 下午（公司）——`alt` 第三次 compact 前交接

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。只調度、跟他交流，事情交 agent（「老規矩，事情盡量交給agent做」「你就負責跟我交流」「可以派多個fable」）。回覆繁中、白話、短。

### session 內授權與規矩

- push：今天**還沒 push**，等他說。只有 `main`。aos-comp-wsl `2b5119a` 也未 push。
- 每份交件要審（「每隻跑完後都讓argon去審」）；argon 額度約 15:00 回來，之前派「沒寫過的 opus 代審」。**藍圖 `6543ca9b4` 等 argon 複審**。
- 交件：agent 寫 `~/.aos/scratch/<名>.files`（`M/A/D 路徑`）與 `.msg`；用 bash 陣列送 `wf/tools/commit-request submit --line main --msg-file … --ops-file … --files … [--rm …]`（zsh 不分詞）；日索引用 `day_upsert` op（只能加或改，不能刪）。Co-Authored-By 一律 Claude Opus 5.5。**plan-commit.sh 第二參數是日索引摘要，別亂填**（今天誤填 x 多一列，他准直接 git commit 刪：`e6eec3ae1`）。
- 待裁做成桌面網頁（`/mnt/c/Users/WG-Guanyu/Desktop/aos-待裁/`）；這輪他是聽我在對話裡列表直接答的。
- 裝 `~/aos/home` 先問他；agent 殼帶活樹 alias，派 agent 一律交代 `env -i` 全路徑；改 `~/.zshrc` 要他說；不改 aos-comp-wsl；新名字他定。
- **新原則（他 12-17 下午）**：「agent之間的溝通可以都用英文，但是我在user中看的東西必須是中文」「agent自己做事的時候也可以用英文」。會動到 wf/ 與 AGENTS.md 的語言規矩：等執事／attention 計畫列出「跟著要改的規矩文字」，先給他看再改。

### 今天下午裁的（四頁都答完）

- 短址＋exec-real：照推薦，模組名改 `aos_mnt.py`（「啊，應該是aos_mnt.py」）。`8c7057a29`。待施工：轉正第 12 批後先 exec-real 再短址。
- 執事（英文 `butler`）＋attention：`cba9413fd`、`31ca3ae1d`（審過）。他的話：「簡體字算貴。圖太寬不行…2.目前先乙，以後我打算全部都算授權…在我的回信中現在先加上固定前綴後綴…3.me ls。4.可以…至少要用opus等級以上…5.先不併…叫他"執事"…注意力這塊，算成user kernel的擴充，叫attention…me afk, me bak…標準的正本我希望能脫離wf/。剩下都按照推薦」；名字 butler、`me back`/`bak` 都認、第 4 題丙要非常謹慎、標準通用的出廠、個人的放 aos-comp-wsl。新待裁 14 題他答「照推薦」，attention 狀態檔叫 `user-state`，執事可聘翻譯員、成本算寄信者。
- link-sandbox：`4a98bcd96`、`d90579bb8`（審過）、`efb204236`（港口節點）。他的話：接整棵樹；「~/aos/peer/manjaro是一個節點…從github pull…依據內部的協議，把信轉送…--from ~/aos/peer/comp-wsl/root/repo-aos/alt…默認是走mnt normal…得另外弄一個規範」「出港時機…先用半小時一次…讓它本身就是一個eca」；WSL 與 Windows 算兩台，Windows 放 `C:/code/aos/peer`；「網頁這件事還沒影，所以先走這塊」；第 5 題授權跟執事同一套。
- cost-llm：照推薦，但「root/llm_proxy那個agent就直接讓他加掛這個kernel」，「確定性先放著…可能是個更加遠大的計畫」。

### 還在跑的 agent（compact 後收到通知照做）

1. cost-llm 已交 `4fb843697`（L 掛 llm-proxy 現在做不到：它是出廠 kernel 節點、規範沒 as-llm；新待裁四題）→ opus 審中，不過就交回寫的 fable（新開也行）改。
2. fable 改執事＋attention（答新待裁、user-state、翻譯員、英文原則；交 `attn-decide.files/.msg`）→ commit、日索引、派 opus 審。
3. opus 審 `efb204236`（港口節點）→ 不過就交回寫的 fable 改。
4. 之後列給他：link-sandbox 新待裁十題加名字表（在 `link-sandbox-1217/12`），以及 1、2 新冒的題。

### 換版（等他說「裝」）

含轉正第 11 批、手冊、unmount、ext-register 第 1 批、lib 修。scratch 試裝、備份、裝；重起兩隻 alt（alt 自己最後或讓他做）；關開 comp-wsl、ops、model-entry-se、control_sender 的 eca 畫面；系統提示第三點擇時拿掉。家機換版前：pull 兩 repo、換 save.json、改 aos-private/argon 的 .exec／mail_notify／agent/llm、重開 eca 畫面、再掃。

### 記著沒做的

ext-register 第 0 批與第 2 批起；p9ft.sh 路徑有空白；install/README.md 超 4 KB；after-promote-fixes；aos help 少字、llm limit 沒程式；webchat s1 forget；ns 擋路；chores 警報廣播。
