# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`AGENTS/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-25 23:45（家機，今天到這裡；他接著 `/clear` 去睡）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論；他常用手機看、用語音說，一次只問一件。當天的流水帳在 `~/aos/scratch/upgrade-1225/PLAN.md`（時刻有些是估的）。

### 他今天給的許可與規矩
- **收得回來、又有推薦的小事先做，一行告訴他**；授權、大方向、新名字、不熟的照問。
- **21:00 後不開工**（美國高峰，額度兩倍；[us-peak-hours](memory/us-peak-hours/memory.md)）。假日只在週日 23:00 推一次（鬧鐘 `push-sunday`）；duet 要跑整套時例外。
- **派工前先問 pick**，沒照做就記一行（[ask-pick-first](memory/ask-pick-first/memory.md)）。
- 規範改寫**停了**（「先停吧」）：量出來沒有比較好。紀錄在 `thinking/2026-12/25/spec-slim-1225/`。

### 方向（他今晚口述，十段在 `thinking/2026-12/25/ask-cost-1225/`）
以後直接討論藍圖（C 語言那層），樹（組合語言）要除錯才看。團隊、管家是資料結構：用 agent 額度換他的注意力。藍圖先補三個字 `start`、`ask`、`handover`，名字他點頭了，先留 Python。他洗澡時在想的題：藍圖跟樹不一樣時聽誰的；信任點誰記分；模組怎麼切給小團隊；agent 的接口最少要哪幾個動作；減少問他的「第三種方法」。他說了就記，不催。

### 明天的主題：規劃整個公司體制（他 23:4x 說的）
閒聊五輪在 `thinking/2026-12/25/evening-talk-1225/README.md`；他最喜歡的一個：agent 先猜著做、在猜的地方留記號，他說不對就退回那個記號（「太棒了」，放哪一層未定）。早上他來之前備好兩樣，他來了先給這個，其他線照跑：
- **量窗口現在做的每種活**（派工、整合出貨、收信支援、陪他聊、記錄）各占多少 context、多少額度、拆出去估省多少：請便宜的模型從紀錄數，粗略就好。
- **把五輪交給最聰明的模型想一次**，回饋整理成一頁：部門、總務、先拆窗口的哪一塊、哪些能自動化或交給 LM Studio 的本地模型。
- 另備幾個**不同方向**的題目，他嫌今晚的太窄。
- 信任點：窗口有 100 點，帳在 `~/repo/aos-private/trust/ledger.csv`（[trust-points](memory/trust-points/memory.md)）。
- `voice`（掛在窗口底下，`~/notes`）負責語音：初音講中文、台灣口音、本機訓練；窗口不用再管。念出來的 `say` 停用了。

### 明早 08:00（鬧鐘 `morning-lines` 會叫）照這個順序
子 agent 都停著；`/clear` 後可能叫不回來，就照各夾的 `STATE.md` 開新的。共用任務書改在 `~/aos/scratch/upgrade-1225/common-brief.md`（舊的在 `/tmp`，21:49 重開機沒了），每條線都要講新路徑。
1. 寄信給 `alt`，請它接著做：測試精簡（42 秒、966 項）他看過、說可以。順序：duet 用**舊**整套跑最後一次 → 過了寄信給 `alt` 才放進 main → 新套件跑一次 → 問他要不要換版。
2. `AGENTS/tools/push-main`，再寄 duet 請它在最新的 commit 跑整套。
3. **three-words-1225**：只有 `brief.md` 與 `STATE.md`，先請 fable 設計一次，再做 `start`、`ask`；`handover` 只做試作。原帶隊 `ac25e6e825497ec6a`（約 11 萬 context）可接。
4. **bugs-1225**：12 筆進了 main（到 01acf2a7f）。剩 `brief-3.md`、aos-mcp 的 JSON 深度，加兩件照推薦做：被截斷的 openai 回覆不算成功、`aos-fork` 搶輸的清掉自己的 `.forking`。開新的 opus。
5. **舊信**（進度 `mail-old-again`，他說「明早做」）：重開後只通知沒通知過的；舊未讀只說幾封、不叫醒；加「標成處理完」。
6. **heavy-queue-1225**：`給他看.md` 寫好了，還沒問他。先問第 1 步（兩個份量設定，不用寫程式），再問他玩時短檢查能不能跑、名字 `job kernel`／`aos-job`。

### 現況
- 活樹跑 `2f47aaf68`；之後的都沒裝：看板 `aos-top --live`（改成問 kernel）、`readings kernel.use/v1`、額度用完自己接著做、寄信到替身夾、`aos write`、藍圖讀回看得出改過什麼、手冊六處。
- 21:49 電腦因記憶體爆掉重開，他說是 `abiotic` 的 mod；已寄信給它。活樹自己回來了，畫面都關著，他說不用開。
- 公司機星期一換 `AGENTS/`：照 `AGENTS/notes/deploy/wf-switch.md`；兩台都填日期就刪 `wf/`，不用再問。
- `home.old`、`run.before`（在 `upgrade-1225/`）沒他開口不刪。

### 小事，還沒做
- **compact 後的 hook 漏讀本檔**：它把窗口自己認成「被派的子 agent」（說 parent 是 main 自己），只讀回 `user.md`。查 `AGENTS/tools/compact_reload.sh` 怎麼認身分。
- `kernuse.py` 的 `at` 是寫出時才蓋，該在量的時候蓋；`impl` 的檔案地圖重產。
- mecha-battle 的三個教訓（它的信 92，摘要在 `PLAN.md`）寫進 `AGENTS/library`；`shutdown-leftover`；換版後把原本開著的畫面開回來，寫進 skill upgrade-install。

### 等他的（不催）
- `arcagi` 的網頁由窗口上傳成 artifact：那邊轉述的，他還沒在這裡點頭。求解器他叫停了；`claude-alt` 退場。
- 進度 `user-*` 三類裡的舊題，都不急。

### 他的提醒
他正在用的畫面不要碰；說明要短；勸一次就好，之後照做。高危險的活關起來做。不用樣式挑要殺的行程。
