這份是 eca kernel 規範的「主線」：定位、名額（`take`、佔多久、`orphan`、`adopt`、沒有空名額時）、停、再起、連不上，和返回碼。

# kernel：主線

← [kernel](readme.md)

proc、state、log、`ctl stop`：見 aos規範/proc。請求、根基：見 aos規範/base/req。`exec --env`：見 aos規範/proc/kernel。eca、它的 CLI adapter、screen、「中途接進正在跑的一輪」：見 aos規範/agent/eca。名額編號、`eca-kernel queue`、`drop`、`move_to`：見支線 [queue.md](queue.md)。下面的 K 是 eca kernel 的根基，CLI 是替 eca 跑的 coding CLI（例如 Claude Code、codex、pi、agy）：一個 process，從它起到它結束。

## 定位

### eca kernel 是什麼

eca kernel 是一台電腦上所有 CLI 的 kernel：它決定同時能跑幾個，並量它們的 cpu 和記憶體。名額是跑一個 CLI 的權利。一台電腦只有一隻 eca kernel。

它不管 proc，也沒有 aos規範/proc/kernel 裡的 `exec`、`kill`、`ls`、`procs` 這些指令。

### K 是一隻 proc

K 是那台電腦上某棵樹的一個 kernel 底下的 proc，通常在根 kernel 底下。K 自己收請求（`.sock`）；`state`、log 和 `ctl stop` 照 aos規範/proc。

### K 在哪收請求

用以 `eca-kernel` 開頭的字叫 K：`K eca-kernel <word>`。字有 `take`、`adopt`、`queue`、`status`、`move_to`、`drop` 和 `help`；實作可以自己加。

它的檔放在 `K/eca-kernel/` 底下。`K/eca-kernel` 收同樣的字，只是不用開頭的 `eca-kernel`（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。

### 問哪一隻 eca kernel

要問哪一隻 eca kernel，寫在 eca 的 llm 那行，就像一般 agent 的 llm 那行指到它的 llm kernel。那是 K 的根基，一條絕對路徑。env 和上層的 proc 都不讀。

- 只要是替 llm 那行指到 K 的 eca 起 CLI 的，都要先向 K 要一個名額，CLI 跑著就一直佔著。對 eca 來說，就是它的 CLI adapter 起的每個 CLI，和 screen 裡的那個。
- 沒指到任何 kernel 的那行：CLI 照沒有 K 時那樣起，不問也不算。
- K 只算有來問的。用別的方式起的 CLI，例如某人自己開的 Claude Code，不算。
- K 只回答。叫的人聽不聽拒絕，是叫的人的事；K 從不殺。

### eca-kernel status

`eca-kernel status` 是 K 自己的狀態，和 aos規範/proc 的 `K/state` 分開。

- 第一行是 `idle`、`busy` 或 `stopping`：有名額被佔著或有人在等時是 `busy`，都沒有時是 `idle`，一開始停就是 `stopping`。
- 可讀的檔 `K/eca-kernel/status` 內容一樣。K 結束時要把它刪掉。

### eca kernel 的 log

照 aos規範/proc 的 log。K 寫的行是 `<time> eca-kernel: …`，不放對話內容。

## 名額

### take

```
eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]
```

替一個 `<cli>` 種類的 CLI 要一個名額，`<cli>` 是一個小寫字，例如 `claude`、`codex`、`pi`、`agy`。K 不認得種類：這個字只說明算的是什麼。

- 名額給出時，stdout 第一行是 `slot <number> <key>`，請求還是開著。開著的請求就佔著名額；連線斷了名額就還回去。沒有哪個字能還。
- 在能給名額之前，叫的人在隊裡等（見「沒有空名額時」）。K 不設等的時間上限。連線斷了的人會離開隊伍。
- 名額那行之後，佔著的人可以在 stdin 寫一行 `scope <path>`：K 在哪量這個 CLI 的 process。`<path>` 指什麼由實作決定。沒有這行，名額就不量。
- `--nowait`：要等的話，就馬上回 1。
- `--again`：CLI 已經在跑，它的名額在 K 停時沒了（見「eca kernel 再起時」）。馬上給，超過上限也給。
- `--how turn|screen`：為螢幕外的一次呼叫起的 CLI（`turn`，預設），或 screen 的 CLI（`screen`）。
- `--from <name>`：誰在要，自己報，不查（eca 給它的根基）；沒有時是 `-`。只有那一行、log 和實作的上限會用到它。

### 名額佔多久

名額從它的 CLI 起之前佔到 CLI 的 process 結束，不管在忙還是閒著。只有那個起和那個結束算數。

- 一輪佔一個名額。中途收訊息的一輪（見 aos規範/agent/eca 的「中途接進正在跑的一輪」）還是一個 process、一個名額；K 不會被告知。
- screen 在它的 CLI 跑著時佔一個名額，不管有沒有人接上去，直到那個 CLI 結束：screen 關了、它的 agent 停了，或有人退出。
- 佔著的人不管怎麼結束（取消、逾時、被殺），它的連線都會斷，名額就還回去。K 不存 pid 清單，也沒有租約。

### orphan

佔名額的連線斷了，但 K 還在 scope 那行說的地方看得到 CLI 的 process，名額就留著，成為 orphan。在那些 process 都沒了之前，它都算被佔著，沒了就還回去。K 停的時候，不會有名額變成 orphan。

### adopt

```
eca-kernel adopt <number> <key>
```

把一個被佔著的名額搬到這條連線：`<number>` 和 `<key>` 是它名額那行的。原本佔著的連線用 0 結束，而且不還名額。從此這條連線像 `take` 一樣佔著名額：回 `slot <number> <key>`，也可以寫 scope 那行。

- 只有被佔著的名額（不是在等、不是 orphan）而且 key 對，才能 adopt；否則回 1，什麼都不變。
- 一種用法是 screen：agent 在開它之前先 take，screen 的 CLI 起動器再 adopt，名額就跟著那個 CLI。

### 沒有空名額時

叫的人在隊裡等。在被同一個上限擋住的人之中，先來的先拿到名額，除非有人把誰移了位置（見支線 [queue.md](queue.md) 的 `move_to`）。沒有任何上限擋住的人，馬上拿到名額，即使別種的還在等。

- 名額有多少，還有什麼會讓人等或被拒（記憶體、cpu），由實作決定。K 只在門口判斷。
- 等的那一輪這段時間用它自己的時間上限（CLI adapter 的，在 aos規範/agent/eca）。
- 不能等的人給 `--nowait`，馬上得到 1，例如不等就開的 screen。

### eca kernel 不碰的

- K 從不起、發信號給、放慢或殺 CLI，也不要求佔著的人結束：名額只在它的 CLI 結束時才還。
- 閒著的 CLI 的名額不會被收回：沒人用的開著的 screen 一直佔著名額，直到有人關掉。

## 停與連不上

### eca kernel 停時

收到 `ctl stop` 時，在等的人和新的 `take`、`adopt` 都得到 `stopping`，返回碼 1。K 關掉佔著的連線，它們用 `stopping` 和 1 結束；CLI 照跑，不動。K 不等它們結束。

### eca kernel 再起時

K 重新起來後什麼都不留：沒有隊、沒有名額，編號從 1 重新開始。每個 CLI 還在跑的佔著的人，用 `take --again` 再問一次，得到新的編號和 key。

### eca kernel 連不上時

K 連不上時，不會有新的 CLI 起：起動的人試一陣子，然後放棄，不起 CLI，需要它的那一輪就失敗。試多久由實作決定。已經在跑的 CLI 照跑，它的起動者繼續試 `take --again`。

### Windows 上的 CLI

從 WSL 起的 agy 跑在 Windows 上。它跟任何 CLI 一樣，佔起它的那棵樹（在 WSL 裡）的 eca kernel 的一個名額。它的 cpu 和記憶體不量。

## 返回碼

### eca-kernel 的返回碼

| 返回碼 | 意思 |
|---|---|
| 0 | 完成。佔著的 `take` 或 `adopt`，在它的名額被別條連線 adopt 時，用 0 結束 |
| 1 | 現在不行；晚點再試可能行：用了 `--nowait` 而現在沒名額、`stopping`、實作現在無法判斷；`adopt`、`drop`、`move_to` 對那個編號做不了 |
| 2 | 叫法錯了；改過再試 |
| 5 | 被擋：被實作的上限拒絕，或在等的時候被 drop |

### 非 0 時的 stdout

非 0 時，在 stdout 用英文說明。K 自己的那行以 `eca kernel <K's endpoint>: …` 開頭。
