user-to-win-1222：調查 user 這條線（user、執事、翻譯員、注意力、aos-me）搬到 Windows 要多少事。結論：同一台電腦上搬過去不會更穩，反而多一層依賴；建議只把「他看的那一面」做成 Windows 瀏覽器開的網頁，user 線留在 WSL。留三題給他裁，沒有實作，兩邊活樹都沒動。

# user-to-win-1222

只調查，不實作。做法：兩隻 sonnet 唯讀收料（WSL 這條線、Windows 那邊）；fable、astra 各出短意見，兩邊都推同一個做法，argon 就沒叫（省額度）；opus 主持、彙總。

## 結論

- **推薦做法：搬「面」，不搬「線」**。user、注意力、執事、翻譯員都留在 WSL。在 user 底下加一個小 proc，把 aos-me 會做的事（看待答的題、回答、晚點、離開、回來）做成網頁，他在 Windows 開瀏覽器就能用。Windows 的 aos 樹、釘的版本、轉信都不在這條路上。
- **為什麼不搬整條**：WSL 就跑在那台 Windows 裡，電腦睡了或 17:00 關機，兩邊一起停，搬過去不會比較穩。而 Windows 的 agent 叫模型還是走 WSL 的 llm-proxy，搬過去等於同時靠兩個 kernel 加一支轉信程式。
- **他要是其實想「關機後還找得到」**：那是交給另一台（家機或 Telegram）的事，不是 WSL 和 Windows 之間搬來搬去。這題放在下面第 1 題。

## 現況

**WSL 這條線**（整棵約 356 KB）
- `user`：人的節點，`src/human`，沒有模型，帶 attention（注意力）ext。新信到時 `mail_copy` 抄一份給執事。
- `butler`（執事）：eca，用 claude CLI 自己的登入跑 opus。只有 aos 的 MCP 工具：看信、寄信、翻譯、設離開、看時間。每 30 分鐘一個 `leave-ask` 計時；他離開前會先跟家機的港口過一次信。
- `translator`（翻譯員）：eca，sonnet，沒有工具，只讓執事叫。
- `me`：不是 proc，是 `aos-me` 這支指令（afk、back、answer、later）。
- Telegram：程式在 `aos-private/tg`，但**現在沒在跑**（沒有 tg proc，也沒裝設定檔）。`aos-private/butler` 是另一版用 llm-proxy 的 fsm 執事，會接 Telegram，也沒上線。

**Windows 那邊**（`C:\code\aos\run\root`）
- 原生 kernel，跑 fsm 的 opus、luna，以及 wca-maigpt 和網頁 W。要手動 `aos-boot` 才起得來，登入不會自己起，沒有看門的，也沒處理睡眠和斷網。
- **跑不了 eca**：eca 要 tmux，Windows 沒有。執事、翻譯員現在都是 eca，搬過去就得改成 fsm，模型從 claude 登入改成經 llm-proxy 按 token 計費。
- 信：WSL 寄到 Windows 會先落在對方的收件夾，Windows 沒開也收得到。Windows 寄到 WSL 要靠 comp-wsl 身上每 5 秒一次的 `win-fsm-relay` 計時，今天有在跑。另外 Windows 還認不出 WSL 寄件人，寄件人會被改成自己。
- 版本：釘在 `7a7f09dd7`，落後 main 63 筆，**早於**今天的 lib 改名 `4cc4f5ec8` 和 decl v2；Windows 裝的還是 `aoslib`、`aoswire` 這些舊名字。升一次版估 0.5～1 天（comp-wsl 那邊約 30 個檔）。人的節點與注意力完全沒搬到 Windows。

## 三種搬法要多少事

| 做法 | 要做的 | 靠什麼 |
|---|---|---|
| A 只搬面（推薦） | WSL 上一個網頁 proc，讀寫的是 aos-me 用的同一份狀態；確認 Windows 瀏覽器連得到 WSL 的埠；WSL 樹登入自動起 | 只靠 WSL |
| B 執事、翻譯員搬成 Windows fsm | 升 Windows 版本；執事、翻譯員改寫成 fsm；Windows 認得 WSL 寄件人；執事的 Unix 寫法（檔鎖、路徑）要改 | 兩個 kernel、轉信、WSL 的 llm-proxy |
| C 全搬（含 user、注意力、Telegram） | B 全部，再加上人的節點、注意力 ext、tg 的 Windows 版；`aos-me` 要改成 Windows 可跑；Windows 要另有一條不經 WSL 的模型路 | 同 B，還要 Windows 自起與看門 |

## 切換點與回退

- **A**：網頁是加上去的，aos-me 照用，兩邊寫同一份狀態。他改用網頁的那天就是切換點；先只讀、跟 aos-me 對照幾天再開放操作。回退就是停掉網頁 proc，不搬狀態，也不改地址。
- **B／C（要做時）**：同一時間只能有一個 `user` 地址活著。挑執事離開的時段把 356 KB 狀態抄過去，WSL 那棵**停掉不刪**，把其他 agent 寄信的地址改到 Windows。回退就是停 Windows 那棵、起回 WSL 那棵，把這段期間 Windows 收到的信抄回來。

## 睡眠、斷網的風險

- **電腦睡眠或 17:00 關機**：哪種做法都一樣，兩邊一起停，他離開電腦就找不到。要在外面收到，只能靠 Telegram 或家機。
- **醒來或 WSL 重啟之後**：現在沒有東西會自動把樹和網頁叫起來，網頁看起來還在，後面其實是死的。A 要做「連不上就明白顯示」；B／C 還多一層：Windows 的 agent 沒了 WSL 就沒有模型，寄到 WSL 的信卡在轉信夾。
- **斷網**：llm-proxy 走同一台電腦，不受影響；模型的上游和 Telegram 斷，哪種做法都一樣。

## 要他裁的

**W1. 搬到 Windows 是要什麼**
- **在 Windows 有個好用的面，線留 WSL（推薦，fable、astra 都推）**：做 A，量最小，不碰 Windows 樹和版本。
- 不再用 WSL，整條線搬到 Windows：做 C，要先升版，還要補 Windows 自起、看門和不經 WSL 的模型路，好幾天的事。
- 關機後還要找得到他：這要交給家機或 Telegram，不是這次搬家，另開一題。
- 先不動：等 Windows 那邊穩一陣子再說。

**W2. Telegram 要不要上線，當他離開電腦時的通道**
- **這次不綁，另開一題（推薦）**：現在本來就沒在跑；跑在公司這台的話，17:00 關機後一樣收不到。
- 在 WSL 上線：程式現成，接到現在的執事要再改。
- 搬到 Windows 上線：tg 要先改 Windows 版，不建議。

**W3. 開機（登入）要不要自動把樹起來**（12-21 說等第一隻 Windows agent 跑起來再說；現在已經跑起來了）
- **只自動起 WSL 這棵（推薦）**：A 只靠它。
- 兩邊都自動起：Windows 那棵也起，給 opus、wca 用；要 comp-wsl 做。
- 都不自動：照現在手動起，睡醒後網頁會是死的。

## 他的話

- 12-18「搞不好以後user和執事這條線，會被我移動到windows這邊」
- 12-17「windows這塊以後應該就直接用網頁了...初期的粗糙想法啦。」
- 12-22 選「user 搬到 Windows 的調查」
