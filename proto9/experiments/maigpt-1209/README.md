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
| `maigpt.user.js` | Tampermonkey 腳本。**跟網頁長相有關的全在檔頭 `CONFIG` 一區**（選擇器、怎麼算打完、新對話與刪對話要點哪幾下、`@match` 網址），其餘邏輯寫完了 |
| `bridge` | 橋：Python 標準庫，只聽 127.0.0.1；一次交一題給分頁，其他的排隊；log 預設只記長度與時間 |
| `maigpt-llm` | 小殼：照 llm介面讀 stdin、印 `{"text": …}`；返回 0 答到、1 沒問成（英文原因在 stdout）、2 stdin 或參數不對；不用 3 |
| `only-from-hook` | 可選的 before_call hook：`--from` 不在 `<hook 檔>.allow` 裡就擋（L 回 5） |
| `fake-chat.html`、`fake-config.js`、`gm-shim.js` | 測試用：照 12-09 截圖排的假聊天頁、指向它的 `CONFIG`、在無頭瀏覽器裡代替 Tampermonkey 的幾個函式 |
| `fake-script` | 測試用：照同一個協定向橋要題目、回答的假腳本端（Python） |
| `test.sh` | 一鍵測試，見下面 |

## 怎麼試

```sh
proto9/experiments/maigpt-1209/test.sh <新的空夾> [--proto <git archive 抄出的 agent-1207>] [--headless <chrome-headless-shell>|none]
```

- 第 1 節：橋與小殼，用 `fake-script` 當分頁。第 2 節：腳本本身，在一個用完即丟的無頭 Chromium（新的空 profile、`--disable-web-security`，只開 127.0.0.1 上的假頁）裡跑；沒給 `--headless` 就找 `~/.cache/ms-playwright/` 底下現成的，找不到印 SKIP。第 3 節：在原型的乾淨複本上起 kernel、上限 1 的 llm kernel、一隻 agent，真的走完一輪 `agent ask`；沒給 `--proto` 印 SKIP。
- 原型的乾淨複本：`git archive HEAD proto9/experiments/agent-1207 | tar -x -C <夾>`，`--proto` 指到裡面的 `proto9/experiments/agent-1207`。
- 最後一行 `TOTAL: N PASS, M FAIL`；起的行程最後都收掉（最後一項查 `pgrep -f <工作夾>`）。三節全跑約 2 分鐘（12-09：79 PASS、0 FAIL）。

## 他本人要做的（安裝，短）

1. **WSL**：起橋，讓它一直開著：`nohup proto9/experiments/maigpt-1209/bridge 2>> ~/.aos/maigpt-bridge.log &`（預設埠 47319；換埠用 `--port`，腳本的 `CONFIG.bridge` 跟著改）。
2. **Chrome**：裝 Tampermonkey；到 `chrome://extensions` → Tampermonkey 的「詳細資料」打開「允許使用者指令碼」；新增腳本、整份貼上 `maigpt.user.js`。
3. **填格**（下一節）：`@match` 換成 MaiGPT 的網址，`CONFIG` 裡的 `FILL-ME` 照 F12 填。
4. 開一個 MaiGPT 分頁，網址後面加 `#aos`、釘選；設定 →「效能」→「一律保持這些網站處於活動狀態」加這個網站。他自己用另開分頁（沒有 `#aos` 的分頁腳本不動）。
5. 看接上了沒：WSL 裡 `curl -s -H 'X-Aos-Bridge: 1' http://127.0.0.1:47319/status` 印 `"script": "online"`；再 `printf '{"history":[{"role":"user","text":"只回 ok"}]}' | proto9/experiments/maigpt-1209/maigpt-llm` 印 `{"text": "ok"}`。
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
7. **留不留對話**：預設留。要改：Tampermonkey 圖示的選單點「aos: keep / delete the chats aos makes」（記在這個瀏覽器裡）；或改 `CONFIG.keepChats`。選「不留」之前要先填好 `deleteChat`，沒填就不刪，橋的 log 記一行 `chat kept although "keep chats" is off`。

不想一開始就碰公司網站，可以先試 WSL 連不連得到：`python3 -m http.server --bind 127.0.0.1 8800 -d proto9/experiments/maigpt-1209`，Tampermonkey 另建一份腳本、`@match http://127.0.0.1:8800/fake-chat.html*`、`CONFIG` 換成 `fake-config.js` 那段（`BRIDGE-PORT` 填 47319、`DELETE-STEPS` 填 `null`），開 `http://127.0.0.1:8800/fake-chat.html#aos`，照第 5 步問。

## 拿到 F12 截圖後要填的格（`maigpt.user.js` 的 `CONFIG`）

| 格 | 現在 | 要看什麼 |
|---|---|---|
| `@match`（檔頭） | `https://MAIGPT-HOST-FILL-ME/*` | MaiGPT 的網址 |
| `input` | `FILL-ME` | 輸入框（placeholder「請輸入您想問的問題」）是 textarea 還是 contenteditable 的 div；是 div 的話 `setInput` 可能要照它用的編輯器改 |
| `sendButton`、`stopButton` | `FILL-ME` | 右下那顆圓鈕：送出時與出字時（方塊）各長怎樣，用什麼屬性分得出來 |
| `answer` | `FILL-ME` | 一則回答的**正文**外框（不含「已思考」那段，不含下面那排圖示） |
| `doneMark` | `null` | 可選：回答下面那排「複製、讚、倒讚、分支」的外框；填了就用「這排出現」判斷打完，比「2 秒沒變」快 |
| `newChat` | `[{ text: '新對話' }]` | 照截圖用字找；F12 確認點得到，也看點了之後網址變不變（決定之後的 B） |
| `deleteChat` | `null` | 刪一段對話要點哪幾下（例如近期對話那列的選單 →「刪除」→「確定」） |
| `loginMark` | `null` | 登出時跳到的頁面上，只有那頁才有的東西 |
| `errorBox` | `null` | 問太快、貼太長時顯示的錯誤字在哪 |
| `choicePanel` | `null` | 12-09 截圖那種「反問＋選項」的面板外框；`choiceSkip` 已照截圖填「略過」 |

## 自己定的（設計沒寫的）

- **橋的協定**：`POST /ask`（小殼）；`GET /script/next?wait=25`（長輪詢）、`POST /script/beat`（心跳）、`POST /script/answer`、`POST /script/log`（腳本）；`GET /status`。埠預設 47319。細節在 `bridge` 檔頭。
- **每個請求要帶 `X-Aos-Bridge` 標頭**（值不拘；`--token-file` 給了就要等於檔裡的字）。別的網頁要送自訂標頭得先過 preflight，橋一律不答應，所以他瀏覽的網頁打不進橋；Tampermonkey 的 `GM_xmlhttpRequest` 不受這個限制。
- **橋自己也排隊**（先來先交）：照設計 L2 上限 1，正常用不到；直接叫橋的兩題會一題一題做。180 秒從橋收到題目算起，含排隊。
- 分頁有題目時每 0.5 秒左右打一次心跳；**10 秒沒聽到就當分頁不見了**，回 1。分頁最後一次長輪詢結束後 5 秒內還算在線；分頁關掉時正在等的長輪詢不會被交題。
- 腳本裡的「等一下」都用向橋的心跳請求來等（橋扣著那個請求幾百毫秒再回）：背景分頁的計時器會被 Chrome 放慢，網路回應不會。
- `#aos` 只在分頁載入時看一次，記在這個分頁的 sessionStorage：開新對話時網址可能變、`#aos` 會掉。
- 開工前看到「停止」鍵還在（上一則還在出字）就回 1，不去按。
- 送出的那段字：第一行 `[aos]`（側欄看得出是 aos 開的），接 `[system]`、`[user]`、`[assistant]`、`[tool result <id>]` 各段，最後一段英文說「只回最後一則 [user]」。assistant 呼叫過的工具只列名字。tools 不理。
- 「不留對話」只刪腳本自己開的、有送出的那段（答到、被叫停、網頁報錯都算）；刪的步驟出錯只記 log，不影響已經回出去的答案。
- MaiGPT 反問的面板（12-09 截圖）：把它的問題與選項接在回答後面（`[MaiGPT asks back]` 一段），再按「略過」關掉。
- 返回碼：沒問成的一律 1（橋沒開、沒有分頁、逾時、分頁不見、網頁報錯、登出、輸入框有字），2 只給 stdin／參數不對；不用 3。小殼先用 5 秒試連橋，連不上不等到逾時。
- L2 的 `conf.json`：模型 `maigpt`、`flags` 空（帶任何旗標都回 2）、`timeout` 240 秒（比橋的 180 長；agent 自己的 llm 上限是 300）。
- `only-from-hook` 的名單放在「hook 檔名＋`.allow`」，一行一個名字；沒寫 `--from`（記成 `-`）也擋。
- 橋的 log 寫 stderr；`--log-content` 才記全文。

## 還缺什麼、哪些沒自動驗到

- **只有他在真的 Chrome 上能驗的**：MaiGPT 真的長相（上表）；Windows 的 Chrome 連不連得到 WSL 的 127.0.0.1（WSL 的 localhost 轉發）；背景分頁、釘選分頁放一整天會不會被凍結；Tampermonkey 的選單、`@match`、`@connect`（假頁測試用的是代替品 `gm-shim.js`，不是 Tampermonkey）；登出、問太快、貼太長時真網頁的反應；他在那頁打字時。
- 自動驗到的：橋與小殼全部（第 1 節）；腳本的邏輯在真的瀏覽器引擎上對假頁跑（第 2 節：打字、送出、等打完、讀回、中文與長字、錯誤字、反問面板、逾時按停止、登出、輸入框有字、刪與不刪、沒 `#aos` 不動、分頁關掉）；接 llm kernel 與 agent（第 3 節）。
- 沒做的：B（認出同一段對話只送新句）、工具呼叫、橋開機自己起、MaiGPT 的字數上限（還不知道多少，超過時看網頁怎麼報錯）。
