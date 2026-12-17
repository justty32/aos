這夾是 12-17 的小規劃：給 `aos-mount` 配一支卸載的 `aos-unmount`；只是計畫，程式、規範、活樹都沒動。

# unmount-1217：aos-unmount 指令

← [12-17](../README.md)

依據：使用者 12-17（公司）「派opus去規劃aos-unmount指令。」；接著補一句「aos-unmount不用預設掛點，就跟aos-mount類似就好」；之後選項框八題全選推薦（獨立 aos-unmount、退 1 加 --lazy、沒掛退 0、不做全部卸、空夾留著、shutdown 不卸、mntinfo.py、規範不補），見 [04](04-待裁.md)。

相關：[short-addr-1217](../short-addr-1217/README.md) 在規劃 `aos-boot --mnt` 順便掛；`aos-shutdown` 不順便卸，兩份同一個答案（本份第 6 題、short-addr 第 9 題）。

## 結論（已裁）

1. **現在沒有卸的指令，也沒有任何紀錄檔。** 掛著的事實只在系統的掛載表（`/proc/self/mounts` 裡型別 `fuse.p9ft` 那行）、兩個 p9ft 行程的命令列、掛點旁的 `<掛點>.ctl`。規範兩棵樹都沒提掛載（見 [01](01-現況.md)）。
2. **獨立指令 `aos-unmount [--lazy] <掛點>`。** 掛點一定要給，寫法跟 `aos-mount` 的掛點一樣（相對路徑、結尾斜線都行）；不設預設掛點；一次一個，不做全部卸。底下用 `fusermount3 -u`，跟掛的時候同一支（見 [02](02-用法.md)）。
3. **有人站在裡面（busy）時不卸**：退 1，列出是哪些行程佔著。加 `--lazy` 才硬卸，走 `fusermount3 -u -z`，p9ft 等最後一個人離開才收。
4. **沒掛著退 0**，stderr 印一行 note。**殘留的斷掉掛載（p9ft 被 kill -9）照卸**，順手清掉留下的 `<掛點>.ctl`。**空夾留著**，`~/aos/mnt` 這種常駐夾下次照用。
5. **不寫進規範**，理由跟 `aos-mount`、`aos-boot` 一樣。**`aos-shutdown` 不順便卸**，`aos-boot --mnt` 採用了也不卸。
6. **共用的 `mounted()`、`p9ft_pids()` 抽到 `tool/p9ft/mntinfo.py`。** 排在轉正十二批之後做；往 `$AOS_HOME` 多裝的三樣見 [03](03-放哪與施工.md)。

## 例子（做完後）

```sh
aos-mount ~/aos/run/root ~/aos/mnt      # 掛
aos-unmount ~/aos/mnt                   # 卸；成功什麼都不印到 stdout，退 0
aos-unmount ~/aos/mnt                   # 殼還站在裡面 → 退 1：
# error: aos-unmount: /home/u/aos/mnt is in use by: 5042 zsh (cwd); cd out of it, or add --lazy
```

## 今天實測（暫存夾，收乾淨了）

在 `~/.aos/scratch/` 裡用 repo 的 `aos-mount` 掛一棵假樹，量到：`fusermount3 -u` 卸掉後兩個 p9ft 行程與 `.ctl` 都自己收；busy 時 `fusermount3` 退 1、`umount` 退 32；`-u -z` 掛載表馬上沒了，但 p9ft 跟 `.ctl` 撐到殼離開才收；kill -9 兩個行程後 `fusermount3 -u` 卸得掉，`.ctl` 留下來；對 p9ft 送 SIGTERM 也會自己卸。活樹的 `~/aos/mnt` 沒碰。

## 分檔

| 檔 | 內容 |
|---|---|
| [01-現況](01-現況.md) | aos-mount 怎麼掛、掛著的東西在哪看得到、規範寫了什麼、實測細節 |
| [02-用法](02-用法.md) | 叫法、怎麼認掛點、busy、殘留、返回碼、英文訊息、邊緣狀況 |
| [03-放哪與施工](03-放哪與施工.md) | 獨立還是 `-u`、檔放哪、install 改什麼、跟 aos-shutdown、規範、驗法、排程 |
| [04-待裁](04-待裁.md) | 已裁紀錄：八題全選推薦（檔名沿用） |

## 施工步驟

**時機**：轉正十二批交完之後（第 10 批理 import 與 README、第 12 批拿舊名連結，先做會撞）。**誰做**：派 opus 一條線，一個 commit，走 `commit-request`。用法細節照 [02](02-用法.md)，檔的改法照 [03](03-放哪與施工.md)；行號以施工時為準（install 的 `cp` 那行今天已從 77 移到 70）。

1. **`proto9/tool/p9ft/mntinfo.py`（新）**：第一行一句話；放 `mounted(mnt)` 與 `p9ft_pids(mnt)`，從 aos-mount 原樣搬來。
2. **`proto9/tool/p9ft/aos-mount`**：拿掉這兩個函式，改 `import mntinfo`（它已經把自己的夾放進 `sys.path`）；`--help` 末行與錯誤訊息裡的 `fusermount3 -u <M>` 改成 `aos-unmount <M>`。
3. **`proto9/tool/p9ft/aos-unmount`（新）**：Python、只用標準庫；叫法、認掛點、busy、`--lazy`、殘留、`.ctl`、返回碼、英文訊息照 02。
4. **`proto9/install/install`**：`cp` 那行加 `aos-unmount`、`chmod 755` 跟著加（`mntinfo.py` 被 `*.py` 帶到）；`bin/` 那串加 `aos-unmount`；檔頭講 aos-mount 那句補上 aos-unmount。**往 `$AOS_HOME` 多裝三樣**（`lib/p9ft/aos-unmount`、`lib/p9ft/mntinfo.py`、`bin/aos-unmount`），算不算已確認見 03。
5. **`proto9/install/README.md`**：`bin/` 列加 `aos-unmount`；「卸：fusermount3 -u <路徑>」改「卸：`aos-unmount <路徑>`」；守 4 KB。順手改 `tool/p9ft/README.md`、`tool/README.md` 的那幾句（03 表）。
6. **驗**：在 `~/.aos/scratch/` 自己裝一棵暫存樹、boot、掛，照 [01](01-現況.md)「今天實測」那五種情形各跑一次，換成 `aos-unmount`：沒人在裡面（退 0、行程與 `.ctl` 都收、空夾留著）；殼站在裡面（退 1、列出殼的 pid、掛載還在）；同上加 `--lazy`（退 0、殼離開後收）；kill -9 兩個 p9ft 後（退 0 加 note、`.ctl` 清掉）；p9ft 收到 SIGTERM 自己卸之後再叫（沒掛著，退 0 加 note）。其餘照 03 驗法表 U1～U15。做完卸乾淨、刪暫存樹；不碰 `~/aos/mnt`。
