這份是 eca 規範的主線：畫面的開、關、看，還有馬上拿到指令的結果。

# eca：主線（畫面）

← [eca](readme.md)

請求和「附的程式是包裝」見 aos規範/base/req。exec 和 metatable 見 aos規範/base。`X agent status`、`X agent tokens`、`X agent say`、`ctl retry`、擱著、paused、`before_llm`、calls 見 aos規範/agent。compact 擴充見 aos規範/agent/compact 的「寫摘要」。CLI adapter、「同一個對話」和「畫面開著時擋掉」見 [main.md](main.md)。下面的 X 是一個 eca 的根基。

## open

`X eca open`：開畫面；如果已經開著，就不再開。

stdout 的最後一行是畫面的名字 xxx；要接上去，用 `open -a`。沒有 `-a` 時，open 是對 X 的請求。

如果 X 的 CLI 沒有畫面（哪些 CLI 有畫面由實作決定），open 拒絕：返回非 0 的返回碼，stdout 印一句英文，說這個 agent 的 llm 沒有畫面，要用信跟它談。什麼都不開。

### open -a

`-a`（`--attach`）：開了以後，把叫的人的終端接到畫面上。接上去只能在叫的人這邊做（agent 沒有終端），所以 `open -a` 是跑的，不是請求：`aos exec X eca open -a`（見 aos規範/base 的「要在叫的人這邊做的字」和 aos規範/base/req 的「附的程式是包裝」）。

- 本體裡有 `X/eca/.exec`（`X/eca` 的 exec metatable），就是 eca 接畫面的程式。用 `eca open -a` 這幾個字跑 X，會在叫的人這邊轉給它，argv 是 `open -a`。
- 如果叫的人的 stdin 和 stdout 都是終端，程式就對 X 送請求 `eca open`，從 stdout 最後一行拿到畫面名 xxx，再把叫的人的終端接上去。open 失敗的話，原樣返回 open 的返回碼，不接；接上去以後，返回接畫面程式的返回碼。
- 如果叫的人的 stdin 和 stdout 不是都是終端，返回非 0 的返回碼，stdout 印一句英文，說接上去要在終端上跑。不開畫面。
- 其他的字（不是帶 `-a` 或 `--attach` 的 `open` 以外的任何字）不需要叫的人這邊做什麼：程式在前面加上 `eca`，原樣當請求送給 X，再把那個回覆的 stdout 和返回碼交回去。所以 `aos exec X eca <words>` 給的，跟 `aos req X eca <words>` 給的一樣。
- `help` 是例外：程式自己答，印出 `open -a` 的那一行（見 aos規範/base 的「附的程式的 help」）。eca 其他的字，看請求 `X eca help` 的回答。
- X 跑著時，它附的程式和請求入口都在，所以 `aos call X eca …` 兩個都不選，會報錯（見 aos規範/base 的「aos call 的訊息」）：`open -a` 要打 `aos exec X eca open -a`，其他的字用 `aos exec` 或 `aos req`。
- 對 X 的請求帶 `-a`（`aos req X eca open -a`）返回碼 2，stdout 印一句英文，說要在終端上跑 `aos exec X eca open -a` 才能接上去。不開畫面。

### 畫面外正在跑時不開

如果畫面關著，而且有模型呼叫在畫面外跑，open 拒絕：返回非 0 的返回碼，stdout 印一句英文，說有一輪在畫面外跑、什麼時候開始的、要怎麼辦（等它答完再 open，或用 `--wait`）。不開畫面，也不改任何東西。畫面裡的 CLI 和畫面外的呼叫共用一個對話；兩邊同時做，就會把同樣的事做兩次。

- `--wait [seconds]`：等那個模型呼叫結束，再 open。最多等給的時間，沒給就等預設的時間。如果呼叫在時間內結束，照常 open，用那時候 X 的 llm（open 在等的時候它可能變了）；不然就返回非 0 的返回碼，stdout 說還在跑，不開畫面。可以跟 `-a` 一起用：`aos exec X eca open -a --wait [seconds]`；附的程式會把它轉成 `eca open --wait`。
- 「在畫面外跑」是指 agent 有一個還沒返回的模型呼叫。一輪的呼叫，和 compact 擴充寫摘要的呼叫，都算（CLI adapter 這時也會起一個 CLI）。CLI 在那個呼叫裡叫自己的工具，也算。
- 這些不算：排著隊、還沒有輪在跑的信；兩次模型呼叫之間的一輪（`before_llm` hook、paused，或 agent 在跑 llm 返回的 calls）。下一次模型呼叫會先照「畫面開著時擋掉」檢查畫面，畫面開著就不起 CLI。
- 畫面開著時開始的呼叫，畫面不在了還沒返回，也算（少見；open 還是擋著）。
- 畫面正在開的時候，新的模型呼叫要等到開好。從 open 檢查到畫面開好之間，沒有呼叫能在畫面外開始。

### 畫面的名額

X 的 llm 那一行指到一個 eca kernel 時，畫面的 CLI 要佔 eca kernel 的一個名額（見 aos規範/agent/eca/kernel）。open 在其他的拒絕都過了以後、開任何東西以前，去拿名額。`open` 從那一行讀。沒指到的那一行，什麼都不要。

- 沒給到名額（沒有空的，或 eca kernel 拒絕或正在停）：open 拒絕，返回非 0 的返回碼，stdout 印一句英文，寫 eca kernel 的原因（哪個上限）和誰佔著名額。什麼都不開。
- 帶 `--wait [seconds]` 時，open 改在 eca kernel 的隊裡等。這個等和等畫面外的模型呼叫共用一個期限；到時候還沒名額，open 就照上面拒絕。
- 連不上 eca kernel：open 馬上拒絕，帶 `--wait` 也一樣。
- 畫面開了以後，名額跟著它的 CLI，直到那個 CLI 結束：畫面關了、agent 停了，或有人退出 CLI。

## close

`X eca close`：關畫面，連畫面裡跑著的一起關；對話留著。它正在回答的時候，拒絕關，返回非 0 的返回碼。

### 畫面不在了

畫面一不在，就自動再跑被「畫面開著時擋掉」停下來的輪，跟 `X agent ctl retry` 一樣。因別的原因停的輪，和擱著的輪，不去動。close 不等再跑完；它的返回碼只說畫面關了沒有。

「畫面開著」不再成立，畫面就不在了，不管是 close 關的，還是別的原因（終端關了，或 CLI 自己結束）。不是 close 關的，怎麼發現、多快發現，由實作決定。

## watch

`X eca watch`：看它在做什麼；這一輪答完就結束。可以隨時離開，不影響它。

## peek

`X eca peek <command>`：馬上返回那個指令的結果，不排隊，也不加進對話。前面少了 `/` 就補上：`peek status` 就是 `peek /status`。

- 能用的指令：status 和 usage。status 的第一行跟 `X agent status` 的第一行一樣；其餘由實作決定。usage 跟 `X agent tokens` 一樣。
- X 的 llm 那一行指到一個 eca kernel 時，status 多一行，`slot: none`、`slot: waiting <seconds> s (<cli>, <how>)` 或 `slot: held <number> <seconds> s (<cli>, <how>)`：說 X 的 CLI 是在等 eca kernel 的名額還是佔著一個、多久了、是哪種，還有 `turn` 或 `screen`。
- 其他的指令不能 peek（context 要有活的畫面；compact 和 clear 會改對話）。返回非 0 的返回碼，stdout 請叫的人改用 `X agent say /xxx`，並列出 peek 能用的指令。不要把指令變成排隊的信。
