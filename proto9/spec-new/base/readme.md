這份是 aos 基礎通用規範：所有領域都要遵守的規範，講物件、七個基礎操作與 metatable。

# base：基礎通用規範

← [spec-new](../readme.md)

aos 面向的是檔案系統：能用 unix 路徑指到的檔或資料夾就是物件。基礎操作有七個，六個取自 9P，加上 exec。資料夾可以替某個操作放一支程式，叫 metatable。物件、七個基礎操作、metatable 怎麼找，合起來叫 aoslua。`.aosm` 是保留字。`AOS_HOME` 是裝好的 aos 所在的資料夾。

所有領域都要遵守這份，其他規範都建立在它的操作上。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 物件、介面、`.aosm`、`AOS_HOME`、aoslua、七個基礎操作、metatable、exec |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：aoslua、七個基礎操作、檔名與找法、metatable 程式誰跑、防遞迴 |
| 子領域 | [iface/](iface/readme.md) | 介面通用規範，另一份規範 |

支線：沒有。會跑的：沒有；實作在夾外，是 `proto9/aos/` 的 aos 指令。
