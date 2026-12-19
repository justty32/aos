這份是 eca kernel 規範實作檔的主線，寫標準的 eca kernel 自己的選擇：原始碼夾、它的檔、key 與 scope 那行、停、上限、讀數、怎麼判、怎麼量、沒有硬上限、帳本、不做的事；細項在檔尾。

# kernel：實作（上限、量、帳本）

← [實作](readme.md)

這個檔裡的規範都不要求：別的 eca kernel 可以選別的，也可以完全不設上限（見 aos規範/impl/std）。eca-run，每次起 CLI 前面套的那支，見支線 [run.md](run.md)。

讀數、三種讀數、`limit`、`limits.json`、「怎麼判斷」「被上限擋下」「表壞了就都不放行」見 aos規範/impl/std/limit。`take`、`adopt`、orphan、「沒有空名額時」「eca kernel 停時」見規範的主線；隊伍的每一行、`move_to` 見支線 queue。下面的 K 是標準的 eca kernel 的根基。

## 原始碼夾與指令

K 用 `kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel` 起一次，通常起在 root kernel 底下。`src/eca-kernel/.exec` 是程式 `eca-kernel`，也裝成 `bin/aos-eca-kernel`；它是一隻 proc，跟 llm kernel 同一個樣子。

起來時照 help 印的那幾列寫 `K/.decl/x.json` 與 `K/.decl/eca-kernel.json`（見 aos規範/base/decl）。`take` 宣告 `"cost": {"sec": null}`。

## K 底下的檔

| 檔 | 是什麼 |
|---|---|
| `K/eca-kernel/limits.json` | 上限表（見「eca-kernel limit」） |
| `K/eca-kernel/status` | `idle`、`busy`、`stopping`（見主線的「eca-kernel status」） |
| `K/eca-kernel/ledger/<UTC 日期>` | 帳本（見「帳本」） |
| `K/meta.json` | K 自己的清單，跟 llm kernel 的一樣 |
| `K/.decl/x.json`、`K/.decl/eca-kernel.json` | 宣告 |

## take

- key 是 16 個小寫十六進位數字。
- scope 那行寫的是它的 CLI 所在那個 systemd scope 的 cgroup 夾（見「怎麼量」）。

## eca kernel 停時

K 最多等 3 秒讓手上的 `take` 與 `adopt` 回完，然後停。結束時每個 orphan 照當時的樣子記一行帳；它的 CLI 照跑，不再算。

## eca-kernel limit

標準的 eca kernel 在它的 `eca-kernel` 領域下提供上限：`K eca-kernel limit ls`，檔是 `K/eca-kernel/limits.json`。

- 沒有這個檔就沒有上限：每個 `take` 當場給；名額照量、照記帳。
- `K eca-kernel limit set <第幾條> <最多>` 改一條上限的 `"max"`（見 aos規範/impl/std/limit 的「limit」），跟支線 queue 的按鈕一樣收 `--from`。在等的當場重新判一次。
- `running` 的上限 `max` 至少是 1：表裡寫得比 1 小就是表壞了，`limit set` 要改成這樣回 2。
- `eca-kernel queue` 第一行的上限，是大家合算（`"who": "all"`、沒有 `"cli"`、沒有 `"how"`、不是 `warn`）的 `running` 上限裡最小的 `max`。其餘這種上限帶 `"cli"` 或 `"how"` 的，各加一段 `<cli> <how> <佔著的>/<max>`。表壞了在最後加一段 `limit table broken`。

## eca kernel 的讀數

| 讀數 | 種類 | 從哪來 |
|---|---|---|
| `running` | 佔用 | 現在佔著的名額（含 orphan），加上這一個 |
| `mem` | 佔用 | 佔著且量得到的名額的記憶體，bytes，最近一次讀的 |
| `cpu` | 佔用 | 佔著且量得到的名額，最近一次讀數間用了幾顆核心 |

- `"per"` 只收 `"now"`。`running` 收 `wait`、`refuse`、`warn`；`mem`、`cpu` 只收 `wait`、`warn`，`"who"` 只收 `"all"`。
- 多兩個鍵：`"cli"` 只算那一種；`"how"`（`turn` 或 `screen`）只算一輪或只算畫面。

## eca kernel 什麼時候判斷

可能有變的時候，在等的照隊伍順序全部重新判一次：有人來或走、名額還了、上限改了、隊伍移了，以及每 10 秒有新讀數時。手改 `limits.json` 從下一次這種時候起算，最晚 10 秒。

- 超過 refuse 的上限：當場回 5，記一行 log、一行帳。
- 超過 wait 的上限：等；排在它後面、同一條上限也判得到的跟著等。
- 超過 warn 的上限：記一行 log，每個人每條上限只記一次。
- 表壞了：新來的與在等的都回 1。
- `take --again` 不判：超過上限、表壞了都給。

## 怎麼量

eca-run 把每個 CLI 放進它自己的一個 systemd scope，都在 `aos-eca.slice` 底下（見支線 [run.md](run.md)），scope 那行送的就是它的 cgroup 夾。

- K 讀那裡的 `memory.current`、`memory.peak`、`cpu.stat` 的 `usage_usec`：scope 那行到時、之後所有名額照同一個鐘每 10 秒、名額結束時 scope 還在才再讀一次；它很少還在，因為 scope 跟著它的 CLI 結束。所以 CLI 最後那幾秒不算進去，跑不到 10 秒的 CLI，看到的差不多只有第一次讀數。
- orphan 的 `cgroup.procs` 每秒看一次；空了名額就還。
- `mem`、`cpu` 加的是 K 自己這些名額，不是整個 slice：同一台電腦上別的 eca kernel 也可能用同一個 slice。
- K 只讀。不往 cgroup 裡寫，也不對行程送訊號。

## 沒有硬上限

`aos-eca.slice` 與各 scope 都沒設 CPU 或記憶體的上限。CLI 不會因為 cpu 或記憶體被壓慢或被殺：`mem`、`cpu` 的上限只讓新來的等，或記一行 log。

## 帳本

`K/eca-kernel/ledger/<UTC 日期>`：每還一個名額記一行 JSON，沒拿到名額就走的也一行。只加不改，不記內容。

| 鍵 | 是什麼 |
|---|---|
| `"t"` | 這行寫下的時間，UTC，`YYYY-MM-DDTHH:MM:SSZ` |
| `"from"`、`"cli"`、`"how"` | `take` 給的 |
| `"wait"` | 排了幾秒 |
| `"sec"` | 佔了幾秒；沒給名額是 null |
| `"mem_peak"`、`"cpu_sec"` | 記憶體高點（bytes）與用掉的 cpu 秒；沒量是 null |
| `"rc"` | 還回來的名額（K 不知道它的 CLI 怎麼結束）與排隊中走掉的是 null；其餘是 K 的返回碼（1、5） |
| `"measured"` | `false`，只出現在給了名額卻從沒量到的那行 |

## 標準的 eca kernel 不做的事

- 有人等很久不通知誰；eca-run 會在 agent 的 log 記一行（見支線 run.md）。
- 沒有優先級，也不保留名額：順序就是隊伍的順序，只有 `move_to` 能改。
- 不按帳號分，也不看 CLI 自己的額度：一個名額算的是這台電腦上的一個行程，不管它用哪個帳號。
- 跑在 Windows 那邊的程式不量。

## 細項

### eca-kernel limit

例如 claude 同時最多 5 個，所有名額合起來超過 40 GB 時記一行 log：

```
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
```

### eca kernel 什麼時候判斷

- 被前面一個擋著的，就等那一個；這時 `--nowait` 拿到的原因是 `take <號碼> waits before it on the same limit`。`"who": "each"` 時，只有 `--from` 一樣的才互相擋。
- 沒有 wait 的上限算到它的，越過在等的直接走：claude 的上限不擋 agy。
- `mem`、`cpu` 把沒量到的名額算 0，新來的也算 0：它還沒有讀數。

### 帳本

例如：

```
{"t": "2026-12-19T09:30:00Z", "from": "/home/u/aos/run/root/kernel/procs/opus", "cli": "claude", "how": "turn", "wait": 48.2, "sec": 612.0, "mem_peak": 913000000, "cpu_sec": 88.1, "rc": null}
```
