這份是 eca 規範實作檔的支線「eca-usage」：怎麼叫 `eca-usage`、它怎麼讀閒著的畫面、怎麼送 `/usage`、印什麼。

# eca：實作（eca-usage）

← [實作](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式讀帳號的用量。指令、畫面、peek 見規範的支線 eca-usage 與 main-screen。下面的 X 是一隻 eca 的根基。

## 叫 eca-usage

- 程式是 `eca-usage` 與它的模組 `ecausage.py`，在 `proto9/lib/agent/eca/claude`；安裝放進 `bin/`，叫 `aos-eca-usage`。
- `-t` 預設 15 秒。

## 只在閒著的畫面上做

- eca-usage 問 `X eca peek status`（最多 20 秒）。問不到就是 X 沒在跑、或不是有畫面的 eca。Claude Code 是 `cli:` 那行第一個字是 `claude`；畫面開著是 `screen:` 那行以 `open` 開頭；eca-a2a 開著是 `a2a:` 那行以 `on` 開頭。
- 它用畫面自己那台 tmux 讀畫面（`capture-pane`，帶跳脫碼）。畫面上有 `esc to interrupt` 就是正在跑一輪。
- 輸入框是最後兩條整行 `─` 之間的行，第一行以 `❯` 開頭，下面那條線底下不空的行最多 3 行。那一行 `❯` 之後除了暗色的提示字沒有字，就是空的。超過一行算有字；其他算看不出來，拒絕。

## 送 /usage

- 用 `send-keys -l` 打 `/usage`，等 1 秒，有一行讀起來是 `❯ /usage`（暗色的字不算）才按 Enter；不是就按 6 個退格把自己打的拿回來。
- 按 Enter 之後每 0.5 秒讀一次畫面（`capture-pane -J`），直到連續兩次讀到的窗一樣。時間到了，有讀到窗就印最後讀到的。最後按 Escape。

## eca-usage 印的

- 有 `N% used` 的一行是一窗。標題是它上面最近一行不空的；那一行也有 `N% used` 時，這一行不算一窗。
- `resets` 是它下面最近一行不空的、以 `Resets` 開頭時，`Resets` 之後到 ` · ` 之前的字。
- 它認的記號（面板的行、`esc to interrupt`、`❯`、`─`）是 Claude Code 現在的樣子；改了的話，eca-usage 會拒絕或回 4，不會亂打字。
