這份是 base 規範的實作檔：我們發佈的 `aos` 指令和發佈的 proc，在規範留白的地方做了哪些選擇。

# base：實作

← [base](readme.md)

這份檔裡的內容規範都沒有要求：別的實作可以選不同的做法。

## aos help 不起任何東西

`aos` 兩邊各等 2 秒：一邊是請求的回覆，一邊是用 `help` 跑起來的程式。時間到就把程式停掉，並算這一邊失敗。

## 發佈的檢查程式

發佈的檢查程式是 `bin/aos-decl-check`（原始碼 `proto9/lib/base/decl-check`）；`aos decl --check` 會跑它。inst 做法的預設 `use` 是 `aos-inst`，放在檢查程式旁邊。

- 它一次跑一個宣告檔裡的 require，一個接一個，每個檔只讀一次並解析一次 `$ref`。
- 它是 Python 程式；每個 require 起一個 process（shell 做法）或兩個（inst 做法，`aos-inst` 和它的指令）。
