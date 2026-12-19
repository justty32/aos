這份是標準 eca kernel 實作檔的主線，說明原始碼夾、檔、鍵、scope 那行、什麼時候停、上限、讀數、怎麼判斷、怎麼量、沒有硬上限、帳本，以及它不做的事；細項在最後。

# kernel：實作（上限、量、帳本）

← [implementation](readme.md)

規範沒有要求這裡的任何做法。別的 eca kernel 可以有不同做法，也可以沒有上限（見 aos規範/impl/std）。每次啟動 CLI 都先跑 eca-run，這個程式見支線 [run.md](run.md)。

讀數、三種類型、`limit`、`limits.json`、「怎麼判斷」、「被上限擋下」、「表壞了就都不放行」：見 aos規範/impl/std/limit。`take`、`adopt`、孤兒、「沒有空名額時」、「eca kernel 停時」：見規範的主線；排隊的各行、`move_to`：見排隊支線。以下用 K 表示標準 eca kernel 的根基。

## 原始碼夾與指令

K 用 `kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel` 啟動一次，通常在根 kernel 底下。`src/eca-kernel/.exec` 就是 `eca-kernel` 程式，也裝成 `bin/aos-eca-kernel`；它跟 llm kernel 一樣，是個 proc。

啟動時，它照說明列出的各行寫出 `K/.decl/x.json` 和 `K/.decl/eca-kernel.json`（見 aos規範/base/decl）。`take` 宣告 `"cost": {"sec": null}`。

## K 底下的檔

| 檔 | 是什麼 |
|---|---|
| `K/eca-kernel/limits.json` | 上限表（見「eca-kernel limit」） |
| `K/eca-kernel/status` | `idle`、`busy` 或 `stopping`（見主線的「eca-kernel status」） |
| `K/eca-kernel/ledger/<UTC date>` | 帳本（見「帳本」） |
| `K/meta.json` | K 自己的清單，跟 llm kernel 的一樣 |
| `K/.decl/x.json`, `K/.decl/eca-kernel.json` | 宣告 |

## take

- 鍵是 16 位小寫十六進位數字。
- scope 那行寫的是 CLI 跑在裡面的 systemd scope 的 cgroup 夾（見「怎麼量」）。

## eca kernel 停時

K 最多等 3 秒讓 `take` 和 `adopt` 的呼叫回覆，接著就停。K 停時，每個孤兒都照當時的狀況寫一行帳；它的 CLI 繼續跑，但不再計入。

## eca-kernel limit

標準的 eca kernel 在 `eca-kernel` 領域底下提供上限：用 `K eca-kernel limit ls` 查看，上限存在 `K/eca-kernel/limits.json`。

- 沒有這個檔就沒有上限：每個 `take` 都會馬上拿到名額；名額還是會量，也會記帳。
- `K eca-kernel limit set <number> <max>` 改一條上限的 `"max"`（見 aos規範/impl/std/limit 的「limit」）；它跟排隊支線的按鈕一樣，接受 `--from`。正在等的人會馬上重新判斷。
- `running` 上限的 `max` 至少要是 1：只要有一條低於 1，表就壞了，`limit set` 也會拒絕，返回碼是 2。
- `eca-kernel queue` 第一行的上限，是所有人一起算的 `running` 上限中最小的 `max`（`"who": "all"`，沒有 `"cli"`、沒有 `"how"`，也不是 `warn`）。其他有 `"cli"` 或 `"how"` 的這類上限，各加一段 `<cli> <how> <held>/<max>`。表壞了就在最後加上 `limit table broken`。

## eca kernel 的讀數

| 讀數 | 類型 | 怎麼來的 |
|---|---|---|
| `running` | 占用 | 目前占用的名額，含孤兒，再加上這次來叫的人 |
| `mem` | 占用 | 已量過且還占著的名額在上次量到的記憶體用量，單位是位元組 |
| `cpu` | 占用 | 已量過且還占著的名額在上次量測區間用了多少 CPU 核心 |

- `"per"` 只能是 `"now"`。`running` 接受 `wait`、`refuse`、`warn`；`mem` 和 `cpu` 只接受 `wait` 和 `warn`，而且 `"who"` 只能是 `"all"`。
- 還有兩個鍵：`"cli"` 只算那一種 CLI；`"how"`（`turn` 或 `screen`）只算輪或只算畫面。

## eca kernel 什麼時候判斷

只要判斷結果可能變，就會照排隊順序重新判斷每個正在等的人：有人來叫或離開、有人還名額、有人設上限、隊伍順序有變，以及每 10 秒拿到新讀數時。手動改 `limits.json`，要等下一次發生這些情況才算，最多等 10 秒。

- 超過會拒絕的上限：馬上回 5，寫一行 log 和一行帳。
- 超過會讓人等的上限：這個人要等，排在後面且也受同一條上限管的人也要等。
- 超過只警告的上限：寫一行 log，每個叫的人在每條上限下只寫一次。
- 表壞了：新來的和正在等的人都拿到 1。
- `take --again` 不做判斷：就算超過上限或表壞了，也會給名額。

## 怎麼量

eca-run 把每個 CLI 放進 `aos-eca.slice` 底下各自的 systemd scope（見支線 [run.md](run.md)），並在 scope 那行送出 cgroup 夾。

- K 在那裡讀 `memory.current`、`memory.peak` 和 `cpu.stat` 裡的 `usage_usec`：收到 scope 那行時讀一次，接著所有名額用同一個節拍，每 10 秒讀一次，名額結束時再讀一次，但只在 scope 還在時才讀。scope 跟著 CLI 一起結束，所以這時通常已經不在了。因此 CLI 最後幾秒不會算進去，跑不到 10 秒的 CLI 也幾乎只有第一次的讀數。
- 每秒看一次孤兒的 `cgroup.procs`；空了就還回名額。
- `mem` 和 `cpu` 只加總 K 自己的名額，不算整個 slice：同一台電腦上的另一個 eca kernel 也可能用同一個 slice。
- K 在那裡只讀。它絕不寫入 cgroup，也不送訊號給任何行程。

## 沒有硬上限

`aos-eca.slice` 和各個 scope 都不設 CPU 或記憶體上限。不會因為 CPU 或記憶體用量而放慢或殺掉任何 CLI：`mem` 和 `cpu` 的上限只會讓新來叫的人等，或寫一行 log。

## 帳本

`K/eca-kernel/ledger/<UTC date>`：每還回一個名額，或每有一個人沒拿到名額就離開，都寫一行 JSON。只往後加；不記內容。

| 鍵 | 是什麼 |
|---|---|
| `"t"` | 寫這行的時間，用 UTC，格式是 `YYYY-MM-DDTHH:MM:SSZ` |
| `"from"`, `"cli"`, `"how"` | 照 `take` 給的值 |
| `"wait"` | 排隊的秒數 |
| `"sec"` | 占用名額的秒數；沒拿到名額就是 null |
| `"mem_peak"`, `"cpu_sec"` | 記憶體最高用量（位元組）和用掉的 CPU 秒數；沒量就是 null |
| `"rc"` | 名額還回來時是 null（K 不會知道 CLI 怎麼結束），叫的人離開隊伍時也是 null；其他情況是 K 的返回碼（1、5） |
| `"measured"` | 只有給了名額卻從沒量過時才寫 `false` |

`"cpu_sec"` 算的是這個名額的用量：用 `take --again` 拿到的名額，從 K 第一次量這個 scope 時開始算（`eca-kernel queue` 上的 CPU 秒數也一樣），所以同一個 CLI 的各行加起來不會超過實際用量，沒有 K 在跑時的用量也不會記在任何一行。`"mem_peak"` 算的是 scope 的最高用量，涵蓋 CLI 從開始到結束的整段時間。

## 標準的 eca kernel 不做的事

- 有人等了很久，它也不通知任何人；eca-run 會在 agent 的 log 裡寫一行（見支線 run.md）。
- 沒有優先順序或保留名額：照排隊順序來，只有 `move_to` 能改順序。
- 不按帳號或 CLI 自己的配額設上限：一個名額算的是這台電腦上的一個行程，不管它用哪個帳號。
- 不量跑在 Windows 上的程式。

## 細項

### eca-kernel limit

例如，同時最多跑 5 個 claude，所有名額加起來用超過 40 GB 時就寫一行 log：

```
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
```

### eca kernel 什麼時候判斷

- 被前面的人擋住，就要等那個人；如果是用 `--nowait` 來叫，拿到的理由就是 `take <number> waits before it on the same limit`。用 `"who": "each"` 時，只有 `--from` 相同的人才會互相擋住。
- 如果沒有任何一條會讓人等的上限把這個人算進去，他就能越過正在等的人：對 claude 的上限不會擋住 agy。
- `mem` 和 `cpu` 都把沒量過的名額算成 0，也把新來叫的人算成 0：還沒有讀數。

### 帳本

例如：

```
{"t": "2026-12-19T09:30:00Z", "from": "/home/u/aos/run/root/kernel/procs/opus", "cli": "claude", "how": "turn", "wait": 48.2, "sec": 612.0, "mem_peak": 913000000, "cpu_sec": 88.1, "rc": null}
```
