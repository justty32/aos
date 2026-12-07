# proto8 llm kernel（kernel_llm）蒐集：它怎麼做、哪裡好用、哪裡出過事，給 proto9 擬 llm kernel 規範參考（只讀蒐集，12-07）

出處縮寫：`K`＝proto8/py/tools/aos/kernel_llm；`D1`＝K/docs/01-用法.md；`D2`＝K/docs/02-token-回報與額度.md；`D4`＝K/docs/04-已知限制.md；`T`＝proto8/thinking。金鑰只寫位置與變數名，沒碰任何值。

## 1. 一句話看全貌

- proto8 的 llm kernel 不是一個常駐程式，是「一輪一次、做完就退」的 Python 工具，由 loop（interval 300ms）反覆叫它，掛在一台 llm daemon 底下（K/README.md:3、:12）。
- agent 不直接打模型：把請求寫成一封信丟進 `$AOS_LLM_KERNEL/requests/new/`，kernel 排隊後請 daemon 把每封掛成一個 proc（`llm_<信名>`）去打端點，下一輪收結果、寄回信（D2:9-21）。
- 這跟 proto9 的「llm 是一支 .sock proc」不同：proto8 是信箱＋輪詢，沒有連線。

## 2. 目錄結構與子指令

| 檔 | 工作 | 出處 |
|---|---|---|
| `_entry` | help、參數、讀設定、呼叫 kernel 骨架 `round.run` | K/README.md:18 |
| `llm_rules.py`（588 行） | 收成品、看信、排序用的 row／rank、放不放、掛去跑、回信、記帳順序、hook | README.md:19 |
| `packs.py` | 讀 kernel.json、能力包、窗 `endpoints.json` | README.md:20 |
| `order.py` | priority／deadline／aging／排序／後端黏著、窗 `queue.json` | README.md:21 |
| `slots.py` | 總格、high 保留格、包格、後端格 | README.md:22；slots.py:1-60 |
| `budget.py`（341 行） | 總額／每包／每寄件人額度、`used.json` | README.md:23 |
| `ledger.py` | 逐封帳 `ledger.jsonl` | README.md:24 |
| `session.py` | session_key 的值 | session.py:1-22 |
| `../kernel/runner.py` | 通用：掛 proc、看表、逾時、重掛一次（不是問腦專用） | README.md:25 |

- kernel 本身只有一個位置參數（kernel.json）加一個旗標 `--enable-counters`；沒有子指令（D1:9）。
- 「子指令」在寄信端：C++ 的 `aos-llm send|recv|ask|regret|ls`（proto8/cpp/aos-llm/README.md:5；docs/01-用法等.md:6-10）。
  - `send`：非同步，必給 `--reply-to BOX`，印信名。`recv BOX 信名`：沒到退 10。
  - `ask`：同步，寄了每 20ms 輪詢回信信箱，Ctrl-C 會撤信。
  - `regret`：信還在 new/ 就抽回。`ls [--json] [--kernel NAME|PATH]`：列能力包與整台格數。
- 11-18 調查過「aos-llm 還要不要」：結論推薦「Python 函式庫＋同名薄指令」；使用者當時沒在檔裡留下裁決（T/2026-11/18/aos-llm-去留調查/README.md:5-9、:21-27）。我沒找到後續施工紀錄，proto8 仍是 C++。

## 3. 怎麼起

- `aos-exec <K 資料夾> [--enable-counters] kernel.json`，要有 `AOS_STACK`、`AOS_DAEMON`（README.md:12；D1:31-32）。
- 範本 `proto8/templates/kernels/llm-kernel/`（`_entry`、`daemon.json`、`kernel.json`、`interfaces.json`、`kernel_hookeds.json`、`endpoints/litellm`）；`llm-team` 是第二層範本（templates/kernels/llm-team/README.md:1）。
- `cp -r $AOS_HOME/templates/kernels/llm-kernel llms/def; aos-exec --stack stacks/llm def`；關：`aos-daemon-ctl -d stacks/llm shutdown`（knowledge/aos/cli/parts/llm_kernel.md:5-9）。
- 起 llm daemon 的殼若有 `AOS_KERNEL` 必須 `unset`，否則問腦 proc 被寄到別台（D4:12；D1:34）。
- agent 找它：環境變數 `AOS_LLM_KERNEL`＝kernel 的 stack；沒設，agent 在第一次問腦就 `LlmKernelMissing` 停下（knowledge/aos/errors/common.md:9；knowledge/aos/kernel.md:17）。

## 4. 對外呼叫介面（agent 怎麼問一次模型）

信 `letter.json` 的 body（D1:50）：

```json
{"endpoint":"<包代號>", "reasoning_effort":"high", "request":{"messages":[...],"tools":[...]}, "priority":"high"}
```

| 鍵 | 規則 | 出處 |
|---|---|---|
| `endpoint` | 只能寫包代號；沒寫用 kernel.json 預設；都沒＝`EndpointMissing`；表裡沒有＝`EndpointUnknown` | D1:52 |
| `request` | OpenAI chat completions 形狀；`messages` 必有；`stream:true`＝`RequestBad`（串流不做） | D1:51 |
| `request` 撞到包釘死的（`fixed` 的 key、或包有 `model` 時的 `model`） | `RequestBad`「換參數、換模型＝換代號」，不默默蓋掉 | D1:25、:51 |
| `priority` | `low/normal/high`、數字、或 `{level, deadline}`；deadline 要帶時區 ISO 或 epoch 秒 | D1:54 |
| `reasoning_effort` | 跟 `endpoint` 並排，給 kernel 看，不是 request 裡的同名參數 | D1:53 |
| 信封 | `sender`、`sent_at`、`reply_to`（回信信箱）；`sender` 由 `aos::stack_identity()` 填＝`$AOS_STACK` | D1:49；D2:50 |

- 回信：成功 `{"message", "usage"?, "model"?}`；失敗 `{"error":{"code","msg", ...}}`（D1:58）。
- 錯誤物件可帶 `retry:true`、`status`、`retry_after_s`、`tries`（knowledge/aos/brain.md 的 Brain error codes 段；D1:63）。
- `BudgetMissing` 另帶 `scope`（total／endpoint／sender）、`window`、`since`、`resets_at`、`limit`、`max`（D2:48）。
- 回信代號全表見 D1:62（`LetterBad RequestBad EndpointMissing EndpointUnknown DirectiveBad CfgBad DeadlineBad BudgetMissing LaunchFailed EndpointFailed ReplyBad HookRejected`）。
- 信處理完整封刪掉，不留請求原文（使用者 11-04「舊信根本不用留，就是刪」；D2:21；D4:13）。

## 5. slot／排隊／stopped slot

| 項目 | 做法 | 出處 |
|---|---|---|
| 總格 `slots` | 同時「在飛」幾封（掛出去還沒收的），跨輪計數；沒寫＝1 | D1:11 |
| `reserved.high` | 留 N 格給宣告 level 達 high 的信；只看宣告級數，不含 aging；N 須小於 slots | D1:12 |
| 包格（pack `slots`） | 到頂就跳過這封看下一封（不停整列）；只擋新掛的 | D2:71；D4:23 |
| 後端格 `backends` | `{"lmstudio":{"slots":1,"max_packs":1}}`，同一個後端一次一個模型；只在本台有效 | D1:64-66；D4:27 |
| 排序 | 級數（含 aging）→ deadline → 同後端黏著 → 包的 speed → 等得久 → 先寄 | README.md:34；D2:62 |
| aging | 每等 `aging_cycles`（預設 3）格升一級，不封頂，不會餓死 | D1:13 |
| 搶位 | 不做（殺掉在飛的低級信＝錢已花） | D2:65；D4:21 |
| 等多久 | 排隊時間算在 `timeout_ms`；deadline 過了回 `DeadlineBad`；kernel.json 的 `timeout_ms` 逾時由 daemon 整群收 | D1:28；D2:61 |
| 被收掉／死在半路 | 重掛一次；第二次還沒結果＝`EndpointFailed` | D2:17 |
| stopped slot | 有人對 `llm_<信名>` 下 stop：kernel 記 `stopped_seen_at`，停滿 300 秒（代定）回 `EndpointFailed` 並放格；`pause` 沒有兜底 | D4:10；tests/test_stopped_slot.py |
| 寄件人走了 | 信裡 `sender.flock` 沒人鎖＝人不在，不跑、刪掉；沒有 flock 的信（send 寄的）照跑 | D1:47-48 |

## 6. session key、effort、retry、nesting

- **session_key**（包的選填鍵）：寫了，kernel 在每封 request 頂層加一個固定值（寄件人 stack 路徑的 sha256 前 32 字）。用在 LiteLLM 的 chatgpt 後端，讓同一隻 agent 的對話接回同一份提示快取（D1:22；session.py）。
  - 實測：不加每輪快取 0，加了第 2 輪起約 99% 命中，4 輪沒中快取的 token 少 74%（T/2026-11/21/session-key-實測-1121.md:1、:21-30）。預設關。
- **reasoning_effort**（11-21）：包列 `reasoning_efforts`（陣列或 `"forward"`，可用 `$ref` 共用清單）；收＝進 `request.json` 頂層，不收＝`RequestBad`，沒列＝忽略；收下的程度記進 ledger（D1:22、:53；T/2026-11/21/llm-effort-1121.md:7-14）。
  - 使用者原話：「或是llm kernel要接受的請求中，允許添加思考程度這個key，然後具體的則由llm kernel處理」「走乙吧」；原案甲（每個程度一包 `sol-high`）沒做完就停。
- **retry 旗標**：kernel 自己產生的掛載失敗、重掛兩次仍沒結果、停太久、逾時、非 0 且看不懂的輸出，錯誤物件帶 `retry:true`；拒絕類（`WriteFailed`、額度、`RequestBad`）不帶；端點函數送來的合格錯誤原樣轉交（D1:63；tests/test_retry_flag.py）。agent-fsm 見 `retry:true` 就冷卻後原請求再送、不設次數上限（knowledge brain.md）。
- **nesting（隊 kernel、llm-team）**：一封信走兩層。上層的包用 `llm_forward` 把信轉給下層 kernel（包寫 `to`、`kernel`）；上層 ledger 以 `child.kernel/child.letter` 指到下層帳，回信拿掉 `child`；合格錯誤原樣穿過、不再包一層；usage 各層都記、加總只加一層（全鏈只加葉子行）；`reasoning_efforts:"forward"` 交給下層查（D1:56-57；templates/kernels/docs/01-llm-kernel.md:71-77；T/2026-11/07/kernel-nest/README.md:9-14、:197）。使用者說的「專精此道的kernel」＝同一台隊 kernel 可把不同包轉給不同下層。
- **hooks**（`kernel_hookeds.json`，由 `interfaces.json` 的 `hookeds` 指）：`before_verdict`（驗信前，可改 body）、`after_verdict`（pass/refuse/queue 可改）、`before_reply`（只有跑過的信，寄回前）。退 10＝擋；擋的訊息可寫 `BudgetMissing`＋`resets_at` 叫寄件人晚點再試（K/README.md「hooks」；D1「hooks」；tests/test_hooks.py、test_hook_retry_later.py）。

## 7. backends 與模型名怎麼列

- 一組 endpoints＝「代號 → 一個能力包」（使用者 11-05：「把endpoint打包成smart-high, stupid-fast, ...這類，並且附上各種屬性(各種temperature也固定)」；D1:15）。
- 包的形狀：`url`、`model`、`exec`、`fixed`、`slots`、`budget`、`speed(fast/normal/slow)`、`cost`、`context`、`summary`、`backend`、`session_key`、`reasoning_efforts`、`api(chat/responses)`、`connect_timeout_s/read_timeout_s`（D1:16-23；knowledge llm_kernel.md:15）。
- kernel 只看 `exec slots budget speed backend` 等，其餘原樣交端點函數；`cost/context/summary` 只進窗檔（D1:22-23）。
- 後端：LiteLLM proxy（`localhost:4000/v1`，包的 exec 指 `endpoints/litellm`）、LM Studio（`localhost:1234/v1`，backend `lmstudio`）、假腦 `llm_fake`（帶劇本 `script`，demo 零成本）（templates/kernels/llm-kernel/kernel.json:2-45）。
- 範本包名：`smart-high judge stupid-fast luna terra sol astra fake fake-demo-*`；模型名是 LiteLLM 的別名（如 `chatgpt-gpt-6.1-sol`）。
- 模型名怎麼列給人與 agent：kernel 每輪把包屬性表寫成窗 `$AOS_STACK/endpoints.json`（不含 url／fixed／exec／budget），`slots.json` 寫整台格數；`aos-llm ls` 讀這兩個窗印出（D1:41-42）。
- 不降級、不替人換包：包額度到頂回 `BudgetMissing`，叫寄件人自己換代號（D2:69；T/2026-11/05/feat-proto/README.md:47，使用者選「不降級，回 BudgetMissing (Recommended)」）。

## 8. ledger／budget

**ledger.jsonl**（本層 stack，追加；只有掛過的信才記，錯誤也記）欄位順序（D2:30-43）：

| 欄位 | 內容 |
|---|---|
| `id` `endpoint` `sender` `model` | 信名、包代號、寄件人、回覆的 model（缺＝null） |
| `seen_at` `mounted_at` `finished_at` `elapsed_ms` | 時間（epoch 秒、毫秒）；`seen_at` 是排隊起點，重掛保留第一次 |
| `usage` `code` `child` `switched` | 回覆原樣；成功＝null／失敗＝error.code；下層指標；後端換包第一封為 true |
| `reasoning_effort` | 收下的程度（D1:53） |

- 不輪替、不存請求原文；寫失敗只印 warning，不擋回信。讀者跳壞行、以 `id` 去重（D2:45）。
- 使用者 11-07 裁定 ledger 留（D1:43）。

**額度 budget**（kernel.json，選填）：`max_calls`、`max_tokens`、`window`（hour／day／all，預設 day，本地時間整點／午夜）、`spent`（refuse 預設＝回 `BudgetMissing`；wait＝留在 new/ 等下一窗）（D2:47-48）。三層同一個窗與判法：

| 層 | 寫在 | 計數在 `used.json` |
|---|---|---|
| 整台 | `budget` | `counter_calls/tokens`、`counter_all_*` |
| 每包 | 包的 `budget`（不可寫 window/spent） | `packs.<代號>` |
| 每寄件人 | `budget.senders.<寄件人>` | `senders.<寄件人>`（key 是相對 stack 路徑） |

- 判法：已用＋在飛＋這次新掛 ≥ `max_calls`，或 `counter_tokens` ≥ `max_tokens`；token 回信才知道，所以最多超過「在飛那幾封的量」（D2:54；D4:6）。
- 用量從回信 `usage.total_tokens`（無則 prompt＋completion）取；沒有 usage 只算次數；端點函數必須照實寫（D2:27；D4:5）。
- 算一次的條件：掛出去過（`proc.json` 在）。`LetterBad`、`RequestBad`、`BudgetMissing`、第一次就寄不出去的不算；`EndpointFailed`、`ReplyBad` 算（D2:46）。
- **used recount**：`used.json` 壞了不從 0 算（那等於額度歸零繼續花錢），改名 `used.json.bad-<時刻>`、從 `ledger.jsonl` 重算，新檔帶 `recounted` 欄；ledger 也沒有才 `UsedBad`（D2:53；tests/test_used_recount.py）。
- 寄件人 kernel 不驗：寫得到信箱的人能冒用別人的名字（使用者 10-15「濫用：先信任」；D2:51；D4:17-19）。要真擋＝照 Linux 權限分帳號、分信箱。

## 9. two machines（搬家）

- 掛信單子裡的路徑不寫死絕對路徑：argv 寫成 `{"$env":"AOS_DAEMON","$path":相對 stack}`，跑的那刻才拼回，整棵樹 `cp -a` 到別台也能跑；重掛照當下 kernel.json 重算（D1:14；tests/test_two_machines.py）。
- `budget.senders` 的 key 不是資料夾時印 warning；`BudgetMissing` 訊息點出是哪個 key（tests/test_two_machines.py:1）。
- 回信 `reply_to` 存相對 kernel 信箱根：只搬 llm kernel、不搬寄信那台，在飛的回信寄不到（D4:11）。
- 寄件人帳跟著「相對 kernel stack 的路徑」走：整包搬、相對位置沒變＝同一本帳（D4:20）。

## 10. 金鑰在哪、誰讀得到（只寫位置與變數名）

| 項目 | 位置／名字 |
|---|---|
| 變數名 | `LITELLM_KEY`（範本）；寫在端點小定義 `endpoints/litellm/_entry` 的 `--key-env LITELLM_KEY`（templates/kernels/llm-kernel/endpoints/litellm/_entry:2-3） |
| 值從哪來 | 起 llm daemon 的 root 殼 export；daemon 子項繼承；小定義的 `.env` 不寫值（D1:24、:35） |
| 誰讀 | 只有 `llm_http`（端點小 proc）從自己的環境讀；kernel 不讀、不寫、不轉交；不進 `request.json`、不進信、不進 kernel.json（D1:24；D2:12、:21；D4:16） |
| 沒設 | 不帶 Authorization 照打；要金鑰的端點回 401／403＝`EndpointFailed`，訊息說變數沒設（py/tools/base/llm_http/_entry:25-26；D4:16） |
| 禁止 | `endpoint.key` 直接寫在包裡會被拒：`ArgumentsBad`（llm_http/_entry:82） |
| sandbox | 預設不傳 API 金鑰；要用須在 sandbox `env` 陣列明列名字（knowledge/aos/cli/sandbox.md:25；D1:35） |
| 實機 | 這台 llm 定義在 `~/aos-home/llm`（內含 `kernel.json`、`endpoints/`、`kernel_hookeds.json`、`daemon.json`、`fake_slow` 等；我只看檔名，沒讀內容）；stack 在 `~/aos-home/.stack/procs/llm`（wf/workflows/dev-env/03-換機.md:10、:27） |
| 代價 | 單根樹時金鑰 export 在起根的視窗，會傳到底下每一列（含別棵樹的 agent）（dev-env/03-換機.md:111） |
| 金鑰檔位置 | LiteLLM proxy 的 master key 在使用者 `~/repo/llm_proxy/...` 底下，用 `$(cat ...)` 帶進環境；金鑰不進 repo（dev-env/01-跨機與外部工具.md:27、:38） |

## 11. 其他相關（llm-team、能力包、budget 散在哪）

- **llm-team**＝隊 kernel 範本：用 `llm_forward` 把信轉給並排的另一個 llm kernel（`../llm-kernel`），預設 fake，另有 sol、terra、luna、local；timeout 180000ms 大於主 kernel 的 120000ms；兩層各有自己的 ledger（templates/kernels/llm-team/README.md:1-7；templates/kernels/docs/01-llm-kernel.md:71-77）。
- **能力包（capability packs）**＝上面第 7 節的 endpoint pack，就是「模型 ＋ 釘死參數 ＋ 屬性（速度／價錢／上下文）＋格數＋額度」的一包，代號即能力名（`smart-high`、`stupid-fast`）。proto8 裡「能力包」一詞幾乎都是這個意思，不是工具權限（K/README.md:20；T/2026-11/05/feat-proto/02-endpoint-packs.md）。
- **budget／ledger 在哪**：K/budget.py、K/ledger.py；`$AOS_STACK/used.json`、`$AOS_STACK/ledger.jsonl`；`interfaces.json` 用 `{"aos-ledger":{"file":"ledger.jsonl"}}` 宣告給別人找（T/2026-11/07/kernel-nest/README.md:159）。
- **daemon 層資源份額**（跟 llm 額度不同層）：daemon 表每列 `limits`（`mem_mb cpu_s procs ...`，走 setrlimit），使用者 11-05「偷偷給底下的proc包」（T/2026-11/05/feat-proto/05-資源份額.md:5-11）。
- **llmk2（部門配額樹）**：11-14 使用者提的「llm kernel 上一層」：計劃是一份 `plan.json` 部門樹＋站內樹狀額度＋報表，使用者「都按照推薦」，但「施工等 ok-release 收線後再開」；我沒有找到它已進 K 的證據，程式裡沒有樹狀額度（T/2026-11/14/llmk2-1114.md:9-22）。
- **資源宣告基底（kres）**：11-20 使用者想要請求可帶 `cost` 宣告、kernel 自行細化／粗化；選「給位置和格式，這都是可選的」，只接成 hook 試了一次，未進 K 本體（T/2026-11/20/aos-kres-1120/00-使用者原話.md；08-使用者已答.md:11-27）。
- agent 側（agent-fsm）如何用：`llm.json` 的 `model`＝包代號、`reasoning_effort`；錯誤 `retry:true` 冷卻重送；`brain_notify` 在連續第三次失敗時送 BLOCKED 信（knowledge/aos/brain.md；proto8/py/docs/05-commands/05-aos-llm與eca入口.md:14）。

## 12. 出過的事、抱怨、撤掉的

| 事 | 內容 | 出處 |
|---|---|---|
| 額度帳壞掉全樹卡住 | `used.json` 壞一次，kernel 每輪 `UsedBad`、什麼都不處理，`aos-llm ask` 無逾時一直等。使用者 11-19 選「改成從流水帳重算並在表上報錯」 | T/2026-11/19/aos-base-audit-1119/02-問題清單.md:43-48；D2:53 |
| shutdown 時在途問腦重打 | daemon 收工、醒來重打端點（每封 2 次），帳只記 1 次，額度少算；使用者口徑「風險自擔」 | 同上:113；D4:9 |
| sender 三種寄法填的不一樣 | aos-post 報 ws，aos-llm 報 stack；額度本來照工作區記，同工作區的 agent 共用一格；11-13 線改成 stack（T31／T38） | 同上:102；D2:50 |
| 同服務多 kernel 搶 LM Studio | 兩台 kernel 放同一 LM Studio 包會同時換模型；只做本台互斥，不做跨 kernel 鎖 | D4:27 |
| 掛錯台 | 人殼的 `AOS_KERNEL` 被 llm daemon 繼承，問腦 proc 掛到別台、收不到 | D4:12；dev-env/03-換機.md:109 |
| agent 靜默停掉 | 沒拿到 `AOS_LLM_KERNEL`＝`LlmKernelMissing` 只在 agent 自己的 stderr.txt，`aos-agent ask` 說「它睡著了」，容易看錯 | dev-env/03-換機.md:205 |
| aos-llm 路徑舊了 | `AOS_LLM_KERNEL` 指到舊 `~/aos-home/.llm-stack`（沒人收），agent 一直等 | dev-env/03-換機.md:206 |
| LiteLLM 沒設快取鍵 | 不加 `session_key`，每輪快取 0（11-14 公司機偶中 18%／31%，只是碰巧） | session-key-實測-1121.md:28-29 |
| 撤掉／不做 | `aos-gate` 與 C++ `aos-kernel-llm`（10-24）後來 11-13 改 Python 骨架；`served.jsonl` 改成 `ledger.jsonl`；`AOS_KERNEL_REPORT` 回報通道改成 stdout 的 `usage`；信箱的 `done/` 格拿掉（回完就刪）；kernel.json 的 `mailbox` 鍵拿掉；`next`、`count_daemon` 這包不認 | T/2026-10/24/llm-kernel/01-使用者原文.md:23-40；T/2026-11/05/kernel-daemon/05-衝突與方向題.md:31；D1:34、:43；D2:21 |
| 沒做的 | 搶位、`max_cost`／`max_wait_ms`、包到頂自動降級（fallback）、串流（stream）、跨 kernel 鎖 | D4:21、:27；D1:51 |
| 使用者明講不要 | 「舊信根本不用留，就是刪」；「不降級」；排程盡量簡單（C-56「不為邊緣狀況加機制」「寫什麼就做什麼」） | D4:13；feat-proto/README.md:47；kernel-nest/README.md:198 |

使用者逐字抱怨：找到的「抱怨」很少，多數是裁定；最接近的是 11-23 對 env 傳遞的調整：「應該說，我預期會有兩棵樹，一棵是這台的，在~/aos-home，底下掛著llm kernel。另一棵是repo aos的，啟動的時候會是CLAUDE_CONFIG_DIR=alt AOS_LLM_KERNEL=...」（dev-env/03-換機.md:13、:237）。

## 13. 使用者重點原話（逐字，附檔）

- 「LLM kernel，也就是把brain這塊弄成一個請求，而不是直接打API，請求會被丟到某個地方，由kernel排隊跑」（T/2026-10/24/llm-kernel/01-使用者原文.md）
- 「把endpoint打包成smart-high, stupid-fast, ...這類，並且附上各種屬性(各種temperature也固定)」（T/2026-11/05/feat-proto；D1:15）
- 「讓kernel能根據信件中額外附送的priority之類資訊做排程」（D2:62）
- 「會想要限制特定aos proc所占用的資源。以及daemon/kernel自己本身被限制占用資源，並且會分配份額給proc」（feat-proto/05-資源份額.md:5）
- 「額度帳本壞掉全樹卡住」→「改成從流水帳重算並在表上報錯」（D2:53；11-19 audit）
- 「llm呼叫是一種資源，每個部門有其優先級，也會有需求和額度分配…算是電力部門」（T/2026-11/14/llmk2-1114.md:7）
- 「給位置和格式。當然，這都是可選的，kernel自己可以選擇不給。」（T/2026-11/20/aos-kres-1120/08-使用者已答.md）
- 「走乙吧」（reasoning_effort 放信裡、kernel 查）（llm-effort-1121.md:12）

## 14. 結論：搬什麼、被什麼取代、使用者不要什麼

**值得搬到 proto9（概念，不搬程式）**

| 東西 | 為什麼 |
|---|---|
| 能力包表（代號 → 模型＋釘死參數＋屬性） | 使用者親口要的；agent 只寫代號，換參數＝換代號 |
| 釘死不給信蓋（撞到回 `RequestBad`，不默默蓋掉） | C-56 寫什麼就做什麼 |
| 金鑰只在端點小 proc 的環境（`--key-env NAME`），kernel／信／設定都不碰 | 與 proto9「金鑰只在 llm proc」同向；已驗證無洩漏路徑 |
| 窗檔 `endpoints.json`／`slots.json`＋ `ls` | agent 與人選模型的唯一入口；proto9 可變成 `ls` 回覆 |
| 三層額度（整台／每包／每寄件人）＋ `window`＋ `spent: refuse|wait` ＋ `BudgetMissing` 帶 `scope/window/since/resets_at` | 回的資訊夠 agent 自己決定等或換 |
| ledger 逐封帳、`used.json` 壞了從 ledger 重算 | 帳是事實來源，快取壞可重建；額度不可歸零 |
| 排序：level＋aging＋deadline；high 保留格；包格不到不卡整列 | 實測可用、不餓死 |
| `retry` 旗標與 `retry_after_s`、`tries` | agent 才知道要不要重送 |
| `reasoning_effort` 放在 kernel 看的位置，包列可接受清單 | 使用者選乙 |
| `session_key`（同一寄件人固定值，換提示快取命中） | 實測省 74% |
| 後端互斥（LM Studio 一次一模型） | 本機模型的硬限制（用不用本機模型是 proto9 的事；注意不要叫 ollama／LM Studio） |
| 隊 kernel／`llm_forward`、各層記 usage、加總只加一層 | 只有需要多 llm kernel 時才搬，優先級低 |

**proto9 呼叫格式大概已取代的**

- 信箱三格（tmp/new/cur）、`sender.flock`、`reply_to`、`aos-llm send/recv/ask/regret`、20ms 輪詢：proto9 是 .sock 連線，連線斷了＝寄件人不在，整套存活判斷與撤信可省。
- 「一輪一次、每輪重讀 kernel.json」的 loop 模式與重掛一次、`stopped` 兜底 300 秒、`proc.json`、`procs_added` 掛信：proto9 llm 是常駐 proc，不需要掛信。
- `AOS_LLM_KERNEL`／`AOS_KERNEL`／`AOS_DAEMON` 找法與「掛錯台」事故：proto9 用 .sock 路徑。
- `$ref`／`$env`／`$path` 指示詞解析、`DirectiveBad`：看 proto9 設定格式是否保留。
- `aos-llm` C++ 寄件人身分（stack identity）：proto9 以連線身分（peer）取得，不用信封自填。

**使用者說過不要／不做的**

- 不留請求原文、舊信直接刪。
- 不降級（包額度到頂不替人換包）；不搶位；不做串流；信裡不寫 `max_cost`／`max_wait_ms`。
- 「寄件人先信任、不驗」（10-15）：proto9 若用 .sock 可免費得到身分，這條反而可升級。
- 「不為邊緣狀況加機制」（C-56）。
- 額度視為「事後才知道」：不做預估 token 的預扣，接受超過一點（D4:6）。

**proto9 擬規範要注意的洞**

- 多層額度的「在飛」量要算進去，否則並行時超發；proto8 接受「最多超過在飛量」。
- 帳（ledger）與額度（used）的寫入順序：先記帳再回信；中斷可能少記一次，proto8 也接受（D4:28）。
- 沒做的但可能要：llmk2 部門樹（只規劃）、kres 資源宣告（只試了 hook）、跨 kernel 後端鎖。
- 金鑰注入靠「起 llm 的 root 殼 export」，單根時會傳給整棵樹，這是 proto8 留下的洞；proto9 若 llm proc 自己讀金鑰檔就能避免。
