tg：使用者的 Telegram 機器人當成他跟 aos 之間的一條線——平常接管家，接通專線時直接接某一隻 agent，`/over` 回到管家。

# proto9/tool/tg

← [proto9/tool](../README.md)｜上樹、換版、怎麼退：[setup.md](setup.md)｜抄信給管家：[lib/agent/butler](../../lib/agent/butler/README.md)

12-19 線 tg-line-1219 照使用者的話重做：「我會跟管家說：幫我接通這個opus fsm，那接下來telegram內就是我和opus fsm的一對一，直到我說over，纔回到管家那邊。」只用 Python 標準庫（proc 那半另用 aos 自己的 `lib/proc/proclib.py`）。裝進 `$AOS_HOME/lib/tg/`，指令是 `bin/aos-tg`；`fake/`、`tg-up`、`butler-src` 與管家的提示不裝，從 repo 跑。

## 它是一隻 proc

12-19 傍晚使用者：「我希望他是掛載mnt/user底下的aos proc」。橋是使用者節點底下、管家旁邊的 proc `tg`：`<根>/kernel/procs/user/kernel/procs/tg`（`~/aos/mnt/user/kernel/procs/tg` 看得到）。

- 起：`aos req <使用者> kernel exec --name tg --log log $AOS_HOME/src/tg`（`tg-up serve` 就是這行）。原始碼夾 `src/tg` 只有 `.exec`，連到 `tg`；tg 不帶字、有 `AOS_PROC_SELF` 就是 proc。樹停它跟著睡，樹起它跟著醒，機器重開後起樹就回來。
- 答 proc 的字：`ctl stop`、`state`／`status`、`log`、`help`，與自己的 `tg line`、`tg line names`（只讀）；起來後寫 `X/.decl/`。
- 讀 `~/.config/aos/tg.env`（樹的 HOME），state 在 `X/tg/`，log 行同時進 `X/log`。
- 舊的那支樹外 `tg serve`（nohup，pid 在 `<使用者>/tg/serve.pid`）還在跑時，proc 不起；第一次起會把舊 state 抄過來一次。

## 細節

| 檔 | 講什麼 |
|---|---|
| [docs/01-commands.md](docs/01-commands.md) | `tg` 的指令、env 檔的鍵、state 夾裡的檔 |
| [docs/02-routing.md](docs/02-routing.md) | 信箱 → Telegram、Telegram → 信、橋上的指令 `/connect /over /who /list /help` |
| [docs/03-files.md](docs/03-files.md) | 每支程式檔做什麼、import 誰（英文） |
| [setup.md](setup.md) | 上樹的步驟、怎麼驗、怎麼退、換版之後 |

## 怎麼試

```
proto9/tool/tg/fake/test.sh <空夾>        # 假 API、假 aos、檔案做的樹；跑 tg serve
proto9/tool/tg/fake/test-tree.sh <空夾>   # git archive HEAD 加這條線改過的檔，install、開機，tg 當 proc 起
```

兩支都起 `fake/fakeapi.py`（127.0.0.1、空的埠、造的權杖），每項檢查也餵錯一次看它變紅；只收自己記下的 pid。`test-tree.sh` 整棵樹的 HOME 是 `<空夾>/h`，env 檔放在那裡；夾要短（unix socket 路徑上限）。
