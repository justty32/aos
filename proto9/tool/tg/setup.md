tg 上樹的步驟：在一棵跑著的樹上建使用者節點與管家、掛抄信的 hook、接上聊天、起 proc `tg`，以及怎麼驗、怎麼退、從樹外的 serve 換成 proc、換版之後要重做什麼。

# proto9/tool/tg：上樹

← [tg](README.md)｜管家的規矩：[butler-system.md](butler-system.md)、[butler-system-hands.md](butler-system-hands.md)｜紀錄：[tg-line-1219](../../../thinking/2026-12/19/tg-line-1219.md)

三支都不裝進 `$AOS_HOME`，從 repo 跑：

| 檔 | 做什麼 |
|---|---|
| `butler-src <目的夾> --user <使用者的根> --llm-proxy <根>` | 做管家的原始碼夾（一隻 fsm：模型走 llm-proxy 的 `anthropic-opus`、`--effort high`，250000 自動 compact；工具是 `$AOS_HOME/tool/base` 全部加 `line_connect`、`shell`；提示是 `butler-system.md` 接 `butler-system-hands.md`，`{user}` 換成使用者的根）。目的夾要不存在或是空的。`--print-system --user <根>` 只印提示 |
| `tg-up check\|node\|env\|serve\|stop\|undo` | 一步一步上樹，每步重跑不會多做；`--dry-run` 只印不做；`undo` 只印退的那幾行、自己不跑。`serve` 起 proc `tg`，`stop` 停它、也停還在跑的樹外 serve |
| `butler-system.md`、`butler-system-hands.md` | 管家的提示（英文），照這個順序接起來 |

`tg-up` 要 `AOS_HOME`；`--root` 給樹的根，使用者節點固定是 `<根>/kernel/procs/user`，管家是它底下的 `butler`，橋是它底下的 proc `tg`。

## 家機照打的（窗口的殼，`AOS_HOME=~/aos/home`）

```sh
R=/home/lorkhan/repo/aos/proto9/tool/tg; L=/home/lorkhan/aos/run
# 1 管家的原始碼夾（放他的另一個 repo），交進那個 repo
$R/butler-src ~/repo/aos-private/butler --user $L/kernel/procs/user --llm-proxy $L/kernel/procs/llm-proxy
git -C ~/repo/aos-private add butler && git -C ~/repo/aos-private commit -m 'butler: the Telegram butler (fsm on anthropic-opus), made by butler-src'
# 2 管家的工作夾（他准的：~/aos/user）
mkdir -p /home/lorkhan/aos/user
# 3 使用者節點、管家、抄信的 hook：先看會做什麼，再做
$R/tg-up --dry-run node --root $L --butler-src ~/repo/aos-private/butler --cwd /home/lorkhan/aos/user --mail-copy /home/lorkhan/repo/aos/proto9/lib/agent/butler/mail_copy
$R/tg-up node --root $L --butler-src ~/repo/aos-private/butler --cwd /home/lorkhan/aos/user --mail-copy /home/lorkhan/repo/aos/proto9/lib/agent/butler/mail_copy
# 4 env 檔補上兩行不是秘密的（AOS_TG_FROM、AOS_TG_TO）
$R/tg-up env --root $L
# 5 接上聊天：他在機器人按 Start，五分鐘內跑這行（會把聊天的號碼寫進 env 檔；env 檔已經有 AOS_TG_CHAT 就跳過這步，不然退 2）
$R/tg setup
# 6 起 proc tg（kernel exec --name tg --log log $AOS_HOME/src/tg），再看一次全部
$R/tg-up serve --root $L
$R/tg-up check --root $L
```

第 3 步做的事：`kernel exec --name user $AOS_HOME/src/human`、`ext add kernel`、`kernel exec --name butler --cwd … <原始碼夾>`、`mail_copy --mark-seen`（信箱裡已有的不抄）、掛 `new_mail` 的 hook `mail_copy`。使用者節點或管家已經在、卻是別的原始碼夾起的，就停下來不換。

`--mail-copy` 給 repo 那一支，是因為 12-18 裝的那一支還沒有 skip 清單（接通時不把那隻的信抄給管家）；不給就用安裝的那支，接通時管家會多叫幾次模型，它寫的條子 tg 會丟掉。repo 那支配 12-18 的安裝在暫存樹試過。

## 怎麼驗（他在手機上，或窗口代看 `aos req <使用者>/kernel/procs/tg log`）

| 做什麼 | 要看到 |
|---|---|
| `echo 測試 \| $R/tg send` | 手機收到「測試」 |
| 手機打 `/who` | 「〔tg〕現在接的是管家。」與可以接的名字 |
| 手機打一句話 | 管家回一則【管家】 |
| 手機打「幫我接通 opus」 | 「〔tg〕已接通 repo-aos/opus（管家接的）…」 |
| 再打一句 | 【opus】的回信 |
| `/over` | 「〔tg〕回到管家了。」 |
| `/connect opus`、`/list`、`/help` | 各自回話，不經過模型 |

## 怎麼退

`$R/tg-up undo --root $L` 印出下面這幾行，自己不跑（刪節點要他說）：

```sh
$AOS_HOME/bin/aos req $L/kernel/procs/user kernel rm --kill tg        # 連 state 一起刪
$AOS_HOME/bin/aos req $L/kernel/procs/user agent hook new_mail rm mail_copy
$AOS_HOME/bin/aos req $L/kernel/procs/user kernel rm --kill butler
$AOS_HOME/bin/aos req $L/kernel/procs/user ext rm kernel
$AOS_HOME/bin/aos req $L kernel rm --kill user
```

只想停橋：`$R/tg-up stop --root $L`（`kernel kill tg`，state 留著；`tg-up serve` 再起）。env 檔裡的 `AOS_TG_FROM`、`AOS_TG_TO`、`AOS_TG_CHAT` 三行手動拿掉；`~/aos/user` 與 `~/repo/aos-private/butler` 留著。

## 從樹外的 serve 換成 proc（12-19 以前上的樹，做一次）

以前橋是 `tg-up serve` 用 nohup 起的樹外行程，pid 在 `$L/kernel/procs/user/tg/serve.pid`，state 在同一夾。換法（`$AOS_HOME` 要是有 `src/tg` 的安裝，也就是這版之後重裝過）：

```sh
$R/tg-up stop                      # 照 serve.pid 停舊的（先確認那個 pid 真的是 tg serve）
$R/tg-up serve --root $L           # 起 proc；第一次起把舊 state 抄過來一次，舊夾留著
$R/tg-up check --root $L           # 要看到 tg proc: running、out-of-tree serve: not running
```

舊的還在跑時 `tg-up serve` 與 proc 都不起（兩支會搶同一個機器人的訊息）。`check` 會提醒舊夾 `$L/kernel/procs/user/tg` 還在；手機上試過沒事，再問他刪不刪。

## 換版（重裝 `$AOS_HOME`）之後

proc `tg` 的目標是 `$AOS_HOME/src/tg`：停樹時它跟著睡，重裝後起樹，它醒來就跑新裝的 `lib/tg/`，不用另外做什麼。其餘照這個順序：

1. 管家的原始碼夾重做一份（`line_connect`、`shell` 的連結才會指進安裝）：刪掉舊的 `~/repo/aos-private/butler`（要他說）再跑第 1 步，然後對管家 `kernel rm --kill`、重跑第 3 步。`tg-up check` 會印這兩支現在指到哪。
2. hook 換成安裝的那支：`agent hook new_mail rm mail_copy`，重跑第 3 步（不帶 `--mail-copy`）。

管家的兩支工具與 hook 沒換之前，跑的是 repo 工作樹裡的檔：在 `~/repo/aos` 改這幾個檔就是改正在跑的東西。

## 知道的限制

- 信不驗寄件人：樹裡任何一隻都能寄一封寫著「使用者寄的、topic `tg`」的信給管家。管家有 `shell`，所以它的提示是唯一的限制（提示寫了：只認使用者的根、危險的事再問一次）。
- 管家讀過抄本就算處理了；它讀完還沒寫條子模型就斷了，那封信不會自己補送。
- 管家的提示沒有跟真的模型對過；第一次上線的那幾句話就是驗收。
- proc 只讀樹的 HOME 底下的 `~/.config/aos/tg.env`；換 env 檔要停了再起（`tg-up stop --root`、`tg-up serve --root`）。
