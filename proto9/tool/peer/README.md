港口（peer）的程式：`~/aos/peer/<機器名>` 這個節點底下掛的那一支，把寄到門牌的信裝成貨櫃推到 hub、把對面來的貨櫃卸進各信箱；安裝程式把它裝進 `$AOS_HOME/lib/peer/`，港口跑的是安裝裡那一份。

# proto9/tool/peer：港口的程式

← [proto9/tool](../README.md)｜規範：[spec/other/peer](../../spec/other/peer/readme.md)（中文 [spec-zh](../../spec-zh/other/peer/readme.md)）
｜規劃：[link-sandbox-1217](../../../thinking/2026-12/17/link-sandbox-1217/README.md)

兩台機器的樹之間只過信。這台代表另一台的夾叫港口；它底下 `root/` 裡一隻一個門牌（只有信門的小夾）；一次出港的那一包叫貨櫃；兩邊共用的 git repo 叫 hub（用的是私人的 `aos-hub`）。

## 用法

```sh
aos exec ~/aos/peer/manjaro/peer sync          # 現在出港一次：抓、卸、對門牌、公布清單、裝、推；印一行結果
aos exec ~/aos/peer/manjaro/peer ls            # 每個門牌一行：位址 TAB 等著幾封
aos exec ~/aos/peer/manjaro/peer status        # 上次出港與結果、連續失敗、等著幾封、擋著沒有
aos exec ~/aos/peer/manjaro/peer hold 30m 理由  # 延後 30 分鐘；不給時間就是暫停到 go（最久 hold_max）
aos exec ~/aos/peer/manjaro/peer go            # 放開；go 不開船，要馬上開再叫 sync
```

要 `AOS_HOME`（請求走 `$AOS_HOME/bin/aos`，放信用安裝裡的 `mailput`、`mailspool`）。返回碼：0 做了（被擋住、已經有一個在跑也是 0）、1 失敗或被拒、2 用法或設定不對。輸出都在 stdout、英文。

寄信的人不用學新東西：`mail send --to ~/aos/peer/manjaro/root/repo-aos/main`。

## 架一個港口

港口是一隻 eca（N 是它的根基，`<放港口的夾>/<對面機器名>` 是連到它的連結）。一行架好，做過的步驟會跳過，可以重跑：

```sh
AOS_HOME=~/aos/home aos-peer-setup manjaro --self comp-wsl --root ~/aos/run/root --ports ~/aos/peer \
    --repo git@github.com:justty32/aos-hub.git --window <窗口的根基>          # 路徑都要寫成絕對路徑
aos exec ~/aos/peer/manjaro/peer sync                                          # 第一班：公布這台的清單
```

它做五件事，都不寫進 `$AOS_HOME`；用到的檔都從 `$AOS_HOME/lib/peer/` 拿（跑 repo 裡那支 `peer-setup` 也一樣），不連進 repo：

1. 在 `<放港口的夾>/.src/eca-peer-<機器名>` 組出那隻 eca 的原始碼夾：安裝裡 `lib/peer/eca-peer/` 的檔，加上連進安裝的連結（`.exec`、四支信與時間的工具、`mail_notify`）。
2. 在根的 kernel 底下起 `peer-<機器名>`（工作夾 `<放港口的夾>/.work/<機器名>`）。`--env NAME=VALUE` 會交給 `kernel exec`，例如選 CLI 用哪個帳號。
3. 建連結 `<放港口的夾>/<機器名>`。
4. 建 `N/peer`（`.exec` 連到安裝裡的 `$AOS_HOME/lib/peer/peer`，原本指到別處（例如 repo）就改指過來；`.exec` 若是一般檔或夾，原樣留著、說出來、退 1；`conf.json`）與 `N/root`。已經有的 `conf.json` 不改。
5. 加定時器 `peer-clock`（預設 30 分鐘，`--every` 改，`--no-timer` 不加）。

`conf.json` 的鍵與預設值在規範的 `impl.md`「Settings」。換版（刪掉 home 重裝）之後重跑一次：連結指的檔不在了它會說。`AOS_HOME` 沒設、不是絕對路徑（例如 `.`、`home`）或含空白，或安裝裡沒有 `lib/peer/`（舊版）、`lib/peer/peer` 不能執行，它什麼都不動、退 2。重跑時那隻 agent 在、可是沒在跑（`stopped`、`sleeping`），它不往下做，印出要先下的那一行 `kernel start`、退 1。門牌的 `.exec` 連結每次 `sync` 都對一次：指到別處（安裝換了路徑）就改指回現在的安裝，不是連結的不動。

## 那隻 eca（`eca-peer/`）

- 模型：`claude --model haiku --fresh`（每次醒來一段新對話）。工具只有四支 aos 的（`mail_ls`、`mail_send`、`mail_show`、`now`）與殼。
- **殼只准跑六種指令**，一條一條寫在它的 llm 那一行（`--tools Bash --allowedTools "Bash(<aos> exec <位址>/peer status)" …`）：
  `status`、`ls`、`sync`、`go`、`hold`、`hold <字…>`。別的指令、接在一起的、轉向、`$( )`、前面加變數，CLI 都會擋。
  12-17 用 Claude Code 2.1.351 試過四十種寫法（紀錄在 `~/aos/scratch/peer-live-1217/t/`）：該擋的都擋了。擋的是 CLI 的權限檢查，
  CLI 換版後要再試一次。
- `eca-peer/agent/llm` 只有前半（沒有准的指令）；`peer-setup` 照港口的位址補上六條。所以只有 `peer-setup` 架出來的港口，殼才打得出指令。
- 提示在 `eca-peer/agent/system.md`，`{MACHINE}`、`{ADDR}`、`{AOS}`、`{WINDOW}` 由 `peer-setup` 填。
- 模型叫不動（額度用完、CLI 壞了）不影響裝卸：通知留在那隻 agent 身上，船到點照開。

## 別的節點要它現在出港

只有一個做法：跑 `$AOS_HOME/bin/aos exec <位址>/peer sync`，看返回碼與那一行結果。

| 怎麼跑 | 怎樣 |
|---|---|
| 直接跑（殼、工具、程式） | 馬上裝、馬上推，不通知港口的模型 |
| 當成某隻 agent 的 timer 的目標（環境裡有 `AOS_TIMER`，包在別的程式裡也算） | 算一班定時的船：有貨就先通知港口的模型、等 `wait` 秒（120）才裝。那個 timer 的 `-t` 要給到 600，預設 60 秒會在等的時候被砍 |

結果：`sent <n>` 出港了；`sending held by <誰> until <幾點>` 被擋著、沒送（返回碼還是 0，要送得先 `go`）；
`already running` 有一班正在開（0）；返回碼 1 是 hub 連不上或推不上去，信都還在門牌裡。跑的那一隻要寫得到 N、推得到 hub（同一個帳號的都行）。

## 檔

| 檔 | 做什麼 |
|---|---|
| `peer` | 入口：sync、ls、status、hold、go、help |
| `peersync.py` | 一趟出港從頭到尾 |
| `peerunload.py`、`peerload.py` | 卸（貨櫃 → 信箱，回標題以 FAILED: 起頭的信）；裝（門牌 → 貨櫃）與出港前那一句 |
| `peerhold.py` | 延後與暫停：`hold.json`、誰能下誰能放、上限 |
| `peerstub.py` | 門牌：建、列、拿掉、讀裡面等著的信；這台自己的清單 |
| `peeraddr.py` | 位址的三種寫法怎麼換（真路徑、hub 裡、別台上） |
| `peerwire.py` | hub 裡兩種檔的格式：貨櫃、清單 |
| `peergit.py` | 工作副本：每次先弄成跟 hub 一樣，最後推一筆 |
| `peernode.py` | 用港口的名義說話、寄信；發不出去的留到下次 |
| `peertrip.py` | 一趟出港帶著走的東西；找安裝裡的信模組 |
| `peerconf.py`、`peerfile.py` | 設定、狀態檔、log、鎖；共用的讀檔寫檔 |
| `peer-setup` | 架一個港口（上面那一節）；裝成 `bin/aos-peer-setup` |
| `eca-peer/` | 港口那隻 eca 的原始碼夾的檔：提示、llm 那一行的前半、三個 meta；連結由 `peer-setup` 補。是樣板不是原始碼夾，所以裝在 `lib/peer/eca-peer/`、不在 `src/` |

只用 Python 標準庫與 git。

## 還沒做的

- 位址只會用算的（名字之間插 `kernel/procs`），不讀掛載；`kernel add` 收進來的寄不出去（要等 `aos_mnt.py`）。
- 對面還沒有清單時這邊沒有門牌，寄不出去；對面架好、各跑一次 `sync` 之後才有（上線的經過在規劃夾的 15）。
- 港口的模型現在用根 kernel 的環境，也就是跟別的 eca 同一個 Claude 帳號。
- 一封信一直放不進去（收件人一直忙）時只會跟港口那隻 agent 說，沒有自動放棄。
