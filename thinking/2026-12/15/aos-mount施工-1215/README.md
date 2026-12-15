這份是 `aos-mount`（把一棵 kernel 樹攤平、唯讀掛出來逛）的施工計畫入口：結論、用法摘要、每個新名字、要問使用者的；細節在同夾 01～03（只擬計畫，沒動規範、程式，沒 commit）。

# aos-mount 施工計畫（12-15 早）

← [2026-12-15](../README.md)｜線 mount-1215｜設計來源：[路人試用aos-1214](../../14/路人試用aos-1214/README.md)、[掛載的@節點-1214](../../14/掛載的@節點-1214/README.md)、原話第 705 段與 12-14 晚 commit `02319c6c9` 他那句（「這個--view normal應該要是默認的，不寫就是這樣。挺好的，那就這樣放。……那就改成弄一個aos-mount root/ root-normal/ --view normal好了，這個normal同樣預設是有的，可以不寫」）

使用者 12-15 早在畫面上說「我迫不及待想要用到最新的架構了，趕快去實作吧」，選項框選了這一塊。轉正那幾樣（README 英文、拆 repo、aos9→aos）不在這次。

## 結論

1. **包一層，不重寫。** 掛載的程式現成：`proto9/tool/p9ft/`（我們自己的，只用 Python 標準庫，經 `fusermount3` 直接講 `/dev/fuse`）。外面的 python fuse 套件（python-fuse、pyfuse3）是 LGPL、這台沒裝、用不到；「每一層攤平」沒有現成工具（overlayfs、mergerfs 只疊整棵，[掛載的@節點](../../14/掛載的@節點-1214/README.md)查過）。`aos-mount` 是新的一支前端，像 `aos-boot` 包 `kernel`、`p9ft.sh` 包 `p9ft` 那樣：檢查參數、算掛載點、把 `p9ft` 丟到背景、等它掛上、印出路徑。`proto9/aos/aosmt.py` 跟掛載無關，它是 `aos` 指令找 metatable 的模組（`mt`＝metatable）。
2. **p9ft 只改一處**：`log()` 寫不出去時不要讓程式掛掉（前端等到掛上就關掉讀的那頭，之後 p9ft 再寫 log 會碰到斷掉的管子）。p9ft 的選項與行為不變，家機活樹用的 `p9ft.sh` 照舊能用（`aos9-switch-p9ft` 12-15 隨換版線刪了，`76cb2fc3f`）。
3. **install 把 p9ft 裝進 `lib/p9ft/`，`bin/aos-mount` 連到 `lib/aos/aos-mount`**（照安裝佈局第3、8條：程式庫放 `lib/<名>/`，bin 只放連結）。
4. **規範不補條文。** 理由同 aos-boot（[aos-boot規劃 03](../../14/aos-boot規劃-1214/03-過渡與施工.md#要不要寫進規範不寫)）：基礎通用規範・操作第2條已經寫「version、auth、attach是掛載的事，這份不管」；怎麼掛是這份安裝自己的工具。他 12-14 晚也說 `@` 那句「不用寫」。所以不用管界面結構那條線搬 `proto9/spec/aos/`。
5. **不加測試檔。** 他 12-14 第 679 段「測試通通刪掉」。驗法照 aos-boot 的做法：暫存夾裝一棵、腳本跑、結果寫進本夾的施工紀錄，腳本不進 repo（[03](03-驗法.md)）。
6. **這台掛得起來。** 實測（暫存夾，假樹）：`fusermount3` 3.14、`/dev/fuse` 可讀寫、`$XDG_RUNTIME_DIR` 有設，指到 `/run/user/<uid>`（tmpfs、0700、自己的）；python 3.12，沒有 python 的 fuse 套件，也不需要。拿 repo 的 p9ft 掛假樹 `ls`、`cat @state`、規則夾、`fusermount3 -u` 都對；「先 fork、子行程掛、父行程等到 ok 印路徑」的原型 0.04 秒回來，`cd "$(…)"` 不會卡住，卸掉後兩個行程都收了。
7. **要問使用者的：沒有。** 他沒講到的（卸載、沒有 `$XDG_RUNTIME_DIR`、`normal` 以外的 view、預設掛載點的確切路徑）都能照「實作時自然可解」擬一個，標【擬】交審查（下面的表）。

## 用法摘要（完整的在 [01](01-用法.md)）

```sh
aos-mount ~/aos9/run/root                    # 掛到 $XDG_RUNTIME_DIR/aos-mount/root-normal，stdout 印這個路徑
cd "$(aos-mount ~/aos9/run/root)"            # 一句走進去；再打一次＝已經掛著，印同一個路徑
aos-mount ~/aos9/run/root ~/aos9/run/root-normal   # 他的例子：自己給掛載點（不在就建最後一層）
aos-mount --view agent ~/aos9/run/root      # 只留 agent（掛到 …/root-agent）
fusermount3 -u "$XDG_RUNTIME_DIR/aos-mount/root-normal"   # 卸（有殼站在裡面加 -z）
```

返回碼：0 掛上或已經掛著；1 沒掛上；2 用法不對（什麼都沒建、沒起）。

## 新名字（★＝他已經說過；【擬】＝我擬的，交審查）

| 名字 | 是什麼 | 來源 |
|---|---|---|
| `aos-mount` | 指令（`$AOS_HOME/bin/aos-mount`） | ★ 12-14 晚 |
| `aos-mount <根> [<掛載點>]` | 參數順序：根在前、掛載點在後、掛載點可省 | ★ 例子 `aos-mount root/ root-normal/`；可省是「掛載預設放 $XDG_RUNTIME_DIR」推的 |
| `--view` | 選哪一種看法 | ★ |
| `normal` | 預設的 view：整棵樹不篩 | ★「normal同樣預設是有的，可以不寫」 |
| `--view <介面名>`（`agent`、`kernel`、`eca`…） | 只留符合那個介面的，其餘往上提 | 【擬】沿用 p9ft 現成的篩法（`--view P=X`），不另取字；審查可改成「這版只收 normal」 |
| `$XDG_RUNTIME_DIR/aos-mount/` | 不給掛載點時放的夾 | ★ 放 `$XDG_RUNTIME_DIR` 底下；夾名【擬】用指令名，不另取 |
| `<根的名字>-<view>` | 預設掛載點的最後一層，例 `root-normal` | 【擬】照他例子的 `root-normal` 抄 |
| 卸載＝`fusermount3 -u <掛載點>` | 不做卸載的子指令 | 【擬】用現成的，不取 `aos-umount` 這類新字 |
| `lib/p9ft/` | 裝進去的 p9ft | 【擬】沿用 p9ft 這個現成的名字 |
| `<掛載點>.ctl` | p9ft 掛著時換 view 用的控制 socket，放在掛載點旁邊 | 現成（p9ft 12-10）；自己給掛載點時會出現在那個夾旁邊，見 [01](01-用法.md) 邊緣第 6 條 |

沒有新的環境變數、沒有新的檔名慣例、沒有新的概念詞。

## 最容易出錯的

1. **背景化的三個管子**（[02](02-實作與檔案.md) 第 2 步）：前端不能等 p9ft 的輸出讀到結尾（看門行程一直拿著）；前端關掉之後 p9ft 寫 log 不能讓它掛掉；p9ft 不能接到前端自己的 stdout，不然 `cd "$(aos-mount …)"` 會卡到卸載為止。
2. **環境裡的 `AOS_*` 要清掉再起 p9ft**：agent 的殼帶 `AOS_PROC_SELF`，不清的話 `aos-shutdown` 會把掛載的行程當成「還留著的」，停完一直退 1。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-用法](01-用法.md) | 完整用法、`--view` 的值、掛載點規則、卸載、返回碼與英文訊息、邊緣狀況 |
| [02-實作與檔案](02-實作與檔案.md) | 實作步驟、會動的每一個檔、跟另外三條線撞在哪與先後 |
| [03-驗法](03-驗法.md) | 暫存區裝一棵、boot、掛、對照、卸、shutdown 的逐項驗法 |
| [04-審查](04-審查.md) | 審查：改完再過，五個新名字都過，必修三條 |
| [05-施工紀錄](05-施工紀錄.md) | 第一段施工（不撞的檔）與驗證結果；第二段（install 與其餘 README）等換版線交完 |

12-15 照 04-審查改了三處：02 的 `start()` 寫明根與掛載點先轉絕對路徑、03 加 V0（他原樣的例子 `root/ root-normal/`）；02 的 `wait_up` 看到掛上後先把管子剩下的讀完再關、03 的 V5 加 `--view agnet`；02 的撞檔表補上換版線也改 `proto9/tool/README.md`、界面結構線也改 `install`，先後照 換版 → aos-mount → 界面結構。另採建議 1（同一掛載點不同 view 退 1，01 改）、3、4、5、6；施工紀錄改叫 05（04 是審查）。
