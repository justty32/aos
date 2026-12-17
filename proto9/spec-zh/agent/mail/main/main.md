這份是 mail 規範的主線：寄件人、收件人與信，投遞與收。

# mail：主線

← [mail](../readme.md)

exec、metatable、`AOS_MTPP` 見 aos規範/base；log 見 aos規範/proc；start、wake 見 aos規範/proc/kernel。agent 的根基見 aos規範/agent。下面的 X 是信箱主人（一隻 agent）的根基，R 是收件人的根基。

## 寄件人與收件人

寄件人、收件人都必須是合 aos規範/agent 的 agent 本體。

- 寄件人一律是信箱的主人：`X agent mail send` 寄出的信，`"from"` 就是 X 的根基，不管是誰叫的 send（它的腦經工具、hook、timer、tools call）。send 不收 `--from`。
- 不是 agent 的（腳本、kernel…）不能自己當寄件人；要寄，經過某隻 agent 的 send，寄件人就是那隻。
- 收件人不驗寄件人：`put` 收到的信，`"from"` 是不是 agent、是不是真的叫 `put` 的那一個，都不查。
- 收件人可以是一個代表別處某隻 agent 的夾：夾裡有那隻的投遞程式，替它收信，再由別的東西把信送過去。寄給它跟寄給 agent 一樣；這種夾只收信，別的都不收。

## 信

信是一個 JSON 物件。

- 必有：`"id"`、`"from"`、`"to"`（根基，絕對路徑）、`"at"`（UTC，寫成 `2026-12-07T14:46:38Z`）、`"status"`、`"title"`（一行，不空，不含 TAB 與其他控制字元〔Unicode 的 Cc 類〕）。
- 可有：`"text"`（內文）、`"re"`（回的是哪一封的 id）、`"reply_to"`（回信改寄到這個根基）。
- 可有：`"topic"`（哪一件事：一行、不空，最多 80 字的短標記；不含 TAB 與其他控制字元〔Unicode 的 Cc 類〕）。同一件事的信帶同一個 topic，就列得出來（`ls --topic`）；回信沿用。沒有 topic 的信照常收、照常讀。
- 建議的鍵：`"outputs"`（產出在哪）、`"not_done"`（沒做到的）、`"decide"`（要對方決定的）；沒內容就不寫。

其他的鍵隨便加，信箱照留、不看。寄出去就不改；要補就再寄一封。

## status

status 只收六種：

- `REQUEST`：請你做一件事。
- `PROGRESS`：還沒完，報個進度。
- `DONE`：做完了。
- `BLOCKED`：卡住了。
- `NEEDS-USER`：只有使用者能決定，我這邊到此為止。
- `FAILED`：放棄了。

後四種是終局。接了 `REQUEST`，最後要回一封終局的（帶 re）；做得久不算 `BLOCKED`。這句沒有東西檢查。

## 投遞

寄一封信給收件人 R，就是寄的那一方跑 R 的投遞程式，整封信（JSON，UTF-8）從 stdin 交給它。

- 投遞程式的位置寫死在 `R/agent/mail/.exec`，argv 是 `put`。跑的是寄的那一方自己的行程。
- 位置寫死，不跟 `AOS_MTPP` 走。檔名剛好跟 exec 的 metatable 同名，所以 `aos exec R/agent/mail put` 也跑得到它；寄信的定義不靠這一點。
- 信箱怎麼存（夾、檔名、格式）是收件人自己的實作。寄件人除了跑投遞程式，不碰 `R/agent/mail/` 底下任何東西。
- 投遞程式不在、跑不起來：寄不進去，返回碼非 0；不改用別的路再試。
- 投遞程式不記 log；出錯照下面寫在 stdout。

## put

`put`：收一封信。投遞程式只收 `put`；給別的，返回碼非 0，stdout 用英文說明。是給 send 用的；直接跑投遞程式寄信的，寄件人照樣要合「寄件人與收件人」（`put` 不驗）。

- 檢查：讀得成 JSON 物件、有必有的鍵、status 在六種裡、`"title"` 與 `"topic"` 合「信」的寫法；不合就不收：返回碼非 0，stdout 用英文說明哪裡不合。細的見細項。
- 收下：給它一個號碼、放進信箱、發 `new_mail`。返回碼 0，stdout 不輸出東西。

## R 跑著與停著時

- R 跑著：投遞程式把信交給 R 的行程，當場編號、進信箱、發 `new_mail`。
- R 停著、睡著時也收：投遞程式照「put」檢查，合的就先放好；等 R 起來才編號、發 `new_mail`。這時返回碼 0，stdout 印一行英文，例如 `R is not running; the letter will be read when it starts.`
- 先放好的信，R 起來收進信箱時照收，不再重查「不含 TAB 與其他控制字元」；印的時候控制字元換成空白（見細項）。
- 怎麼交給 R 的行程、停著時放在哪，是 R 自己的實作。

## 收

`put` 回 0 就是收下了：跑著的當場收進信箱；停著、睡著的等它起來。收件人不用定時去看什麼。

- 信不叫醒對方；要叫醒，自己去叫管它的 kernel（wake、start）。
- 壞的信由 `put` 當場拒收，寄件人馬上知道，不進信箱。

## 讀不懂的信直接刪

已經放進信箱的東西後來讀不懂（例如停著時由投遞程式放好的，X 起來時讀不成「信」的樣子）：直接刪；不給號碼、不發事件、不通知寄件人。

刪的時候往 agent 的 stderr 印一行英文警告，進 `X/log`，只寫原因、不寫內容，例如 `2026-12-08T09:30:01Z mail: deleted a letter it could not read (not a JSON object)`。
