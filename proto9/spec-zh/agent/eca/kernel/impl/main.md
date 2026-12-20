這份是標準 eca kernel 實作檔的主線：原始碼夾、檔、key 和 scope 行、停、上限、讀數、判斷、怎麼量、沒有硬上限、帳本，以及它不做的事；細項在最後。

# kernel：實作（上限、量、帳本）

← [implementation](readme.md)

這裡沒有一條是規範要求的。別的 eca kernel 可以選不同的做法，也可以沒有上限（見 aos規範/impl/std）。eca-run 是每次 CLI 啟動前先跑的程式：見支線 [run.md](run.md)。

讀數、三種、`limit`、`limits.json`、「怎麼判斷」、「被上限擋下」、「表壞了就都不放行」：見 aos規範/impl/std/limit。`take`、`adopt`、orphan、「沒有空名額時」、「eca kernel 停時」：見規範的主線；排隊的行、`move_to`：見支線 queue。下面的 K 是標準 eca kernel 的根基。

## 原始碼夾與指令

K 用 `kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel` 起一次，通常掛在 root kernel 底下。`src/eca-kernel/.exec` 是程式 `eca-kernel`，也裝成 `bin/aos-eca-kernel`；它跟 llm kernel 一樣是一個 proc。

## K 底下的檔

| 檔 | 是什麼 |
|---|---|
| `K/eca-kernel/limits.json` | 上限表（見「eca-kernel limit」） |
| `K/eca-kernel/status` | `idle`、`busy` 或 `stopping`（見主線的「eca-kernel status」） |
| `K/eca-kernel/ledger/<UTC date>` | 帳本（見「帳本」） |
| `K/meta.json` | K 自己的清單，跟 llm kernel 的一樣 |

## take

- key 是 16 個小寫十六進位數字。
- scope 行寫出它的 CLI 所跑的 systemd scope 的 cgroup 夾（見「怎麼量」）。

## eca kernel 停時

K 最多等 3 秒，讓它的 `take` 和 `adopt` 叫用回答，然後就停。結束時，每個 orphan 照原樣得到它的帳本行；它的 CLI 繼續跑，不再被算。

## eca-kernel limit

標準的 eca kernel 在它的 `eca-kernel` 領域下提供上限：`K eca-kernel limit ls`，用的檔是 `K/eca-kernel/limits.json`。

- 沒有這個檔，就沒有上限：每個 `take` 馬上給；名額還是照樣量、照樣記帳。
- `K eca-kernel limit set <number> <max>` 改一條上限的 `"max"`（見 aos規範/impl/std/limit 的「limit」）；它跟排隊支線的按鈕一樣，收 `--from`。等著的叫的人馬上重新判斷。
- `running` 的上限，`max` 至少是 1：表裡比這小的就是壞的，`limit set` 會用 2 拒絕。
- `eca-kernel queue` 第一行的上限，是對所有人一起（`"who": "all"`、沒有 `"cli"`、沒有 `"how"`、不是 `warn`）的 `running` 上限裡最小的 `max`。其他每條帶 `"cli"` 或 `"how"` 的這類上限，各加一段 `<cli> <how> <held>/<max>`。表壞了就加一段 `limit table broken`，放最後。

## eca kernel 的讀數

| 讀數 | 種類 | 來源 |
|---|---|---|
| `running` | held | 現在占著的名額，包括 orphan，再加這個叫的人 |
| `mem` | held | 量得到的占著名額用的記憶體，單位 byte，取自最後一次讀數 |
| `cpu` | held | 量得到的占著名額在最後一次讀數期間用的核數 |

- `"per"` 只能是 `"now"`。`running` 收 `wait`、`refuse`、`warn`；`mem` 和 `cpu` 只收 `wait` 和 `warn`，`"who"` 只能是 `"all"`。
- 另外兩個 key：`"cli"` 只算那一種；`"how"`（`turn` 或 `screen`）只算輪或只算畫面。

## eca kernel 什麼時候判斷

只要可能有變，每個等著的叫的人就照行的順序重新判斷一次：有叫的人來或走、有名額還回來、有上限被設、行動了，還有每 10 秒帶著新讀數判斷一次。手動改 `limits.json`，從下一次判斷起算，最多晚 10 秒。

- 超過會拒絕的上限：馬上給 5，寫一行 log，寫一行帳本。
- 超過會等的上限：叫的人等著，被同一條上限判斷、排在它後面的叫的人也等著。
- 超過會警告的上限：寫一行 log，每個叫的人和每條上限只寫一次。
- 表壞了：每個新來的和等著的叫的人都得到 1。
- `take --again` 不判斷：就算超過上限或表壞了，也照給。

## 怎麼量

eca-run 把每個 CLI 放進它自己的 systemd scope，在 `aos-eca.slice` 底下（見支線 [run.md](run.md)），並在 scope 行送出它的 cgroup 夾。

- K 在那裡讀 `memory.current`、`memory.peak`，和 `cpu.stat` 的 `usage_usec`：scope 行來的時候讀一次，之後每 10 秒讀一次（所有名額共用一個時鐘），名額結束時再讀一次，但只有 scope 還在才讀；它很少還在，因為 scope 隨它的 CLI 一起結束。所以 CLI 最後幾秒不算，短於 10 秒的 CLI 差不多只看得到第一次讀數。
- orphan 的 `cgroup.procs` 每秒看一次；空了，名額就還回來。
- `mem` 和 `cpu` 加的是 K 自己的名額，不是整個 slice：這台電腦上別的 eca kernel 可能用同一個 slice。
- K 在那裡只讀。它從不寫進 cgroup，也不對 process 發 signal。

## 沒有硬上限

`aos-eca.slice` 和 scope 都沒有設 CPU 或記憶體上限。不會因為 cpu 或記憶體而把哪個 CLI 變慢或殺掉：`mem` 和 `cpu` 的上限只會讓新來的叫的人等，或寫一行 log。

## 帳本

`K/eca-kernel/ledger/<UTC date>`：每還一個名額、每個沒拿到名額就走掉的叫的人，各寫一行 JSON。只能附加；沒有內容。

| Key | 是什麼 |
|---|---|
| `"t"` | 這行寫下的時間，UTC，`YYYY-MM-DDTHH:MM:SSZ` |
| `"from"`、`"cli"`、`"how"` | 照 `take` 給的 |
| `"wait"` | 排隊的秒數 |
| `"sec"` | 占著的秒數；沒給名額就是 null |
| `"mem_peak"`、`"cpu_sec"` | 最高記憶體（byte），和用掉的 cpu 秒數；沒量到就是 null |
| `"rc"` | 還回來的名額，或離開行的叫的人，是 null（K 不會知道它的 CLI 怎麼結束的）；否則是 K 的返回碼（1、5） |
| `"measured"` | `false`，只出現在給了名額卻從沒量過的 |

`"cpu_sec"` 是名額的：用 `take --again` 拿的名額，從 K 第一次讀 scope 起算（`eca-kernel queue` 裡它的 cpu 秒數也是），所以同一個 CLI 的各行加起來最多就是它用掉的，沒有 K 在跑時用掉的不在任何一行裡。`"mem_peak"` 是 scope 的，涵蓋 CLI 整個生命。

## 標準的 eca kernel 不做的事

- 叫的人等很久，它不通知任何人；eca-run 會在 agent 的 log 寫一行（見支線 run.md）。
- 沒有優先順序，也沒有保留名額：順序就是行的順序，只有 `move_to` 能改。
- 不照帳號或 CLI 自己的配額設上限：一個名額算這台電腦上的一個 process，不管它用哪個帳號。
- 不量在 Windows 上跑的程式。

## 細項

### eca-kernel limit

例如，claude 同時最多 5 個，所有名額加起來用超過 40 GB 就寫一行 log：

```
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
```

### eca kernel 什麼時候判斷

- 被前面的人擋住的叫的人，就等那一個；這時 `--nowait` 的叫的人得到的原因是 `take <number> waits before it on the same limit`。`"who": "each"` 時，只有 `--from` 相同的叫的人會互相擋住。
- 沒被任何等的上限算到的叫的人，會越過在等的人：claude 的上限擋不住 agy。
- `mem` 和 `cpu` 把沒量過的名額算 0，新來的叫的人也算 0：它還沒有讀數。

### 帳本

例如：

```
{"t": "2026-12-19T09:30:00Z", "from": "/home/u/aos/run/root/kernel/procs/opus", "cli": "claude", "how": "turn", "wait": 48.2, "sec": 612.0, "mem_peak": 913000000, "cpu_sec": 88.1, "rc": null}
```
