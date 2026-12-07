這夾是「proto8 整套搬到 proto9，在 12-07 這套介面上還要設計哪些介面」的調查：結論、12 個要設計的介面、建議順序、7 題拍板題、各階段檔。全部是推薦與草稿，沒有一條已定。

# proto8 搬 proto9：還要設計哪些介面（12-07）

題目（使用者原話）：「去幫我調查，關於proto8的整套現有的aos體系，如果想要搬到proto9，在我們這套介面上，還有哪些需要做的。重點在於需要設計哪些介面」

「主檔」＝`proto9/user-advice/20261207-aos呼叫格式.md`，數字是行號；「原型」＝`proto9/experiments/agent-1207/`。

## 結論

1. **一隻 agent 自己的事都定了，原型也做了**：對話、控制、history、llm、tools、hook、goal，run.sh 521 項全過。proto8 的 `aos-agent` 子指令幾乎都有對應。
2. **還缺 12 個介面，P0 有 5 個**：停了再起（I1）、工作夾（I2）、出廠佈局與工具逾時（I3）、`tools call`（I4）、proc 怎麼找到 kernel（I6）。這 5 個不先做，proto8 的檔案工具、subagent、sleep／wake 都搬不過來。
3. **要新開領域的只有 3 個**：`timer`（計時）、`user`（使用者專區）、`llm` 管理面（llm kernel，建議以後再做）。其他都是在 kernel、agent、eca 上加一兩個子指令或旗標。
4. **很多 proto8 功能不用另設計，現有的拼得出來**：
   - compact＝hook＋`history summarize`
   - on_clock＝timer＋`emit`＋hook
   - self_* 工具＝`$AOS_AGENT_SELF agent …`
   - 一包工具＝一個夾，逐支 `tools add`
5. **你每天用的 eca-claude 和 `aos-user send／verify`，proto9 都還沒有原型**。照建議順序要做到第 7 步，才能整個離開 proto8。
6. proto8 的 loop／fsm／idle、procs_requests 信箱、poke、lock、sweeper、`$ref`／`$env`、agent.py 編譯、kits、board、三套沙箱，**建議不搬**。它們是實作零件，或已經被呼叫格式取代。
7. 失敗表示法（`error:` 第一行）可能會換，另一條線在查：[error回報調查-1207](../error回報調查-1207/README.md)。換了只影響草稿裡「失敗怎麼表示」，不影響要設計哪些介面。

## 要設計的介面

以 [04-細化](04-細化.md) 第五節的修正版為準。P0 的第一版條文草稿在 04 第四節。

| 介面 | 領域 | 要回答的問題／大概長怎樣（草樣） | 靠它搬的 proto8 東西 | 大小 | 優先 | 拍板題 |
|---|---|---|---|---|---|---|
| I1 停了再起 | kernel、agent | 停了之後列與本體留不留、怎麼叫起來：`X kernel start <id>`、`ls -l`（id TAB running／stopped TAB target）；kernel 停時，它起的一起停；agent 接著原本體 | sleep／wake／start、procs_state 全表、history 持久、adopt、auto_restart | 中（agent 與 kernel 都要開始存檔） | P0 | 2 |
| I2 工作夾 | agent | 工具的相對路徑從哪算：`X agent ws`、`ws set <絕對路徑>`、`S/agent/ws`；只管自己執行的工具 | `AOS_WS`、全部檔案工具、eca 的專案夾 | 小 | P0 | 4 |
| I3 出廠佈局與工具逾時 | tooldef、佈局 | 出廠工具放哪、一次掛一包、工具逾時誰定：`$AOS_HOME/packs/<包>/<工具>/`、標準實作進 `$AOS_HOME/tool/`、`tools add -t S` | 80 多支工具、packs、kits、install.py、starts | 介面小，工作大（幾十支要改成 tooldef） | P0 | 5 |
| I4 `tools call` | agent | 外面怎麼經 agent 叫它的工具，照樣過檢查與 hook：`X agent tools call <名字>`，參數走 stdin | `aos-tools call`、aos-mcp（eca 要用） | 小 | P0 | — |
| I5 eca 補完 | eca | eca 原始碼怎麼寫、CLI 怎麼接、tools 怎麼交給 CLI：`S/eca/cli`、`aos-mcp <X>`；再加一張「eca 做到哪」的表 | eca-claude、eca-pi、cli.json、tools_sub、screen | 大（沒有原型） | P1（第 1 題選乙就變 P0） | 1 |
| I6 proc 找 kernel | kernel、agent | subagent 該去叫哪個 kernel。乙：agent 本體也合 kernel 規範（三種切法）。甲：多給 env `AOS_PROC_KERNEL` | subagent、fork、agents_ctl、kernel 串鏈 | 甲小、乙中 | P0 | 3 |
| I7 用量與 compact | agent | 用了多少 token、太長怎麼收：llm 回覆加可選 `usage`；加一個用量指令（不能叫 `usage`，會跟 eca peek 撞）；加事件 `llm`；compact 用 hook 拼 | context_wrap、/compact、observed.jsonl | 小 | P1 | — |
| I8 計時 | timer（新） | 到時間叫誰：`T timer add --every S -- <target> <argv…>`、`rm`、`ls`；時刻用 ISO 8601 | aos-clock、clock_register、on_clock、mail_notify | 小 | P1 | 7 |
| I9 使用者專區與信 | user（新）、agent | 問人一題、答案回來、驗真：`U user send／ls／show／answer／verify`；agent 之間用 ask／say 加 `--from` | aos-user、letter.json、mailbox_*、brain_notify | 中 | P1 | 6 |
| I10 llm kernel | llm | 多隻共用模型時的排隊與額度：L 是一支 `.sock` 的 llm，管理面放 `L/llm/` | kernel_llm、能力包、budget／ledger、llm-team | 中 | P2 | 以後再問 |
| I11 誰是什麼 | iface | 一棵樹裡哪隻是 agent：`$AOS_HOME/iface/{proc,kernel,agent,eca,tooldef}`＋`iface-check` | 全景頁、`ctl ls --deep`、`ctl who` | 中 | P1 | 卡在主檔 318（檢查時准做哪些呼叫） |
| I12 hook 補事件與改寫 | agent | 加 `started` 事件；`-r` 改寫參數（隱含 `-b`） | loop after_start、before_tool 改 arguments | 小 | P2 | — |

會動到已定條文的地方：
- I6 甲：主檔 34～35 多一個 env。
- I7：主檔 125 的 llm 回覆多一個可選鍵。
- I12：主檔 147～151 多一種掛法。
- I1：原型現在「停了就從名單拿掉」（洞 11）要改；條文本身沒寫這點。

## 建議順序（一版疊一版）

| 步 | 做什麼 | 做完後能在 proto9 跑的 proto8 用法 |
|---|---|---|
| 0 | 原型先對齊條文：`goal set -m`；`goal remind` 用過工具也照催（第 82 段）；`ctl pause -t`（檔尾 255 AI 擬定，條文 v0.1.1 要補） | 不是新介面，先讓原型等於規範 |
| 1 | I2 工作夾＋I3 佈局與第一批工具（look、change、delete、shell、json、index）＋I4 | 一隻 API 模型的 agent 在專案夾裡讀檔、改檔、跑指令 |
| 2 | I1 停了再起 | 停掉、隔天叫起來接著做；看全表；重開機後對話還在 |
| 3 | I7 用量與 compact | 長對話自己壓縮；有帳 |
| 4 | I6 proc 找 kernel | subagent、fork、派一隊子 agent |
| 5 | I5 eca 補完 | Claude Code 當 agent 的身體，用得到 aos 工具 |
| 6 | I8 計時 | 定時叫醒、定時發事件 |
| 7 | I9 使用者專區與信 | wf 隊伍問使用者、驗過才動手；agent 互相交辦 |
| 8 | I11 誰是什麼 | 全景頁改讀 proto9 的樹 |
| 9 | I10、I12 | 多隻共用額度；改寫參數的 hook |

第 1 題選乙的話，第 5 步提到第 2 步之後。

## 給使用者拍板的題目（一次一題，照順序問；都只是推薦）

**第 1 題：先搬哪一條**
- 甲：先搬 API 模型那條（第 1～4 步），eca 排第 5 步。
- 乙：第 2 步之後先做 eca（要 tmux 和真的 Claude Code），工具與 subagent 往後。
- 丙：兩條同時開兩條線。
- **推薦甲**：eca 也得先有工作夾、`tools call`、停了再起，先做這三樣，eca 就不用回頭改。代價是能離開 proto8 的日子比乙晚。

**第 2 題：停掉的 proc，本體與對話留不留**
- 甲：停了就沒了，從名單拿掉（原型現況）。要接著做，就自己先把 history 存出來，再起一隻新的、用 `history append` 塞回去。
- 乙：停了之後，名單那一列和本體都留著。`kernel start <id>` 用原本體再起，agent 接著原來的 history 與設定。
- 丙：不加 `start`。本體留著，由 `kernel exec` 加一個旗標指定「用這個舊本體起」。
- **推薦乙**：proto8 的 sleep／wake、重開機接續都靠它；選甲的話，agent 自己改過的工具與 hook 一停就沒了。代價是 agent 和 kernel 都要開始存檔，原型現在兩邊都只放在記憶體。

**第 3 題：subagent 去叫哪個 kernel**
- 甲：kernel 起 proc 時多給一個 env（草稿名 `AOS_PROC_KERNEL`，避開 proto8 的 `AOS_KERNEL`）。會動到主檔 34～35；子 agent 跟自己同一層。
- 乙：agent 本體也合 kernel 規範，子 agent 掛在自己底下（`X/kernel/procs/<id>`），自己停了就一起收。
- 丙：規範不定，工具自己想辦法。
- **推薦乙**：父子關係看得到，下屬也不用知道老闆的 kernel 在哪。這就是你 12-06 晚說的「agent當kernel管理agent」（`proto8/thinking/2026-12/06/四合一agent-1206.md` 第 9 行）。代價是要照 kernel 切法條開三種切法，而且照 12-07 規範還沒人試過。

**第 4 題：工作夾放哪一層**
- 甲：放 agent 領域：`X agent ws`、`ws set`、`S/agent/ws`；叫工具時 cwd 就是工作夾。
- 乙：放 kernel 領域：`kernel exec --cwd <絕對路徑>`。要改主檔 246 那句 AI 定的「cwd 就是本體夾」。
- 丙：不設計，工具一律只收絕對路徑。
- **推薦甲**：跟 llm、system 同一個模式（原始碼有預設、跑著能換），不碰 kernel。名字用 `ws` 還是 `cwd` 請你定。走 `.sock` 的工具，甲乙都管不到。

**第 5 題：出廠工具包與標準實作放哪**
- 甲：工具包放 `$AOS_HOME/packs/<包>/<工具>/`；kernel、agent 這些標準實作放 `$AOS_HOME/tool/`。
- 乙：工具包放 `$AOS_HOME/tools/<包>/<工具>/`，kernel、agent 放頂層。
- 丙：全部放進 `$AOS_HOME/tool/`。
- **推薦甲**：
  - 照你 12-06 說的「$AOS_HOME/tool/schema-check之類」（`proto9/spec/iface.md` 第 104 行）。
  - proto8 本來就叫 packs。
  - 乙的 `tools/` 跟現有的 `tool/` 只差一個字，`iface/tools` 又是另一個意思，很容易混。

**第 6 題：使用者專區與 agent 之間的信**
- 甲：專區做成一隻 proc，新開 `user` 領域（send／ls／show／answer／verify），答案用 `agent say` 送回去。agent 之間不另開領域，用 ask／say 加 `--from`。
- 乙：另開 `mail` 領域，每隻 agent 一個信箱，有六種 status。最像 proto8。
- 丙：先不設計，proto8 的 `aos-user` 照用。
- **推薦甲，過渡期用丙**：agent 之間的要求與回答，ask／listen 已經對得上，再開信箱等於第二套投遞。人不是 agent，才需要一個放題目的地方。

**第 7 題：計時放哪**
- 甲：新開 `timer` 領域，一隻 proc 負責 `timer add／rm／ls`，到點就照呼叫格式叫一次。
- 乙：不做，用系統的 cron。
- 丙：做進 agent，加一個內建的定時事件。
- **推薦甲**：agent 要能自己登記「十分鐘後叫我」，也要叫得到 agent 以外的東西。乙在沙箱裡多半用不了；丙會讓每隻 agent 都多一個計時器。

以後再問：llm kernel 現在要不要做。推薦的是「現在不做」，llm 直接打本機 proxy，也就是現況。做到第 9 步再問。

## 建議不搬（或換做法）

全表在 [03-fable方案](03-fable方案.md) 第 3 節。重點：

- aos-loop／fsm／idle：agent 內部怎麼跑，規範不管。
- procs_requests、poke、`ctl.json`：kernel 的 `.sock` 當場就回。
- aos-post 當 IPC 底層、aos-llm send／recv：呼叫格式已經取代；撤回改用 `agent ctl cancel`。
- lock、sweeper：kernel 實作內部的事。
- `$ref`／`$env`：`.aosm` 只指路，不需要。
- agent.py 編譯、kits：`S/agent/` 直接擺檔就好。
- stack 覆蓋層：改本體就是改它自己。
- cooldown：llm 沒問成就回 idle（主檔 127）。
- 兩鐘規則：一律用秒。
- 三套沙箱、kernel 白名單：主檔 316 已決定交給執行環境。
- board、guard、claude／codex 工具、reviewer 換版線、aos-gdb：出廠定義沒掛，或已被別的功能蓋掉。

## 各檔與隊形

| 檔 | 誰寫 | 內容 |
|---|---|---|
| [01-蒐集-daemon-kernel](01-蒐集-daemon-kernel.md) | sonnet | proto8 daemon／kernel／proc／clock／sandbox／llm kernel，約 45 項 |
| [01-蒐集-agent-tools](01-蒐集-agent-tools.md) | sonnet | proto8 agent 模板、stack、80 多支工具、pack、hook、mailbox、eca |
| [01-蒐集-前端與部署](01-蒐集-前端與部署.md) | sonnet | 全景頁、使用者專區、知識庫、install、外部依賴 |
| [01-蒐集-proto9規範](01-蒐集-proto9規範.md) | sonnet | 已定條文到子指令層級、先放著的、AI 加的、13 處新舊並存 |
| [01-蒐集-proto9原型](01-蒐集-proto9原型.md) | sonnet | agent-1207 實作清單、74 個洞、py／cpp／舊實驗現況 |
| [02-匯總](02-匯總.md) | opus（帶隊） | proto8 功能 × proto9 狀態表（A／B／C／X）、15 個候選 |
| [03-fable方案](03-fable方案.md) | fable | 12 個介面（各附草樣）、不搬、順序、7 題 |
| [04-細化](04-細化.md) | opus | 逐條查核 03（21 列）、草樣衝突（21 列）、P0 條文草稿、修正版總表與題目 |

## 證據不足

- 主檔開頭就寫明是 AI 照口述擬的草稿（第 1 行），其中 231～264、289～310 行是「AI 自己加的，可以撤」。I1、I2 踩到的 246 行就在裡面。
- I5（eca）和 I6 乙，照 12-07 規範都沒人試過；quad-1206 用的是舊介面，`run.sh` 現在跑不完。
- 走 `.sock` 的工具拿不到 env 和工作夾（原型洞 43，沒測）。草稿全靠「出廠工具做成自己執行的」來避開，這點沒驗過。
- proto8 的工具沒逐支驗證 stdin 欄位；全景頁、aos-gdb、aos-share 有沒有人在用，沒查到紀錄。
- `proto9/spec/README.md`、`spec/obey.md`、`docs/01` 是 12-07 之前的模型，沒標哪些已經被取代；寫 I1、I3 的條文時會跟它們撞。
- 過渡期會有兩套 `AOS_HOME`：殼現在指 proto8，proto9 要指 `proto9/home`。
- 帶隊者複查 04：
  - 04 第二節第 21 列說「`--kind` 有哪幾種沒查到」，不對。`proto8/knowledge/aos/user_zone.md` 第 15～20 行有列：decide、verify、trial、chore、fyi，03 寫對了。
  - 04 的條文草稿版號還沒排好：I1、I3、I4 都寫 agent v0.1.8，寫成條文前要重排。
