這份寫公司那台上 WSL 裡的 aos 樹跟 Windows 本機怎麼互通：現在已經通的、實測哪些路跨得過去、路徑怎麼對、缺的那一塊怎麼補、風險；12-17 裁了照現在的路線走，兩邊算兩台機器。

# 07 WSL 與 Windows 本機

← [入口](README.md)｜上一份 [06-待裁題](06-待裁題.md)（這份的題目是第 13、14 題，已裁）｜下一份 [08-裁決](08-裁決.md)

依據：使用者 12-17（公司）「兩樹相連這塊，讓fable去額外想想，wsl與window本機的交流」。只有公司那台有這件事（家機是原生 Linux）。

## 12-17 裁的

依據：使用者 12-17（公司）「WSL和windows算兩台。」「WSL與windows這塊，windows這塊要放C:/code/aos/peer」；第 13、14 題其餘照推薦。

- **路線**（第 13 題甲）：請求走 `127.0.0.1` 的指標檔，信走檔案信箱，就是 win-proc、win-mail 現在的做法，不換。缺的那一塊等點子第 13 條（Windows 上開 kernel 操控 Chrome）要用時再做。
- **Windows 那側的夾放 `C:/code/aos/peer`**，不是原本提的 `C:\Users\WG-Guanyu\aos\peer`。底下照 WSL 這邊的樣子分機器名：`C:/code/aos/peer/comp-wsl/`（WSL 看是 `/mnt/c/code/aos/peer/comp-wsl/`）。WSL 這邊那支程式叫 `win-peer`。
- **算兩台**：Windows 本機有自己的機器名（新待裁，推薦 `comp-win`），位址從它自己的根算起（[09](09-位址與中轉.md)）。它現在沒有根，這條等它有根才用得上；那之前信照 win-mail。
- **這兩題不因為「Windows 那側以後直接用網頁」的粗想法拿掉。** 使用者 12-17（公司）：「網頁這件事還沒影，所以先走這塊」。
- 還沒定的三樣（那台的名字、`aosmail` 夾搬不搬、`C:` 那個夾底下怎麼擺）在 [08](08-裁決.md) 新待裁第 6 到 8 題。

## 結論

1. **已經通的**：WSL 叫 Windows 的 proc、兩邊互寄信、WSL 直接跑 Windows 的程式。
2. **沒通的只有一塊：Windows 叫 WSL 裡的 proc。**
3. **跨得過的只有三樣**：檔案、`127.0.0.1` 的埠、互相叫對方的程式。unix socket 兩個方向都不行，named pipe 從 WSL 開不到。
4. **缺的那一塊用同一招補**：在 `C:` 給 WSL 那隻一個夾，`.sock` 是指標檔，WSL 這邊一支小程式接到真的 socket（試通了）。這是 [02](02-相連-做法.md) 第二級「一隻一個夾」的做法，ssh 換成本機的埠。

## 現在有的（都在 `~/repo/aos-comp-wsl/`，只讀）

| 方向 | 做什麼 | 靠什麼 |
|---|---|---|
| WSL → Windows | 發請求：`aos req /mnt/c/Users/…/aos/run/root kernel ls -j` | win-proc、win-kernel 的 `.sock` 是指標檔（一行 `tcp 127.0.0.1:<埠> <密碼>`），WSL 的 `aos` 12-16 起認得 |
| WSL → Windows | 寄信：`--to /mnt/c/Users/…/aosmail/<名>` | win-mail：那個夾長得像 aos 的信箱，信落進它的 spool |
| Windows → WSL | 寄信：`to` 寫 `/home/…` | win-mail：先放 `out/`，WSL 這邊的 `pump` 每 5 秒送一次 |
| WSL → Windows | 跑程式：eca-agy 的 `--bin /mnt/c/…/agy.exe` | WSL 能直接跑 `.exe` |
| Windows → WSL | 發請求 | **沒有**。win-proc 說明寫「要經過 `wsl.exe`，這次不做」；win-kernel 的 `add` 也不收 WSL 裡的 proc |

Claude Desktop 接的是 win-mail 的 MCP：能收寄信，不會被信叫醒。Windows 那邊現在沒有 kernel 的根（`C:\Users\…\aos\run` 底下只有一個 `hello` 夾）。

## 今天試的

Windows 11（26300）、WSL2、`.wslconfig` 寫 mirrored 網路；Windows 那邊用 Python 3.13。腳本在 `~/.aos/scratch/link-sandbox-1217/win/`，Windows 的暫存夾已刪。

| 試什麼 | 結果 |
|---|---|
| Windows 經 `\\wsl.localhost\Ubuntu\…` 寫檔進 WSL、改名；WSL 寫 `/mnt/c` 給 Windows 讀 | 都可以。前一種 7 毫秒，建不了符號連結 |
| WSL 在 `/mnt/c` 上開 unix socket | 不行（Operation not supported） |
| Windows 開 unix socket，WSL 經 `/mnt/c` 去連 | 不行。WSL 看到的是一個普通檔，連線被拒 |
| WSL 開 unix socket，Windows 經 `\\wsl.localhost` 去連 | 不行（WSA 10050） |
| 一邊聽 `127.0.0.1`，另一邊連 | 都通。Windows 連 WSL 44 毫秒（寫 `localhost` 要多等 5 秒），反過來 4 毫秒 |
| Windows 開 named pipe，WSL 開它 | WSL 沒有路徑可以開。只能跑一支 Windows 程式居中轉 |
| Windows 跑 `wsl.exe -e aos req <WSL 的 proc> agent status` | 通，一次約 200 毫秒；1 MiB 的二進位原樣過；返回碼照傳 |
| **`C:` 上一個夾，`.sock` 是指標檔，WSL 一支 40 行的程式接到真的 socket；Windows 跑 `aos.cmd req <那個夾> agent status`** | **通，win-proc 的 `aos` 一行沒改** |
| 同樣的做法接信門，Windows 跑 `aos.cmd req <那個夾>\agent\mail\door put < 信` | 通，信當場進 WSL 那隻的信箱 |

Windows 那邊的 unix socket 是直接叫 winsock 試的（它的 Python 沒有）。

## 路徑怎麼對

- **Windows 的東西，aos 這邊一律寫 `/mnt/c/…`。** win-mail 已經這樣：信裡的位址都是這種寫法，Windows 那邊自己換成 `C:\…`。照舊。
- **WSL 的東西，Windows 那邊有兩種看法。** `\\wsl.localhost\Ubuntu\home\…` 看得到檔、能讀寫，但 socket 不能用，win-kernel 的 `add` 也不收 `\\` 開頭的。另一種是把 `/home/…` 當成一串字（win-mail 的 `to`）。所以 Windows 要對 WSL 的 proc 發請求時，用的是 `C:` 上那個夾的路徑；信裡的位址不變。

邊角：`/mnt/c` 上的檔，WSL 這邊看都是自己的、權限全開。寄信那支程式「信門是不是這個使用者的」的檢查，在 `/mnt/c` 上等於沒查；真正擋人的是 Windows 那邊的權限。

## 跨得過的三條路

- **檔案信箱**（現在的 win-mail）：只有信。Windows→WSL 最慢 5 秒。WSL 沒開時信先排著。
- **`127.0.0.1` 的埠加指標檔**：這台上每支程式都連得到那個埠（別的 Windows 帳號的也是），擋的只有指標檔裡的密碼。
- **叫對方的程式**（`.exe`、`wsl.exe`）：每次約 200 到 300 毫秒。籠子裡的 Windows proc 開不出 `wsl.exe`（win-proc 驗過）。

## 缺的那一塊怎麼補（要做時）

- WSL 這邊常駐一支小程式，當成一隻 proc 掛在樹裡。設定檔列要給 Windows 叫的那幾隻。
- 每一隻：聽 `127.0.0.1` 的一個埠、產生一次性的密碼、在 `C:` 那個夾寫好指標檔。連進來的先對密碼、回 `ok`，之後原樣接到真的 `.sock`。停的時候把指標檔拿掉。
- 估 60 行，只用標準庫。放 `~/repo/aos-comp-wsl/win-peer/`，跟 win-mail 同一排（只有這台用得到）。
- Windows 那邊不用改：`aos req <那個夾>` 就通；那個夾是磁碟上的資料夾、有 `.sock`，win-kernel 的 `add` 應該收得進去（沒試）。
- 信門不接，信照 win-mail：WSL 沒開時 Windows 照樣寄得出去。
- 驗：照 win-proc「驗過的」那一串（`state`、大的二進位、同時幾十個、密碼不對的不理、對方停掉時說沒在跑）。

沒選的：`wsl.exe`（第 13 題丙）；讓 WSL 的 proc 自己多開一個指標檔（要改規範與每支收請求的程式）。

## 風險

1. **給了 `.sock` 就是把那一隻交給 Windows 上讀得到那個夾的所有程式**，跟 [03](03-相連-網路與風險.md) 講的一樣。交出 `.sock` 的只接要的那幾隻（這是發請求，不是信；信照第 4 題接整棵樹）。`C:/code/aos/peer` 不在使用者資料夾底下：`C:` 底下新建的夾，預設別的 Windows 帳號也讀得到，而指標檔裡有密碼。要做時先看那個夾的權限。
2. **只綁 `127.0.0.1`。** mirrored 網路下綁到全部位址，區網上的別台可能連得到。
3. **靠 mirrored 網路。** 哪天 `.wslconfig` 改掉，WSL 連 Windows 的 `127.0.0.1` 就不通，現在已經通的那幾樣一起斷。
4. **籠子裡的 Windows proc** 連不連得到這個埠沒試。win-proc 說明寫的是這台上的埠都還連得到，推的是可以。
