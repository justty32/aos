這份是 aos 介面通用規範：拿一個物件 A 描述另一個物件 target 該長什麼樣，並判 target 合不合。

# iface：介面通用規範

← [base](../readme.md)

A 可以是可執行檔、可讀的檔、可寫的檔或資料夾，照主線的五條依序判；資料夾還可以直接拿佈局去比。寫介面的人與做檢查程式的人要讀。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 五條判法：可執行檔、可讀的檔、可寫的檔、有入口的資料夾、比佈局 |
| 細項 | [main-detail.md](main-detail.md) | 「比佈局」的邊角：怎麼指到 meta、layout 的鍵、判的順序、不合與寫錯 |
| 子領域 | 介面檢查程式（iface-check） | 照這五條判的檢查程式，另一份規範；還在 `proto9/iface/other/iface/iface-check` |

會跑的：沒有。
