# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-25 13:10（家機，進行中）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論；待裁用選項框。公司那條（12-24 16:30，alt）看 `git show 065874475:wf/HANDOFF.md`，週一換版的步驟仍有效。今天上午的細節看 `git show dd61e11c3:wf/HANDOFF.md`。

### 正在做：今天 16:15 換版
- 他的話：「換版等下午四點過後，你自己去找他們約時間」。`mecha-battle`、`rimworld`、`cultist2`、`arcagi`、`api-proxy` 都答應 16:15。
- **照 `~/aos/scratch/upgrade-1225/PLAN.md` 做**：步驟、換完看什麼、怎麼退回都在那。新安裝已備在同一夾的 `home.new`（`2f47aaf68`），停樹到起樹是 `swap.sh`，由樹外的保險 session 跑。暫存樹演練過換上、退回、再換上，沒有反對的理由。
- 還差：整套測試在 `2f47aaf68` 上跑完（輸出在 scratchpad 的 `full-b.out`；前一版 10009 過 1 不過，那一項已知是忙的時候才壞）。不過就先不換，寫信告訴五個。
- 鬧鐘：15:30 收回信、16:03 開始、16:45 開 duet 港口。
- 窗口的子 agent 換版時會死，都叫它們 16:00 前收尾。

### 他今天定的
- **開 duet 的港口**（「開」）：換版驗好後，先 push `main`，用 `aos-peer-setup duet --self manjaro --under <peer kernel>` 架，只登記 `repo-aos/main`；回它的信（hub `mail/manjaro/duet/…-000034.json`，內容讀過了）；第一件派乾淨機器重跑新版整套。之後「有需要的話可以派東西給他」。
- eca 總上限做成**可選、預設關**（「可選吧，選不的話就是讓cpu/mem去限制」）；重程式排隊的工具先不收。
- 真 CLI 測試可用，只用 haiku。Lua／Python 兩邊都可往下做，有餘力才做。
- `arcagi` 可唯讀 `~/repo/aos`（已開，`thinking/user` 與 `thinking/quotes/user-advice` 遮住）；「途中改 namespace」記在 `progress/later.json` 的 `ns-live-change`。

### 還在跑的線（都不進今天這版）
- `lessons-1225`：每隻 eca 自己的暫存夾、`aos-top` 把不知道顯示成 0、手冊的 stdin。
- `duet-patches-1225`：duet 五個補丁，0003～0005 收了、0002 不用收；0001（離開鍵不收 C-g）他說「都按照推薦」，正在收。

### 今天做完的
- eca 記憶體總上限（bf6fdb9e2）：可選、預設關；cpu 的總上限他定不做（「都按照推薦」）。不在今天裝的版本裡。
- 找 bug 約 70 多個，都修好、有測試，清單看 `git log 1777ea77d..`。先前記的 `stop_serving_all` 壞處已修（7a1056c65）。
- Lua：`proto9/tool/lualib/trial/`（兩小步）、`world/`（常駐的世界）；Python：`trial-host/`，結論是可行、現在不值得。都不進安裝，頁在 `thinking/2026-12/25/`。
- `~/aos/mnt` 早上被我們一條線誤殺，已重掛。從此禁止用樣式挑要殺的行程。

### 等他的（不催）
- Lua 世界兩題：被打斷的程式重開後怎麼辦（推薦：只說清楚）、接下來（推薦：先用用看）。
- grow-prog-1223 兩題、方向題、成本上限與 usage.jsonl 缺口、來源能不能指名一個底、活樹的 `user` 要不要帶 attention。
- `kernel` 自己取的 id 會把中文檔名變成底線。

### 記著沒做的
- `aos_serve.py` 很多連線同時送超長第一行仍吃記憶體；`aos-boot`、`aos-shutdown`、`aos-link` 不給路徑只認 `~/aos/run/root`；關在最嚴的框裡的 eca 數不到因記憶體被殺。
- 私庫 `aos-private`、`llm_proxy` 的 commit 都還沒 push。公司若有 Ubuntu 24.04，換版前要先試 namespace。

### 他的提醒
- 他正在用的畫面不要碰；說明要短、白話；勸一次就好，之後照做。高危險的活關起來做。
