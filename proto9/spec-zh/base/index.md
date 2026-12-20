這夾列出 base 規範夾裡有什麼。

# base：夾裡有什麼

← [base](readme.md)

| 組 | 名稱 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 物件、領域、介面、`.aosm`、領域的 meta、aoslua、七個基礎操作 |
| 主線 | [main-metatable.md](main-metatable.md) | metatable（預設行為、檔名和查找、誰來跑程式、防遞迴）、exec、`AOS_HOME` |
| 細項 | [main-detail.md](main-detail.md) | 主線裡幾條規則的邊角情況：各系統的路徑怎麼寫、`.aosm` 裡的 `"meta"` 鍵、aoslua、七個基礎操作、預設行為、檔名和查找、誰來跑 metatable 的程式、防遞迴、什麼是可執行檔 |
| 支線 | [call.md](call.md) | 叫：每次叫都用同一種寫法（`aos req` 或 `aos exec`，接著物件，再接字）、字的順序、要叫的人這一邊配合的字、共用的動作字、常見返回碼、不用字來叫的東西 |
| 支線 | [call-help.md](call-help.md) | 從 call.md 分出來，講 `help`：每一級都回答 `help`、`help` 後面接字會往深處看、夾用 `help` 跑只會印出來、接上的程式怎麼回答 |
| 細項 | [call-detail.md](call-detail.md) | call.md 和 call-help.md 裡規則的邊角情況：什麼算接受請求、只有第一個字會被導向、`help` 的行、說明動作的行 |
| 支線 | [call-abi.md](call-abi.md) | 從 call.md 分出來，講叫的約定：叫的兩邊各傳什麼、回什麼，全放在一張表裡；沒有新的條 |
| 支線 | [decl.md](decl.md) | 宣告：規範夾裡放 decl 檔，每個檔是一串 requires；四個位置、兩種方式（shell、inst）、找 `use`、環境、時間上限、用返回碼看結果、循環、什麼時候檢查 |
| 細項 | [decl-detail.md](decl-detail.md) | decl.md 的邊角情況：壞檔、`$ref`、`aos-inst`、找 `use`、上限、循環 |
| 支線 | [cmd/](cmd/readme.md) | aos 指令：裝好的 `aos` 怎麼依七個操作分派、只說明不執行；`aos req`，替使用者送請求；`aos call`，先看再送或跑；`aos help`，看有什麼可以叫；`aos decl --check`，看物件合不合規範夾；單用 `aos` 的特別模式；夾裡也有細項 |
| 子領域 | [req/](req/readme.md) | 請求規範，另外獨立的規範 |
| 子領域 | [ext/](ext/readme.md) | 擴充規範：跑著的東西每一級帶哪些領域或擴充，怎麼看、加、拿掉 |
| 子領域 | [home/](home/readme.md) | 安裝的配置：`$AOS_HOME` 裡每個夾放什麼、怎麼裝和換版本 |
| 實作 | [impl.md](impl.md) | 規範沒有要求：裝好的 `aos help` 等回答要等多久；裝好的檢查程式 |

可執行的檔：沒有；實作在夾外面，在 `proto9/lib/base/cmd/` 的 aos 指令裡。
