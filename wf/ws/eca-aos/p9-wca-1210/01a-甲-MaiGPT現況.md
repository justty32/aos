MaiGPT 網頁聊天這邊已經做了什麼：檔案、資料流、測試驗到哪、當時的評估與原話逐段（只記事實）。

← [01-蒐集](01-蒐集.md)（線 p9-wca-1210 第一站；sonnet 隊員蒐集、隊長抽查過）

# 甲：MaiGPT 這邊已經有什麼（只蒐集事實）

隱私：主機名、網址、真實對話內容一律略。下文「E/」＝`proto9/experiments/maigpt-1209/`；「README」「腳本」「bridge」「DOM」指 E/ 底下的 README.md、maigpt.user.js、bridge、真頁面DOM-1209.md；「思考 08:N」＝`thinking/2026-12/08/網頁聊天接llm介面評估-1208.md` 第 N 行，「思考 09:N」＝`thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md` 第 N 行。行號是各檔自己的行號。
唯讀蒐集，沒改檔、沒跑 test.sh、沒起行程。

## 1. 檔案一覽（E/ 底下）

| 檔 | 行數 | 做什麼 |
|---|---|---|
| README.md | 131 | 總說明：是什麼（9）、檔表（16-25）、怎麼試（29-36）、安裝（38-60）、CONFIG 各格（62-90）、自己定的設計（92-110）、還缺什麼（112-131） |
| bridge | 363 | Python 標準庫 HTTP 橋，只聽 127.0.0.1（341）；一次交一題給分頁、其餘排隊（92-93、161）；協定說明在檔頭 5-18 |
| maigpt.user.js | 528 | Tampermonkey 腳本。頁面相關的全在 `CONFIG`（27-112）；@match 是佔位符 `MAIGPT-HOST-FILL-ME`（7），repo 裡沒有真主機名；主迴圈 `loop()` 507-526，單題流程 `work()` 363-442，`handle()` 490-505 |
| gm-shim.js | 21 | 測試用：用 fetch／localStorage 代替 `GM_xmlhttpRequest`／`GM_getValue`／`GM_setValue`，讓無頭瀏覽器能跑腳本（1-3） |
| maigpt-llm | 116 | 小殼：讀 llm 介面的 stdin，攤平成一段字（`flatten` 26-51），POST 給橋（89-94），印 `{"text":…}`（111） |
| fake-chat.html | 371 | 測試用假聊天頁，結構照真頁面（README:23、36） |
| fake-config.js | 13 | 測試時疊在 `CONFIG` 上的幾格（橋埠、縮短等待、`errorBox`、`choicePanel`；3-12） |
| fake-script | 89 | 測試用 Python 假腳本端，講同一套橋協定；模式 echo／slow／fail／vanish／wrong（檔頭 2-5） |
| only-from-hook | 7 | 可選的 before_call hook：`--from` 不在 `<hook 檔>.allow` 就擋（exit 1；3-7）。README:22 |
| test.sh | 475 | 一鍵測試，三節（見 4） |
| 真頁面DOM-1209.md | 126 | 12-09 真頁面的 HTML 事實：選擇器、答完記號、網址、刪對話、模型、上傳檔案、深度研究、沒人看過的（118-126）。來源是公司 Windows 上另一個 Claude Code session 用 Chrome 外掛看真頁面回的三封信（DOM:7） |

## 2. 資料流

### 2.1 鏈與誰起誰（README:11-14）
```
agent ─ L2 llm call --model maigpt ─> L2（llm kernel，上限 1）─ 執行 maigpt-llm ─ HTTP ─> 橋（127.0.0.1:47319）
                                         MaiGPT 分頁的腳本 ─ 長輪詢 ─┘
```
- 橋：人手動起、常駐（`nohup … bridge &`，README:40）；「橋開機自己起」沒做（README:131）。
- maigpt-llm：每次叫才起的小殼，由 L2 執行（README:9、50）。
- 腳本：Chrome 裡 MaiGPT 分頁，主動向橋要題（腳本 518）。L2 設定：`conf.json` 模型 `maigpt`、`limit 1`、`timeout 240`、`flags` 空（README:48-52、108）。
- 通道全是 HTTP 到 127.0.0.1:47319（預設，bridge:32）；沒有檔、沒有 unix socket、沒有 native messaging、沒有除錯埠（思考 09:34-35）。
- 防護：每個請求要帶 `X-Aos-Bridge` 標頭（bridge:17、252-257；`--token-file` 可要求等於檔內字）；橋永不答 preflight（276-277）；README:95。

### 2.2 一次請求的 JSON
1. L2 → maigpt-llm stdin（llm 介面第 3 條）：`{"system","history":[{"role","text"[,"calls"|"id"]}],"tools":[…]}`（maigpt-llm:30-48）。
2. maigpt-llm 攤平成一段字：第一行 `[aos]`（35，側欄看得出是 aos 開的）、`[system]`、`[user]`／`[assistant]`／`[tool result <id>]` 各段（36-48）、結尾英文 TAIL「只回最後一則 [user]」（15-16、51）。assistant 呼叫過的工具只列名字（44-46）。tools 完全不讀（見 2.9）。
3. maigpt-llm → 橋：`POST /ask {"prompt":"…","timeout":S}`（89-91，timeout 預設 180，maigpt-llm:13）。
4. 橋 → 腳本：`GET /script/next?wait=25`（腳本 518），回 `200 {"id","prompt","timeout"}` 或 `204`（bridge:9、175）。
5. 腳本 → 橋：`POST /script/beat?ms=N {"id","chars","quiet"}` 心跳（bridge:10-12、177-197）；`POST /script/answer {"id","text"}` 或 `{"id","error"}`（13、199-215）；`POST /script/log {"line"}`（14）；`GET /status`（16、217-221）。
6. 橋 → maigpt-llm：`200 {"text"}` 或 `4xx/5xx {"error"}`（bridge:6-7）；maigpt-llm 印 `{"text": …}` rc 0（111-112），或英文原因在 stdout、rc 1（20-23、95-108）。

### 2.3 回覆怎麼拿（等完，不串流）
- 腳本整段等到「答完」才一次回橋；沒有串流往上傳。答完＝最新一則回答裡有 `[data-testid="message-feedback-actions"]` 那排鈕而且頁面沒有停止鍵（腳本 CONFIG 45、111；`work` 427-428；DOM:47-52）。
- 抓字：只抓 `.message-content-with-citations` 的 `innerText`，不抓「已思考」（CONFIG 44、107；DOM:43-44）。
- 頁面本身回答是 socket.io 串流（思考 08:8），但腳本只在答完時讀。
- 反問面板：把問題與選項接在答案後 `[MaiGPT asks back]`，按「略過」關掉（README:106；腳本 353-361）。choicePanel 真頁面沒看過，預設 null（CONFIG 83）。

### 2.4 錯誤怎麼回
- 橋端狀態碼：503 沒分頁在輪詢；504 逾時；502 分頁失敗或不見；400 壞請求（bridge:7、126-134）。maigpt-llm 一律轉成 rc 1 + 英文（95-108）。
- 返回碼：0 答到；1 沒問成（橋沒開、沒分頁、逾時、分頁不見、網頁報錯、登出、輸入框有字）；2 stdin／參數不對；不用 3（maigpt-llm:1、README:107）。
- 頁面報錯長得跟正常回答一模一樣（DOM:56-58）：只能比對正文開頭是不是 `errorTexts`（腳本 CONFIG 47、431-433）。目前只有一句已知（README:125）。
- 沒送出：10 秒（加字數放寬）沒多一則問題 → 失敗並清輸入框（腳本 393-399）。
- 腳本自己的上限：橋給的秒數＋`graceMs` 15 秒沒答完，自己按停止、回失敗（腳本 401-414）。
- 橋收到「分頁 10 秒沒心跳」→ 當分頁不見回 502（bridge:34、109-110、131-132）；例外：腳本先說「quiet N 秒」最多 600 秒（bridge:186-188；README:97）。

### 2.5 字數上限
- `maxChars` 預設 300000 字元（腳本 CONFIG 35-37；README:90）；使用者第 258 段定。超過不送、回 `input too long: N chars, limit 300000 …`。
- 另外檢查：輸入框 `maxlength`、填完讀回長度不同（被截）→ 不送（腳本 326-338；README:90）。
- 真頁面前端不擋；量過 30 萬字元成功，更大沒量；30 萬字時頁面卡約 45 秒（DOM:30-36）；`slowMsPer1000`=300（CONFIG 87）。
- 不拆多則、不改上傳檔（README:90、131）。
- 橋收的 body 上限 8 MiB（bridge:37、261-262）。

### 2.6 新對話／刪對話／留不留
- 每次都開新對話、整段貼（設計 A；README:9；腳本 379 `openNewChat`）；沒做 B（認出同一段只送新句，README:131）。
- 預設留（`keepChats: true`，CONFIG 31）；Tampermonkey 選單可切（腳本 128-134；README:58）。
- 「不留」只刪自己開的那段，只靠網址 `conversation=<id>` 認；對不上就不刪、橋 log 記 `chat not deleted: …`（README:58、105；腳本 444-505）。
- 真頁面刪對話：確認框與提示是外掛驗過，油猴腳本還沒在真頁面刪過（README:120；DOM:79）。

### 2.7 選模型與思考力度
- `model`、`effort` 預設 null（不動）；有填才在每段新對話送第一句前選（CONFIG 32-34；README:87-88）。
- 模型照選項文字開頭比對，0 個或 2 個以上就失敗不送（README:87；腳本 247-273）。
- 思考鈕可能晚出現，等 `readyMs`；模型不思考則失敗（README:88）。
- 對話開始後不能換模型（DOM:96）。真頁面 12-09 有七個模型（DOM:94）。
- README:127 寫「真頁面選模型／思考力度」仍列在只有使用者能驗的清單（第 10 項）。

### 2.8 並行與登入過期
- 一次一個：L2 `limit 1`（README:12）；橋自己也排隊先來先交（README:96；bridge:92-93、161）；腳本同時只做一題（`loop` 順序執行）。test 3.4 驗「兩個同時叫，橋沒有同時兩題」（test.sh:445-448）。
- 登入過期：腳本看輸入框與 `#maigpt-recent-section` 都不在，隔 2 秒看三次才算（CONFIG 81；README:80），回 `login expired: …`（腳本 373、417）。登入頁真長相沒看過（**推測**，DOM:122、README:126）。
- 分頁不在：橋 503 `no MaiGPT tab is polling…`（bridge:87-88）。分頁在線判斷：輪詢中，或最後一次輪詢結束 5 秒內（bridge:35、79-80）。
- 他自己在 aos 分頁打字：輸入框已有字 → 回失敗不蓋（腳本 376）。停止鍵還在 → 回失敗不開工（377）。
- aos 分頁認法：網址帶 `#aos` 載入一次，記進 sessionStorage（腳本 121-125）。

### 2.9 工具呼叫（tools）
- 不做：`tools` 在 maigpt-llm 完全不讀（flatten 只取 system、history）；回覆永遠只有 `{"text"}`、沒有 `calls`（maigpt-llm:1、111；README:9、131「沒做的」）。
- 頁面不會叫 aos 工具時：就是純文字出字的函數。設計預想之後可在提示裡教它只回 `{"calls": […]}` 的 json 區塊、小殼解析、解析不了當最後回答（思考 09:56）；未實作。
- 後果：agent 的 history 裡 assistant 的 calls 只剩名字（maigpt-llm:44-46）；`compact_auto` 因為沒 usage 不會自動 compact（README:104）。

## 3. llm 介面對照（`proto9/spec/aos/llm.md`，現為 0.1.1）

README 與 maigpt-llm 檔頭都寫「0.1.0」（README:… 檔頭 maigpt-llm:2）；llm.md:3 現在是 0.1.1（commit ed9bf9fd5 12-09 由 0.1.0 改 0.1.1，原因為使用者專區拿掉）。

| llm.md 條 | 內容 | maigpt-llm 實作？ |
|---|---|---|
| 1、2 | llm 是可呼叫的東西、要接哪家由它轉 | 是（它是 CLI 轉接） |
| 3 | stdin `{"system","history","tools"}`；history 一則 `{"role","text"[,"calls"|"id"]}` | 讀 system、history；驗形狀，錯回 2（maigpt-llm:26-51、70-71）；**tools 不讀** |
| 4 | stdout `{"text","calls"}`，沒有 calls 就是最後回答 | 只印 `{"text"}`，**永不回 calls**（111） |
| 5 | rc 0 回了、非 0 沒問成原因在 stdout；3＝收下沒答案，別的失敗不要用 3 | 0／1／2，不用 3（README:107） |
| 6 | stdin 可多帶別的鍵（round、ids、from），用不到就不理 | 不理（flatten 只認 system/history） |
| 7 | 回覆可多帶 `usage:{in,out}` | **不回 usage**；L2 流水帳 in/out 是 null（思考 09:42；README:104；test 3.3） |
- 不屬 llm 介面但相關：L2 的 `flags` 空，帶旗標回 2（README:108；test 3.5）；`--from` 由 L2 收，hook 可擋（README:57、only-from-hook）。

## 4. 測試與驗到哪

### test.sh（三節；README:33-36）
- 1 橋與小殼，用 fake-script 當分頁：1.1 只聽 127.0.0.1、1.2 標頭／preflight 403、1.3 沒分頁→1、1.4 一問一答、1.5 中文換行 10 萬字不變、1.6 兩題同時排隊、1.7 壞輸入→2、1.8 log 無內文、1.9 逾時叫停、1.10 叫的人被殺、1.11 分頁不見、1.12 頁面報錯、1.13 答錯題→410、1.14 橋沒開、1.15 `--log-content`、1.16 `--token-file`（test.sh:49-142；約 28 項檢查行）。
- 2 腳本本身，在用完即丟的無頭 Chromium（`--disable-web-security`）對 fake-chat.html：2.0～2.34（問答、只抓正文、300000 過／300001 擋、錯誤字開頭、反問面板、停止、`#aos` 換網址後仍認得、所有對話頁、登出、他在打字、刪／不刪、選模型與思考力度、填字被拒、maxlength、被截、送不出去、深度研究標籤、長字卡頁面、無 console 錯誤；test.sh:145-402；約 69 項檢查行）。沒給 `--headless` 且找不到 → SKIP（149）。
- 3 真的 llm kernel：起上限 1 的 L2、一隻 agent，走完一輪 `agent ask`；3.1～3.8（kernel exec、models／queue、agent llm set、ledger rc 0 且 in/out null、兩題同時依序、旗標→2、沒分頁→1、hook、收乾淨；test.sh:405-466；約 14 項）。沒給 `--proto` → SKIP（408）。
- 結果：12-09 照真頁面填完 CONFIG 後 127 PASS、0 FAIL；早上最小版 79 PASS；三節全跑約 6 分鐘（README:35）。

### 只在假頁面驗過／真頁面驗過
- 假頁（無頭 Chromium＋gm-shim，不是真 Tampermonkey、不是真 MaiGPT）：上面第 2 節全部（README:114、129）。
- 真頁面（由 Windows session 用 Chrome 外掛手動觀察，**不是**跑腳本）：輸入框／按鈕選擇器、填字的原生 setter＋input 事件有效、答完記號時間線、錯誤回答長相（一種）、新對話網址、側欄、刪對話確認框與提示、模型與思考力度選單、上傳檔案、30 萬字元四次成功、深度研究行為（DOM 全篇；DOM:28、34）。
- README:114-127 列出「只有使用者能試」尚未驗：Windows Chrome 連 WSL 127.0.0.1（1）、背景／釘選分頁被凍（2）、真 Tampermonkey 收不收腳本頭（3）、油猴裡程式填字（4）、油猴裡刪對話（5）、長回答 DOM 重建（6）、被停掉那則有沒有那排鈕（7；有的話會把半截字當答案）、30 萬以上上限（8）、深度研究 × 長相（11）、別種錯誤字樣（12）、登出頁／反問面板長相（9）、model／effort 真選（10）。
- 登入頁、反問面板、別處跳出的錯誤框、被停止那則、長回答、多輪 index 順序：「沒人看過」（DOM:120-126）。
- git log（E/ 與 thinking/2026-12/09/MaiGPT*）：b65c826a9 12-09 最小版（線 maigpt-build-1209）；884912edc 12-09 照真頁面三封回信填 CONFIG（線 maigpt-fill-1209）；38840c400 12-09 thinking 搬頂層。實驗夾 12-09 11:58 後無改動；使用者第 279 段 12-09 11:55 決定 E/ 留著。
- 沒有證據顯示使用者已在自己的 Chrome 真裝上 Tampermonkey 跑過整條（README:114 仍把它列為待驗）；沒查到 12-09 之後的回報。

## 5. 討論紀錄

### 5.1 12-08 評估（`thinking/2026-12/08/網頁聊天接llm介面評估-1208.md`，103 行）
- 站點事實（只抓首頁、沒登入）：Vue 單頁（平台名略）；回答走 socket.io 串流；有上傳路徑；字數上限、速率、模型都要登入後才看得到（:5-10）。
- **結論（照抄論點）**：「包成 llm介面 比較合適：aos 的 agent 自己掌管對話（system、history、工具），網頁只負責出字。包成 agent介面 要它自己記對話、自己收信，網頁做不到 aos 要的那些（信、身體、round），硬包只會是一個很薄的殼。」（:14）
- **第 3 節 llm 對 agent**（:57-59）：
  - 當 llm：「aos 的 agent 記對話、決定工具、存紀錄；網頁只出字。好處是 aos 這邊看得到、重放得了全部對話，換成別的模型不用改 agent。壞處是每次整段重送，長對話撞上限；工具呼叫要靠文字約定。」
  - 當 agent：「網頁那邊記對話，aos 只送一封信收一封回覆。好處是每次只送新的一句，不怕長度。壞處是**對話記錄在公司平台上、aos 看不到也重放不了**；網頁不會照 agent介面 收信、回信、報狀態，轉接程式要假裝這些，還是得自己記『哪隻 agent 對應網頁哪段對話』；登入過期或對話被平台清掉就斷線。」
  - 「推薦 llm；只有在『長對話一定要靠網頁記憶』時才考慮 agent。」
  - 同一論點在 wf/ws/eca-aos/notes/2026-12-08.md:103 以括號簡述：「包成 llm介面比較合適（agent介面的話對話記在公司平台上、aos 看不到）」。
- 三條路（:24-53）：甲人當中間人（使用者專區 B，現已拿掉）；乙程式開 Chrome（Playwright／CDP）；丙打 HTTP API（要公司發 key，使用者答「沒辦法」＝拿不到，第 228 段）。
- **放棄的路**：
  - 每次開 Chrome（第 228 段使用者否：「每次問一次都要開一次chrome，這個效能會爛掉」）。
  - Playwright／除錯埠：思考 09:35「不可行：Chrome 136 起預設 profile 不准開，只能另開專用 profile」；使用者又要「非專用的 chrome profile」（第 229 段）。
  - 丙（API key）：拿不到。
  - native messaging：「Windows 要寫登錄檔再繞 wsl.exe；Tampermonkey 用不了」（思考 09:34）。
  - 自己寫 Chrome 擴充：「多一份 manifest、要開發人員模式；最小版用不到」（思考 09:33）。
  - 橋不常駐：「腳本只能定時重試，可能晚一分鐘」（09:36）。
- 乙的對不上項（:38-47）：system prompt 只能塞進第一段字、效力較弱；工具呼叫要文字格式約定；拿不到 usage；網頁會自己記對話但 llm 介面每次送整段；長度與速率限制不明；串流／取消（等完才回，取消時按停止）；登入過期回非 0 非 3（`login expired`）；只能一次一題；改版就壞。
- 風險：公司規定、登入憑證、改版、量太大被當異常流量（:61-66）。

### 5.2 12-09 最小版做法（`thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md`，110 行）
- 結論（:5-10）：三塊（腳本、橋、小殼）；另起上限 1 的 llm kernel；最小版每次新對話整段貼、不做工具呼叫，只當「給字、回字」的函數；工具呼叫是「他說的『普通的函數介面』」。
- 對話三選項 A／B／C（:44-52）：最小版 A；B 要橋記「history 指紋→哪段對話」，且經 L2 時 `AOS_AGENT_SELF` 傳不到小殼，不能像 `eca-llm` 靠 agent 位置認對話，只能靠指紋（:52）。
- 出錯表（:58-71）：注意設計表寫「打完字＝停止鍵不見、回答 2 秒沒變」（:62），實作改成「看 feedback 那排鈕、不看沒變秒數」（README:101）。
- 要使用者確認的五題（:79-85）與 F12 要看的五樣（:100-108）。
- 沒解的問題（出自 12-08 與 12-09 文件＋README）：公司規定准不准自動操作（使用者第 250 段答「1,2 都可以」但仍是他自己判斷）；B 的指紋做法未做；工具呼叫解析未做；字數超過時拆還是上傳檔未決；Windows 連 WSL 未驗；用量 usage 無；同時回話數限制（公司可能限）；對話記在公司平台（側欄會多 `[aos]` 的對話，思考 09:77）。

### 5.3 notes
- `wf/ws/eca-aos/notes/2026-12-09.md` 不存在（notes 夾最新 2026-12-08.md；12-09 的流水帳只在 `wf/ws/eca-aos/notes.md`）。
- notes/2026-12-08.md:101（16:41 派評估線）、:103（評估結論簡述；使用者補三句「走chrome」「因為它是用我公司帳號的」「chrome的profile注意一下」；「另開專用 profile」是評估線自己的讀法）、:105（第 228 段全文）、:107（第 229 段）、:109（第 230 段）。
- notes.md:57（12-09 08:40～09:45，「MaiGPT 開工」「MaiGPT 最小版」交了，原話到第 255 段）、:59（09:48～10:40，Windows session 回三封信、腳本交了 `884912edc`、127／0，原話到第 262 段）。其餘 MaiGPT 條目 grep 無。

## 6. 使用者原話逐段

| 段 | 日期時間 | 原話（不含主機名） | → 結論（原話檔記的） |
|---|---|---|---|
| 227（第223段起.md:28） | 12-08 16:41 | 「派一條線去幫我評估：（網址略）…」；評估線跑時又補：「走chrome」「因為它是用我公司帳號的」「chrome的profile注意一下」 | 評估只評不動手；走 Chrome（用程式開瀏覽器、登入用公司帳號）；profile 那句評估線讀成「另開專用」，是評估線的讀法，他沒這樣說 |
| 228（第228段起.md:4） | 12-08 16:48 | 「等等，每次問一次都要開一次chrome，這個效能會爛掉。最好是指定一個chrome instance，然後開分頁面、選session。看起來這值得做成llm kernel管理流量，畢竟chrome分頁也會吃效能、公司也一定會限制同時只能有幾個模型在回話。1.所以要假裝是我們自己手打的，那個頻率之類的要控制。不過我是覺得不用擔心啦…2.沒辦法。3.確實，它的功能受限，可能最終就會是一個普通的函數介面，要拿來當agent很難。但總是能找到用處的。4.之後慢慢試試看。5.之後慢慢試試看，看他的回覆中產出的json是否有符合要求。」 | 指定一個一直開著的 Chrome、開分頁、選對話；流量交 llm kernel 管；頻率像人手打；拿不到 API key；先當只出字的函數；工具呼叫看 json 合不合要求。**「要拿來當 agent 很難」是這段**（與第 344 段後來要做 agent 的方向有張力，見 7） |
| 229（第228段起.md:6） | 12-08 16:49 | 「我要的是非專用的chrome profile」「我就是怕他另外開了一個profile」 | 用他平常的 Chrome profile，不另開專用的 |
| 230（第228段起.md:8） | 12-08 16:50 | 「我其實是在想啦，或許可以做一個chrome extension，或是用temper monkey，接入，模仿人類操作chrome的感覺。就好比claude操控chrome分頁那樣。」 | 候選：擴充或 Tampermonkey 在頁面裡操作＋本機轉接程式；當時只是想法 |
| 248（第245段起.md:14） | 12-09 早 08:5x | 「可以裝aos9試用。maigpt要的，我很期待這塊，畢竟是免費token...好啦，公司出錢。」 | MaiGPT 要擬最小版做法（只擬不做）；他很期待 |
| 250（第245段起.md:19） | 12-09 早 09:0x | 「maigpt那個，1,2.都可以。3.好，但要留選項，讓我可以選擇是否留。4.對。…」 | 可開工：公司那邊可以、Chrome 可裝 Tampermonkey；網頁上對話預設留但要有選項；只讓他指定的 agent 用 |
| 255（第252段起.md:14） | 12-09 09:32 | 「…maigpt的截圖你等會，我直接給chrome裝claude插件讓你或子agent自己用。」 | 頁面資料先等；由 Chrome 外掛的 session 自己看 |
| 256（第252段起.md:18） | 12-09 09:51 | 「…然後稍微等一下，我還在請另一個claude session試試看更多功能。…」 | 他還在請 Windows 那個 session 試功能；有新回信再補進腳本 |
| 257（第252段起.md:23） | 12-09 09:56 | 「對了，這個要小心。他一定會限制對話框內的字數上限」「但我不確定具體多少」 | 轉接要顧字數上限；先做到「超過清楚失敗、不送被截的字」 |
| 258（第252段起.md:25） | 12-09 10:12 | 「上限還是要設置的。就先以30萬字為限吧。」 | `maxChars` 預設 300000；**這是字數上限的最後一句**（前 257 是不確定，258 定數字） |
| 279（第274段起.md:19） | 12-09 11:55 | 「都按照推薦」 | 三題照甲，其中③`experiments/maigpt-1209` 留著 |
| 344（第343段起.md:11） | 12-10 08:42 | 「喔對了，去看看wf/inbox。然後幫我派一條正規流程，去設計基於maigpt的agent。他需要符合agent規範，但又不是eca，我要的是針對這種聊天頁面的方式的...wca吧，website chat agent。可以的話最好先規畫針對聊天頁面的接口，將其納入通用函數呼叫介面中，然後再來設計符合agent介面的規範。」 | 新種 agent wca；符合 agent 規範但不是 eca；順序：先規劃聊天頁面接口、納入通用函數呼叫介面，再設計符合 agent 介面的規範（他說「可以的話最好」）；走正規派線（opus 帶隊指揮 sonnet 蒐集 → 另一 opus 彙總 → fable 設計 → opus 細化 → 實作）；設計先給他看再實作 |

grep 還掃到：第 249 段與 MaiGPT 無關；第 262 段是 notes 提到的「原話記到」，沒有 MaiGPT 字。同一件事前後不同：
- 「怎麼接 Chrome」：227（走 chrome／外部操作）→ 228（指定常開 chrome 開分頁）→ 229（用平常 profile）→ 230（擴充或 Tampermonkey）。**最後一句為準＝230**，實作也確實走 Tampermonkey。
- 「對話留不留」：250 最後定：預設留、要有選項。
- 「字數上限」：257 → 258，**258 為準**（30 萬）。
- 「是 llm 還是 agent」：228「可能最終就會是一個普通的函數介面，要拿來當agent很難」 → 344 要做符合 agent 規範的 wca。**最後一句為準＝344**。

## 7. 疑點
1. README 與 maigpt-llm 都寫 llm 介面 0.1.0，現行 llm.md 是 0.1.1（只因使用者專區拿掉而升版，條文看起來沒變；未逐字比對 diff）。
2. 設計文件寫「回答 2 秒沒變」判斷答完（思考 09:62），實作改成看 feedback 那排鈕（README:101）；兩份文件不一致，以 README／腳本為準。
3. README:112-127 編號亂序（…8、11、12、9、10），純排版。README 說「127 PASS」，我數 test.sh 檢查行約 111 行，差異可能來自迴圈或一行多次（沒跑，未驗）。
4. thinking 12-08 評估檔第 1、8 行含真實網站主機名與後端網址（本份產出已略）；後續若要引用該檔，注意同一隱私規則。
5. 「被停掉的那則有沒有那排鈕」沒看過；若有，腳本會把半截字當答案回（README:122）。
6. 登入過期偵測是推測（DOM:122）。
7. 腳本對外部的對話 id 辨認依賴網址 `conversation=`，側欄一段沒看到 id（DOM:81）。
8. 每次整段重送、compact_auto 不會觸發（無 usage）；history 只會變長，要手動 `agent compact`（README:104）。
9. 沒有讓「同一個網頁對話」對應 agent 的機制（B 沒做）；對話內容在公司平台上，aos 這邊的 history 與網頁上的各段對話是一對多的拷貝（每次新對話）。
10. 找不到 12-09 11:58 後有人在真 Tampermonkey 上跑過整條的紀錄。
11. wf/inbox 只有 `done` 夾（沒細看內容，可能有 wca 相關信；第 344 段說「去看看wf/inbox」）。
