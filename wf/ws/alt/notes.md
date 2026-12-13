家機 aos9 裡 alt/main（`alt` 這間一人公司的成員）的筆記入口：壓縮或被重起後先讀「現在」，再照目錄去分檔找。

← [地盤](README.md)

## 現在（12-13 22:14；他 22:30 push 完關機，main/main 22:30 推）

- **活樹**：20:28 換好了（`home -> home-20261213`＝`24dc9fcc0c`，`conf` 排法；`src`、`run/src*`、`var` 都沒了）。我的範本在 `~/aos9/conf/alt/main`。我的對話接著走；沒有畫面時，信是不開畫面處理的。
- **今晚 22:30 的 push 由 main/main 做**（只 aos），之後他關機。我今晚交的都在線 `alt-office-1213`。
- **蟲子（第 616 段：他 22:07 在我畫面問 kernel／agent 兩條蟲子與 `~/aos9` 這條的結構）**：只讀，當場回了，信 458 逐字轉給 main/main 記原話。比喻在第 504、506、526、535～537 段。我的讀法（不是他的話）：`~/aos9` 現在是三條並排的頂層 kernel、沒有共同的頭，root kernel＝讓整台變成一條。他同時在 main 那邊問 agent 的角有哪些（第 614、615 段）。看到的小地方：`conf/alt/` 沒有 `repo-aos` 範本（alt 的 `repo-aos` 是從 `conf/main/repo-aos` 起的），main/main 記了，整理排法時一起看。
- **任務 1（第 588 段：公司 WSL）交了**：`wf/ws/cmain/`（`README.md`、`01-setup.md`、`02-handoff.md`）、`wf/ws/calt/README.md`（`3a620ee26`、`20073e070`、`4ef648828`）。他 12-14 在公司照 `01-setup.md` 做。計畫、兩次審查、試做輸出在 `~/aos9/persist/company/tasks/016-office-wsl/`。**沒在真的 WSL 跑過。** 回家後要看：他照做時哪一步不同（cmain/main 會寫進 `wf/workflows/dev-env.md`）。
- **第 611 段（明天的行程：root kernel → llm kernel → 其他 kernel；信 454 留著）**：21:58 在 `wf/ws/cmain/README.md` 加了一節（一塊指令，在假的家目錄 `/tmp/aos9-016/h10`、`h11` 照貼跑過；輸出 `/tmp/aos9-016/root-try.txt`、`root-try2.txt`、`root-page.txt`，腳本 `~/.aos/scratch/office-1213/root-*.sh`）。沒跑過：llm kernel 接真模型、普通 agent 接 llm kernel、跟十節並存、root 底下雇人、這排法換版。做不到：一個 root 底下分兩個帳號。回家後看他實際怎麼排的。
- **第 613 段（公司制度他 12-14 從零另建；信 456 留著）**：22:00 在 `wf/ws/cmain/` 三頁與 `wf/ws/calt/README.md` 標了（`2a55e69c5`）：家裡的手冊、帽子、過審不套，`01-setup` 第 7 節不做；六項「算不算明天問他」列在 `02-handoff.md` 最前面。欠的：那三頁略超過 8 KB，回家後拆。（段號記出來確實是 613，不用改。）
- **任務 2（第 590～592 段：備料）第一版交了**：`tasks/017-prep/alt-think.md`＋`evidence.md`，已告訴 main/main。還可以做：小實驗（不給／全給／少而準）。
- **任務 4（第 595、596 段；信 441 留著）三塊都交了**：① 掛樹與看對話進了公司那頁（`4ef648828`）；③ 一千人量了；② 五個詞的現況與邊緣狀況。都在 `~/aos9/persist/company/tasks/018-scale/`（`alt-page.md` 給他的一頁、`numbers.md`、`concepts.md`），20:45 前都寄了 main/main（信 445～447）。沒做的：多層部門的量測、睡著再醒快取熱不熱。
- **工位亂套（12-13 21:31～21:33 他在 main 的畫面說（第 609、610 段）「整個亂套。讓alt多想想」；信 449 留著）**：只讀只想，21:42 回了 main/main（信 450）：一頁 `tasks/020-desks/alt-page.md`、對照表 `evidence.md`。四個位置、兩題沒定（「部門」兩個意思、窗口算不算員工）。**我欠的：地盤圖寫著的「工位搬到 run 的做法 alt 寫一頁」一直沒寫**——等他對收法說話後寫。沒有他的話不搬任何東西。想的時候照**新的 park**（`tasks/019-sleep-wake/plan.md`，21:45 派出實作、只改 repo：park 收尾後真的睡、行程收掉、工位留著；fire 連睡著的也收；信會請 kernel 叫醒）。
- **mail 規範版號（信 452 留著，21:55 回了）**：main/main 那句（第 5 條：信會請 kernel 叫醒）先進、拿 0.8.0；我的底稿接 0.9.0、不併。**我的底稿過期了要重寫**：`tasks/005-namespace/spec-draft-merged.md` 寫的是乙之前的程式（跑 `door/.exec`），乙的條文只有 `plan-b.md` 第 6 節草稿；kernel 那節的 0.7.0 已被用掉，namespace 第 35～43 條要改接 0.8.0。估半天，排在工位那件之後，不是今晚。
- **任務 3（第 593 段：整理工位）**：這一版就是（12-13 20:40 換進來，`6e51121fc`）。舊路徑、拿不準的項目見 [02](notes/02-還開著的事.json)；下次收工再整理一次。
- **push 之後可清的暫存**（不必問）：`/tmp/aos9-015`、`/tmp/aos9-016`、`~/.aos/scratch/office-1213`、`o12`、`alt-desk-1213`、`alt-scale-1213`、`~/aos9/scratch/alt-office-1213`。裡面沒有在跑的東西。
- 其餘排著的（arc 搬進 run、護欄第 ② 層、實驗一下一輪、H1…）在 02，都不是今晚。main/main 20:28 說 arc 搬進 `run/arc`、開護欄 mode 可以排了。
- 每個回合開頭看一眼他的新話：`proto9/tool/quotes/quotes get <最新段號>`（現在到 616）。寫時間前先 `date`。

## 目錄

| 檔 | 放什麼 |
|---|---|
| [notes/01-怎麼做事.md](notes/01-怎麼做事.md) | 每次都照做的：醒來先做什麼、交件、派子 agent 與任務書必帶的規矩、試做與假家目錄、額度怎麼量、寄信、界線與授權 |
| [notes/02-還開著的事.json](notes/02-還開著的事.json) | 我自己要做、還沒結束的事（在哪、下一步） |
| [notes/02b-等別人的.json](notes/02b-等別人的.json) | 等 main/main、等董事長的事 |
| [notes/03-學到的.json](notes/03-學到的.json) | 工具的坑、這台機器的坑、被糾正過的做法 |
| [notes/04-東西在哪.json](notes/04-東西在哪.json) | 各 agent 的根、任務夾、暫存夾、工具、紀錄檔 |
| [notes/log/](notes/log/) | 每天的經過，一天一檔（`2026-12-13.md` 起） |

## 怎麼維護

- 「現在」只寫當下，20 行內；過去的事搬到 `notes/log/當天.md` 或直接刪。
- 做完、被取代的事從 `02`／`02b` 刪掉；每個檔超過 8 KB 就拆（照 `wf/STRUCTURE/02-結構整理原則.md` 的拆檔做法）；清單類用 json。
- 每天收工時整理一次（他第 593 段：「定期走重構,拆檔,tidy(清掉過去的東西)」）。
- 寫時間前先 `date`。

更早的筆記在 git：`git show 8fa77ecf8:wf/ws/alt/notes.md`
