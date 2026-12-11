這夾是 webchat proc 的「頁面那半」：Tampermonkey 腳本 `maigpt.user.js`，加上測它的假聊天網頁與 `test.sh`。webchat proc 本身（W）在 [agent-1207](../agent-1207/README.md)。

# maigpt-1209：MaiGPT 的頁面那半（webchat proc 的分頁腳本）

← [proto9](../../README.md)｜設計：[MaiGPT網頁聊天最小版做法-1209](../../../thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md)｜接口：[webchat介面](../../spec/aos/webchat.md)、[wca](../../spec/aos/wca.md)｜12-10 起，線 p9-wca-1210（[施工計劃第五節](../../../wf/ws/eca-aos/p9-wca-1210/04c-施工計劃.md)）

## 是什麼

12-09 的最小版是一個常駐的橋加一支 llm 小殼，每次都開新對話、整段貼。12-10 照 webchat介面重做：那三個檔（橋、小殼、假腳本端）都拿掉，改成

```
agent（wca）─ llm 是 webchat-llm ─ W webchat send ─> W（webchat proc，127.0.0.1:41319）
                                       MaiGPT 分頁的腳本 ─ 長輪詢 ─┘
```

- **W**：`kernel exec` 起的一隻 proc（原始碼夾 `$AOS_HOME/src/webchat-maigpt`，出廠設定 `{"port": 41319, …}` 不含網址；程式在 `agent-1207/webchat`）。對話、排隊、字數上限、返回碼都在 W 這邊。
- **腳本**：他 Chrome 裡 MaiGPT 分頁上的 `maigpt.user.js`，向 W 要事做（送一句、刪一段），在頁面上開新對話或用網址開舊的、填字、送出、等答完，把回答連同那段的編號送回 W。
- **webchat-llm**：agent 的 llm 轉接，同一段對話接著送、只送新的幾則（`agent-1207` 的 README 有全文）。

| 檔 | 做什麼 |
|---|---|
| `maigpt.user.js` | Tampermonkey 腳本（0.3.4）。**跟網頁長相有關的全在檔頭 `CONFIG` 一區**，12-09 照真頁面填好（對照 [真頁面DOM-1209](真頁面DOM-1209.md)）；使用者只要填主機名，其餘可選 |
| `真頁面DOM-1209.md` | 真頁面 12-09 的 HTML 事實（選擇器、答完的記號、網址、刪對話、模型、上傳檔案），頁面改版時拿來對 |
| `only-from-hook` | 可選的 before_call／before_send 擋人 hook：`--from` 不在 `<hook 檔>.allow` 裡就擋 |
| `fake-chat.html`、`fake-env.js`（`<head>` 最前面：假瀏覽器那層，並在腳本該跑的時間點插入腳本）、`fake-chat.js`、`fake-chat-side.js`、`fake-config.js`、`gm-shim.js` | 測試用：照真頁面結構做的假聊天頁（選擇器跟真的一樣；有側欄、新對話、所有對話頁、刪除選單、反問面板）、測試時疊在 `CONFIG` 上的幾格（W 的埠、短一點的等待）、在無頭瀏覽器裡代替 Tampermonkey 的幾個函式 |
| `test.sh`、`test-page.sh` | 一鍵測試，見下面 |

## 怎麼試

```sh
proto9/experiments/maigpt-1209/test.sh <新的空夾> --proto <git archive 抄出的 agent-1207> [--headless <chrome-headless-shell>|none]
```

- **第 2 節**：腳本本身，在一個用完即丟的無頭 Chromium（新的空 profile、`--disable-web-security`，只開 127.0.0.1 上的假頁）裡跑，向一隻真的 W 要事做；沒給 `--headless` 就找 `~/.cache/ms-playwright/` 底下現成的，找不到印 SKIP。**第 3 節**：同樣的瀏覽器與假頁，再起一個 kernel、一隻 wca（`defs/wca-fake`，llm 是 `webchat-llm <W>`），真的走完 `agent ask`、接著同一段、`wca new`、一次性問答。**第 2、3 節都要 `--proto`**（W 在原型的複本裡起），沒給就印 SKIP；因此不帶 `--proto` 什麼都沒測。
- 原型的乾淨複本：`git archive HEAD proto9/experiments/agent-1207 | tar -x -C <夾>`，`--proto` 指到裡面的 `proto9/experiments/agent-1207`（要測工作樹裡還沒交的東西就改用 `cp -r`）。
- 最後一行 `TOTAL: N PASS, M FAIL`；起的行程最後都收掉。要 headless Chromium，跑一次約 5 分鐘。
- 第 2 節用的是**腳本本來的 `CONFIG`**（真頁面的選擇器），只在後面疊 `fake-config.js`；所以假頁面的結構要跟真頁面一樣，真頁面改版時兩邊一起改。
- W 與 wca 那邊（不要瀏覽器）的測試是 `agent-1207/run-webchat.sh`，對的是 `tests/fake-page`（一支 Python 假分頁）。

## 他本人要做的（安裝，短）

接上真頁面的整套步驟（起 W、U1～U5、實機驗證那段、哪些只有他能看）寫在 [施工計劃第五節](../../../wf/ws/eca-aos/p9-wca-1210/04c-施工計劃.md)；這裡只放安裝：

1. **WSL：用 kernel exec 起 W**（不再有「橋」，也沒有 `nohup` 起的常駐檔）：

   ```sh
   K=~/.aos/run/K                       # 他的 kernel 根；沒有就 kernel $K & 先起一個
   aos req $K kernel exec $AOS_HOME/src/webchat-maigpt       # 印 W 的名字，W＝$K/kernel/procs/<名字>
   aos req $W webchat status                                  # offline（第二行：no tab is polling）；腳本接上後變 idle
   ```

   埠出廠是 **41319**（`conf.json` 的 `port`）。不要用 47319：它落在這台 WSL 的隨機埠範圍（44620～48715）裡，mirrored 網路下會被別的連線臨時佔掉（使用者 12-10 第 357 段）。要換埠就改自己那份 `conf.json`（先 `cp -r $AOS_HOME/src/webchat-maigpt` 到 `$AOS_HOME` 外面再改），腳本的 `CONFIG.webchat` 跟著改。
2. **Chrome**：裝 Tampermonkey；到 `chrome://extensions` → Tampermonkey 的「詳細資料」打開「允許使用者指令碼」；新增腳本、整份貼上 `maigpt.user.js`。12-09 裝的那份舊腳本要**停用**（不然兩個腳本搶同一個分頁）。
3. **填格**（見下一節）：**主機名這一格你自己填**——檔頭 `// @match        https://MAIGPT-HOST-FILL-ME/maigpt*` 的 `MAIGPT-HOST-FILL-ME` 換成 MaiGPT 網址的主機名（repo 裡不寫主機名，所以只改你 Tampermonkey 裡那份）。其餘 `CONFIG` 已照真頁面填好；要改字數上限（預設 30 萬字元）再改那一格。模型與思考力度不在腳本裡填：由每一次呼叫帶（`webchat new|send --model/--effort`、wca 寫在 `agent/llm` 那行的 `--model`），而且要 W 的 `features` 開了 `model`、`effort` 才收（出廠只開 `rm`）。
4. 開一個 MaiGPT 分頁，網址是 `https://<主機>/maigpt#aos`（**第一次開時**後面要有 `#aos`；之後點「新對話」網址會變、`#aos` 會不見，沒關係，腳本記在這個分頁裡，重新整理也還認得）、釘選；設定 →「效能」→「一律保持這些網站處於活動狀態」加這個網站。他自己用另開分頁（沒帶 `#aos` 開的分頁腳本不動）。注意：用 Chrome「複製分頁」複製 aos 分頁，新分頁也會被當成 aos 分頁。
5. **看接上了沒**，兩步，缺一不可：
   - **U3（Windows 通不通）**：在 **Windows 的 Chrome** 網址列打 `http://127.0.0.1:41319/status`。該看到一行 JSON 錯誤 `{"error": "missing or wrong X-Aos-Bridge header"}`（403）。看到這行＝Windows 的 Chrome 連得到 WSL 的 127.0.0.1；打不開、連線被拒＝不通。這台 WSL 用的是 **mirrored 網路**（Windows 與 WSL 共用 127.0.0.1），理論上通；**通不通要實測，沒人試過**。在 WSL 裡 `curl` 只證明 WSL 自己連得到自己。
   - 腳本接上：WSL 裡 `aos req $W webchat status` 印 `idle`（腳本來要事做了才會）。
6. 叫它：`aos req $W webchat send -t 120 '只回一個字：好'`（開新對話、送一句、印回答、對話留著，最後印那段的 id）；`aos req $W webchat ls`、`aos req $W webchat rm c1`。起一隻 wca、讓 agent 用它：原始碼夾範本在 [agent-1207 的 README](../agent-1207/README.md)（`agent/llm` 寫 `webchat-llm <W 的絕對路徑>`）。要再擋失手：`aos req $W webchat hook before_send add -b <hook 檔>`，hook 檔可用 `only-from-hook`（`cp only-from-hook ~/wc-hook && echo <那隻 agent 的名字> > ~/wc-hook.allow`）。

不想一開始就碰公司網站，可以先試 WSL 連不連得到：`python3 -m http.server --bind 127.0.0.1 8800 -d proto9/experiments/maigpt-1209`，Tampermonkey 另建一份腳本、整份貼 `maigpt.user.js`，`@match` 改成 `http://127.0.0.1:8800/fake-chat.html*`，`CONFIG` 底下（`// ==/CONFIG==` 那行後面）貼上 `fake-config.js` 的內容、把 `WEBCHAT-PORT` 換成 41319、`TEST-OVERRIDES` 換成 `{}`；開 `http://127.0.0.1:8800/fake-chat.html#aos`，照第 5 步看。

### 實機驗證時的 U1～U5（施工計劃第五節的「使用者本人的一次性準備」）

| # | 他做什麼 | 意思 |
|---|---|---|
| U1 | WSL 裡 `ss -ltnp \| grep 41319` | 只該有一行，是 W（python3）。有兩隻（例如 12-09 的舊橋還開著）就自己 `kill` 舊的那隻 |
| U2 | Tampermonkey：停用舊腳本、新增整份貼 `maigpt.user.js`、`@match` 換主機名、存檔 | 清單裡新的「aos webchat MaiGPT」啟用、舊的停用 |
| U3 | Windows 的 Chrome 開 `http://127.0.0.1:41319/status` | 看到 403 那行 JSON 錯誤（上面第 5 步） |
| U4 | 開 `https://<主機>/maigpt#aos`、釘選、加進「一律保持活動」 | 頁面正常已登入；Tampermonkey 圖示顯示 1 |
| U5 | 跟協調者說好了，驗證那段時間不在這個 #aos 分頁打字 | 之後 `webchat status` 該是 idle |

## CONFIG 的格（`maigpt.user.js` 檔頭）

12-09 照真頁面填好的（照 [真頁面DOM-1209](真頁面DOM-1209.md)；帶 `data-v-…`、`css-…` 雜湊的一律沒用）：

| 格 | 填了什麼 | 怎麼用 |
|---|---|---|
| `input` | `textarea[name="text"]` | 等它出現（開頁、點新對話後那塊可能空白一兩秒），最多 `readyMs` |
| `sendButton`、`stopButton` | `button.ant-btn-circle.ant-btn-primary`、`button.stop-response-btn` | 兩顆是整顆換掉、中間可能都不在，所以不拿送出鍵判斷答完 |
| `question` | `.message-item.message-client` | 送出後 `sentMs`（10 秒）內沒多一則 → 當成頁面沒收、回失敗 |
| `answer`、`answerText` | `.message-item.message-agent`、`.message-content-with-citations` | 最後一則是最新的；正文只抓後者，不抓「已思考」 |
| `doneMark`、`isDone` | `[data-testid="message-feedback-actions"]` | 答完＝最新一則裡有這排、而且沒有停止鍵 |
| `errorTexts` | `['很抱歉，系統暫時無法處理您的請求']` | 頁面的錯誤長得跟正常回答一模一樣（同一種框、正文、那排鈕，沒有 error class）；答完後正文**開頭**是其中一句就回 1 `page returned its error message: …`。只比開頭，回答裡引到這句不算 |
| `researchChip` | `button.selected-chip[title="深度研究"]` | 這個標籤送出後不會自己消失；開新對話後還掛著就先按掉它的 ×（× 的長相沒看過，依序試：顯示 × 的子元素、子 svg、標籤本身），按不掉就回 1、不送，免得普通問答變深度研究、白扣點數 |
| `newChat` | 照字找「新對話」的 `button`；有兩顆時挑離 `#maigpt-recent-section` 最近的（側欄那顆） | 所有對話頁另有一顆 |
| `chatId`、`offPage`、`homeUrl` | 網址的 `conversation=`；`/maigpt/chats`；`/maigpt` | 等題時發現在所有對話頁就先回 `/maigpt` |
| `modelButton`、`modelOption`、`effortButton`、`effortOption` | 見檔頭 | 只在 `model`／`effort` 有填時用 |
| `deleteChat` | 側欄 `#maigpt-recent-section .conversation-item`、開著的 `bg-gray-200/60`、`更多操作`、`li[data-menu-id="delete"]`、確認 `.ant-modal-confirm .ant-btn-dangerous`、提示 `.ant-message-notice`「刪除成功」 | W 的 `rm` 用（只刪腳本自己開過的那幾段）；`null`＝`rm` 回 notsent、不刪 |
| `sentMs`、`slowMsPer1000` | 10 秒，每 1000 字加 0.3 秒 | 30 萬字時頁面會卡約 45 秒；等送出鍵、等新的一則問題、等回答開始都照字數放寬（30 萬字約 100 秒），而且先跟 W 說「我可能這麼久不出聲」，W 不會把卡住當成分頁不見 |
| `loginMark` | 輸入框與 `#maigpt-recent-section` 都不在（**推測**） | 隔 2 秒看三次都是才算登出 |
| `errorBox`、`choicePanel` | `errorBox` 是 `null`（另一種「別處跳出來的錯誤框」，真頁面沒看過）；`choicePanel` 是 `.ask-tray`（反問面板，12-09 在真頁面看到：它取代輸入框、按略過才回來），`choiceSkip` 是略過鍵 `.ask-tray__skip-btn`，`readChoice` 讀題目與選項 | `errorBox` 是 `null` 時頁面出錯就等到 `startMs` 沒答案回失敗；反問面板出現時把題目與選項接在回答後面（`[MaiGPT asks back]` 一段）、再按略過 |

使用者可選的格（預設都是 `null`＝不動）：

| 格 | 例子 | 有填時 |
|---|---|---|
| `model` | `'Claude Sonnet 5.5'` | 每段新對話送第一句前選好（對話開始後頁面不准換）；照選項文字開頭比對，對到零個或兩個以上（例如 `'GPT-6.1'`）就回失敗、不送，不默默用別的模型 |
| `effort` | `'高'`（預設／關閉／低／中／高） | 同上；那顆鈕可能晚出現，等最多 `readyMs`（15 秒），沒出現（例如模型不會思考）就回失敗、不送 |

字數上限 `maxChars`：**預設 300000**（算字元數，跟 `textarea.value.length` 同一種算法）。這個數字是**他定的**（12-09，原話檔第 258 段）：Windows session 實測送到 30 萬字元都成功、模型讀到整段，更大的沒量。要送的字超過就不送、回 notsent（W 的 `send` 返回 1），說 `input too long: N chars, limit 300000 (CONFIG.maxChars); not sent`。W 自己的 `limit`（`conf.json`，出廠也是 300000）更早擋：超過就回 2、根本不交給分頁。改成 `null`＝不設限。另外不管 `maxChars` 怎麼設都會查兩樣：輸入框有 `maxlength` 而且字比它長 → 不送；填完讀回來長度不一樣（被頁面截掉）→ 清掉輸入框、不送。送出後頁面沒多一則問題（被擋）→ 10 秒內回失敗。都不會拆成好幾則送、也不會改成上傳檔案（那要他決定）。


## 自己定的（設計沒寫的）

協定本身（腳本與 W 之間：`GET /script/next?wait=25` 長輪詢、`POST /script/beat` 心跳、`POST /script/answer`、`POST /script/log`、`GET /status`；工作有 `send` 與 `rm`；失敗帶代碼 notsent→1、sent→3、gone→4、human→5）寫在 12-10 的 04a「跟分頁的協定」，W 這邊的實作在 `agent-1207/wcpage.py`。腳本這邊自己定的：

- **每個請求要帶 `X-Aos-Bridge` 標頭**（`CONFIG.token`，值不拘；W 的 `token_file` 給了就要等於檔裡的字）。別的網頁要送自訂標頭得先過 preflight，W 一律不答應，所以他瀏覽的網頁打不進 W；Tampermonkey 的 `GM_xmlhttpRequest` 不受這個限制。標頭名是 12-09 起的舊名，沒改。
- 分頁有事做時每 0.5 秒左右打一次心跳；W 在 `gone` 秒（預設 10）沒聽到就當分頁不見了。例外：腳本在填長字、送出前先說「接下來可能 N 秒不出聲」（心跳帶 `quiet`，最多 600 秒），這段時間內不算不見（因為 30 萬字時頁面卡約 45 秒）。分頁最後一次長輪詢結束後 5 秒內還算在線。
- 腳本裡的「等一下」都用向 W 的心跳請求來等（W 扣著那個請求幾百毫秒再回）：背景分頁的計時器會被 Chrome 放慢，網路回應不會。
- `#aos` 只在分頁載入時看一次，記在這個分頁的 sessionStorage：點「新對話」後網址會被換成 `?inboxId=…&conversation=…`、`#aos` 就掉了（12-09 真頁面看到）。
- 開工前看到「停止」鍵還在（上一則還在出字）、或輸入框裡有人打到一半的字，就回 notsent，不去按、不蓋掉。
- **答完沒**：最新一則回答裡出現那排「複製、讚…」而且沒有停止鍵才算答完；再看正文開頭是不是 `errorTexts`。停止鍵不見、那排卻 `endMs`（5 秒）都沒出現＝被停掉或出錯，回 sent 並說寫了幾個字。出字中不看「幾秒沒變」。
- **腳本自己的上限**：W 給的秒數再加 `graceMs`（15 秒）還沒答完，腳本自己按停止、回 sent；W 連不上、叫不了停時也不會卡死。
- 選模型、思考力度、填字、刪對話的每一步都「等到出現、有逾時」（3～10 秒），找不到就回清楚的英文錯誤。模型與思考力度由每個工作帶來（`model`、`effort`），選的方式照 CONFIG 兩格的說明。
- 送出去的字是 W 給的整段（`webchat-llm` 攤平：第一行 `[aos]`，側欄看得出是 aos 開的，接 `[system]`、各則訊息、工具說明）；腳本只填字、不改字。接著同一段時只送新的幾則（前文留在頁面上）。
- **開同一段**：用網址 `?conversation=<id>` 打開，等 `openedMs` 內看到前面的訊息，看不到就當這段不在了（gone，W 回 4）。腳本記下自己開過的頁面編號（GM 儲存），`rm` 只刪這些、而且**只靠網址的 `conversation=<id>` 認**，不看側欄第幾列、不看標題：側欄裡（有某段的屬性帶著這個 id 就用那段，沒有就用標成「開著」的那唯一一段）才刪，否則不刪；刪完等「刪除成功」提示或那個元素不在，最多 10 秒。他會同時在用，側欄不是只有腳本在動，所以不數側欄有幾段。
- **填字**（0.3.3）：點「新對話」後，真頁面的舊輸入框（空的、還在頁面上）會留 0.4～1 秒，接著一段沒有輸入框，再畫一個新的（12-10 claude-win 量的）；所以要等到畫面上的輸入框**不是點之前那個元素**、是空的、維持 `settleMs`（0.3 秒）才填，不靠固定等幾毫秒（舊框過了 `readyMs` 還在才用它）。填字前一刻重找畫面上的那個輸入框；填完等送出鍵亮（同名的元素有好幾個時，只看畫面上看得到的、離輸入框最近的那顆）。沒亮就清空、確認是空的，照 `CONFIG.fillOrder` 換下一種：原生 setter＋`input` → `execCommand('insertText')`（瀏覽器自己打，事件是 trusted）→ 人打字會有的那串事件 → 用頁面自己的 `unsafeWindow` 做 setter＋事件（腳本沒被隔離時跳過）。輸入框中途被換成新的，同一種再填一次。一律不疊字；都不成回 notsent，訊息列出每種讀回幾個字、輸入框還在不在、送出鍵狀態、分頁前景背景、有沒有焦點、畫面上有幾個輸入框與送出鍵、腳本跑在哪（`GM_info`）。成功時 W/log 記一行用的是哪一種。
- **分頁看不到時**（0.3.4）：**0.3.4 在真頁面（專用 Chromium，不經 Tampermonkey）驗過出廠設定、背景 6 分鐘、被停掉那句與按停後緊接的工作、address 模式（12-11 13:10，見本段末）；只剩 Tampermonkey 本身的三點（①②③）要重貼後看 W/log 那兩行才知道。** 還沒在真頁面驗的項目：① `@run-at document-start` 在 Tampermonkey 裡真的早於頁面自己的程式、包 rAF 那層裝得上；② Worker 在 Tampermonkey 裡建得起來（`Blob` URL，頁面沒 CSP，但沙盒模式看不到；建不起時退回 setTimeout，W/log 有 `timers by setTimeout`）；③ 包到的 rAF 是頁面真的在用的（W/log 的 `the page's requestAnimationFrame is ours: yes|no`，開頁後與 load 後 5 秒各一行）；④ hidden 6 分鐘以上（Chrome 把層層套的計時器壓到每分鐘一次後，Worker 計時與補畫面的節拍還正常）；⑤ 工作之間（長輪詢期間）hidden 時的補畫面節拍（約每 250 ms，Worker 計時）；⑥ hidden 時不拿舊框（新框等不到就回 notsent，不打進失效的舊框）；⑦ `sendJob` 在 `quiet()` 之後、按送出之前的重查（輸入框值等於 prompt、送出鍵 enabled；不成就再填一次、還不成回 notsent）；⑧ `newChatBy: 'address'` 模式。
  12-11 12:38 真頁面（專用 Chromium、腳本由 CDP 在頁面一開始注入，**不經 Tampermonkey**；分頁擋在另一頁後面，全程 hidden）：①③ 在真頁面上驗到（W/log 開頁與 load 後 5 秒兩行都是 `ours: yes`），Tampermonkey 裡的時間點與沙盒沒驗；② 在真頁面上 `timers by worker`（建得起），Tampermonkey 裡沒驗；出廠設定 hidden 開新對話 1.9 秒與 1.6 秒、甲 6.6 秒答完、刪對話 0.9 秒；被停掉那句（`-t 8` 乙）回 3、7.3 秒按了停。④⑤⑥⑦⑧ **沒驗到**：按停之後緊接的刪除（約 0.05 秒後）被腳本以「還在出字」擋下（回 1，3 秒後再刪就成），照停止條件整串停下，6 分鐘那步與 address 模式沒跑。
  12-11 13:10 修了按停後緊接的工作（上一條）之後再跑一次（同樣不經 Tampermonkey、全程 hidden，4 句）：④ 驗到——背景 6 分鐘後送甲，新對話 2.0 秒、6.3 秒答完；⑤ 驗到——這 6 分鐘沒工作，之後新對話照常換得出；⑧ 驗到——address 模式 hidden 重載後 5.4 秒答完，**但答完時網址仍沒有對話編號，W 當成「沒上過頁面」只刪了自己的表，那段留在頁面上**（address 模式不是出廠；當天下午在假頁面修了，見下面「新對話的編號」，真頁面沒再跑）；被停掉那句回 3，停止鍵 0.8 秒後收，緊接著送下一句 0、刪兩段都 0。⑥⑦ 仍沒走到（每次都等到新框、填字一次就成，退路沒用上）。①②③ 在真頁面上 `ours: yes`、`timers by worker`，Tampermonkey 裡沒驗。
  現況：12-10 四回實機（分頁在背景 13:31、視窗最小化 15:58 兩回點「新對話」後換不出新輸入框，前景兩回換得出）。真頁面（Vue + ant-design-vue）換輸入框那段靠 `requestAnimationFrame`，Chrome 不給 hidden 分頁畫面，新框永遠不來、失效的舊框一直掛著。12-10 傍晚 V2 在真頁面驗過：把 rAF 換成自己代跑的版本，hidden 時新對話 2.3 秒、回答照常出字、答完判得出、刪對話也成。0.3.4 照這個做成出廠：
  - `CONFIG.frames` 出廠 `'pump'`（只有 `'pump'` 與 `null`；`null` = 不碰頁面的 rAF；舊的 `'timer'` 拿掉）。看得到時照用瀏覽器的 rAF；hidden 時頁面要的畫面排進腳本自己的佇列，由腳本代跑；變 hidden 那一刻已向瀏覽器要、還沒跑的那幾格取消原生的、接進自己的佇列；變回 visible 全部跑掉。
  - `@run-at document-start`：判定是 #aos 分頁後立刻包 rAF，早於頁面自己的程式；要 DOM 的（`loop()` 等）等到 `DOMContentLoaded`（`readyState` 不是 `loading`）才開始。
  - 計時用 Worker（`Blob` URL 建的）：`localSleep` 由 Worker 的 `setTimeout` 回訊，不受背景分頁壓慢（hidden 的 `setTimeout` 每秒最多一次，hidden 超過 5 分鐘、層層套的壓到每分鐘一次；Worker 裡不受此限）。建不起 Worker 退回 `setTimeout` 並在 W/log 說一次。`pause()` 照舊是 W 拿住的請求，結束時照舊 `runFrames`。
  - 沒工作時也有節拍：hidden 且佇列有東西時，由 Worker 計時約每 250 ms 跑一次 `runFrames`（含工作之間的長輪詢期間）；佇列空就不排。
  - hidden 時不拿舊框：`openNewChat` 等不到新框，只有 `visibilityState === 'visible'` 才退回用舊框；hidden 直接回 notsent，訊息帶 tab hidden、page frames 的模式與包到的 rAF 是否是我們的。
  - 確認包到的是頁面真的在用的 rAF：DOMContentLoaded 後（`up in this tab` 那行）與 load 後約 5 秒各檢查一次 `W.requestAnimationFrame === 我們裝的那個`，寫進 W/log；`frames: null` 時寫 `page frames left alone`。
  - `sendJob` 在 `quiet()` 之後、按送出之前再查一次輸入框（重抓）與送出鍵；不成立再填一次，還不成立回 notsent（此時還沒送出）。
  - `CONFIG.newChatBy: 'address'` 仍是開關（不點鈕，讓分頁載入 `homeUrl`，W 把工作交回來 resumed 再填字），**出廠仍是 `'click'`**：12-10 真頁面 V3（address）兩次沒過、原因不明；載入網址開的新對話在送第一句前沒有編號。假頁加了 `?hidden=1`（沒有畫面的分頁）、`?late=1`（腳本比頁面晚）、`?redraw=ms`（quiet 之後框被換掉）、`window.__fakeFrames = {asked, ran}`；測試 2.39a–i 驗上面各點。
  - 按停之後等停止鍵消失、開工遇到停止鍵先等（**0.3.4 含 12-11 下午這個修正**，版本號不變）：12-11 真頁面 `-t 8` 那句腳本按了停、回 3，約 0.05 秒後的 rm 到了，停止鍵還在（真頁面按停後要等伺服器收尾才收鍵），被當成「還在出字」丟 notsent、回 1，3 秒後再 rm 才成；按停後緊接的 send 也會一樣被擋。修法兩層：乙，腳本自己按停（W 叫停、自己的上限）之後先等停止鍵消失才回報這件工作，上限 `CONFIG.stopGoneMs`（10 秒），到了還在就照原結果回（返回碼不變），W/log 有 `the stop button went N s after stop was clicked` 或 `was still shown 10 s after ...`；甲，`pageFree`（send 與 rm 都走）開工看到停止鍵先等它消失，上限 `CONFIG.busyWaitMs`（5 秒），消失就照常往下，5 秒後還在才回 notsent（訊息 `(the stop button stayed 5 s)`），所以真的有人在這分頁出字時，最慢 5 秒多回 1。假頁面開關 `?stoplinger=ms`（按停後停止鍵再留 ms）與 `?selfbusy=1`（頁面自己寫一則很慢的回答）；測試 2.40a–e（a 把兩個上限設 0 重現當天的失敗）。
  - 新對話的編號（**0.3.4 含 12-11 下午第二個修正**，版本號不變；只在假頁面驗過）：12-11 13:17 真頁面 address 模式答完時網址還沒有 `conversation=`，腳本回給 W 的編號是空的，W 把空當成「這段從沒上過頁面」，`rm` 只從自己的表拿掉就回 0，頁面上那段留著。假頁面重現時還看到更糟的一種：點「新對話」後網址若還留著前一段的編號（真頁面 0.4 秒就換，沒遇過），舊腳本把**前一段**的編號報給 W、還記成自己開的，之後 `rm` 刪到的是前一段（測試 2.41c 裡那段是使用者原有的）。原因兩側都有：腳本照抄網址、沒等編號；W（agent-1207，這條線不改）把「沒有編號」一律當成「沒上過頁面」。修法：(1) 心跳與回答只報這件工作自己的編號——新對話是工作開始後網址才出現的編號，舊對話是 W 要的那段，不再照抄網址；(2) 答完時新對話還沒編號，等最多 `CONFIG.idWaitMs`（10 秒），等到就照常（W/log `the new chat's id showed in the address N s after the answer`）；(3) 等不到（或送出後還沒編號就結束），告訴 W 這段的編號是 `aos-no-id`（不是空），W 照樣記著；之後 `rm` 它回 1，訊息 `... cannot open it to delete it: the chat may still be on the page (delete it there by hand, then "webchat forget" it)`，`send --conv` 它也回 1、不送。出廠的 `'click'` 有同一個洞（網址慢於回答時），一起補了。假頁面開關 `?idlate=ms`（新對話網址的編號晚 ms 才出現，`-1` 永不出現；記在分頁裡，整頁重載後仍有效）、假頁回答 `LIST CHATS`（列出頁面上還有哪些對話，給測試看刪掉沒）；測試 2.41a–d。
  - 假頁面上真的切到背景 6.5 分鐘（12-11，看得到的 Chromium、分頁擋在另一頁後面；同頁一條 setTimeout 鏈最後一分鐘的間隔 60 秒，表示 Chrome 的長時間背景壓制已生效）：沒工作時頁面要一格畫面 251 ms 就跑到；接著送一句，新對話 2.5 秒、整句 4.1 秒答完、刪對話成。假頁要加 `?net=1`（答案出字由 Worker 計時，像真頁面的網路事件）；不加時是假頁自己的計時器被壓到每分鐘一次、答不完，不是腳本的事。
- MaiGPT 反問的面板：把它的問題與選項接在回答後面（`[MaiGPT asks back]` 一段），再按「略過」關掉。
- `only-from-hook` 的名單放在「hook 檔名＋`.allow`」，一行一個名字；沒寫 `--from`（記成 `-`）也擋。


## 還缺什麼、哪些沒自動驗到

**只有他能試的**（假頁測試用的是照真頁面做的假頁、代替品 `gm-shim.js`，不是真的 Tampermonkey 也不是真的 MaiGPT）：實機驗證怎麼做（哪些由第五站代做、哪些只有他本人看得到）全寫在 [施工計劃第五節](../../../wf/ws/eca-aos/p9-wca-1210/04c-施工計劃.md)：「使用者本人的一次性準備」U1～U5、「準備好之後第五站自己做的實機驗證」R0～R12、「要使用者本人看的」P1～P7。其中本來列在這裡的各項，現在的去處：

| 本來的疑問 | 在第五節哪裡 |
|---|---|
| Windows 的 Chrome 連不連得到 WSL 的 127.0.0.1 | U3 |
| 背景分頁、釘選分頁放一整天會不會被 Chrome 凍住 | U4、P5 |
| 真的 Tampermonkey 收不收這個腳本頭（`@match`、`@noframes`、`@connect 127.0.0.1`） | U2 |
| 程式填字（油猴裡第一次在 12-10 R1 沒成，0.3.3 改成換法再試、失敗講清楚） | R1 |
| 油猴腳本在真頁面刪對話；側欄一段有沒有帶 conversation id | R5 |
| 長回答（正文拆成很多塊、出字中整塊重建） | R3 |
| 被停掉時那則有沒有那排鈕（有的話半截字會被當成答完） | R4 |
| 字數上限在哪、長字時頁面卡多久 | P7（上限只量到 30 萬） |
| 用網址開被刪掉的對話時頁面的樣子 | R6 |
| 登出頁、反問面板、他在那頁打字時 | P2、P4 |
| `model`／`effort` 在真頁面選 | P6（第五站不碰模型選單） |
| 深度研究的標籤 ×、頁面別的錯誤字樣（只看過 `很抱歉，系統暫時無法處理您的請求`） | P7 |

**自動驗到的**：W 與 wca 全部（`agent-1207/run-webchat.sh`）；腳本在真的瀏覽器引擎上對假頁跑（第 2 節：側欄的「新對話」、網址換掉後 `#aos` 不見與重新整理後仍認得、等輸入框出現、送出鍵與停止鍵整顆換掉、只抓正文不抓「已思考」、答完看那排鈕、被停掉、W 的逾時與腳本自己的上限、錯誤字與反問面板、登出、輸入框有字、所有對話頁、選模型與思考力度、填字沒被收、換填法、新對話後輸入框晚換新、同名的隱藏元素、字數、頁面的錯誤回答、深度研究標籤、刪與不刪、沒 `#aos` 不動、分頁關掉、用網址開同一段）；wca 接 W 與腳本走完一輪（第 3 節）。

**沒做的**：工具呼叫由 `webchat-llm` 在字裡約定（真模型照不照要實機看，R10）、W 開機自己起、超過字數時拆開送或改上傳檔案（等他決定；上傳檔案的頁面事實記在 [真頁面DOM-1209](真頁面DOM-1209.md)）、改名、搜尋。
