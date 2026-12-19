這份是 eca 規範的主線（畫面）：把畫面開起來、關掉、跟著看、馬上問一個指令。

# eca：主線（畫面）

← [eca](readme.md)

請求、「附的程式是包裝」見 aos規範/base/req；exec、metatable 見 aos規範/base；`X agent status`、`X agent tokens`、`X agent say`、`ctl retry`、擱著、paused、`before_llm`、calls 見 aos規範/agent；擴充 compact 見 aos規範/agent/compact 的「寫摘要」。CLI 轉接、「同一個對話」「畫面開著時擋掉」見 [main.md](main.md)。下面的 X 是一隻 eca 的根基。

## open

`X eca open`：把畫面開起來，已經開著就不重開。

stdout 最後一行是畫面的名字 xxx；要接上用 `open -a`。不帶 `-a` 的 open 是對 X 發請求。

X 的 CLI 沒有畫面時（哪些 CLI 有畫面是實作），不開：返回碼非 0，stdout 一句英文說這隻 agent 的 llm 沒有畫面、請用信跟它說話。什麼都不開。

### open -a

`-a`（`--attach`）：開完把叫的人的終端機接上畫面。接上只有在叫的人這邊做得到（agent 那邊沒有終端機），所以 `open -a` 是用跑的，不是請求：`aos exec X eca open -a`（見 aos規範/base 的「要在叫的人這邊做的字」與 aos規範/base/req 的「附的程式是包裝」）。

- 本體裡擺 `X/eca/.exec`（`X/eca` 的 exec 的 metatable），就是 eca 附的程式。帶著 `eca open -a` 這幾個字跑 X，在叫的人這邊轉給它，argv 是 `open -a`。
- 叫的人的 stdin、stdout 都是終端機時：它對 X 發請求 `eca open`，拿 stdout 最後一行的畫面名 xxx，在叫的人的終端機接上。open 失敗時返回碼是它的、不接；接上之後返回碼是接畫面那支的。
- 叫的人的 stdin、stdout 不都是終端機：返回碼非 0，stdout 一句英文說明只有在終端機上跑才接得上，畫面不開。
- 別的字（不是帶 `-a`、`--attach` 的 `open`）不用在叫的人這邊做事：它在前面加上 `eca`，原樣轉成對 X 的請求，stdout 與返回碼就是那次回覆的。所以 `aos exec X eca <字>` 得到的跟 `aos req X eca <字>` 一樣。
- `help` 除外：它自己答，印 `open -a` 那一行（見 aos規範/base 的「附的程式的 help」）。eca 別的字在請求 `X eca help` 的回答裡。
- X 跑著時附的程式與收請求的地方都在，`aos call X eca …` 不選、報錯（見 aos規範/base 的「aos call」）：`open -a` 要打 `aos exec X eca open -a`，別的字打 `aos exec` 或 `aos req` 都行。
- 對 X 發請求帶 `-a`（`aos req X eca open -a`）：返回碼 2，stdout 一句英文說明要在終端機上跑 `aos exec X eca open -a` 才接得上，畫面不開。

### 畫面外正在跑時不開

畫面關著、有一次問模型正在畫面外跑時，不開：返回碼非 0，stdout 一句英文說有一輪在畫面外跑、從幾點起、怎麼辦（等它答完再 open，或用 `--wait`）。不開畫面，什麼都不動。畫面裡的 CLI 跟畫面外那次是同一個對話，兩個同時在上面做事，同一件事會做兩遍。

- `--wait [秒數]`：等那一次問模型結束再開，最多等那麼久，不給秒數就等預設的時間。等到了照常開，照那時 X 的 llm 判斷（等的時候可能換過）；等不到返回碼非 0，stdout 說明還在跑，不開。`-a` 可以一起用：`aos exec X eca open -a --wait [秒數]`，附的程式照樣轉給 `eca open --wait`。
- 「正在畫面外跑」看 agent 這邊有沒有一次問模型還沒回：一輪的那一次，與擴充 compact 寫摘要的那一次（CLI 轉接一樣起 CLI）都算；CLI 在那一次裡自己叫工具，也算。
- 不算的：有話在排隊、還沒有一輪在跑；一輪在兩次問模型之間（`before_llm` 的 hook、paused、agent 跑 llm 回的 calls）。這些之後的那一次，開頭照「畫面開著時擋掉」先看畫面，畫面開著就不另起 CLI。
- 畫面開著時起的那一次，畫面不在了還沒回的，也算（少見，照樣擋）。
- 畫面正在開的那一下子，新的一次問模型等畫面開好才起：不會有一次在 open 查過之後、畫面開好之前，在畫面外起來。

### 畫面的名額

X 的 env 有 `AOS_ECA_KERNEL` 時，畫面裡的 CLI 佔 eca kernel 的一個名額（見 aos規範/agent/eca/kernel）。open 在它別的拒絕之後、開任何東西之前先拿這個名額。沒有這個變數就什麼都不問。

- 拿不到名額（沒有空的，或 eca kernel 拒絕、正在停）：open 拒絕，返回碼非 0，stdout 一句英文帶 eca kernel 的原因（哪一條上限）與誰佔著名額。什麼都不開。
- 帶 `--wait [秒數]` 時，open 改成在 eca kernel 的隊伍裡等。這段等與等畫面外那一次問模型共用同一個期限；到期還沒拿到，照上一條拒絕。
- eca kernel 連不上：open 當場拒絕，帶 `--wait` 也一樣。
- 畫面開起來之後，名額跟著畫面裡的 CLI，佔到它結束：畫面被關、agent 停、人自己退出 CLI。

## close

`X eca close`：關掉畫面，連裡面跑的全部收掉，對話保留。正在回答時拒絕關，返回碼非 0。

### 畫面不在了

畫面不在了之後，畫面開著時照「畫面開著時擋掉」擋下而停著的輪，自動照 `X agent ctl retry` 重跑。別的原因停著的、擱著的不管。close 不等重跑做完，返回碼只看畫面關掉了沒有。

畫面不在了，就是「畫面開著」不成立了：close 關的，或不是 close（那個終端機被關掉、CLI 自己結束）都算。不是 close 關的，多久發現、怎麼發現，是實作。

## watch

`X eca watch`：跟著看它在做什麼，這一輪答完就結束。隨時可以退出，退出不影響它。

## peek

`X eca peek <指令>`：馬上回那個指令的結果，不排隊、不進對話。前面的 `/` 可以省略，會自動補上：`peek status` 就是 `peek /status`。

- 現有 status、usage。status 的第一行跟 `X agent status` 的第一行一樣，後面怎麼寫是實作；usage 跟 `X agent tokens` 一樣。
- X 的 env 有 `AOS_ECA_KERNEL` 時，status 多一行：`slot: none`、`slot: waiting <秒數> s (<cli>, <how>)` 或 `slot: held <號碼> <秒數> s (<cli>, <how>)`，說 X 的 CLI 在等 eca kernel 的名額還是佔著一個、多久了、哪一種 CLI、是 `turn` 還是 `screen`。
- 其他指令（context 要問活著的畫面；compact、clear 會改對話）不能 peek：返回碼非 0，stdout 說請改用 `X agent say /xxx`，並列出能 peek 的。不會自動轉成排隊。
