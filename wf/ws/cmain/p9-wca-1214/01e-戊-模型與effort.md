<!-- 01e-戊-模型與effort.md: 線 p9-wca-1214 第一站戊的蒐集：wca 現在能不能指定模型與 effort、怎麼指定、卡在哪（只有事實，沒有建議）。 -->
一句話：這份是蒐集員戊查「一隻 wca 設模型與思考力度（effort）」的事實清單，沒有建議。

縮寫：`E/`＝`proto9/experiments/maigpt-1209/`，`A/`＝`proto9/experiments/agent-1207/`，`S/`＝`proto9/spec/aos/`，`P/`＝`wf/ws/eca-aos/p9-wca-1210/`。

## 重點（10 行內）

1. 頁面有兩顆控制：模型鈕（每段新對話選，對話開始後鎖死）與思考力度鈕（只有帶「思考」標籤的模型才有，檔位 預設／關閉／低／中／高）。`E/真頁面DOM-1209.md:93-100`。
2. 腳本、W、webchat-llm 三層的程式都已寫好，也有假頁面測試：`--model`、`--effort` 從 argv 一路傳到頁面上去點。`E/maigpt.user.js:399-446,651-656`、`A/wcllmcall.py:51-52`、`A/webchat-llm:65-66`。
3. 活樹 `webchat-maigpt/webchat/conf.json` 的 `features` 只有 `["rm"]`，所以現在叫 `--model`／`--effort` 會被 W 擋成返回碼 2（`A/wcconv.py:32-34,42-46,100-103`）。出廠就這樣設（`P/05-實作.md:320`）。
4. 沒有真頁面驗過：選模型與選思考力度只在假頁面（`fake-chat.js`）上測過，真頁面這兩步仍在只有使用者能驗的清單（`E/README.md:154` P6、`P/01a:79`、`P/04c:341`）。
5. wca 沒有「執行中改模型」的專用呼叫：換模型＝`X agent llm set <webchat-llm> <W> --model M --effort E`（`S/agent/02-llm-tools.md:8`），下一次問模型起換一段新對話（`S/wca.md:13`）。
6. wca 記錄檔裡 model／effort 一變就換新對話整段重貼（`P/04b:206-208`，`A/wcllmconv.py:67`）。
7. 一般 agent 的 llm 請求（stdin）沒有 model／effort 欄位，只有 system、history、tools（`S/llm.md:19`）；model／effort 是 argv，寫在 `agent/llm` 那一行。

## 一、頁面那邊（真頁面 12-09 看到的）

- 模型鈕：輸入框右下，`button.model-selector-trigger`，aria-label 帶目前模型名；點開面板，選項 `[role="option"]`，有搜尋框。`E/真頁面DOM-1209.md:95`。
- 12-09 的七個選項：Claude Haiku 5.5、Claude Sonnet 5.5、Gemini 3.8、GPT-6.1 Sol、GPT-6.1 Terra、GPT-6 Luna、Grok 4.7（括號裡是雲端商，略）。標籤：Haiku「預設」；Haiku、Sonnet、Gemini 帶「思考」；其餘不帶。`DOM:96`。
- 預設模型：「預設」標籤（Haiku 5.5）是組織的預設；「畫面記住上次選的」是推測。新開對話實際用哪個，沒有實測。`DOM:96-97`。
- 每段對話各自設：對話開始後不能換（提示「對話開始後即無法更換模型」）。`DOM:98`。整個帳號有沒有一個「預設模型」設定頁，紀錄裡沒有。
- 沒有網址參數選模型：紀錄與腳本都沒有這種做法。
- 思考力度鈕：模型鈕左邊 `button.thinking-trigger`，字是目前檔位；點開 popover（標題「思考力度」），選項 `button.thinking-opt`。檔位：預設、關閉、低、中、高。`DOM:100`。
- 這顆鈕有一次晚出現，原因不明；對話開始後看起來沒鎖，中途能不能改沒試。`DOM:99-100`。
- 腳本行為：`CONFIG` 裡 `modelButton`／`modelOption`／`effortButton`／`effortOption`（`E/maigpt.user.js:61-66`）；`pickModel`（:399-419）照選項文字開頭比對，0 個或 2 個以上就丟錯、不送；`pickEffort`（:420-446）等鈕最多 `readyMs`，沒出現（模型不思考）就丟錯、不送；只在新開對話時、送第一句前才選（:651-656），帶 `--conv` 接舊對話時不選。job 沒帶 model／effort（null）就不動頁面（:400、:421）。

## 二、W 與 webchat 規範

- 規範 `S/webchat.md:20-22`（第2條 new）、`:34-38`（第5條 send）：`new [--model] [--effort]`、不帶 `--conv` 的 `send` 可帶；帶 `--conv` 給了就返回碼 2，一段開了之後不換模型（`:37`，暫定，洞 271）。
- 第11條（`:80-84`）：`--model`、`--effort`、`models` 是「可有可無」，沒有的叫了回 2。
- 實作：`A/wcconv.py:42-48`（new）、`:95-103`（send）擋 `--conv` 加旗標與 features 沒列；`A/wcpage.py:11-26` 把 model、effort 放進工作 JSON 給分頁。`models` 這版 W 不提供（`P/05-實作.md:425`）。
- 設定檔：`~/aos9/home/src/webchat-maigpt/webchat/conf.json` 只有 port、limit、running、gap、timeout、max_sends、`features: ["rm"]`。可用鍵見 `A/wcconf.py:1`。`webchat-fake` 的 conf 沒看。

## 三、llm 介面與 agent 這邊

- 一般 agent 的模型：`S/agent-src.md:23` 的 `agent/llm` 一行；`S/agent/02-llm-tools.md:6-10`（第14條）：`X agent llm set <路徑> [參數...]`，參數每次呼叫都帶，換 model、effort 就是同一路徑換參數。執行中可換，沒有叫 `agent model` 的呼叫（`S/` 全文搜過沒有）；`ext/compact.md:16` 只是沿用同一個 llm。
- llm 介面請求：stdin 只有 `system`／`history`／`tools`（`S/llm.md:19`）；沒有 model／effort 欄位。llm kernel 才有：`llm call [preset] --model --effort`（`S/llm-kernel/01-定位與模型名單.md:26-37`）。
- `webchat-llm` 收的是 argv：`<W> [--model M] [--effort E] [-t S] [--keep]`（`A/webchat-llm:2,65-66`）；argv 不認得回 2（`:76`）；stdin 多帶的欄位有沒有被丟掉或報錯，沒逐行驗。
- `agentwca.py` 只管 `wca new`（`A/agentwca.py:47-50`），不碰 model／effort；`wca.md:13` 說換 W、換模型靠 `agent llm set`。

## 四、wca 規範有沒有提

- `S/wca.md:13`（0.3.0 第1條）只在「帶的參數（例如 --model）」與換模型＝`llm set` 提到 model；effort 一個字沒提。
- `P/04b:165,204,206`：範例 `--model "<模型名>"`、argv 含 `--effort E`。03b、04b 沒有把 model／effort 列成「不做」或「拿不準」。
- `P/02a:99` 列了「對話開始後不能換」；`P/04c:341` 把「真頁面不試 `--model`、`--effort`」寫成第五站界線（怕被頁面記成預設）。

## 五、先例：eca 與 hire

- eca：`A/eca-llm` 把後面的 CLI 旗標原樣傳給 CLI（例如 `--model haiku`，`:2`）；`eca-claude`、`eca-claude-sub` 的 `agent/llm` 只有 `eca-llm claude --dangerously-skip-permissions`，沒有 model 也沒有 effort 鍵。`S/eca.md` 無 model 條文。effort 在 eca-llm 內有沒有特別處理，沒逐行查。
- `aos9-hire`：`--model M` 寫進 `.hire` 與 `occupant.json`，組成 `eca-llm claude ... --model haiku`（`proto9/install/hire/README.md:179`）；`reseat --model M` 換模型（:207）。hire 沒有 effort 旗標（grep 無）。`litellm` 有 `--effort`（`A/llm/litellm:11`）。

## 六、使用者原話

`proto9/spec/aos-原話/` 找不到使用者談 MaiGPT／wca 的模型、effort 的段（搜過「effort」「思考力度」「選模型」配 MaiGPT／wca／網頁）。只有 effort 指他自己調 Claude Code 畫面的 effort（第 511、586、587 段），與 wca 無關。12-14 那句「如何讓wca…設置模型和effoat」要等原話檔收進去才有段號。

## 七、清單

| 項目 | 已有 | 沒有 | 要看真頁面 |
|---|---|---|---|
| 指定模型 | 腳本、W、webchat-llm 全串好；假頁面測過 | 活樹 W 的 features 沒開（現在回 2）；wca.md 沒寫 | 真頁面選得動 |
| 指定 effort | 同上 | 同上；wca.md 沒提 effort | 同上 |
| 中途換 | 換模型＝`llm set`＝下次換新對話 | 對話內換模型頁面不給 | 思考力度對話中能不能改 |

**要看真頁面才知道（使用者放行才能碰）**
1. `pickModel`、`pickEffort` 在真頁面真的點得動、點完按鈕字有變。
2. 新開對話時預設是哪個模型、哪個 effort；頁面會不會記上次選的；選了會不會被存成帳號預設。
3. 思考力度鈕晚出現多久；`readyMs` 15 秒夠不夠。
4. 思考力度在對話開始後能不能改。
5. 「預設」檔位實際是什麼力度（頁面寫「跟隨助理設定」）。
7. 有沒有網址參數或帳號設定頁可預設模型；選項清單現在有哪些。

## 還查到但沒寫進來的

`P/01d:22-24` 通則；`webchat-fake` 的 conf 沒看。
