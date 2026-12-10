符合 agent 規範最少要做到哪些條、eca 在 agent 之上多了什麼、程式裡 eca 怎麼接上、iface-check 怎麼認種類（只記事實）。

← [01-蒐集](01-蒐集.md)（線 p9-wca-1210 第一站；sonnet 隊員蒐集、隊長抽查過）

# 乙：agent 規範與 eca 這個先例（只蒐集事實，唯讀）

出處縮寫：規範檔都在 `proto9/spec/aos/`（下面省略這段路徑）；分件在 `agent/01～05`。程式在 `proto9/experiments/agent-1207/`（下面省略）。「agent N」＝agent.md 的分件條號（agent.md 本身只是入口，條文在分件裡）。

---

## 1. agent 規範最少要做到的（本體必備／擴充可不帶）

### 1.0 規範自己怎麼分必備與擴充
- agent.md 檔頭（入口）「需要」：基礎通用規範、擴充通用規範、proc、kernel、tooldef、hook介面、llm介面、agent・原始碼、timer、mail。README.md:38 同。
- 擴充只有七個（README.md:63～73）：goal、compact、tools-call、llm-self、aos-mcp（agent 的擴充，agent 05 第 61 條列的五個）、as-kernel（X 那一級，不算 agent 擴充）、eca-a2a（eca 的擴充）。
- 「擴充」的判法：擴充通用規範（ext-common.md）第 5 條「列了的才帶、沒列的不帶」；agent・原始碼第 7 條。

### 1.1 一隻東西是 proc（agent 的底，proc.md 與分件）
- 能 `kernel exec <S>` 起成一隻，起來的符合 agent 規範，src 指回 S：agent-src.md 第 1 條。
- 不認得的呼叫／不帶 argv：返回碼非 0、英文說明、不做事：proc 第 6 條、agent-src.md 第 2 條。不帶 argv 又沒有 AOS_PROC_SELF 不變成 agent：agent-src.md 第 2 條。
- `ctl stop`：proc/01 第 1、5 條。停前回完手上呼叫、每個送完收尾；開始停後不收新呼叫；kernel kill 最多給 5 秒：proc/01 第 5 條。
- `X/state`（running／stopping）可讀檔、`X state`／`X status` 同義；結束了拿掉 X/state：proc/01 第 2 條。叫得動的 proc 自己要收 state、log 兩個呼叫：proc/01 第 4 條。
- `src`（可選）：proc/01 第 3 條。`ctl pause/resume`、`cwd`（可選）：proc/01 第 7、8 條；agent 這版對 X ctl pause/resume 要回 2：agent 01 第 12 條；agent 沒有自己的 cwd，`X cwd`、`X cwd set` 是 proc 的：agent 04 第 28 條。
- log（可選，proc/02 第 9 條）；子領域 log 規範不管（proc/02 第 17 條）。

### 1.2 `X agent …` 的呼叫（agent 01～05）
對話（01）：
- `say`（收下就回、stdout 最後一行是話的 id）、`ask`（等回答、-t 預設 600 秒、逾時退回或回 3）：agent 01 第 1、2 條。
- `listen <id>`（標「可選」）：agent 01 第 3 條。`chat`：agent 01 第 4 條；chat 結束返回碼：第 4、6 條。
- 返回碼 3＝已收下還沒做完（不要重送），哪些情況會回 3：agent 01 第 5 條。
- `--queue`、`-k/--keep-waiting`、`-t`：agent 01 第 3、2 條，agent 02 第 14 條。
- `--from <根基>` 與發起端補 `--from $AOS_AGENT_SELF`：agent 04 第 35～37 條。
控制與狀態：
- `agent ctl pause/resume/cancel [<id>]`；沒有 stop：agent 01 第 7、9、10 條。`ctl retry [<id>]`：agent 04 第 31 條。
- `agent status`（＝state；第一行 idle／busy／paused／stopping）：agent 01 第 8 條。結束就拿掉擺成檔的 `X/agent/status`，警告寫在 status 第二行起，agent 指令一律不往 stderr 印：同第 8 條。
- `agent history ls|append|rm|set|summarize`、`agent system [set]`：agent 01 第 13 條。
- `agent tokens [-j]`（last／total）：agent 05 第 38～40 條。
llm（02）：
- `agent llm`、`agent llm set <絕對路徑> [參數…]`：agent 02 第 14 條；呼叫 llm 的 stdin/stdout/返回碼照 llm.md 第 3～5 條。
- 沒問成：這一輪停下回 idle、話留著；ask 回 3、chat 印一行 (llm failed: …)：agent 02 第 14 條。不自動重試：第 16 條；llm_failed 事件多帶 "exit"：第 16 條。
- llm 回覆多帶的鍵不理：agent 02 第 15 條。"usage" 的讀法：agent 05 第 38 條。
- llm 回 3＝擱著、發 parked、不跟後面併輪：agent 04 第 30 條。stdin 多帶 "round"：agent 04 第 29 條。一輪答完 history 最後 assistant 多帶 "ids"：agent 04 第 33 條。
tools（02）：
- `agent tools add|rm|ls|get`（`ls -j`）；add 要合 tooldef、絕對路徑、`--name`、`--desc`；叫工具前先驗 inputSchema；叫工具時 env 多 AOS_AGENT_SELF：agent 02 第 17、18 條。
hook／事件（03）：
- `agent hook <事件> add|rm|ls`、`agent hook ls [-a]`（照 hook.md 第 4～7 條）：agent 03 第 19 條。
- 現有事件 received、done、tool、llm_failed、status、cancelled、started、parked、llm、before_received、before_tool、before_llm：agent 03 第 19 條（cancelled 見 01 第 9～11 條、started 第 21 條、parked 04 第 30 條、llm 05 第 41 條）。
- `agent emit <事件>`：agent 03 第 20 條。before_tool 的 -b 可改參數：第 22～25 條。
停起：
- 被 kernel 再起（start／wake）接著本體裡的 history、system、llm、tools、hook、cwd，不從原始碼重來；話的 id 接著編；停時沒答完的留著再起後一起送：agent 04 第 26 條。擱著的輪與答完沒人拿的答案也存：第 34 條。
- 用量 last／total 存進本體、停了再起接著算：agent 05 第 39 條。
- 被停時還在等的：listen 回 1（第 43 條）；ask、chat 回 3（第 44～50 條）。
子領域：
- timer：`X agent timer …`，agent 05 第 51～55 條（"有timer子領域"）；mail：`X agent mail …`、`X/agent/mail/.exec`，agent 05 第 56～60 條（"有mail子領域"）。
- ext：`X ext ls|add`（平級領域）、`X agent ext ls|add`（agent 擴充）：agent 05 第 61 條；通則在 ext-common.md 第 1～7 條。

### 1.3 原始碼夾（agent-src.md；定義那一份）
- 唯讀查預設：`S agent llm|system|tools ls|get|hook ls`；沒有 set/add/rm：agent-src.md 第 3 條。
- 資料夾擺法 `S/agent/llm`、`system`、`tools/`、`hooks/<事件>/notify|blockable/`；找檔規則：agent-src.md 第 4 條。
- 一次性 `agent ask`（可選）：agent-src.md 第 6 條。
- meta（`S/.aosm`＋`S/meta.json` 的 `"ext"`；`S/agent/.aosm`＋`S/agent/meta.json`）：agent-src.md 第 7 條、ext-common.md 第 5 條。

### 1.4 本體裡的檔（規範明寫的）
- `X/state`（proc/01 第 2 條）、`X/log`（可選）、`X/agent/status`（agent 01 第 8 條）、`X/agent/mail/.exec`（agent 05 第 57 條）、`X/ext/.sock`（見程式 agentext.py:86～89；規範寫的是 `X ext` 呼叫，ext-common.md 第 1 條）、`X/meta.json`＋`X/.aosm`、`X/agent/meta.json`＋`X/agent/.aosm`（ext-common.md 第 6 條；四個鍵 ext、ext-original、ext-added、ext-deleted）、`X/agent/` 底下存 history 等：agent 04 第 26 條說「放在 X/agent/ 底下，怎麼存是實作」。
- history、system、llm、tools、hook、cwd、timer 名單、信箱、用量、停著的輪、話的 id 都要在停了再起後還在：agent 04 第 26、34 條，agent 05 第 39、52、58 條。

### 1.5 本體必備 vs 擴充（可不帶）整理
必備（agent.md 本體主線）：say/ask/chat、ctl pause/resume/cancel/retry、status、history、system、llm、tools、hook＋emit＋12 個事件、tokens、停了再起存取、--from、被停時的返回碼、ext 兩級、proc 的 stop/state。
條文是「有…子領域」的：timer（agent 05 第 51 條）、mail（agent 05 第 56 條）；但檔頭「需要」把 timer、mail 列為必需（README.md:38、agent.md 檔頭）。
可不帶（擴充）：goal、compact（agent 05 第 61 條列的；`agent goal`、`agent compact` 呼叫；agentcalls.py:176 沒帶就回 2）、tools-call（在返回碼加 4，ext/tools-call.md）、llm-self（llm 的 env 帶 AOS_AGENT_SELF，agent 04 第 36 條那句換掉，README.md:70）、aos-mcp（需要 tools-call）、as-kernel（X 那一級當 kernel）。擴充檔頭見 README.md:63～73。

---

## 2. eca.md 多出來的逐條分類（eca 0.14.2）

分類（我的歸類，是分類事實不是建議）：(a) CLI／tmux 特有；(b) 換成網頁聊天也會遇到同類問題；(c) 拿不準。

| 條 | 一句話 | 類 | 備註（為何） |
|---|---|---|---|
| 檔頭 | eca 是有畫面的 agent；畫面是 tmux 裡跑的 CLI，一個畫面一台 tmux 伺服器；切法 `X eca <子指令>`；承繼 agent 規範每條照舊（eca.md:3～6） | (a)＋ | 「承繼 agent 規範、照舊不換讀法」本身是先例的結構 |
| 1 | `eca open [-a]`：開畫面（已開不重開）；伺服器名＝畫面名；stdout 最後一行是畫面名；-a 由呼叫端接終端機，非終端機回非 0 | (a) / (c) | tmux、attach 是 CLI 特有；「有一個可開的畫面」網頁聊天分頁對得上嗎＝拿不準 |
| 2 | `eca close`：關畫面（整台 tmux 收掉）、對話保留；正在回答時拒絕；畫面不在了，因第 6 條擋下而停著的輪自動 `ctl retry` | (a) / (c) | tmux 特有；「畫面開著擋 llm 路、關了自動重跑」的機制網頁分頁若可被人佔用則同類 |
| 3 | `eca watch`：跟著看這一輪做什麼，答完結束 | (c) | 看的是畫面或進度，網頁的對應物不明 |
| 4 | `eca peek <指令>`：不排隊、不進對話；現有 status、usage；其他回非 0 請改 `agent say /xxx` | (a) / (c) | 斜線指令是 CLI 的；網頁聊天頁多半沒有斜線指令 |
| 5 | eca 的 llm 是 CLI 轉接：照 llm 介面第 3～5 條被叫，把這一次交給 CLI 做完才回；CLI 自己叫工具所以回覆不帶 calls；stdin 的 tools 經 aos-mcp → `agent tools call`（擴充 tools-call 第 1 條） | (b)（對方自己做完才回、不帶 calls、對方有自己的工具） ＋ (a)（aos-mcp 這條路） | MaiGPT 最小版也是「不做工具呼叫」（maigpt-1209/README.md） |
| 6 | 畫面裡跑的 CLI 與 llm 那條路是同一個對話；畫面關著話照樣要答；畫面開著時 llm 路直接擋掉（非 0 不用 3、英文一句、信照收）；「怎麼接同一個對話、轉接怎麼對上 history」是實作；還沒對話就 open 算不算同一個是實作 | (b) | 對話存在對方那邊、人與 aos 兩個入口同一個對話、history 對不上 |
| 7 | 這版不管三樣：人在畫面上自己打的（不算一輪，status/history/事件不反映）；CLI 自己的工具（不經 agent、不驗參數、不發 before_tool/tool，要擋用 CLI 自己的 hook）；CLI 自己動了它的對話（自己壓、/clear、/compact，history 不跟著改） | (b) | 對方自己有工具、自己會 compact／清、人直接在頁面打字，網頁一樣會有 |
| 8 | CLI 轉接從 env 的 AOS_AGENT_SELF 知道替哪隻 agent 做事（擴充 llm-self） | (b) / (c) | 任何 llm 轉接可用；網頁轉接是否經 env（maigpt-llm 是被 llm kernel 自己執行起來）＝拿不準；env 過不了 .sock（基礎通用規範・呼叫第 7 條） |
| 9 | 是不是 eca 以實際為準不純看清單：llm 是 CLI 轉接且清單沒寫也算 eca，起來後照實際登記；要它起來就是 eca 就寫進原始碼夾最上層清單；清單寫了 eca 但 llm 不是 CLI 轉接：不算、不登記、警告一行；對不是 eca 的叫 `X eca …` 返回碼非 0 | (b)（機制通用，ext-common.md 第 7 條）；「CLI 轉接」「eca-llm」字面是 (a) | 新一種 agent 同樣要定「怎麼算是它」 |
| 10 | eca 被停：畫面開著就跟著關（正在回答照關）；再起不自動開畫面；因第 6 條停著的輪，再起時畫面不在就自動重跑，還在就等不在了再重跑 | (a) / (c) | tmux 行程隨 agent 停；網頁分頁不是 agent 開的，無對應＝拿不準 |
| 11 | eca 那一級照 ext-common 接 ext：`X eca ext ls|add`；一開始帶什麼寫在 `S/eca/.aosm` 指的 meta；要它起來就帶 eca，寫進最上層清單（第 9 條）；是不是 eca 以實際為準 | (b) | 子領域那一級自己的 ext，結構通用（ext-common.md 第 5 條「子領域不限 agent、eca」） |

eca-a2a（`ext/eca-a2a.md`，0.3.1；不是 eca 必備，eca 檔頭沒列）：
- 第 1 條：畫面開著時把這一輪的 "round" 一句一則投進畫面 CLI 的收件口（Claude Code 的跨 session socket）；不投 history、system、tools：(a) CLI 特有，但「畫面開著時把話投進同一個對話」(b)。
- 第 2 條：每則寫明寄件人（from 或 aos-notify），CLI 把它當不是畫面前的人打的：(c)。
- 第 3 條：投到＝CLI 把那則收進對話；T 秒（預設 30）沒收進去算投不進去：(a)。
- 第 4 條：CLI 正在答也照樣投、併成一輪：(a)。
- 第 5 條：回覆＝CLI 答完那輪最後回答，不帶 calls，usage 拿得到才帶：(b)。
- 第 6 條：投到了、畫面沒了：算沒問成，非 0（不用 3），話留著、CLI 可能看到兩次：(b)。
- 第 7、8 條：投不進去（沒收件口、格式不認、被拒、連不上、T 到）照 eca 第 6 條擋；斜線開頭不投：(a)。
- 第 9 條：預設開、可關：(c)。

---

## 3. llm 介面與 llm kernel

### 3.1 llm.md（0.1.1）
- llm 是一個可呼叫的東西（根基）；接哪家模型由那個 llm 自己轉換：llm 第 1 條。
- 叫 llm 的一方稱「叫的人」：現在是 agent、llm kernel 的 llm call、eca 的 llm（CLI 轉接）：llm 第 2 條。
- 一次請求（stdin）：`{"system": "...", "history": [一則,…], "tools": [tooldef,…]}`；一則＝`{"role": user|assistant|tool, "text"}`，assistant 那則可帶 `"calls": [{id,name,args}]`，tool 那則帶 `"id"`：llm 第 3 條。
- 回（stdout）：`{"text", "calls"}`，沒有 calls 就是最後的回答：llm 第 4 條。
- 返回碼：0 回了；非 0 沒問成、原因在 stdout；3＝收下了還沒答案、別的失敗不要用 3：llm 第 5 條。
- 可多帶的鍵：stdin 與 history 的一則（agent 多帶 round、ids、from）；回覆（例如 usage {in,out}）：llm 第 6、7 條。
- 沒有串流（llm kernel 第 3 條「不做串流」）。
- agent 這邊多帶：stdin 的 "round"（agent 04 第 29 條）、history 的 "from"（第 37 條）、"ids"（第 33 條）。

### 3.2 llm-kernel.md（0.3.3）怎麼找到轉接程式
- 模型名單：L 只認登記過的模型，名字背後綁「送去哪裡、金鑰、收哪些旗標」；怎麼登記是實作；名字背後可以是另一個 llm（根基與帶的參數）或 L 自己問上游：llm-kernel/01 第 1 條。`llm models` 列名單，沒有預設模型。
- preset：模型名字＋旗標：llm-kernel/01 第 2 條；`llm call [<preset>] [--model <名字>] [旗標…] [--from <名>]`，沒給 preset 一定要 --model，沒有預設模型：第 3 條。
- 旗標：--model、--temperature、--top-p、--top-k、--max-tokens、--effort；不認得或模型不收＝叫法不對：第 3 條。
- agent 接法：`X agent llm set /abs/L llm call <preset>`（或 `--model <名字>`）：第 3 條。
- 排隊上限、返回碼 0/1/2/（後面回 3 原樣轉回）/5（hook 擋）：第 4、5、17 條；金鑰只在 L 這邊：第 6～10 條；用量、流水帳 `L/llm/ledger/<日期>`、`llm tokens`：第 11～14 條；hook 只有 before_call：第 15～19 條。
- 規範沒寫「登記格式」；程式上怎麼登記（檔、格式）這次沒查（屬 llm-kernel 程式 llmkconf.py，非本題範圍）。

---

## 4. 程式裡 eca 怎麼接上（agent-1207/）

| 檔 | 做什麼 | 行號 |
|---|---|---|
| `eca-llm` | 一支獨立程式，是 eca 的 llm（eca 第 5 條）：`eca-llm claude|codex|pi [--no-a2a] [--a2a-wait S] [CLI 旗標]`，從 stdin 讀請求、用 "round"（沒有就取最後 assistant 之後的 user 行）當題目，開 CLI 做一輪（`claude -p`／`codex exec`／`pi -p`），回 `{"text"[, "usage"]}` | main 83～172；prompt_of 20～38；round_items 41～53 |
| 同上 | 讀 env `AOS_AGENT_SELF` 得 root；畫面開著且 a2a 開：投進畫面（into_screen 56～75）；畫面開著且 a2a 關：回 1、英文「the eca screen is open …」（105～109）；否則另起 CLI，session 存 `X/eca/session.json` | 100～109、116～118 |
| `ecalib.py` | eca-llm 與 agenteca 共用：CLIS＝('claude','codex','pi')（11）；SELF_ENV（12）；SCREEN_MARK＝'the eca screen'（16，agent 看到這字樣的停著的輪才自動重跑）；read/write_session（25～43）；`mcp_argv` 把 aos-mcp 接到 CLI（50～72）；畫面名 `aos-eca-<sha1[:10]>`（79～83）；tmux_argv（86）；SCREEN_KEYS（99）；attach（103）；screen_open（120）；turn_argv（132）；screen_argv（169）；own_opts（202，eca-llm 自己的旗標）；**split_llm（243～251）**；a2a_of（254） | 如左 |
| `agenteca.py` | agent 上的 EcaMixin：`eca_cli()`（67，就是 split_llm 的包裝）、h_eca（82，分派 open/close/watch/peek；不是 eca 就回 2「this agent is no eca: its llm is not eca-llm」85～86）、eca_open（108）、eca_close（156）、screen_shut（172）、screen_stop_start/screen_stop_wait/screen_after_start（184～217，停起）、screen_blocked/retry_screen_blocked/screen_watch（220～261，擋下的輪自動重跑）、eca_watch（263）、eca_peek（282；PEEKABLE＝status、usage，15） | 如左 |
| `ecaa2a.py` | eca-a2a 本體：寫 `--settings`（write_settings 42）、讀 hook 事件（read_events 57）、包信封（envelope 106、wire 124）、投到收件口（deliver 136）、run（158）、slashed（153）；HAS_INBOX＝E.A2A_CLIS（只有 claude；ecalib.py:196） | 如左 |
| `eca-a2a-hook` | Claude Code hook：SessionStart 寫收件 socket、UserPromptSubmit 寫收據、Stop 寫最後回答；一行 JSON 進 `X/eca/a2a/events.jsonl`；永遠 exit 0 | 11～43 |
| `defs/eca/` | 範例原始碼夾：`.aosm`＝`{"lookup":"shallow","meta":"meta.json"}`、`meta.json`＝`{"ext":["agent","eca","kernel"]}`；`agent/.aosm`、`agent/meta.json`、`agent/llm`＝`../../../eca-llm claude --model haiku`、`agent/system.md`；`eca/.aosm`、`eca/meta.json` | 檔案層 |
| `proto9/install/install` | 生 `src/eca-claude` 與 `src/eca-claude-sub`（mkeca 124～143；呼叫 145、146）：`agent/llm` 寫 `../../../lib/$LIBNAME/eca-llm claude --dangerously-skip-permissions`（131）、`.exec` 連到 agent-src（128）、七支基礎工具連過去（132～134）、new_mail 通知 hook（135）、system.md（138、142）；再為兩個都寫 `.aosm`／`meta.json`（156～163：最上層 `["agent","eca"]`、`agent/` 五個擴充、`eca/` 的 `["eca-a2a"]`）；bin 連 eca-llm（171～173） | 如左 |
| `aoscall`（-a 處理） | 在終端機上叫 `X eca open -a`：拿掉 -a 叫 open，取最後一行畫面名（要以 `aos-eca-` 開頭）再 `ecalib.attach`（執行 tmux attach） | aoscall:54～85 |
| `agentcalls.py` | 分派：`head == 'eca'` → h_eca（73～74）；`X <子領域> ext` → ext_call（53～54，靠 ext_here）；usage 字串（21） | 如左 |
| `agentround.py` | 呼叫 llm 前取 `self.llm_argv()`（113；沒列 eca-a2a 就多塞 `--a2a-unlisted`）；停著的輪交給 `screen_watch`（223） | 如左 |
| `agenttools.py:70～77` | llm_env：有 llm-self 才給 llm 的 env 帶 AOS_AGENT_SELF | 如左 |
| `agent.py` | 混入 EcaMixin、ExtMixin（19）；啟動時 `ext_load`（234）、`ext_serve`（248）、`screen_after_start`（264）、停時 `screen_stop_wait`（274）；`agentctl.py:27` 停時 `screen_stop_start` | 如左 |
| `install/aos9-up`、`aos9-down` | up：首次啟動 kernel 時起 `src/eca-claude`，印 `aoscall <root> eca open -a`（77～79）；down：關殘留的畫面，名稱用 `aos-eca-<sha1[:10]>` 算（27、49～67） | 如左 |

---

## 5. 子領域登記（commit `499453fd9`）

- commit 說明：「ext 第五筆：清單是登記的結果（第 340 段）…每一級自己一個 .aosm 用 "meta" 指那一級的 meta，原始碼夾與本體同一個樣子…defs/alice、eca、human…改新寫法；新第 34 節」（`git show --stat 499453fd9` 的訊息；改到 agentext.py、extdom.py、ecalib.py 等 30 檔）。
- **那一行**：`agentext.py:29`
  `register('eca', ('eca-a2a',), here=lambda a: a.eca_cli() is not None, absent='its llm is not eca-llm')`
  前一行（28）是 `register('agent', ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp'))`。登記函式 `register(name, known, here=None, absent='')` 在 agentext.py:23～25；`Dom` 類在 10～17；`DOMS` 字典在 20（agentext.py:9 註解「registered here and nowhere else」）。
- 登記一個子領域後，程式自動做什麼（都讀 DOMS，不再逐個寫）：
  - `read_levels(S)`（35～42）：對 `S` 與 `S/<DOMS 裡每個名字>` 各讀一份 `.aosm`→meta→`ext`。
  - `ext_plug`（66～79）：給每個 DOMS 名字一個 `ExtList`（對應 `X <名字> ext ls|add`）；最上層 `X ext` 的 `fixed=tuple(DOMS)`（這些領域不能執行中 add，只有 kernel 能，73）、`base` 列出現在 `ext_here` 為真的子領域（74）。
  - `ext_load`（104～142）：對每層讀本體 meta（`meta_path`，extdom.py:49）、算要帶什麼、對最上層清單寫了但 `here` 不成立的子領域發警告 `"<名>" is in the top-level ext list but it is not there (<absent>); not registered`（124～125）、只在 `ext_here(lv)` 為真時寫 `X/<名>/meta.json`（137～138）。
  - `ext_here(name)`（54～56）：`name in DOMS and DOMS[name].here(self)`；agentcalls.py:53 用它決定要不要收 `X <名> ext …`。
- **eca 怎麼被認成 eca**：`here=lambda a: a.eca_cli() is not None`→ agenteca.py:67～69 `eca_cli()` → `ecalib.split_llm(list(self.llm))`（ecalib.py:243～251）：條件是 `os.path.basename(os.path.realpath(llm[0])) == 'eca-llm'` 且 `len(llm) >= 2` 且 `llm[1] in CLIS`（claude／codex／pi）。**判準只看 `agent llm` 的第一個詞的真實檔名與第二個詞，不看清單。**
- 原話第 343 段情形「清單寫了 eca、llm 不是 eca-llm」：不是 eca、不登記、警告一行：對應 agentext.py:124～125 的警告（`absent='its llm is not eca-llm'`，29）；規範在 eca 第 9 條、ext-common 第 7 條。清單沒寫 eca、llm 是 eca-llm：`ext_load` 在 `has = [n for n in DOMS if self.ext_here(n)] + …`（132）照實際登記（ext-common 第 7 條）。
- 對不是 eca 的叫 `X eca …`：agenteca.py:84～86 回 2（規範寫「非 0」）。

---

## 6. 新增一種 agent（比照 eca 成為子領域／一種 llm 轉接）照現有結構會碰到的檔（只列檔與理由）

規範側：
- `proto9/spec/aos/` 新增一份該 agent 的規範檔（比照 eca.md），並更新 `README.md` 的檔案一覽、誰需要誰、版號表（README 規矩第 12 行：新加一條要在 map/ 對應檔加出處表一列；`map/<名>.md` 新增）。理由：README.md 規矩（第 9～12 行）。
- 若有擴充：`ext/<名>.md` 與 `ext/README.md`、`map/ext-<名>.md`（命名規矩 README.md:75）。
- 若碰到 llm 介面或呼叫格式的通則：`llm.md`（第 2 條列「現在照這份的」）、`base.md` 呼叫（原話第 344 段說要先規劃進通用函數呼叫介面；這是使用者的指示不是檔案事實）。
- eca 第 9 條與 ext-common 第 7 條（認定以實際為準的寫法）目前是以 eca 為例；新種類不一定要改它們，但它們條文裡寫的「例如 eca」是舉例。

程式側（agent-1207）：
- `agentext.py:28～29` 區：加一行 `register(...)`（登記表，agentext.py:9 說「registered here and nowhere else」）。
- 一個類似 `ecalib.py` 的 `split_llm` 的判斷函式（像 `eca_cli()`）：認它的依據；eca 是看 llm 第一個詞檔名與第二個詞。理由：`here` 要一個 callable。
- 類似 `agenteca.py` 的混入（Mixin）：自己的 `X <名> …` 呼叫；`agent.py:19` 的 class 混入清單要加；`agentcalls.py:73～74` 的 `head == '…'` 分派要加；`agentcalls.py:21` usage 字串、`agentcalls.py:53` 的 ext 轉接已通用（用 ext_here）。
- 類似 `eca-llm` 的一支轉接程式（被 agent 當 llm 叫），與（若有共用）`ecalib.py`。
- 停起掛勾：`agentctl.py:27`（stop 時 `screen_stop_start`）、`agent.py:264`、`agent.py:274`（啟動後與結束前的掛勾）：eca 用這三處，新種類若要停起連動會碰。
- 停著的輪自動重跑掛勾：`agentround.py:223`（`screen_watch`）、`ecalib.SCREEN_MARK`（agentround 靠 llm 回的字樣認）。
- `agentround.py:113` 的 `llm_argv()`（目前專為 eca-a2a 加 `--a2a-unlisted`）：eca 專用。
- 安裝：`proto9/install/install` 的 mkeca 區（119～163）生 `src/<名>`；bin 連結 171～173；`install/aos9-up`、`aos9-down`（有畫面殘留要收的話）；`install/test.sh`；`proto9/tool/test.sh`。
- `defs/<名>/`：範例原始碼夾，`.aosm`、`meta.json`、`agent/…`。
- iface-check 的 kind 檔（見第 7 節）。
- 測試：`tests/`（agent-1207 的測試如 30～34-ext*.sh）、`run.sh`。

---

## 7. iface-check 的 kind（C 部分）

### 7.1 規範
- iface-check.md（0.2.1）：分件 01（第 1～6 條）、02（第 7～12 條）。
- 第 9 條：`kind ls` 一行一種：名字 TAB 怎麼認 TAB 呼叫…；「怎麼認」要寫出叫之前看什麼、什麼情況不叫；kind 的 add、rm 這版沒定（iface-check/02 第 9 條）。
- 第 10 條：`check <種類名> <target>` 不以 `/` 開頭＝種類名，用 C 自己的認法判；名字不在 kind ls 上回 `error:` 並列出種類。
- 第 11 條「承諾」：check 時 C 對 target 做的呼叫只有「那一種在 kind ls 上列、且也在 readonly 上」的；只看檔不算呼叫。第 8 條 readonly（`readonly ls|add|rm`，每條一個呼叫整串 argv）。
- 判不了／不合：叫不到＝判不了；等太久＝判不了（第 3 條，T 預設 3 秒）。

### 7.2 程式（`proto9/py/`）
- kind 檔放 `proto9/py/kinds/<名>.json`，現有三個：`agent.json`、`eca.json`、`kernel.json`。
- 欄位（ifacekind.py:2～12、19、29～45）：`how`（必填，一行）、`calls`（呼叫清單，每個是 argv 詞表）、`ext`（選填，在 target 最上層 meta `"ext"` 裡登記的名字）、`first-line`（選填，最後一個呼叫的 stdout 第一行須是其中之一，且要有 calls）；沒有 `ext` 也沒有 `calls` 就報錯（ifacekind.py:44）。
- `eca.json` 全文：`how`（先看 `.aosm`→meta 的 `ext` 有沒有 eca，有就是，不叫任何呼叫；否則叫 `TARGET eca ext ls`，exit 0 就是）、`ext: "eca"`、`calls: [["eca","ext","ls"]]`。
- `agent.json`：`ext: "agent"`、`calls: [["agent","status"]]`、`first-line: [idle,busy,paused,stopping]`。`kernel.json`：`ext: "kernel"`、`calls: [["kernel","ls"]]`。
- 判準（ifacekind.py:76～103，`tell`）：①目標不存在→不合；②`ext` 有給、目標是資料夾、且登記了（`registered` 64～73：`.aosm` 的 `"meta"` 是字串→讀那份 meta→`"ext"` 列了名字）→符合，不叫呼叫；③否則 calls 都必須在 readonly 上，不在就 `Broken`（「kind X needs the call … not on readonly」，判不了）；④依序叫每個呼叫，exit 非 0 或沒回應→不合；最後一個呼叫的第一行不在 `first-line`→不合。
- 所以「x 是不是 eca」＝①登記了 eca（`S/.aosm`→meta→`ext` 有 eca；這是 ext-common 第 5、6 條本體 `X/.aosm`、`X/meta.json` 的登記）或②`X eca ext ls` 回 0。
- 「x 是不是某種新 agent」要加的機制（只列機制）：在 `proto9/py/kinds/` 加一個 `<名>.json`（名字限小寫英數與 -、不能叫 check／rules／timeout，ifacekind.py:17～18、58）；裡面至少要有 `ext` 或 `calls`；若走呼叫認法，那個呼叫要也加進 readonly（`iface-check iface readonly add …`；readonly 在沒 add/rm 過時預設就是各 kind 的 calls，iface-check:67～70）；若走登記認法，該種 agent 的本體 meta 要把那個名字寫進最上層 `"ext"`（也就是它得是 DOMS 登記的子領域，程式上由 `ext_load` 寫進 `X/meta.json`；agentext.py:130～139）。
- 安裝帶走 kinds：`proto9/install/install:60～62`（把 `kinds` 整夾複製到 `lib/checkers/`）。
- 測試：`proto9/py/test-kind.sh`（第 10 節，10.4 `eca ext ls` 回 1 不是 eca、10.7～10.9 登記、10.19～10.20 readonly 擋）。
- 派線紀錄：`wf/ws/eca-aos/p9-iface-redo-1210/for-dispatcher.md:8～9、23`（使用者第 342 段②丙：「認種類先看登記、沒登記再看實際」；第 23 行：出廠三種 agent／eca／kernel，proc 沒出，認法要另想）。第二段.md 我沒逐行讀，只確認存在。

---

## 8. 疑點／我沒查到或有出入的地方

1. timer、mail 在 agent 檔頭「需要」列為必需（README.md:38），但條文寫「有 timer 子領域」「有 mail 子領域」（agent 05 第 51、56 條）。是否「不帶 timer／mail 也算符合 agent 規範」，條文沒明說。
2. `listen` 標「（可選）」（agent 01 第 3 條），但 agent 01 第 2 條 ask 逾時訊息、第 14 條、第 43 條都用到它；沒有 listen 的 agent 的 ask 逾時等返回碼 3 怎麼辦，條文沒寫。
3. eca 第 9 條與 ext-common 第 7 條都把「是不是 eca」的判準說成「llm 是 CLI 轉接」，程式實際判準更窄：必須是檔名 `eca-llm` 且第二個詞在 claude／codex／pi（ecalib.py:246）。ext-common.md 第 7 條寫「llm 是 eca-llm（CLI 轉接）」較接近程式。
4. 規範說 `X eca …` 對非 eca 回「非 0」，程式回 2（agenteca.py:85）；不衝突，只是更具體。
5. 規範沒寫「X/eca/session.json、mcp.json、a2a/events.jsonl」這些 eca 自己的檔；eca 第 6 條說「怎麼接同一個對話…是實作」。session 檔是程式自訂（ecalib.py:28、43）。
6. `X/ext/.sock` 規範沒明寫，是程式自己放（extdom.py:199～203；呼叫格式第 4 條下「X/ext ls」也叫得到）。
7. 規範上「畫面」的概念（eca 第 1 條）是 tmux 專用；沒有任何條文寫過「對話存在對方網頁」「要登入帳號」的處理。程式只有 `SCREEN_ENV = ('AOS_HOME','PATH','CLAUDE_CONFIG_DIR','CODEX_HOME')`（agenteca.py:18），讓畫面 CLI 用同一個帳號。
8. 規範沒有 compact 的對方（CLI 自己壓）的處理：eca 第 7 條明說「這版不管」；`ext/compact.md` 是 agent 自己壓它自己 history 的擴充，與 eca 這條無關（我沒細讀 compact.md）。
9. `llm-kernel` 的模型登記格式與 `llmkconf.py` 沒查。`maigpt-1209` 只讀了 README 開頭與檔案表（它是用 llm kernel 的 `--model maigpt` 接 `maigpt-llm`，每次開新對話、整段貼、不做工具呼叫），沒細查。
10. 本題要的「要算符合 agent 規範最少做到哪些」沒有規範自己寫的「最小集」；上面第 1 節是我從條文歸類，必備／擴充的邊界依據是檔頭「需要」與條文裡的「（可選）」「有…子領域」字樣。iface-check 的 agent kind 實際只問 `agent status`（agent.json），是更鬆的認法。
