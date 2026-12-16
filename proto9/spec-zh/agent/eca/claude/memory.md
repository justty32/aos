這份是擴充 claude 的支線「記憶」：專案的指示檔不管、system 怎麼給 CLI、自動記憶預設關掉，與把自動記憶放進本體的 `memory` 項目；細項在檔尾。

# claude：記憶

← [claude](readme.md)

system、「agent 沒有自己的 cwd」「接著本體裡的東西」見 aos規範/agent；「每一輪一段新對話」「同一個對話」見 aos規範/agent/eca。起 CLI、「不動使用者自己的設定」「做不到時要說」、claude 這一級的項目見主線。下面的 X 是一隻帶了 claude 的 eca 的根基。

自動記憶：Claude Code 自己記、自己讀的筆記夾。一個入口檔 `MEMORY.md`，一則一個 markdown 檔；記什麼、什麼時候記由 CLI 決定。

## 專案的指示不管

CLI 照它的 cwd 自己讀專案的指示檔（`CLAUDE.md`、`AGENTS.md`、`.claude/rules/`）與使用者自己的。那是專案與使用者的，不是這隻 agent 的：轉接不產生、不改、不擋。

agent 換了 cwd（見 aos規範/agent 的「agent 沒有自己的 cwd」），下一次起 CLI 讀到的就是新 cwd 的。

## system 接在後面

`X agent system` 的字接在 CLI 自己預設的系統提示後面交給它，不整份換掉：CLI 用它自己工具的說明還在。

同一個對話中途改了 system：下一次起 CLI 起用新的。

## 預設關掉自動記憶

帶了 claude、沒帶 `memory` 項目：轉接起 CLI 時關掉自動記憶。

CLI 的自動記憶預設照 repo（不在 repo 裡就照 cwd）分。在同一個 repo 做事的幾隻 agent，與使用者自己開的 session，會寫進同一份，分不出是誰記的。

要跨輪記的東西，照 aos規範/agent/eca 的「每一輪一段新對話」說的：agent 自己寫進檔。

## memory 項目

帶了 `memory`：CLI 的自動記憶開著，放在 `X/eca/claude/memory/`。一隻 agent 一份，不跟別的 agent、使用者自己的 session 共用。

- CLI 每次起來只讀入口檔的前面一段（多長是 CLI 定的），其餘的用到才讀。
- aos 不驗、不整理裡面的東西。人與別的程式可以直接讀、改、刪。
- 算「接著本體裡的東西」：agent 停了再起、換了 cwd、換了登入的帳號，都還是這一份。
- 拿掉 `memory`：下一次起 CLI 起照「預設關掉自動記憶」關掉。`X/eca/claude/memory/` 留著不刪，再帶上接著用。
- CLI 不照指定的地方放（例如版本太舊）：照主線「做不到時要說」寫一行警告；這時轉接關掉自動記憶，不讓它寫到共用的那一份。

## subagent 的記憶不管

CLI 自己起的 subagent 可以另有它自己的記憶夾，在使用者的設定夾或專案的 `.claude/` 底下。不在本體，這份不管。

## 細項

### system 接在後面

- 做法：`--append-system-prompt`。
- Claude Code 會把第一次的系統提示記在對話上、之後重用。轉接發現 system 跟上一次交的不一樣時，那一次起 CLI 叫它重讀（`--system-prompt-snapshot off`）。

### 預設關掉自動記憶

做法：轉接交的設定裡 `"autoMemoryEnabled": false`。

### memory 項目

做法：轉接交的設定裡 `"autoMemoryEnabled": true`、`"autoMemoryDirectory"` 是 `X/eca/claude/memory` 的絕對路徑。夾不在就先開。
