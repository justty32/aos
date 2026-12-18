這份是 aos 基礎通用規範：所有領域都要遵守的規範，講物件、領域、七個基礎操作與 metatable。

# base：基礎通用規範

← [spec](../readme.md)

aos 面向的是檔案系統：能用 unix 路徑指到的檔或資料夾就是物件。基礎操作有七個，六個取自 9P，加上 exec。資料夾可以替某個操作放一支程式，叫 metatable。物件、七個基礎操作、metatable 怎麼找，合起來叫 aoslua。`.aosm` 是保留字。`AOS_HOME` 是裝好的 aos 所在的資料夾。

所有領域都要遵守這份，其他規範都建立在它的操作上。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 物件、領域、介面、`.aosm`、領域的 meta、aoslua、七個基礎操作 |
| 主線 | [main-metatable.md](main-metatable.md) | metatable（預設的做法、檔名與找法、程式誰跑、防遞迴）、exec、`AOS_HOME` |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：各系統的路徑怎麼寫、`.aosm` 的 `"meta"`、aoslua、七個基礎操作、預設的做法、檔名與找法、metatable 程式誰跑、防遞迴、可執行檔是什麼 |
| 支線 | [call.md](call.md) | 叫法：每次呼叫都寫成的那一個樣子（`aos req` 或 `aos exec`、物件、再來是字）、字的順序、要在叫的人這邊做的字、共用的動作字、共通的返回碼、不帶字叫的 |
| 支線 | [call-help.md](call-help.md) | 從 call.md 切出來的 `help`：每一級都收 `help`、`help` 後面接字就往深處看、被跑的夾只收到 `help` 時只印、附的程式答什麼 |
| 細項 | [call-detail.md](call-detail.md) | call.md 與 call-help.md 幾條的邊角：怎樣算收請求、只轉第一個字、檢查器的 `help`、`help` 印的那幾行、說明一個動作的那幾行 |
| 支線 | [call-abi.md](call-abi.md) | 從 call.md 切出來的呼叫慣例：一次呼叫兩邊各傳什麼、回什麼，收成一張表，不另定規則 |
| 支線 | [cost.md](cost.md) | 宣稱的成本：物件可以在 `.cost` 裡說叫它要花多少；是表或程式、一條成本怎麼寫、哪一條來答、答的那幾行、宣稱的成本只是一句話；細項在檔尾 |
| 支線 | [decl.md](decl.md) | 宣告：物件可以在 `.decl`（檔或夾）裡寫它能被怎麼叫；一份宣告、鍵、哪一條來答、宣告只是一句話、誰寫 |
| 支線 | [decl-fields.md](decl-fields.md) | 從 decl.md 切出來的欄位：一個呼叫的欄位、參數的一項、stdin 與 stdout、怎麼組出呼叫與工具描述 |
| 細項 | [decl-detail.md](decl-detail.md) | decl.md 與 decl-fields.md 幾條的邊角：寫錯時、跟實際對不上時 |
| 支線 | [cmd/](cmd/readme.md) | aos 指令：出廠的 `aos` 怎麼照七個操作轉派、只解釋不執行；代發請求 `aos req`、先看再選的 `aos call`、說出能叫什麼的 `aos help`、說出要花多少的 `aos cost`、說出宣告的 `aos decl`、只打 `aos` 進的特殊模式；細項也在夾裡 |
| 子領域 | [iface/](iface/readme.md) | 介面通用規範，另一份規範 |
| 子領域 | [req/](req/readme.md) | 請求規範，另一份規範 |
| 子領域 | [ext/](ext/readme.md) | 擴充通用規範：跑著的東西每一級帶了哪些領域或擴充，怎麼看、帶上、拿掉 |
| 子領域 | [home/](home/readme.md) | 安裝佈局：`$AOS_HOME` 裡各夾放什麼、怎麼安裝與換版 |
| 實作 | [impl.md](impl.md) | 規範不要求：出廠的 `aos help` 等回答等多久；出廠的 `aos cost` 怎麼跑 `.cost` 程式 |

會跑的：沒有；實作在夾外，是 `proto9/lib/base/cmd/` 的 aos 指令。
