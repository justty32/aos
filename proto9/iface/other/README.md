這夾收 iface 第一層節點介面以外的：通用規範、proc、aos指令、安裝佈局與兩份已拿掉的；這夾本身不是一份介面，沒有檔頭，版號表只在入口。

# other

← [iface](../README.md)

iface 第一層只放節點會符合的介面（agent、eca、kernel、llm、wca、webchat），其餘的收在這裡（使用者 12-15「然後一些散亂的小的，也都盡量整合成other/或啥的」、看過整理前的 16 夾後「對，盡量整合」）。搬進來的條文、代號、版號都沒有變；分三層（領域／子領域／擴充）是條文裡的關係，跟住在哪一夾無關，見[入口「檔案一覽」](../README.md#檔案一覽)。

| 夾、檔 | 是什麼 |
|---|---|
| [base/](base/README.md) | 基礎通用規範（概念、操作、版本號） |
| [iface/](iface/README.md) | 介面通用規範；子介面 [iface/iface-check/](iface/iface-check/README.md)（介面檢查程式） |
| [req/](req/README.md) | 請求規範 |
| [ext-common/](ext-common/README.md) | 擴充通用規範 |
| [hook/](hook/README.md) | hook介面 |
| [tooldef/](tooldef/README.md) | tooldef；有 `.exec`（檢查器兼一支工具） |
| [proc/](proc/README.md) | proc（每個東西的底） |
| [aos-cmd/](aos-cmd/README.md) | aos指令（工具包） |
| [home/](home/README.md) | 安裝佈局（$AOS_HOME） |
| [user.md](user.md) | 使用者專區，已拿掉 |
| [tool-shell.md](tool-shell.md) | aoscall介面，已拿掉 |

每一份的出處在它自己夾裡的 `map.md`。已拿掉的不算介面，不開夾；拿掉的依據寫在下面。

## user.md 的出處

已拿掉，沒有出處表。拿掉的依據是第 251 段（沒有使用者專區了，人類就當成一隻普通的 agent）；檔裡「人類就是一隻普通的agent…」那句出自第 303、304、307 段。

## tool-shell.md 的出處

aoscall介面已拿掉，這裡只記依據的段號（12-15 從 `map/tool-shell.md` 併進來）。

| 哪一句 | 來自哪 |
|---|---|
| 拿掉 aoscall | 第 386 段（aoscall 應該直接刪掉）、第 389 段（aoscall 一定拿掉，以後要執行就自己跑 aos exec 或寫 .sock 之類） |
| 改成 aos指令 | 第 386 段（要有一個 aos 指令；只打 aos 進特殊模式，像現在的 aoscall）；舊 6 條各去了哪，看 [aos-cmd/map.md](aos-cmd/map.md) |
| 檔留著、只寫拿掉了 | 照 [user.md](user.md) 的前例（AI 定的） |

拿掉前的出處表看 git 歷史（commit a9cf03b8d）。
