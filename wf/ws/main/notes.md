家機 `main`（main/main，家機工作室負責人）的筆記：他＝董事長；壓縮或重起後先讀「現在」，再照目錄去分檔找。

← [地盤](README.md)

## 現在（12-13 22:12 寫；他 22:30 推完就關機睡覺）

- **12-13 22:30 推了 aos（只 aos），之後他關機。** 12-14 他在公司 WSL（那邊是 cmain／calt，筆記在 `wf/ws/cmain/`、`wf/ws/calt/`），家機可能整天沒開。
- **家機開機後先做**：`aos9-up` → 讀 log（每個 kernel up、成員 running）→ 巡查 `janitor-loop` → `tg serve` → LiteLLM（指令在 01「常駐行程」）→ fuse 掛載：`python3 proto9/tool/p9ft/p9ft --root ~/aos9/mnt/root --view tree ~/aos9/mnt/agents`（環境 `P9FT_MNT=~/aos9/mnt/agents`；12-13 是這樣起的，他要長期掛著）。暫存 `/tmp` 的 scratchpad 會清掉，`~/aos9/scratch` 還在。
- **活樹**：`home -> home-20261213`（`24dc9fcc0c`），`home-backup`＝`7d03279e3f`。`~/aos9` 底下 `conf`、`home*`、`mnt`、`persist`、`run`（main alt user）、`scratch`。換版紀錄 `~/aos9/persist/company/switch/`（12-14 起換版工具改放 `/tmp/aos9-switch/`，重開機就清掉；舊的下次換版時工具自己搬過去，第 659、660 段）。
- **做到一半（第 606 段「去補那兩個缺口」）**：計畫第三版審過；實作 12-13 22:20 交了（它自己跑十套測試全過），**還沒品管、沒進 repo、沒上活樹**，下一步見 02 `sleep-wake`。
- **等他說**：工位亂套（第 609、610 段，見 02b `desks-mess`）；今晚沒搬。
- **他 12-13 晚說的、還有效的**：公司明天的行程是 root kernel、llm kernel、其他幾個 kernel（第 611 段；`wf/ws/cmain/README.md` 有一節，品管在假家目錄重跑過，真的 WSL 沒人跑過）；公司制度他從零另建（第 613 段，家裡的手冊、帽子不套過去）；「給我挑」消耗注意力、審查部門（第 585 段，**他的概念，不替他寫成條文**）；公司會長大、估一千人（第 595 段）；工位照 wf 拆檔方式整理、每天 tidy（第 593 段）。
- **蟲子的比喻**（第 526、535 段）他 12-13 22:00 又問：agent 的角有哪些（第 614 段，我給了表）、兩條蟲子與 `~/aos9` 的結構（第 616 段，在 alt 畫面問的，alt 答了，信 587）。alt 的讀法：root kernel＝讓整台變成真的一條蟲子。`agent emit` 能用（第 615 段）；**問介面用法不要打 `--help`**，不帶參數才會印用法。
- **做事的方法**：先擬計畫（窗口自己擬）→ 有新名字先請 haiku 只看名字猜 → 派沒參與的照審查帽 `handbook/hats/review.md` 審 → 才做；新名字審過就用，回他時放最上面一行。照表操課的活派出去只看結論；別人交的東西只取結論；原話攢幾句一個指令記完。
- **回他**：他問話先用文字答，記原話與改筆記放回答之後；調查回來報結果與我的整理，不是報檔案在哪；最上面先寫「要你定的」（沒有就寫沒有）；問狀況 500 字內；不丟題目給他挑；**寫時間前先 `date`**（12-13 晚憑感覺寫錯四次）。這個畫面 effort 是 max。
- 原話記到第 622 段，下一段 623。第 618～622 段：他在 alt 畫面一路問各層現況（aoslua、界面、kernel／proc、aos req／which、iface-check、namespace、bwrap、agent、fsm、eca；信 594～600，alt 答了）。第 617 段：他以後基本上都從 `~/aos9/mnt` 那棵樹去訪問 agent（在 alt 畫面說的，信 593；掛載現在不跟 `aos9-up`、要手動重掛）。
- 沒做的小事：`03-學到的.json` 9 KB 要拆；12-13 的每日 tidy 沒做；`wf/ws/cmain/` 三個檔略超 8 KB（alt 說回家後拆）；alt 這條 kernel 的 `repo-aos` 是從 `conf/main/repo-aos` 起的（`conf/alt/` 沒有這個範本，不影響執行，整理排法時一起看）。

## 目錄

| 檔 | 放什麼 |
|---|---|
| [notes/01-怎麼做事.md](notes/01-怎麼做事.md) | 每次都照做的流程與指令：記原話、交件、派子 agent、換版、常駐行程、寄信與聯絡他、回覆格式、界線 |
| [notes/02-還開著的事.json](notes/02-還開著的事.json) | 我自己要做、還沒結束的事（在哪、下一步） |
| [notes/02b-等別人的.json](notes/02b-等別人的.json) | 等 alt、等他、等別人的事。**問過他而他沒回的題不列在這裡**（不追問；頁與題目的位置在 04） |
| [notes/03-學到的.json](notes/03-學到的.json) | 工具的坑、這台機器的坑、他糾正過的做法 |
| [notes/04-東西在哪.json](notes/04-東西在哪.json) | 各 agent 的根、公司的檔、任務夾、工具、網頁連結、紀錄檔 |
| [notes/log/](notes/log/) | 每天的經過，一天一檔（`2026-12-13.md` 起） |

## 怎麼維護

- 「現在」只寫當下，20 行內；過去的事搬到 `notes/log/當天.md` 或直接刪。
- 做完、被取代的事從 `02` 刪掉；每個檔超過 8 KB 就拆（照 `wf/STRUCTURE` 的拆檔做法）；清單類用 json。
- 每天收工時整理一次（他第 593 段：「定期走重構,拆檔,tidy(清掉過去的東西)」）。

更早的筆記在 git：`git show 3a3de2ba1:wf/ws/main/notes.md`
