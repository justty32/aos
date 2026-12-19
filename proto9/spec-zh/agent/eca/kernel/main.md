這份是 eca kernel 規範的主線：定位、名額（`take`、名額佔多久、`orphan`、`adopt`、沒有空名額時）、停、再起、連不上、返回碼。

# kernel：主線

← [kernel](readme.md)

proc、state、log、`ctl stop` 見 aos規範/proc；請求、根基見 aos規範/base/req；`exec --env` 見 aos規範/proc/kernel；eca、它的 CLI 轉接、畫面、「中途接進正在跑的一輪」見 aos規範/agent/eca。名額的號碼、`eca-kernel queue`、`drop`、`move_to` 見支線 [queue.md](queue.md)。下面的 K 是 eca kernel 的根基；CLI 是替 eca 跑的寫程式 CLI（例如 Claude Code、codex、pi、agy）：一個行程，從起來到結束。

## 定位

### eca kernel 是什麼

eca kernel 是一台電腦上 CLI 的 kernel：它決定同時跑幾個，並量它們吃的 cpu 與記憶體。一個名額就是可以跑一個 CLI。一台電腦一隻 eca kernel。

它管的不是 proc，所以沒有 aos規範/proc/kernel 的 `exec`、`kill`、`ls`、`procs`。

### K 是一隻 proc

K 是一隻 proc，起在這台電腦上某棵樹的一個 kernel 底下，通常是那棵樹的 root kernel。K 本身收請求（`.sock`）；`state`、log、`ctl stop` 照 aos規範/proc。

### K 在哪收請求

叫 K 的字以 `eca-kernel` 開頭：`K eca-kernel <字>`。字有 `take`、`adopt`、`queue`、`status`、`move_to`、`drop`、`help`；實作可以加自己的字。

它自己的檔都放 `K/eca-kernel/` 底下。`K/eca-kernel` 收同樣的字、不帶開頭的 `eca-kernel`（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。

### AOS_ECA_KERNEL

`AOS_ECA_KERNEL` 是 K 的根基，一個絕對路徑，放在起 CLI 的那一方的環境裡。放進上一層 kernel 的環境（用 `exec --env`，或那個 kernel 起來時的環境）：那個 kernel 起的都帶著它。

- 環境裡有 `AOS_ECA_KERNEL` 的，起 CLI 之前先向 K 拿一個名額，CLI 跑著的時候一直佔著。對 eca 來說，就是它的 CLI 轉接起的每一個 CLI，與它畫面裡的那一個。
- 沒有這個變數或是空的：CLI 照沒有 K 時那樣起，不問、不算。
- K 只算來問過它的。用別的方式起的 CLI（例如人自己開的 Claude Code）不算。

### eca-kernel status

`eca-kernel status` 是 K 自己的狀態，跟 aos規範/proc 的 `K/state` 各管各的。

- 第一行是 `idle`、`busy`、`stopping` 其中一個：有名額佔著或有人在等是 `busy`，都沒有是 `idle`，開始停之後是 `stopping`。
- 可讀檔 `K/eca-kernel/status` 的內容跟它一樣。K 結束了就拿掉。

### eca kernel 的 log

照 aos規範/proc 的 log：K 自己記的行寫成 `<時間> eca-kernel: …`。不記對話內容。

## 名額

### take

```
eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <名>]
```

替 `<cli>` 這一種 CLI 拿一個名額；`<cli>` 是一個小寫的字，例如 `claude`、`codex`、`pi`、`agy`。K 不認得種類：這個字只說算在哪一種。

- 給了名額，stdout 第一行是 `slot <號碼> <key>`，請求不結束。開著的請求就是佔著名額；連線斷了，名額就還。沒有另外一個「還」的字。
- 還給不了名額時，來拿的在隊伍裡等（見「沒有空名額時」）。K 不設等的時限。連線斷了的就離隊。
- 名額那行之後，佔著的可以在 stdin 寫一行 `scope <路徑>`：K 到哪裡量這個 CLI 的行程。`<路徑>` 指的是什麼是實作。沒寫這行，這個名額就不量。
- `--nowait`：要等的時候不等，當場回 1。
- `--again`：CLI 已經在跑，它的名額在 K 停的時候沒了（見「eca kernel 再起時」）。當場給，就算超過上限也給。
- `--how turn|screen`：畫面外為了一次呼叫起的 CLI（`turn`，預設），或畫面的 CLI（`screen`）。
- `--from <名>`：誰來拿，自己報的、不驗（eca 報它的根基）；沒給記 `-`。只有隊伍、log 與實作的上限用它。

### 名額佔多久

名額從 CLI 起來之前佔到 CLI 的行程結束，在做事、閒著都算。只看這個起來與這個結束。

- 一輪佔一個名額。一輪中途接進別的話（見 aos規範/agent/eca 的「中途接進正在跑的一輪」），還是同一個行程、同一個名額；K 不用知道這回事。
- 一個畫面在它的 CLI 跑著時佔一個名額，有沒有人接著都算，直到那個 CLI 結束：畫面被關、它的 agent 停、人自己退出。
- 佔著的不管怎麼結束（取消、逾時、被殺），連線都會斷，名額就還。K 不記 pid，沒有租約。

### orphan

佔著的連線斷了，但 K 在 scope 那行說的地方還看得到 CLI 的行程：名額留著，狀態是 orphan。照樣算佔著，等那些行程都沒了才還。K 正在停的時候，名額不會變成 orphan。

### adopt

```
eca-kernel adopt <號碼> <key>
```

把一個佔著的名額交給這條連線：`<號碼>` 與 `<key>` 是那個名額那一行的。原本佔著的連線退 0 結束，名額不還。之後由這條連線像 `take` 一樣佔著：回 `slot <號碼> <key>`，也可以寫 scope 那行。

- 只有佔著的名額（不是在等的、不是 orphan）配上它自己的 key 才接得過來；不然回 1，什麼都不動。
- 用在畫面上：agent 開畫面前先拿名額，畫面裡起 CLI 的那支接手，名額就跟著那個 CLI 走。

### 沒有空名額時

來拿的在隊伍裡等。被同一條上限擋著的，先到的先給，除非有人移了順序（見支線 [queue.md](queue.md) 的 `move_to`）。沒有上限擋著的當場就給，別種的有人在等也一樣。

- 名額有幾個、還有什麼會讓人等或擋掉（記憶體、cpu），是實作。K 只在門口判。
- 在等的那一輪照用它自己的時限（CLI 轉接的，見 aos規範/agent/eca）。
- 不能等的給 `--nowait`，當場拿到 1，例如不等就要開的畫面。

### eca kernel 不碰的

- K 不起、不送訊號、不壓、不殺 CLI，也不請佔著的結束：只有 CLI 結束，名額才還。
- 閒著的 CLI 名額也不收回：開著沒人用的畫面一直佔著名額，直到有人關掉它。

## 停與連不上

### eca kernel 停時

收到 `ctl stop`，在等的與新來的 `take`、`adopt` 回 `stopping`、返回碼 1。佔著的連線由 K 關掉，它們以 `stopping` 與 1 結束；CLI 照跑、不被碰。K 不等它們結束。

### eca kernel 再起時

K 什麼都不留過重起：沒有隊伍、沒有名額，號碼從 1 重新數。CLI 還在跑的佔用者各自用 `take --again` 再拿一次，拿到新的號碼與 key。

### eca kernel 連不上時

K 連不上時不起新的 CLI：起 CLI 的那一方重試一陣子，還不行就放棄、不起那個 CLI，要它的那一輪就失敗。重試多久是實作。已經在跑的 CLI 照跑，它的起動者一直試 `take --again`。

### Windows 上的 CLI

從 WSL 起的 agy 跑在 Windows 那邊。它跟別的 CLI 一樣，佔起它的那棵樹的 eca kernel（WSL 那邊的）一個名額。它的 cpu 與記憶體量不到。

## 返回碼

### eca-kernel 的返回碼

| 返回碼 | 意思 |
|---|---|
| 0 | 做了。佔著的 `take` 或 `adopt`，名額被別的連線接走時以 0 結束 |
| 1 | 現在不行，晚點再試可能可以：`--nowait` 而現在沒名額、`stopping`、實作現在判不了；`adopt`、`drop`、`move_to` 對那個號碼做不了 |
| 2 | 叫法不對，改了再叫 |
| 5 | 被擋下：被實作的上限擋掉，或排隊中被 drop |

### 非 0 時的 stdout

非 0 時在 stdout 用英文說原因。K 自己的那一行以 `eca kernel <K 的根基>: …` 開頭。
