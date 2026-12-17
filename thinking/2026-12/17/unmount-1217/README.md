這夾是 12-17 的小規劃：給 `aos-mount` 配一支卸載的 `aos-unmount`；只是計畫，程式、規範、活樹都沒動。

# unmount-1217：aos-unmount 指令

← [12-17](../README.md)

依據：使用者 12-17（公司）「派opus去規劃aos-unmount指令。」；接著補一句「aos-unmount不用預設掛點，就跟aos-mount類似就好」（已定案，不列待裁）。

相關：[short-addr-1217](../short-addr-1217/README.md) 在規劃 `aos-boot --mnt` 順便掛；`aos-shutdown` 要不要順便卸，兩份推薦一樣（不卸），見待裁第 6 題與 short-addr 待裁第 9 題。

## 結論

1. **現在沒有卸的指令，也沒有任何紀錄檔。** 掛著的事實只在系統的掛載表（`/proc/self/mounts` 裡型別 `fuse.p9ft` 那行）、兩個 p9ft 行程的命令列、掛點旁的 `<掛點>.ctl`。規範兩棵樹都沒提掛載（見 [01](01-現況.md)）。
2. **做成獨立指令 `aos-unmount <掛點>`。** 掛點一定要給，寫法跟 `aos-mount` 的掛點一樣（相對路徑、結尾斜線都行）；不設預設掛點。底下用 `fusermount3 -u`，跟掛的時候同一支（見 [02](02-用法.md)）。
3. **有人站在裡面（busy）時預設不卸**：退 1，列出是哪些行程佔著。要硬卸加一個旗標（名字待裁），走 `fusermount3 -u -z`，p9ft 等最後一個人離開才收。
4. **殘留的斷掉掛載（p9ft 被 kill -9）照卸**，順手清掉留下的 `<掛點>.ctl`。空夾留著不刪，`~/aos/mnt` 這種常駐夾下次照用。
5. **不寫進規範**，理由跟 `aos-mount`、`aos-boot` 一樣：怎麼掛是這份安裝自己的工具。**`aos-shutdown` 不順便卸**（就算 `aos-boot --mnt` 採用了也不卸），跟 short-addr 對齊。
6. **排在轉正十二批之後做。** 放 `proto9/tool/p9ft/aos-unmount`，install 多裝一支、`bin/` 多一個連結——**往 `$AOS_HOME` 加東西要使用者先確認**（見 [03](03-放哪與施工.md)）。

## 例子（做完後）

```sh
aos-mount ~/aos/run/root ~/aos/mnt      # 掛
aos-unmount ~/aos/mnt                   # 卸；成功什麼都不印到 stdout，退 0
aos-unmount ~/aos/mnt                   # 殼還站在裡面 → 退 1：
# error: aos-unmount: /home/u/aos/mnt is in use by: 5042 zsh (cwd); cd out of it, or add --lazy
```

（`--lazy` 是暫擬的名字，待裁第 2 題。）

## 今天實測（暫存夾，收乾淨了）

在 `~/.aos/scratch/` 裡用 repo 的 `aos-mount` 掛一棵假樹，量到：`fusermount3 -u` 卸掉後兩個 p9ft 行程與 `.ctl` 都自己收；busy 時 `fusermount3` 退 1、`umount` 退 32；`-u -z` 掛載表馬上沒了，但 p9ft 跟 `.ctl` 撐到殼離開才收；kill -9 兩個行程後 `fusermount3 -u` 卸得掉，`.ctl` 留下來；對 p9ft 送 SIGTERM 也會自己卸。活樹的 `~/aos/mnt` 沒碰。

## 分檔

| 檔 | 內容 |
|---|---|
| [01-現況](01-現況.md) | aos-mount 怎麼掛、掛著的東西在哪看得到、規範寫了什麼、實測細節 |
| [02-用法](02-用法.md) | 叫法、怎麼認掛點、busy、殘留、返回碼、英文訊息、邊緣狀況 |
| [03-放哪與施工](03-放哪與施工.md) | 獨立還是 `-u`、檔放哪、install 改什麼、跟 aos-shutdown、規範、驗法、排程 |
| [04-待裁](04-待裁.md) | 八題，每題標推薦 |
