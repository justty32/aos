webchat-pageerr-1221 的匯總與計畫：MaiGPT 跳「請求出錯，請稍後重試。」時，頁面腳本該怎麼報、aos 這邊要改什麼、哪些要他裁。

# 匯總與計畫（opus）

← [README](README.md)

## 查到的事實（兩隻 sonnet 收的，唯讀）

- **今天的時間線拼不出來**：活的 W（`webchats-maigpt/…/webchat`）與 agent `test` 都沒帶 `--log` 起，`log` 回 `keeps no log`，fd 1、2 指 `/dev/null`。97k 那次 compact、4930 字失敗那次的時間、間隔都沒有紀錄。所以「是不是限流」現在無法證明，只能推。
- **「too long for the page?」是錯的提示**：頁面輸入框沒有 `maxlength`（`真頁面DOM-1209.md:34`），12-09 實送四次 30 萬字都成功（`:35-37`）；同一段時間 97k 的貼上也過了。4930 字不是原因。
- **腳本根本沒在看頁面的提示框**：`CONFIG.errorBox` 是 `null`（`maigpt.user.js:87`），`pageError()` 永遠回 null；就算填了，它也只在等滿 11 秒後看一次（`:829`）；toast 停留多久沒量過（antd 預設約 3 秒，推測），多半已不在。`errorTexts`（`:51`）只比對已完成答案的開頭，對「沒出現新問題」那條路沒用。頁面的提示都在 antd 的 `.ant-message-notice`（`DOM:88`：刪除成功、已釘選、已取消釘選、儲存成功；`deleteChat.notice` 已在用）。「請求出錯，請稍後重試。」多半也是它（推測，沒量過）。
- **錯誤碼**：腳本送 `code: 'notsent'`，W 照 `CODES`（`wcbase.py:51`）回 1，即使 W 已收過 `sent` 心跳；1 的意思「沒送出、對話沒變、晚點再試可能行」（`spec/webchat/main-send.md:92`）；後端在說「請求出錯」前有沒有先存下這則，沒人看過，頁面上沒出現問題，讀成沒送出最合理（推論）。adapter 1→1（`wcllmcall.py:4`），agent 不分非零碼（`spec/agent/main/llm.md`），所以另開新碼現在沒人用得上；W 遇到不認得的碼會照 phase 回 7（錯的意思）。
- **節奏**：W 有 `gap`（活的 conf `gap: 2`、`running: 1`，`wcsend.py:113`），沒有退避；腳本自己也沒有。spec 只有一句「可設 gap」（`main-queue.md:15`）。
- **重試**：agent「No automatic retry」（`spec/agent/main/llm.md:53-57`），wca 只對碼 6 例外（`wca/long.md:34`）；正規的重試是掛 `llm_failed` hook（`spec/agent/hook.md:63`）。
- **compact 在 wca**：summary 走 `send --throwaway` 整份貼（上限 W 的全額），接著因 `summarize` 必須切換，下一輪 `send --new` 再整份貼一次（`wca/main-session.md:28,36,57`）。所以一次 compact＝兩次大貼上緊接著，之後又是工具往返的快速小輪。若公司閘道是按 token 的每分鐘上限，這一串最可能踩到；只是推論。
- **W 的帳（審查實跑發現）**：拒收時 phase 已是 `sent`、rc 1，`job_ended` 仍叫 `job_opened` 與 `count_used`（`wcsession.py:95,123`）。拒收的新對話沒頁面 id，被 `to_go` 標成 `rm-by-hand`、算進 `max_sessions`；拒收 8 次（throwaway 也算）之後所有新對話回 5，要人 forget。現有 11 秒那條路就有這問題。
- **測試**：W 只有行程內的 `p-webchat.sh`，沒測 `code`；假分頁 12-14 刪了。comp-wsl 0.3.11／0.3.12 用的是 `~/aos/scratch/maigpt-token-1221` 的暫存 W＋無頭 Chromium 假頁（假頁只有輸入框與側欄，測不到送出）。

不請 fable：偵測是機械的修補；節奏與自動重試是方向題，交他裁。

## 四題的答

1. **能偵測，不必新碼**：腳本在按下送出後到新問題出現前，持續看新出現的 `.ant-message-notice`／`.ant-notification-notice`；看到就短等一下新問題，仍沒有就回 `notsent`，訊息寫「the page refused the message: MaiGPT said: 請求出錯，請稍後重試。…」。不另開碼：1 的意思已對，新碼 W 會誤判成 7、agent 也不分碼（照慣例定，不問他）。
2. **節奏**：見下「他裁的」——gap 改從做完起算、5 秒；不退避、不自動重試。
3. **4930 字不是因素**；腳本拿掉那句「too long for the page?」。
4. **compact 的大貼上**：先不另寫說明；若 2 選了冷卻，compact 那串也一起被擋到。等有 log 再說。

## 要做的（不需他裁）

A. **comp-wsl（寄信，他們改、他們在暫存假頁測）**：maigpt.user.js 0.3.13，內容見 [02-letter.md](02-letter.md)。
B. **aos（sonnet 做，commit-request 交）**：
  - W 的帳：rc 1 且 phase `sent`（只會來自分頁明說 `notsent`；W 自己的逾時那時回 3）不當成進了對話：`job_ended` 的 `job_opened` 條件與 `count_used` 都排除它。
  - `proto9/spec/webchat/main-detail.md`「Reasons for 1」加：「The page did not take the message: after the send click no new question appeared in the conversation (the page may show its own notice, such as an error toast). The conversation is unchanged.」；7 的「The page returned an error, including exhausted quota.」改成「…after the message showed in the conversation, including exhausted quota.」
  - `proto9/test/misc/p-webchat.sh` 加：`--new --from t`＋phase `sent`＋`notsent` → rc 1、錯誤字原樣、`ls` 空、不算進 named 的數；已有對話＋`notsent` → `used` 不變、stage 仍 current；不認得的碼＋phase `sent` → 7。
  - （他裁後加）gap 從上一件做完起算：`wcsend.py`、`wcpage.py`、`wcconf.py` 檔頭、`main-queue.md:15`，`p-webchat.sh` 加一例。
C. **建議窗口**：活的 W 與 `test` 下次起時帶 `--log`，不然下次還是查不到。

## 他裁的（12-21）

- gap 實際沒作用：從上一件「交給分頁」起算（`wcsend.py:113`、`wcpage.py:122`），running 1 加上一輪超過 2 秒，下一件在上一件做完當下就送。第二次出錯（24177 字，多半是 compact 後換新對話的整份貼上）也是緊接著。
- 他裁「好，照做完起算加5秒做」：aos 改成從上一件做完起算（spec 本意是訊息之間的間隔，算修 bug）；MaiGPT 的 conf `gap` 2→5 寄 comp-wsl（n=284）；proto9 的通用預設留 0。退避沒准，不做。自動重試沒提，照「No automatic retry」不做。
- 原本擺的選項（甲先不加、乙冷卻、丙自動重試、丁調大 gap）就此收掉。

## 審查與採納（沒參與的 opus 審，12-21）

| # | 審查意見 | 採納 |
|---|---|---|
| 1 | 拒收的新對話被記成 `rm-by-hand`、算進 `max_sessions`（實跑重現） | 採納：B 加 W 的帳 |
| 2 | 錯誤提示後只等 2 秒，慢頁面（30 萬字卡 45 秒）會誤判 | 採納：等 `refusedMs + slow` |
| 3 | 回答途中寬鬆的錯字比對會把好答案判失敗、且沒按停 | 採納：回答途中只記 log，附進本來就會失敗的訊息 |
| 4 | 普通提示被寫成「refused」 | 採納：只有錯誤提示才寫 refused |
| 5 | antd 帶 key 的提示就地更新會漏看 | 採納：記元素→文字，文字變了算新 |
| 6 | SVG 的 className 是物件 | 採納：一律 `getAttribute('class')` |
| 7 | 「2～3 秒消失」是誤讀 | 採納：改寫成推測 |
| 8 | main-session.md 行號錯 | 採納 |
| 9 | 「1 正好合」是推測 | 採納：寫明推論；真頁面怎麼驗留給他（拒收後用網址重開那段對話看問題在不在），不在這條線做 |
| spec | 1 加一條、7 改寫 | 採納原文 |
| 選項 | 甲以 C 為前提、乙整個 W 停、丙會連帶重試別的碼 1 | 採納，寫進選項 |

## 之後再排、不在這條線（alt 轉來，他同意記下）

wca 的使用回饋（`~/aos/scratch/sys-trim-1221/wca-task2.txt` 第二部分）第 1、2、4 項：
1. 有界的唯讀搜尋工具（文字與檔名，限根目錄、筆數、大小），不給 shell。
2. `mail_send` 寄到掛載路徑（`~/aos/mnt/…`）報「no mail door」：錯誤加提示「這可能是掛載入口，看 `@real`」，或工具自己解開。
4. wca 的提示寫清楚：MaiGPT 頁面自己的工具只碰網頁沙箱，aos-calls 才碰主機。
