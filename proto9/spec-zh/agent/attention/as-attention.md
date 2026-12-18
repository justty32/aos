這份是 attention 規範的支線「as-attention」：哪個節點帶 attention、它的東西在哪、信與當面問的話怎麼轉給它、別的 agent 怎麼找到 user 節點、兩支工具、停了再起。

# attention：as-attention

← [attention](readme.md)

`ext`、清單、「當場拿掉：rm」「清單是登記」見 aos規範/base/ext；「X 這一級能帶上、拿掉的」見 aos規範/agent；通知用的 hook、`new_mail`、`parked` 見 aos規範/agent（hook）與 aos規範/agent/mail；停著等見 aos規範/agent（park）；工具見 aos規範/agent；呼叫見 [main.md](main.md) 與 [main-user.md](main-user.md)。下面 X 是帶 attention 的那隻 agent 的端點。

## 哪個節點帶

attention 在 X 這一級帶：`X ext add attention`、`X ext rm attention`，或寫在原始碼夾最上面那一級的清單裡。它是給使用者坐在後面的那一個節點用的，那個節點的 llm 就是使用者（一隻 human agent）。沒有人檢查這一點：llm 是模型的 agent 也可以帶，那它排的就是給讀它那條隊的人的東西。

一次性的 agent 不能帶（它沒有端點）。

## 東西在哪

- 請求：在 X，字以 `attention` 開頭；另外在 `X/attention/.sock`，同樣的呼叫、少掉第一個字。兩個都只在帶著的時候有。`X/attention` 是 X 的 attention 面向夾（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）；沒有 `X/attention/.exec`。
- `X/attention/`：它自己的夾：各筆、帳，還有這個節點自己的標準與上限表（有的話，見支線 standard）。把 attention 拿掉時這個夾留著，帶回來時再讀。
- `X/user-state.json` 是節點的，不是 attention 的（見 main-user 的「user-state」）。

## 信會轉進來

帶著 attention 的時候，`new_mail` 上掛著一支通知用的 hook `mail_to_user`。寄到 X 信箱的每一封信都變成一筆，所以寄信繞不過這條隊：

| 信的狀態 | 變成 |
|---|---|
| `NEEDS-USER`、`BLOCKED` | 要回的一題，種類 `open` |
| `REQUEST` | 要回的一題，種類 `do` |
| 其他 | 一則通知 |

- 信本身不改、不搬、不標成讀過。那一筆寫著信的號碼，使用者可以到信箱讀原信。
- 信不會被退：寄的人沒有叫 attention，沒辦法回它一個 2。不合標準的地方改成標在那一筆上。不是使用者那種語言的信只顯示一行（誰寄的、哪一封），不顯示內文。
- 那一筆記在寄件人的帳上，跟用 `ask` 送的一樣。
- 回那一筆，就是回那封信，並把它標成讀過（見 main-user 的「答案怎麼送回去」）。
- 帶上 attention 時信箱裡已經有的信照舊：只有之後到的才轉。

## 當面問的會轉進來

帶著 attention 的時候，`parked` 上掛著一支通知用的 hook `talk_to_user`。有人直接對 user 節點說話（`X agent ask`）、那一輪停著等人回的時候，那一輪變成一題種類 `open` 的 ask，問的人是說話的那一隻。回那一題就是回那一輪並放行它；對那一題說不用問，就是取消那一輪。什麼都沒有被擋：說話的那個呼叫照舊過去。

照舊的方式回掉的一輪（直接寫在人的桌上），它那一筆以答過結束。

## 拿掉的時候

`X ext rm attention` 把兩支 hook 與 `X/attention/.sock` 拿掉，並結束每個等著的 `listen`。之後 `X attention ...` 退 2、回 `unknown call`；信照沒有 attention 以前那樣進信箱，當面問的照以前那樣停著等。`X/attention/` 裡什麼都不刪；`ext add` 之後隊伍照原樣回來。

## 怎麼找到 user 節點

別的 agent 靠環境變數 `AOS_USER_KERNEL` 找到 user 節點：它指到整個 user 節點的根，不是指到這個擴充。呼叫寫成 `aos req "$AOS_USER_KERNEL" attention ask --from "$AOS_AGENT_SELF" ...`，不寫死路徑。

- 這個名字在起一隻 agent 時給（`kernel exec --env AOS_USER_KERNEL=...`），跟 `AOS_LLM_KERNEL` 一樣。
- 起的時候沒給的，到它那棵樹的手冊寫的位置去找。

## 工具

沒有殼的 agent 用兩支工具 `user_ask` 與 `user_notify`。參數是 `ask`、`notify` 的旗標（`kind`、`level`、`by`、`topic`、`replace`）、`item`（那一筆）與 `check`（只判）。工具先看 `AOS_USER_KERNEL`，沒有就往上找最近的 `kernel/procs/user`；`--from` 一律是這隻 agent 自己。

工具印出那個呼叫印的東西。返回碼就是那個呼叫的，只改一處：`ask` 退 3（收下了）的時候工具退 0，因為 agent 把工具任何不是 0 的返回碼都當成失敗給模型看。所以 `user_ask` 退 0 是收下了、還沒答：答案之後用信送來。其餘的返回碼原樣，算工具失敗，印的還是那幾行。

## 停了再起

attention 知道的全部都在 `X/attention/`，一有變動就寫下去。節點停了再起（自己停，或整棵一起停），隊伍、號碼、哪些看過、是哪條路拿的、帳都跟原來一樣；沒有哪一筆出現兩次。被停下來打斷的 `listen`，由呼叫的人再叫一次。

節點停著的時候，`X attention ...` 照任何停著的 proc 那樣回（aos規範/base/req），信照常在收件口等；起來之後才轉進來。
