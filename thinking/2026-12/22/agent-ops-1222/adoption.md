agent-ops-1222 的採納表：第二輪的分歧怎麼定（D1～D13），合稿檢查（astra、argon）與 Argon 審計畫，每一點收不收、改在哪。

# 採納表

← [README](README.md)｜設計 [design.md](design.md)｜計畫 [plan.md](plan.md)

## 第二輪分歧（opus 計票，細節 [work/round3-brief.md](work/round3-brief.md)）

| 點 | 定案 | 依據 |
|---|---|---|
| P1 做到哪 | 狀態檔一行 `round:`；自報進度另做選用 ext、往後 | fable、astra 兩票；argon 的 `step.json` 拿掉（一個地方就好） |
| P2 誰等誰 | 不從 `from` 畫等待線；收件方那列寫 `held` | 三方一致：`from` 可有可無、未驗證 |
| P3 該起什麼 | 選用的政策檔，沒列就不碰；`on-failure`／`always` | 三方一致；systemd 一個服務一個設定 |
| P4 卡住 | 列了的、不回應的要重起，用條件式 kill；付費中的一輪不殺、超時只通知 | 他的原話「卡住或掛掉的自動偵測、重起」；astra 的競態顧慮用 `--if-since` 解 |
| P5 狀態 | 政策檔旁一個小 JSON，`flock`；一次一輪 | 兩票；`--interval` 往後 |
| P6 通知 | 由政策寫目的地；預設給誰留給他（U1） | 沒有前例可定 |
| P7 fork 機制 | `exec --stopped --like`；欄位表歸 agent lib | 三方收斂 |
| P8 母體在跑 | 只在沒有工作中的輪、收件匣空時能分；不暫停、不截斷 | astra：截斷不一定是前綴 |
| P9 細節 | `n` 保留、提醒不寫進對話、`--to-source` 往後、cwd 跟母體 | 三方收斂 |
| P10 問他的 | 通知誰、先顧哪些、指令名字 | 其餘有前例：fork 帶整段對話與工具（他的「連同它學到的」、`fork(2)`） |

## 合稿檢查：16 點全收（[work/round3-fixes.md](work/round3-fixes.md)）

| 來源 | 點 | 改在 design.md |
|---|---|---|
| fable 異議、astra 5 | 不回應要重起前，重讀狀態，期限內不殺 | §4 `unresponsive` |
| astra 4 | `left` 只給沒在跑的 | §4 |
| astra 2、argon 1 | kill 比請求久：先記 `pending`，kill 給 30 秒，下一輪補完；新增事實 `ran` | §2、§4 |
| astra 3 | 條件式 start：`start --if-since` | §2、§4 |
| astra 6 | 放棄後鎖住：**照前例定**（systemd、supervisord）到有人手動起；不採自動解除 | §4 |
| astra 7 | 注意力的 `notify` 看了就結束，改用會等回覆的 `ask`，修好就 `rm` | §4 |
| astra 1、argon 5 | 暫存中的子 agent 不可被起；id 長度上限 | §5 |
| argon 4 | `--cwd` 放進 kernel 那一呼叫 | §5 |
| argon 3 | 對話裡的圖片要一起複製、路徑改寫 | §5 |
| astra 8、argon 2 | eca 不吃對話摘要：摘要另存，第一輪新對話時附上 | §5 |
| argon 6 | 「你是分出來的」提醒由同一個函式產生 | §5 |
| argon 7 | `round:` 不含 compact，沿用既有的 `compacting:` | §2、§4 |
| argon 8 | 計時器只複製定義、一次性的丟掉、下次時間在子 agent 起來時算 | §5 |

## Argon 審計畫：8 點、提案 4 點，全收

| 點 | 處理 |
|---|---|
| 1 安裝清單 | 新指令加進 `install/install-bin`（與 `install-copy`） |
| 2 測試放法 | `test/misc/p-*.sh`、kernel 的放 `spec/proc/kernel/test/` |
| 3 檔名與函式名 | 照程式改（`kerncalls.py` 的 `c_kill`、`kernreg.py`、`agentround.py` 的 `take`、`timerproc` 的 `load`…） |
| 4 漏了 `compacting:`、eca 用量 | 第 4、6 步加回；第 1 步讀 `eca/usage.jsonl` 與完整收件匣 |
| 5 第 6 步測試太慢 | 時間參數進政策檔（`timing`），測試用短值 |
| 6 標記檔讓 kernel 懂 agent | 改成 kernel 通用的 `exec --staging`，`rename` 時解除；design §5 已改 |
| 7 摘要寫進 save.json 會被蓋 | 改放 `eca/fork-recap.txt`；design §5 已改 |
| 8 計畫自創的 `no_answer`、`--full` | 拿掉 |
| 提案 1 | 指令放 `lib/`，與 `aos-boot` 同處 |
| 提案 2 | 第 7 步拆 7a（fsm）、7b（eca） |
| 提案 3 | 同第 5 點 |
| 提案 4 | 每步同時改對應的 README／index |

## 他的裁決（12-22，在 alt 畫面，窗口轉來）

| 題 | 他選 | 影響 |
|---|---|---|
| U1 修不好先告訴誰 | 先寄給窗口（非推薦） | 他的樹的政策檔用 `{"mail": 窗口}`；窗口試修、修不好才問他；注意力那種寫法留著給別人用；design §4、§8 |
| U2 先顧哪些 | 只顧服務：llm-proxy、llm-local、eca-kernel、peer、chores、user（推薦） | 第 5 步後窗口照這份寫政策檔 |
| U3 名字 | `aos-top`、`aos-watch`、`aos-fork`（推薦） | 計畫不變 |
