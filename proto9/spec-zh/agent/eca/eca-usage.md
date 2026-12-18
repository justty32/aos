這份是 eca 規範的支線「eca-usage」：一支指令，從閒著的 eca 畫面裡 Claude Code 的 `/usage` 面板，讀 Claude 帳號的額度用了多少。

# eca：eca-usage

← [eca](readme.md)

`eca-usage` 是一支指令，不是請求。它在一隻跑 Claude Code、閒著的 eca 畫面裡打 `/usage`，讀面板、關掉面板，印出每一個額度窗用了多少。不叫模型。

畫面、open、peek 見 main-screen；「哪一隻是 eca」見支線 [as-eca.md](as-eca.md)；`X agent status` 見 aos規範/agent；eca-a2a 與 `X/eca/busy` 見 aos規範/agent/eca/eca-a2a。下面的 X 是一隻 eca 的根基，畫面是 X 的畫面。

## 叫 eca-usage

`aos-eca-usage [-t S] X`。X 是一隻跑著的 eca，CLI 是 Claude Code，畫面開著。

- `-t S`：送出 `/usage` 之後，最多等面板 S 秒。S 是大於 0 的數。沒給 `-t` 用實作的預設。
- eca-usage 跑的時候畫面要閒著、沒有人在裡面打字。最好專門開一隻什麼都不做的 eca 來量。

## 只在閒著的畫面上做

按任何一個鍵之前先看下面每一條。有一條不成立、或看不出來，就拒絕：一個鍵都不按，返回 1。

- X 跑著，是一隻有畫面的 eca。
- 畫面的 CLI 是 Claude Code（`/usage` 是它的指令）。
- `X agent status` 第一行是 `idle`。
- 畫面開著。
- X 帶 eca-a2a 時，`X/eca/busy` 不在。
- 畫面上沒有正在跑的一輪，輸入框是空的。

怎麼知道這些由實作決定。

## 送 /usage

在輸入框打 `/usage`。打完輸入框裡正好是 `/usage` 才送出。不是的話就是有人同時在打字：只把 eca-usage 自己打的拿回來，什麼都不送，返回 1。

送出之後，等到面板的窗讀得出來、不再變，或過了 S 秒為止。之後不管讀到沒有都把面板關掉。

## eca-usage 印的

成功時 stdout 是一行 JSON：

```
{"at": 1797000000, "windows": [{"title": "Current week (all models)", "used_pct": 37, "resets": "Dec 20, 9am"}]}
```

- `at`：讀到的時候，Unix 紀元起算的整數秒。
- `windows`：面板上每一個額度窗一筆，照畫面上的順序。有幾窗、叫什麼都不固定。
- `title`：面板上寫的那一窗的標題，照字留下。
- `used_pct`：用掉的百分比，一個數；面板上沒有小數時是整數。
- `resets`：那一窗什麼時候重算，照面板上寫的；面板沒寫就是 null。

## 數字是整個帳號的

面板顯示的是畫面裡 Claude Code 用的那個 Claude 帳號。同一個帳號在別處（別的畫面、別的 session、別台機器）用的都算進來，分不出來。

## eca-usage 的返回碼

| 碼 | 意思 |
|---|---|
| 0 | 讀到；stdout 照「eca-usage 印的」 |
| 1 | 拒絕，或 `/usage` 拿回來了：什麼都沒送 |
| 2 | 叫法不對，例如 `-t` 不大於 0 |
| 4 | 已經對畫面按了鍵（或按鍵失敗），卻讀不到任何一窗 |

失敗時 stdout 是空的，stderr 一行英文，以 `error: ` 開頭。
