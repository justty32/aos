這份是基礎通用規範的支線「aos 指令」的入口：出廠的 `aos` 這支指令是什麼，與夾裡有什麼。

# cmd：aos 指令

← [base](../readme.md)

`aos` 是照 base 主線的模型做的那一支出廠指令：照七個基礎操作轉派，`aos which` 只解釋不執行，`aos req` 代發請求，`aos call` 先看 X 再發請求或跑它，`aos help` 說出 X 能叫什麼，`aos cost` 說出 X 宣稱一次呼叫要花多少，`aos decl` 說出 X 宣告它能被怎麼叫，只打 `aos` 進特殊模式。

這夾是 base 的一條支線，不是另一份規範：別處提到這裡的條，照舊寫 aos規範/base 與那一條的標題。

要用 `aos` 這支指令、或要自己寫一支的人要讀。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 這條支線最先要讀的：子指令與印的字、照七個基礎操作轉派 |
| 細項 | [main-detail.md](main-detail.md) | main.md 與 help.md 幾條的邊角，多半是印的那幾行英文 |
| 支線 | [req.md](req.md) | 切出來的代發請求：`aos req`；先看再選的 `aos call`；細項在檔尾 |
| 支線 | [help.md](help.md) | 切出來的說出能叫什麼：`aos help` 看 X 一次，收請求的那邊與被跑的那邊都問，分組印出能叫什麼 |
| 支線 | [cost.md](cost.md) | 切出來的說出要花多少：`aos cost` 去讀 X 在 `.cost` 裡宣稱的，印出來，不叫 X；細項在檔尾 |
| 支線 | [decl.md](decl.md) | 切出來的說出宣告：`aos decl` 去讀 X 在 `.decl` 裡宣告的，一條一行印出來，不叫 X；`aos decl --claims` 印 X include 了什麼；細項在檔尾 |
| 支線 | [decl-check.md](decl-check.md) | 切出來的查宣告：`aos decl --check` 拿 X 宣告的每一條（自己的或 include 進來的）去對 X 的 `help` 或 metatable 檔，並列出解不開的 include 與衝突的鍵；細項在檔尾 |
| 支線 | [which.md](which.md) | 切出來的只解釋不執行：`aos which` 說出一個操作會跑哪個 metatable、`aos call` 會選哪一邊，什麼都不跑；細項在檔尾 |
| 支線 | [shell.md](shell.md) | 切出來的特殊模式：只打 `aos` 進的子 zsh；細項在檔尾 |

會跑的：沒有；實作在夾外，是 `proto9/lib/base/cmd/` 的 aos 指令。
