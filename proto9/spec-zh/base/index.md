這夾列出 base 規範夾裡有什麼。

# base：夾裡有什麼

← [base](readme.md)

| 組 | 名稱 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 物件、領域、介面、`.aosm`、領域的 meta、aoslua、七個基礎操作 |
| 主線 | [main-metatable.md](main-metatable.md) | metatable（預設行為、檔名與查找、誰來跑程式、遞迴防護）、exec、`AOS_HOME` |
| 細項 | [main-detail.md](main-detail.md) | 主線中幾條的邊角情況：各系統的路徑怎麼寫、`.aosm` 裡的 `"meta"` 鍵、aoslua、七個基礎操作、預設行為、檔名與查找、誰來跑 metatable 的程式、遞迴防護、什麼是可執行檔 |
| 支線 | [call.md](call.md) | 叫：每次叫都用同一種寫法（`aos req` 或 `aos exec`，接著物件，再接著字）、字的順序、要叫的人這邊配合的字、共用的動作字、常見返回碼、不用字來叫的東西 |
| 支線 | [call-help.md](call-help.md) | 從 call.md 分出來的 `help`：每一級都回答 `help`、`help` 後面接字就往深處看、夾用 `help` 跑只會印出來、掛上去的程式怎麼回答 |
| 細項 | [call-detail.md](call-detail.md) | call.md 和 call-help.md 中幾條的邊角情況：什麼算接受請求、只有第一個字會被導向、`help` 的各行、說明動作的各行 |
| 支線 | [call-abi.md](call-abi.md) | 從 call.md 分出來的叫法約定：叫的兩邊各傳什麼、回什麼，全放在一張表裡；沒有新的條 |
| 支線 | [cost.md](cost.md) | 宣告的花費：物件可以在 `.cost` 裡說叫它要花什麼；表或程式、一筆花費怎麼寫、哪一項來回答、回答的各行、宣告的花費只是一種說法；細項在檔尾 |
| 支線 | [decl.md](decl.md) | 宣告：規範夾裡放 decl 檔，每個檔是一串 require；四個位置、兩種方式（shell、inst）、找 `use`、環境、逾時、用返回碼看結果、循環、什麼時候檢查 |
| 細項 | [decl-detail.md](decl-detail.md) | decl.md 的邊角情況：壞檔、`$ref`、`aos-inst`、找 `use`、上限、循環 |
| 支線 | [cmd/](cmd/readme.md) | aos 指令：裝好的 `aos` 怎麼照七個操作分派、怎麼只說明不執行；`aos req`，替使用者送請求；`aos call`，先看再送或再跑；`aos help`，什麼可以叫；`aos cost`，叫一次要花什麼；`aos decl --check`，物件合不合規範夾；單獨一個 `aos` 的特別模式；細項也在夾裡 |
| 子領域 | [req/](req/readme.md) | 請求規範，另一份獨立的規範 |
| 子領域 | [ext/](ext/readme.md) | 擴充規範：跑著的東西每一級帶哪些領域或擴充，以及怎麼看、加、拿掉 |
| 子領域 | [home/](home/readme.md) | 安裝的配置：`$AOS_HOME` 裡每個夾放什麼、怎麼裝、怎麼換版本 |
| 實作 | [impl.md](impl.md) | 規範不要求的：裝好的 `aos help` 等回答要等多久；裝好的 `aos cost` 怎麼跑 `.cost` 程式；裝好的檢查器 |

能跑的檔：沒有；實作在夾外面，在 `proto9/lib/base/cmd/` 的 aos 指令裡。
