這份是擴充 claude 的主線：當擴充的幾件事、誰管什麼，與哪個職責誰做的一覽。

# claude：主線

← [claude](readme.md)

`ext`、原始碼夾的 meta、本體裡的清單見 aos規範/base/ext；log 見 aos規範/proc；「接著本體裡的東西」「起別的 proc」見 aos規範/agent。CLI 轉接、畫面、open、「同一個對話」「不管的三樣」「哪一隻是 eca」、`X eca ext` 見 aos規範/agent/eca。下面的 X 是一隻 eca 的根基，S 是它的原始碼；CLI 指 Claude Code。

起 CLI：CLI 轉接每次把 CLI 跑起來，畫面外答一輪的那一次與開畫面的那一次都算。畫面外那一輪：畫面關著時，llm 那條路起 CLI 答的那一次。

## 當擴充

### 誰能帶 claude

一隻 eca 的 eca 這一級能帶 claude（`X eca ext`），沒有別的前提。帶了就是宣告它的 CLI 是 Claude Code；沒人檢查是不是真的。不是的話這份的功能可能用不了，風險自己承擔（同 eca 的「哪一隻是 eca」）。

跑 Claude Code 的 eca：llm 照現在跑的樣子（`$AOS_…` 字換掉以後）是用 Claude Code 跑的 CLI 轉接的 eca。沒人檢查那支程式是不是真的 Claude Code。

沒帶 claude 的 eca 不用這份的規則，CLI 是 Claude Code 也一樣，照 eca 走；壓縮也是。

### 跑 Claude Code 的 eca 預設帶 claude

跑 Claude Code 的 eca 不用在 `"ext"` 列 claude 就帶著，除非拿掉過。`X eca ext ls` 會列出它。別的 eca 列了才帶。

這是「列了才帶」的例外（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）。預設帶著的 claude 不記進本體的 `"ext"`：一個東西可以有某個域而沒有它的紀錄（見 aos規範/base/ext 的「清單是登記」）。

- 拿掉：`X eca ext rm claude`。記成拿掉過（eca 這一級清單的 `"ext-deleted"`，aos規範/base/ext），重起、換 llm 都還是拿掉的。
- `X eca ext add claude` 再帶上；從此就是列著的。預設帶著、從沒拿掉過的 eca 上，它什麼都不改、什麼都不記（說 claude 已經帶著）。
- 帶不帶 claude 在 agent 叫它的 llm 那一刻、那一通開頭就定了：畫面外的一輪、開畫面、`X agent compact`。那一通中間有 hook 改了清單，下一通才算。

### claude 的帶上與拿掉

- 一開始帶：原始碼夾 eca 那一級的 meta（預設 `S/eca/meta.json`）的 `"ext"` 列了 `claude`。跑 Claude Code 的 eca 不用列（見「跑 Claude Code 的 eca 預設帶 claude」）。
- 跑著時 `X eca ext add claude`、`X eca ext rm claude` 當場帶上、拿掉：下一次起 CLI 起算。開著的畫面不替他重開，畫面裡那支 CLI 照它起來時的樣子。
- 拿掉時 `X/eca/claude/` 留著不刪；再帶上接著用。

### claude 這一級的項目

claude 這一級照 aos規範/base/ext 接上 ext：`X eca claude ext ls`、`X eca claude ext add <名字>`、`X eca claude ext rm <名字>`。一開始帶哪些寫在 claude 那一級的 meta（預設 `S/eca/claude/meta.json`）；列了才帶，只有 `compact` 例外：沒拿掉過就帶著（見 compact.md 的「compact 預設帶著」）。

項目有兩個：`memory`（見支線 [memory.md](memory.md)）、`compact`（見支線 [compact.md](compact.md)）。帶上、拿掉都是下一次起 CLI 起算。

### claude 的東西在哪

- 收請求：只有 `X eca claude ext …`。
- 原始碼裡：`S/eca/claude/meta.json`、`S/eca/claude/skills/`（見支線 [skills.md](skills.md)）、`S/eca/claude/hooks.json`（見支線 [hook.md](hook.md)）。
- 本體裡：`X/eca/claude/`。`memory/` 見支線 [memory.md](memory.md)；轉接起 CLI 時編出來的檔也放這裡，檔名是實作。

### X 停與再起時的 claude

帶著就照樣。`X/eca/claude/memory/` 與這一級的清單算 aos規範/agent 的「接著本體裡的東西」。對話接不接得上見支線 [session.md](session.md)。

## 誰管什麼

### aos 管宣告，CLI 管做

交給 CLI 做的事，要它做什麼寫在 agent 這邊：原始碼 S、本體 X、aos 的請求。CLI 那邊要的設定，由轉接每次起 CLI 時照這邊的編出來交給它。

編出來的檔不是設定的地方：人直接改它，下一次起 CLI 就被蓋掉。

### 不動使用者自己的設定

轉接只用這一次起 CLI 的旗標、env，與這隻 agent 本體裡的檔。不寫使用者的 Claude Code 設定夾，也不寫 cwd 底下專案的 `.claude/` 與指示檔。

- 使用者自己的設定、專案的設定照樣被 CLI 讀進來：那是使用者與專案的，這份不管。兩邊講到同一件事時誰贏，照 Claude Code 的規則。
- llm 那一行的旗標自己帶了設定檔的：轉接不再加自己的。這份靠設定檔做的事可能失效，風險自己承擔。

### 交出去的東西放本體

交給 CLI 存的東西，能放本體的就放 `X/eca/claude/` 底下，是一般的文字檔：人與別的程式讀得到，換別的 CLI 時帶得走。只能放 CLI 那邊的（對話的內容）見支線 [session.md](session.md)。

### 做不到時要說

交給 CLI 的事 CLI 做不到（這個版本沒有那個功能、被它的設定關掉、其實不是 Claude Code）：

- 有人叫的（例如 `X agent compact`）：返回碼非 0，stdout 用英文說明。
- 起 CLI 時順帶做的（例如掛 skill、指定記憶放哪）：在 `X/log` 寫一行英文警告，那一次照樣起。支線寫了要擋的照支線。

不當成做了。轉接查不出來的不管，風險自己承擔。

### agent 之間照舊走 aos

agent 跟 agent 之間說話、寄信、起別的 agent，照舊用 aos 的：say、ask、信、kernel。CLI 自己找到的別的 session、自己起的 subagent 與 agent team 都不是 aos 的 agent。見支線 [keep.md](keep.md)。

## 職責一覽

### 哪個職責誰做

| 職責 | 帶了 claude 的 eca 上 | 見 |
|---|---|---|
| 跨輪記事 | 沒帶 `memory`：agent 自己寫檔，CLI 的自動記憶關掉。帶了：CLI 的自動記憶，放本體 | memory.md |
| 專案的指示 | CLI 照 cwd 自己讀，這份不管 | memory.md |
| system | aos 的，接在 CLI 預設的後面 | memory.md |
| agent 的工具 | aos 的，經 aos-mcp | skills.md |
| 做法說明 | skill，由原始碼帶 | skills.md |
| 擋、看 CLI 自己的工具 | CLI 的 hook，由原始碼帶 | hook.md |
| agent 的事件與 hook | aos 的；CLI 的三件事另外轉成 aos 事件 | hook.md |
| 壓縮 | 預設 CLI 壓（`compact`，沒拿掉就帶著）。拿掉了：照 aos規範/agent/compact | compact.md |
| 同一個對話、停了再起 | aos 記是哪一段，內容在 CLI 那邊 | session.md |
| 畫面開著時接話 | eca-a2a，收件口是 CLI 的 session 傳訊 | keep.md |
| agent 之間的信 | aos 的信 | keep.md |
| 目標 | aos 的 goal | keep.md |
| 定時 | aos 的 timer；畫面外那一輪關掉 CLI 的排程 | keep.md |
