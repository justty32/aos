這份是 12-16 把 spec-new／spec-zh 改成不綁作業系統的工作筆記：每個檔改了什麼、哪些是我自己選的要使用者點頭、哪些還綁著系統。

# os-neutral-1216：規範不綁作業系統

← [12-16](../README.md)

依據：使用者 12-16「規範不綁作業系統，就照這樣做；以後真的要綁系統的規範是它們自己的事」（轉述）。主線寫要做到什麼，unix／Windows 各自的寫法放細項或 `spec-new/impl`。材料：comp-wsl 寄來的 Fable 報告第 4 節（信 9）、試作 `~/repo/aos-comp-wsl/win-proc` 的發現（信 10 與它的 README）。

英文正本 `proto9/spec-new`，中文 `proto9/spec-zh`，兩邊同檔同改。沒動 `proto9/iface`、沒動程式、沒 commit。unix 上的意思不變，只有下面「我自己選的」第 4 點例外。

## 改了什麼

| 檔 | 改動 |
|---|---|
| `base/main.md` | 「unix 路徑」改成「這台機器檔案系統裡平常的路徑，照那個系統的寫法」；名字不換 |
| `base/main-detail.md` | 新三節：「檔案系統與物件」（各系統路徑怎麼寫、Windows 上 `\` 等同 `/`、不分大小寫、有不能用的名字）、「預設的做法」（點名的 unix 指令只是說明；沒有權限位元的系統 wstat 改權限失敗）、「exec／可執行檔是什麼」（unix 看執行權；Windows 看第一行 `#!`，做 exec 的人自己讀）。「算數的條件」改指到它 |
| `base/cmd.md`、`cmd-detail.md` | 「把自己換成那支程式」改成「交給那支程式」，換得掉的系統才換；Windows 上起它、等它、回它的返回碼。沒有 unix 指令的系統 `aos` 自己做；`mode=` 在 Windows 不收（返回碼 2）。「沒有執行權」改「不是可執行檔」 |
| `base/cmd-req.md` | 連不上多一種：時限內沒回應 |
| `base/req/main.md`、`main-detail.md` | 寫明 sock 是什麼：unix socket，或指標檔（普通檔，一行 `tcp 127.0.0.1:<埠> <密碼>`，連上先送密碼一行，之後照舊）。`.in`／`.out` 是 FIFO，沒有 FIFO 的系統只有 sock。細項新「sock」「連不上」：連線最多等 1 秒；舊埠被別人拿走、回來不成框算 125 |
| `base/req/callable.md`、`base/iface/main-detail.md`、`base/hook/main-detail.md`、`llm/tooldef.md` | 「執行權」改成「是不是可執行檔」並指到 base；callable 補「普通檔是不是 sock，讀那一行判」 |
| `base/hook/main-detail.md`、`agent/main-llm.md` | 「小殼」改「小程式（例如小殼）」 |
| `base/home/main-detail.md` | 「不以 `/` 開頭」標成 unix 上的，別的系統指到 base 細項 |
| `proc/main.md`、`main-detail.md` | 「絕對路徑怎麼認」的表加 Windows 一列（磁碟代號、`\\`）；細項新一節講邊角 |
| `proc/log.md`、`proc/kernel/log.md`、`llm/kernel/key.md` | `O_APPEND`、0600 標成 unix 上的寫法；`/dev/null` 補「沒有它的系統接到相當的東西」；「Linux 帳號」改「使用者帳號」 |
| `proc/kernel/main.md` | add 的連結：符號連結，或系統代替它的東西（Windows 的 junction） |
| `proc/kernel/main-detail.md` | 通知停與強制收掉，補沒有訊號的系統的例子；「被別人 SIGKILL」改「被別人強制收掉（例如 SIGKILL）」 |
| `proc/kernel/main-restart.md` | 收拾：`.sock` 名字認名字不認型態；`.in`／`.out` 只拿 FIFO |
| `proc/kernel/exec.md` | `--name` 不收這台機器不能當夾名的名字（Windows：`con`、`nul`…、結尾 `.`）；不分大小寫的地方只差大小寫算同名 |
| `agent/eca/readme.md` | 補一句：只能跑在有 tmux 的地方（unix，Windows 上在 WSL 裡） |
| `spec/writing.md` | 新一節「作業系統」：把這次的裁定寫成寫規範的規矩 |
| `impl/py/os.md`（新） | 支線「在 unix 與 Windows 上」：不一樣的收在一個模組、開 sock 與連 sock、檔案、跑程式 |
| 各 `readme.md` | base、base/req、proc、spec、impl、impl/py 的「夾裡有什麼」跟著補字 |

## 我自己選的，要使用者點頭

1. **Windows 上什麼算可執行檔**：第一行 `#!` 開頭就算，`x.exe` 這種系統自己起得來的也算。例：`tool\.exec` 第一行是 `#!/usr/bin/env python3` → 算，由 aos 讀那一行去起 python。`/usr/bin/env python3` 在 Windows 上怎麼找到 python，留給實作。
2. **Windows 上 `/x`、`C:x` 算相對路徑**。例：Windows 上的 kernel 收到 `exec /mnt/c/Users/x/src` 會說「請給絕對路徑」。WSL 與 Windows 兩邊路徑怎麼對（`C:\x` ⇄ `/mnt/c/x`）沒寫進規範。
3. **unix 上連的人也要認指標檔**（WSL 才叫得到 Windows 的 proc）；unix 上收請求的照舊只開 unix socket。
4. **收拾時 `.sock` 名字上的普通檔也拿掉**，這點 unix 上跟原本不一樣。例：`P/foo.sock` 是一個普通文字檔，proc 結束時 kernel 會刪掉它（原本留著）；`P/a.out` 是普通檔照舊不碰。另一種做法：只拿內容真的是那一行的。
5. **`--name` 只在 Windows 上不收 `con`、`nul`**；unix 上 `--name con` 照舊可以。另一種做法：兩邊都不收，樹才能整棵搬。
6. **`aos wstat P mode=644` 在 Windows 上拒絕**（返回碼 2、什麼都不改），不悄悄只設唯讀。那行英文的字沒定。
7. **沒有 `ls`、`rm` 這些指令的系統，`aos` 自己做同一件事**，收哪些選項是實作。例：`aos ls -la X` 在 Windows 上認不認 `-la` 沒規定。
8. **密碼只寫「隨機、不含空白，例如 32 個十六進位數字」**，沒釘死長度；密碼不對直接關、不回覆（照試作）。
9. **金鑰檔「權限只給自己」在 Windows 上怎麼查**：留給實作。
10. **`spec/writing.md` 加「作業系統」一節、`impl/py` 加支線 `os.md`**。os.md 裡「不一樣的收在一個模組」取自 Fable 的建議；表裡 Windows 的做法只寫驗過的，但「交給程式用 `subprocess.run`」「自己讀 `#!`」試作沒做（它只有 req），是照條文推的。

## 還綁著系統的（沒動）

- `base/main-metatable.md` 預設 write「是 unix socket：失敗」與 `aos write` 對 sock 不寫。**未決**：Windows 上指標檔是普通檔，`aos write X\.sock` 會把它蓋掉，要不要擋沒定。
- `base/cmd-shell.md` 特殊模式要 zsh；`agent/eca` 整份要 tmux（含「收掉整個行程群組」）；`.in`／`.out` 要 FIFO。
- 當例子的 SIGTERM、SIGKILL、`kill -9`、`$(realpath x)`、`/proc/<PID>`、FUSE 都留著。
- `spec/structure.md` 的「`.exec` 用 symlink 指過去」、`impl/cpp`（fork 與 exec 之間）沒動。
- kernel/ns、掛載檢視還在 `proto9/iface`，不在 spec-new。
- Windows 上的 kernel（收掉整棵行程要 Job Object）沒人試過，條文只給例子、沒規定。Windows 叫 WSL 的 proc 要經 `wsl.exe`，沒寫。

## 實作還沒跟上的

- `aos req` 不認指標檔，連線沒有 1 秒上限。
- kernel 收拾還是只看型態；`--name` 沒查保留名。
- `aos exec` 在 Windows 的 `#!` 讀法、`mode=` 的拒絕都還沒有程式。

## 檢查

- 相對連結：兩棵樹各 316 個，0 壞（多的 2 個是 os.md）。
- 標題：原有的 984 個兩邊都沒變；兩邊各新增 13 個，一一對應。
- 大小：都在上限內（readme 4 KB、其他 8 KB）；最大的是 `spec-new/proc/log.md` 7887 byte。
- 兩棵樹改到的檔行數一一相同。

## 使用者裁定（12-16 下午）

- 收拾 `.sock`：名字對就拿（照 fable）。
- `--name` 保留名：只在 Windows 擋（照 fable）。
- Windows 上 `aos write X/.sock` 蓋掉指標檔：先不擋，記進待辦。
- 其餘第 1、2、3、6、7、8、9、10 點：全照 fable。
