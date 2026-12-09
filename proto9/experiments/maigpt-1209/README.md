這夾是「MaiGPT 網頁聊天接進 llm kernel」的最小版：Tampermonkey 腳本、橋、小殼 `maigpt-llm`，加上測它們用的假聊天網頁、假腳本端與 `test.sh`。

# maigpt-1209：MaiGPT 接進 llm kernel（最小版）

← [proto9](../../README.md)｜設計：[MaiGPT網頁聊天最小版做法-1209](../../../proto8/thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md)｜使用者 12-09 09:04 點頭（原話檔第 250 段）

## 是什麼

agent 問模型時，經一隻專用的 llm kernel（上限 1）叫 `maigpt-llm`；`maigpt-llm` 把題目送到 WSL 裡常駐的「橋」；他 Chrome 裡 MaiGPT 分頁上的腳本自己向橋要題目，開新對話、貼上、送出、等它打完、把回答送回橋。每次都開新對話、整段貼（設計的 A）；不做工具呼叫。

```
agent ─ L2 llm call --model maigpt ─> L2（上限 1）─ 執行 maigpt-llm ─ HTTP ─> 橋（127.0.0.1:47319）
                                         MaiGPT 分頁的腳本 ─ 長輪詢 ─┘
```

| 檔 | 做什麼 |
|---|---|
| `maigpt.user.js` | Tampermonkey 腳本。**跟網頁長相有關的全在檔頭 `CONFIG` 一區**，12-09 照真頁面填好了（對照 [真頁面DOM-1209](真頁面DOM-1209.md)）；使用者只要填主機名，其餘可選 |
| `真頁面DOM-1209.md` | 真頁面 12-09 的 HTML 事實（選擇器、答完的記號、網址、刪對話、模型、上傳檔案），頁面改版時拿來對 |
| `bridge` | 橋：Python 標準庫，只聽 127.0.0.1；一次交一題給分頁，其他的排隊；log 預設只記長度與時間 |
| `maigpt-llm` | 小殼：照 llm介面讀 stdin、印 `{"text": …}`；返回 0 答到、1 沒問成（英文原因在 stdout）、2 stdin 或參數不對；不用 3 |
| `only-from-hook` | 可選的 before_call hook：`--from` 不在 `<hook 檔>.allow` 裡就擋（L 回 5） |
| `fake-chat.html`、`fake-config.js`、`gm-shim.js` | 測試用：照真頁面結構做的假聊天頁（選擇器跟真的一樣）、測試時疊在 `CONFIG` 上的幾格（橋的埠、短一點的等待、兩格真頁面還沒看過的）、在無頭瀏覽器裡代替 Tampermonkey 的幾個函式 |
| `fake-script` | 測試用：照同一個協定向橋要題目、回答的假腳本端（Python） |
| `test.sh` | 一鍵測試，見下面 |

## 怎麼試

```sh
proto9/experiments/maigpt-1209/test.sh <新的空夾> [--proto <git archive 抄出的 agent-1207>] [--headless <chrome-headless-shell>|none]
```

- 第 1 節：橋與小殼，用 `fake-script` 當分頁。第 2 節：腳本本身，在一個用完即丟的無頭 Chromium（新的空 profile、`--disable-web-security`，只開 127.0.0.1 上的假頁）裡跑；沒給 `--headless` 就找 `~/.cache/ms-playwright/` 底下現成的，找不到印 SKIP。第 3 節：在原型的乾淨複本上起 kernel、上限 1 的 llm kernel、一隻 agent，真的走完一輪 `agent ask`；沒給 `--proto` 印 SKIP。
- 原型的乾淨複本：`git archive HEAD proto9/experiments/agent-1207 | tar -x -C <夾>`，`--proto` 指到裡面的 `proto9/experiments/agent-1207`。
- 最後一行 `TOTAL: N PASS, M FAIL`；起的行程最後都收掉（最後一項查 `pgrep -f <工作夾>`）。三節全跑約 6 分鐘（12-09 照真頁面填完 CONFIG 後：127 PASS、0 FAIL；早上最小版是 79 PASS）。
- 第 2 節用的是**腳本本來的 `CONFIG`**（真頁面的選擇器），只在後面疊 `fake-config.js`；所以假頁面的結構要跟真頁面一樣，真頁面改版時兩邊一起改。

## 他本人要做的（安裝，短）

1. **WSL**：起橋，讓它一直開著：`nohup proto9/experiments/maigpt-1209/bridge 2>> ~/.aos/maigpt-bridge.log &`（預設埠 47319；換埠用 `--port`，腳本的 `CONFIG.bridge` 跟著改）。
2. **Chrome**：裝 Tampermonkey；到 `chrome://extensions` → Tampermonkey 的「詳細資料」打開「允許使用者指令碼」；新增腳本、整份貼上 `maigpt.user.js`。
3. **填格**（見下一節）：**主機名這一格你自己填**——檔頭 `// @match        https://MAIGPT-HOST-FILL-ME/maigpt*` 的 `MAIGPT-HOST-FILL-ME` 換成 MaiGPT 網址的主機名（repo 裡不寫主機名，所以只改你 Tampermonkey 裡那份）。其餘 `CONFIG` 已照真頁面填好；要指定模型、思考力度，或改字數上限（預設 30 萬字元）再改那幾格。
4. 開一個 MaiGPT 分頁，網址是 `https://<主機>/maigpt#aos`（**第一次開時**後面要有 `#aos`；之後點「新對話」網址會變、`#aos` 會不見，沒關係，腳本記在這個分頁裡，重新整理也還認得）、釘選；設定 →「效能」→「一律保持這些網站處於活動狀態」加這個網站。他自己用另開分頁（沒帶 `#aos` 開的分頁腳本不動）。注意：用 Chrome「複製分頁」複製 aos 分頁，新分頁也會被當成 aos 分頁。
5. 看接上了沒：WSL 裡 `curl -s -H 'X-Aos-Bridge: 1' http://127.0.0.1:47319/status` 印 `"script": "online"`；再 `printf '{"history":[{"role":"user","text":"只回 ok"}]}' | proto9/experiments/maigpt-1209/maigpt-llm` 印 `{"text": "ok"}`（或差不多的字）。
6. 起 L2、指定 agent（照 [install README](../../install/README.md) 的 `aoscall` 用法；`K`＝他的 kernel 根）：

   ```sh
   mkdir -p ~/maigpt-lk/llm && ln -s "$AOS_HOME/bin/llm-kernel" ~/maigpt-lk/.exec
   cat > ~/maigpt-lk/llm/conf.json <<EOF
   {"limit": 1, "models": [{"name": "maigpt", "about": "MaiGPT through the browser tab (no tools)",
     "llm": ["$HOME/repo/aos/proto9/experiments/maigpt-1209/maigpt-llm"], "flags": [], "timeout": 240}]}
   EOF
   aoscall $K kernel exec ~/maigpt-lk                                   # 印 maigpt-lk
   aoscall $K/kernel/procs/<他指定的 agent> agent llm set $K/kernel/procs/maigpt-lk llm call --model maigpt --from <那隻 agent>
   ```

   要再擋失手：`cp only-from-hook ~/maigpt-lk-hook && echo <那隻 agent> > ~/maigpt-lk-hook.allow`，`aoscall $K/kernel/procs/maigpt-lk llm hook before_call add -b ~/maigpt-lk-hook`。
7. **留不留對話**：預設留。要改：Tampermonkey 圖示的選單點「aos: keep / delete the chats aos makes」（記在這個瀏覽器裡）；或改 `CONFIG.keepChats`。「不留」只刪腳本這次自己開的那段：用網址的 `conversation=` 對，對不上（分頁換到別段、側欄看不出哪段是它）就不刪，橋的 log 記一行 `chat not deleted: …`。

不想一開始就碰公司網站，可以先試 WSL 連不連得到：`python3 -m http.server --bind 127.0.0.1 8800 -d proto9/experiments/maigpt-1209`，Tampermonkey 另建一份腳本、整份貼 `maigpt.user.js`，`@match` 改成 `http://127.0.0.1:8800/fake-chat.html*`，`CONFIG` 底下（`// ==/CONFIG==` 那行後面）貼上 `fake-config.js` 的內容、把 `BRIDGE-PORT` 換成 47319、`TEST-OVERRIDES` 換成 `{}`；開 `http://127.0.0.1:8800/fake-chat.html#aos`，照第 5 步問。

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
| `deleteChat` | 側欄 `#maigpt-recent-section .conversation-item`、開著的 `bg-gray-200/60`、`更多操作`、`li[data-menu-id="delete"]`、確認 `.ant-modal-confirm .ant-btn-dangerous`、提示 `.ant-message-notice`「刪除成功」 | 只在「不留對話」時用；`null`＝永遠不刪 |
| `sentMs`、`slowMsPer1000` | 10 秒，每 1000 字加 0.3 秒 | 30 萬字時頁面會卡約 45 秒；等送出鍵、等新的一則問題、等回答開始都照字數放寬（30 萬字約 100 秒），而且先跟橋說「我可能這麼久不出聲」，橋不會把卡住當成分頁不見 |
| `loginMark` | 輸入框與 `#maigpt-recent-section` 都不在（**推測**） | 隔 2 秒看三次都是才算登出 |
| `errorBox`、`choicePanel` | `null`（另一種「別處跳出來的錯誤框」與帶選項的反問面板，真頁面都沒看過） | `null` 時：頁面出錯就等到 `startMs` 沒答案回失敗；反問面板不理 |

使用者可選的格（預設都是 `null`＝不動）：

| 格 | 例子 | 有填時 |
|---|---|---|
| `model` | `'Claude Sonnet 5.5'` | 每段新對話送第一句前選好（對話開始後頁面不准換）；照選項文字開頭比對，對到零個或兩個以上（例如 `'GPT-6.1'`）就回失敗、不送，不默默用別的模型 |
| `effort` | `'高'`（預設／關閉／低／中／高） | 同上；那顆鈕可能晚出現，等最多 `readyMs`（15 秒），沒出現（例如模型不會思考）就回失敗、不送 |

字數上限 `maxChars`：**預設 300000**（算字元數，跟 `textarea.value.length` 同一種算法）。這個數字是**他定的**（12-09，原話檔第 258 段）：Windows session 實測送到 30 萬字元都成功、模型讀到整段，更大的沒量。要送的字超過就不送、回 `input too long: N chars, limit 300000 (CONFIG.maxChars); not sent`（`maigpt-llm` 返回 1）。改成 `null`＝不設限。另外不管 `maxChars` 怎麼設都會查兩樣：輸入框有 `maxlength` 而且字比它長 → 不送；填完讀回來長度不一樣（被頁面截掉）→ 清掉輸入框、不送。送出後頁面沒多一則問題（被擋）→ 10 秒內回失敗。都不會拆成好幾則送、也不會改成上傳檔案（那要他決定）。

## 自己定的（設計沒寫的）

- **橋的協定**：`POST /ask`（小殼）；`GET /script/next?wait=25`（長輪詢）、`POST /script/beat`（心跳）、`POST /script/answer`、`POST /script/log`（腳本）；`GET /status`。埠預設 47319。細節在 `bridge` 檔頭。
- **每個請求要帶 `X-Aos-Bridge` 標頭**（值不拘；`--token-file` 給了就要等於檔裡的字）。別的網頁要送自訂標頭得先過 preflight，橋一律不答應，所以他瀏覽的網頁打不進橋；Tampermonkey 的 `GM_xmlhttpRequest` 不受這個限制。
- **橋自己也排隊**（先來先交）：照設計 L2 上限 1，正常用不到；直接叫橋的兩題會一題一題做。180 秒從橋收到題目算起，含排隊。
- 分頁有題目時每 0.5 秒左右打一次心跳；**10 秒沒聽到就當分頁不見了**，回 1。例外：腳本在填長字、送出前先說「接下來可能 N 秒不出聲」（心跳帶 `quiet`，最多 600 秒），這段時間內不算不見（12-09 加，因為 30 萬字時頁面卡約 45 秒）。分頁最後一次長輪詢結束後 5 秒內還算在線；分頁關掉時正在等的長輪詢不會被交題。
- 腳本裡的「等一下」都用向橋的心跳請求來等（橋扣著那個請求幾百毫秒再回）：背景分頁的計時器會被 Chrome 放慢，網路回應不會。
- `#aos` 只在分頁載入時看一次，記在這個分頁的 sessionStorage：點「新對話」後網址會被換成 `?inboxId=…&conversation=…`、`#aos` 就掉了（12-09 真頁面看到）。
- 開工前看到「停止」鍵還在（上一則還在出字）就回 1，不去按。
- **答完沒**：最新一則回答裡出現那排「複製、讚…」而且沒有停止鍵才算答完；再看正文開頭是不是 `errorTexts`。停止鍵不見、那排卻 `endMs`（5 秒）都沒出現＝被停掉或出錯，回 1 並說寫了幾個字。出字中不看「幾秒沒變」。
- **腳本自己的上限**：橋給的秒數再加 `graceMs`（15 秒）還沒答完，腳本自己按停止、回 1；橋連不上、叫不了停時也不會卡死。
- 選模型、思考力度、填字、刪對話的每一步都「等到出現、有逾時」（3～10 秒），找不到就回清楚的英文錯誤。
- 送出的那段字：第一行 `[aos]`（側欄看得出是 aos 開的），接 `[system]`、`[user]`、`[assistant]`、`[tool result <id>]` 各段，最後一段英文說「只回最後一則 [user]」。assistant 呼叫過的工具只列名字。tools 不理。**每一次都是整段**：system＋這隻 agent 從上次 compact 以來的全部 history＋這一句，黏成一則送；不是只送這一輪。原型裡的普通 agent（alice，system 29 字）問一句短的，送出去約 220 字（固定的頭尾約 190 字）；之後每問一次就多「上一句＋上一個回答」。`maigpt-llm` 不回 usage，所以 `compact_auto`（看 usage 的 in）**不會自動 compact**，history 只會一直長，要靠手動 `agent compact`。
- 「不留對話」只刪腳本自己開的、有送出的那段（答到、被叫停、網頁報錯都算）。他會同時在用，側欄不是只有腳本在動，所以**只靠 `conversation=<id>` 認**，不看側欄第幾列、不看標題：點「新對話」後記下網址的 id；刪之前網址還是它、側欄裡（有某段的屬性帶著這個 id 就用那段，沒有就用標成「開著」的那唯一一段）才刪，否則不刪。刪完等「刪除成功」提示（只認點確認之後新冒出來的），或網址已離開這段且那個元素已不在，最多 10 秒；不數側欄有幾段（他可能同時加或刪）。刪的步驟出錯只記 log，不影響已經回出去的答案。
- MaiGPT 反問的面板（12-09 截圖）：把它的問題與選項接在回答後面（`[MaiGPT asks back]` 一段），再按「略過」關掉。
- 返回碼：沒問成的一律 1（橋沒開、沒有分頁、逾時、分頁不見、網頁報錯、登出、輸入框有字），2 只給 stdin／參數不對；不用 3。小殼先用 5 秒試連橋，連不上不等到逾時。
- L2 的 `conf.json`：模型 `maigpt`、`flags` 空（帶任何旗標都回 2）、`timeout` 240 秒（比橋的 180 長；agent 自己的 llm 上限是 300）。
- `only-from-hook` 的名單放在「hook 檔名＋`.allow`」，一行一個名字；沒寫 `--from`（記成 `-`）也擋。
- 橋的 log 寫 stderr；`--log-content` 才記全文。

## 還缺什麼、哪些沒自動驗到

**只有你能試的**（假頁測試用的是照真頁面做的假頁、代替品 `gm-shim.js`，不是真的 Tampermonkey 也不是真的 MaiGPT）：

1. Windows 的 Chrome 連不連得到 WSL 的 127.0.0.1（WSL 的 localhost 轉發）。
2. 背景分頁、釘選分頁放一整天會不會被 Chrome 凍住。
3. 真的 Tampermonkey 收不收這個腳本頭（`@match https://<主機>/maigpt*`、`@noframes`、`@connect 127.0.0.1`、選單）。
4. **程式填字**：原生 value setter＋`input` 事件——Windows session 用外掛驗過有效（送出鍵會亮、送得出去），**油猴裡還沒**。收不到時腳本會回 `the send button stayed disabled after typing`。
5. **刪對話**：確認框與「刪除成功」提示是 Windows session 用外掛試過的，**油猴腳本還沒在真頁面刪過**；側欄的一段上面有沒有帶 conversation id 也沒看到（沒有時靠「開著那段」的 class）。
6. **長回答**：正文會不會拆成很多塊、出字中整塊重建（假頁每次都重建，腳本每次重抓，應該沒事）。
7. **被停掉時的樣子**：停止鍵按下去後那則有沒有那排鈕。沒有的話腳本 5 秒後回 1；**有的話會被當成答完、把半截字當答案回去**——這點要你在真頁面停一次看看。
8. **字數上限**：前端完全不擋（沒有 `maxlength`、沒有計數）；量過送到 30 萬字元沒事、模型讀到整段，**上限在哪沒量到**，超過時頁面怎麼反應也沒看過。腳本照他定的先擋在 30 萬。長字時頁面卡住的時間（30 萬字約 45 秒）在油猴裡是不是一樣、`slowMsPer1000` 夠不夠寬，要他試。
11. **深度研究的標籤**：× 長怎樣沒看過，腳本是照猜的三種方式按。
12. 頁面那句錯誤只看過一種（`很抱歉，系統暫時無法處理您的請求`）；別的錯誤字樣要看到再加進 `errorTexts`。
9. 登出頁、帶選項的反問面板真的長怎樣；他在那頁打字時。
10. `model`／`effort` 在真頁面選：選項的字、點了之後面板會不會自己關（腳本另外按一下 Esc）。

**自動驗到的**：橋與小殼全部（第 1 節）；腳本在真的瀏覽器引擎上對假頁跑（第 2 節：側欄的「新對話」、網址換掉後 `#aos` 不見與重新整理後仍認得、等輸入框出現、送出鍵與停止鍵整顆換掉、只抓正文不抓「已思考」、答完看那排鈕、被停掉、橋的逾時與腳本自己的上限、錯誤字與反問面板〔填了與 `null` 兩種〕、登出、輸入框有字、所有對話頁、選模型與思考力度〔對、找不到、對到兩個、模型不會思考、思考鈕晚 3 秒出現〕、填字沒被收、字數〔剛好 300000 過、300001 擋、改小的 `maxChars`、`maxlength`、被截掉、被擋、長字讓頁面卡 12 秒而橋的不見上限只有 4 秒〕、頁面的錯誤回答〔開頭是那句才算錯〕、深度研究標籤〔按掉、按不掉〕、刪與不刪〔確認框晚 2.5 秒、網址對不上、側欄看不出哪段〕、沒 `#aos` 不動、分頁關掉）；接 llm kernel 與 agent（第 3 節）。

**沒做的**：B（認出同一段對話只送新句）、工具呼叫、橋開機自己起、超過字數時拆開送或改上傳檔案（等你決定；上傳檔案的頁面事實記在 [真頁面DOM-1209](真頁面DOM-1209.md)）、釘選、改名、搜尋。
