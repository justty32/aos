線 p9-wca-1214 第二站給設計者的分檔之二：缺口清單的前兩塊——(一) 符合 agent 介面、(二) 不要每次開一段。出處縮寫同 [02a](02a-現在的樣子.md)。

← [02-給設計者](02-給設計者.md)

## (一) 符合 agent 介面：say／listen／ask／收信／寄信

| 項 | 規範 | 程式 | 假頁面測過 | 真頁面 | 要補什麼才算「有」 |
|---|---|---|---|---|---|
| say | 有：wca 第6條承繼 agent 第1條 | 有（agent 本體共用） | **沒有** | 沒有 | 測試：say 拿 id、listen 拿答案、同一段；真頁面一次 |
| listen | 有：agent 第3條（標「可選」） | 有 | 只在強制壓之後（40-wca.sh:89、:97） | 沒有 | 跟 say 同一個測試 |
| ask | 有：agent 第2條 | 有 | 有（:34-37 同段兩問） | **沒有**（R8 沒跑；真頁面只驗到 W 那層 R1、R2） | 真頁面兩次 ask 同一段 |
| chat | 有：agent 第4條 | 有 | 沒有 | 沒有 | 他沒點名，列著 |
| 收信 | 有：mail 第9條（`mail/02:43`）預設在 new_mail 掛 `mail_notify`，對自己 say 一句；agent 第59條 | 本體有；**wca-fake 與 README 範本（`agent-1207/README.md:30-40`）都沒掛 hook** | 沒有 | 沒有 | 原始碼夾掛 `agent/hooks/new_mail/notify/mail_notify`（eca 的做法：`install/install:156`）；測試：寄一封→頁面那段多一句 `[mail] …`；真頁面一次 |
| 讀信、寄信（wca 自己寄） | agent 第56條：信箱的子指令是對 agent 的請求；腦要寄信得有工具 | 工具 `mail_ls`、`mail_show`、`mail_send` 在 `~/aos9/home/tool/base/`；**wca-fake 只有 echo**；工具走文字約定（wca 第3條，暫定洞 284） | 只測過 echo 工具來回（:49-50） | **沒有**；真模型照不照約定（R10）沒驗 | 原始碼夾帶這幾支工具；測試：頁面回 aos-calls 叫 mail_send→對方收到；真頁面靠 R10 那一類 |

補充事實：
- 信進來就是一句話：mail_notify 用 `agent say --from <寄件人>`（`agent-1207/builtin/mail_notify:54`），wca 第4條 :27「話帶了from的，轉接把它寫在那一句前面」，所以信的通知會接在同一段後面送進頁面（`map/wca.md` 對照表「信的通知 hook 對自己 say」）。
- 加工具＝tools 變了＝下一次換段整段重貼（wca 第5條 :34）。工具要在第一句之前就掛好，否則第一次加就多換一段。`goal set` 會加 goal_done，每設一次換一段（洞 275，`map/wca.md:93`）。
- 人用 `aos req $X agent mail send …` 以 wca 的名義寄信，不經頁面，現在就做得到（agent 第56條）；但那不是「wca 的腦寄信」。
- human 的先例：沒掛通知 hook，自己 `mail ls`（`install/README.md:100`）；eca：掛 hook、信變一句話（01c 重點 6）。

## (二) 不要每次開一段

### 每條送話的路

| 路 | 會不會新開 | 開了收不收 | 出處 |
|---|---|---|---|
| 人直接 `webchat send`（不帶 `--conv`）——**今早就是這條** | 一定新開 | **不收**，W 記著等人 rm | `wcconv.py:131-136、211-217`；webchat 第5條 :38-39 |
| 人直接 `webchat send --conv cN` | 不開 | — | 第5條 :37 |
| `webchat-llm` 一次性（沒 `AOS_AGENT_SELF`，或 compact 那趟） | 一定新開 | 答完 rm；`--keep` 才留 | `webchat-llm:31-54`；wca 第2、9條 |
| wca 平常一句 | 對得上就不開 | — | `wcllmconv.py:62-74` |
| wca 對不上（history／system／tools 改、cancel、上次沒拿到、換模型、`wca new`、第一次） | 新開、整段貼 | 新的答到後刪舊的 | `wcllmconv.py:96-99、120-133`；wca 第5、8條 |
| wca 那段頁面上不見了（W 回 4） | 當場新開 | W 已忘，沒東西可刪 | `wcllmconv.py:101-111` |

### 會留在頁面上的情況（第一站列 7 種，第二站讀程式再找到 4 種）

| # | 情況 | 誰還認得 | 現在能不能由 aos 收 |
|---|---|---|---|
| 1 | 直接送不帶 `--conv`（今早 c1、c2） | W | 能：`webchat rm`；只是沒人去做 |
| 2 | 頁面沒給編號 `aos-no-id`（答完 10 秒網址沒編號） | W 記著，但 rm 回 1 | 不能：人在頁面上刪，再 `forget`（`maigpt.user.js:787-790`） |
| 3 | 一次性 rm 失敗 | W | 能再 rm；現在只記警告 |
| 4 | wca 刪舊失敗 | W（wca 第8條「不再管」） | 能再 rm；沒人去做 |
| 5 | 送進去沒拿到完整答案的半截段 | W；wca 記在 conv.json，下一次答到才刪 | wca 那條會收；一次性有時間才刪（`wcllmcall.py:62-66`） |
| 6 | 一次性帶 `--keep` | W | 刻意留的 |
| 7 | 腳本沒開過的段（GM 儲存沒記到） | 可能誰都不認 | 不能：腳本只刪自己開過的（`maigpt.user.js:794`） |
| 8 | **新查到**：送話的人中途斷線（殼被 Ctrl-C、`webchat-llm` 被收掉——例如 wca 被停時正在開新段） | **W 不記**：斷線直接 return，沒走 `keep`（`wcconv.py:141-143`）；wca 記錄那時 conv 是 null（`wcllmconv.py:96-99`） | 不能：只能人在頁面刪。webchat 第7條 :58 只說「留在頁面」，沒說 W 記不記 |
| 9 | **新查到**：換段那一次的新段回 3 | W | 換段**前**那一段：記錄的 conv 被蓋成新的半截段（`wcllmconv.py:116-118`），之後只刪半截那段，前一段沒人刪 |
| 10 | **新查到**：wca 被拿掉（kernel rm）或 `X/wca/conv.json` 不見 | W | 能 rm，沒人做；wca 第16條只說「被停」不刪，被拿掉沒寫 |
| 11 | **新查到（沒驗）**：分頁送出後、報編號前不見（回 3，W 記的頁面編號是空的） | W 記成「沒上過頁面」 | 之後 rm 走 `wcconv.py:180-183` 直接算刪掉，頁面那段留著；會不會發生看分頁什麼時候在心跳裡報編號（`wcpage.py:138`） |

### 數量與擁有者

- W 沒有對話數上限，也沒有自動清；`max_sends` 數的是句數不是段數（`wcconv.py:159-166`），現在 null。
- 沒有擁有者檢查：誰都能 `send --conv cN`（`wcconv.py:131` 不看 `--from`）；`--from` 自己報、不驗（webchat 第8條 :67）。能擋的只有可有可無的 `before_send` hook（第12條，`maigpt-1209/only-from-hook`），現在那隻 W 的 features 只有 rm，沒開。
- wca 只認自己 conv.json 裡那段；別人往同一段送的，wca 不知道（wca 第13條 :75 的「人在那一段對話裡自己打的」同類）。
- 30 萬字：一句的上限（webchat 第9條，現在 300000）；一段累積多長頁面才不行，沒量到（`maigpt-1209/真頁面DOM-1209.md:35-38`，01b 第 6 節）。
