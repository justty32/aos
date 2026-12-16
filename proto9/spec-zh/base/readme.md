這份是 aos 基礎通用規範：所有領域都要遵守的規範，講物件、領域、七個基礎操作與 metatable。

# base：基礎通用規範

← [spec-new](../readme.md)

aos 面向的是檔案系統：能用 unix 路徑指到的檔或資料夾就是物件。基礎操作有七個，六個取自 9P，加上 exec。資料夾可以替某個操作放一支程式，叫 metatable。物件、七個基礎操作、metatable 怎麼找，合起來叫 aoslua。`.aosm` 是保留字。`AOS_HOME` 是裝好的 aos 所在的資料夾。

所有領域都要遵守這份，其他規範都建立在它的操作上。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 物件、領域、介面、`.aosm`、領域的 meta、aoslua、七個基礎操作 |
| 主線 | [main-metatable.md](main-metatable.md) | metatable（預設的做法、檔名與找法、程式誰跑、防遞迴）、exec、`AOS_HOME` |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：各系統的路徑怎麼寫、`.aosm` 的 `"meta"`、aoslua、七個基礎操作、預設的做法、檔名與找法、metatable 程式誰跑、防遞迴、可執行檔是什麼 |
| 支線 | [cmd.md](cmd.md) | aos 指令：出廠的 `aos` 怎麼照七個操作轉派、只解釋不執行 |
| 支線 | [cmd-req.md](cmd-req.md) | aos 指令切出來的代發請求：`aos req` |
| 支線 | [cmd-shell.md](cmd-shell.md) | aos 指令切出來的特殊模式：只打 `aos` 進的子 zsh |
| 細項 | [cmd-detail.md](cmd-detail.md) | aos 指令的邊角，多半是印的那幾行英文 |
| 子領域 | [iface/](iface/readme.md) | 介面通用規範，另一份規範 |
| 子領域 | [req/](req/readme.md) | 請求規範，另一份規範 |
| 子領域 | [ext/](ext/readme.md) | 擴充通用規範：跑著的東西每一級帶了哪些領域或擴充，怎麼看、帶上、拿掉 |
| 子領域 | [hook/](hook/readme.md) | hook 介面：某件事發生時去跑一支程式，怎麼掛、怎麼叫、怎麼擋 |
| 子領域 | [home/](home/readme.md) | 安裝佈局：`$AOS_HOME` 裡各夾放什麼、怎麼安裝與換版 |

會跑的：沒有；實作在夾外，是 `proto9/aos/` 的 aos 指令。
