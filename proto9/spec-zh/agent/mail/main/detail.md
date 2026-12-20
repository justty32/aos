這份是 mail 規範的細項；每節都沿用主線裡對應那條的標題。

# mail：細項

← [mail](../readme.md)

## put

- `"title"` 必須是非空的一行，不能有 TAB 或其他控制字元。
- 如果有 `"topic"`，它必須是字串：非空的一行，最多 80 個字元，不能有 TAB 或其他控制字元。
- 不要檢查其他鍵的格式，也不要比對 `"to"`。「信」沒列出的鍵都原樣保留。

## R 跑著與停著時

把已存的信放進信箱時，不要再檢查有沒有控制字元。所以信箱裡的 `"title"` 和 `"topic"` 值可能含有控制字元；`ls` 和 `mail_notify` 會把這些字元印成空格。

## send

`-j` 的 JSON：

- send 會自己填入 `"id"`、`"from"` 和 `"at"`；JSON 物件只要帶了其中任何一個鍵，就拒絕（傳回非零返回碼，在 stdout 用英文說明，不寄出任何信）。
- JSON 裡的 `"to"` 和 `--to` 意思相同。`"to"` 只能給一次，不能同時用 `--to` 和 JSON 裡的 `"to"`；`"re"` 也一樣（不能同時用 `--re` 和 JSON 裡的 `"re"`）。
- 其他鍵不管是什麼值，都原樣放進信裡。

## send 的回信與 topic

- `--re` 只接受收到的信。如果編號指的是寄出的信，就傳回非零返回碼，並在 stdout 用英文說明。
- `--re` 找不到已讀且已移除的信。要回信，就用 `--to`，並自己在 `-j` 的 JSON 裡加上 `"re"`。

## ls

每封信印一行：

```
number TAB in|out TAB new|seen|- TAB other side TAB at TAB title
```

信沒有 `"at"` 時，在那一欄印 `-`。信有 `"topic"` 時，在標題後多印一欄：TAB topic。沒有就省略這一欄。標題和 topic 裡的控制字元印成空格，讓欄數不變。

## show 與 rm

- `show`：每行印一組「鍵：值」。先印「信」裡列出且這封信有的鍵（`id`、`from`、`to`、`at`、`title`、`topic`、`re`、`reply_to`），再印其他所有鍵。值不是字串就用緊湊的 JSON 印出；正文最後印。`-j` 會原樣印出整封信。
- 如果 `"re"` 指的信還在信箱裡，就多印一行，寫出那封信的編號和標題。

## mail_notify

範例：

```
[mail] 2 new: #7 from main/repo-aos/main (/…/run/main/kernel/procs/repo-aos/kernel/procs/main) [dept-1212]: <title>; #8 from bob (/…/bob): <title>. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.
```

- 先寫寄件者的短名，再用括號寫出完整、不縮短的根基。短名的組法：取根基裡第一個 `kernel/procs` 正前面那一段路徑（只取那一段，不取整個前綴），接著取每個 `kernel/procs` 正後面那一段，用 `/` 接起來（如範例的 `main/repo-aos/main`）。如果沒有 `kernel/procs`，就取最後兩段。
- 如果信有 `"topic"`，就在寄件者後面寫 `[topic]`。標題和 topic 裡的控制字元印成空格。
- 如果有 `"unread"`，就在末尾加上 `N unread from before:`，接著用同樣的格式列出每封信，一封一項。如果 `"letters"` 是空的，就只印這一部分。
