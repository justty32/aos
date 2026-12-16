這份是 12-16 規劃 spec 子領域 agent/eca/claude 的筆記：Claude Code 自己的功能能接下 aos 哪些職責、aos 怎麼還是作主，草稿寫在哪、名字哪些是暫定、哪些還沒實測、要問使用者的題。

# eca-claude-1216：規劃 agent/eca/claude

依據：使用者 12-16（公司）「規劃 spec/agent/eca/claude：一些是 Claude Code CLI 特有的東西——例如它的 skills／memory／a2a 能代替一些東西、接下一些職責」。fable 規劃與寫。沒 commit、沒動程式、沒動 proc/、spec/、base/。

## 產出

- `proto9/spec-new/agent/eca/claude/` 與 `proto9/spec-zh/agent/eca/claude/`，各八個檔：readme、main、memory、skills、hook、compact、session、keep。
- 兩棵樹的 `agent/eca/readme.md` 各加一列、簡介那句加上 claude。
- 檢查：`.exec proto9/spec-new/agent/eca` 與 zh 同夾都 `ok`；`agent/eca` 兩棵對照 `ok`。整棵 `spec-zh --same-as spec-new` 有 20 行不合，全是別條線正在做的 `base/iface/check`、`webchat`（英文樹有、中文樹還沒有），跟這份無關。

## 設計的五句話

- aos 管宣告，CLI 管做：要 CLI 做什麼寫在 S、X、aos 請求；CLI 的設定由轉接每次起 CLI 時編出來（`--settings <本體裡的檔>`）。
- 不動使用者的設定夾與專案的 `.claude/`；它們照樣被讀，不管。
- 交出去的東西能放本體就放 `X/eca/claude/`（換 CLI 帶得走）。
- 做不到時要說：有人叫的返回碼非 0，順帶做的 `X/log` 一行。
- agent 之間照舊走 aos（say、信、kernel）。

## 職責表

| 職責 | 判斷 | 理由 |
|---|---|---|
| 跨輪記事 | 接起來（`memory` 項目，預設關） | 自動記憶預設照 repo 分：同 repo 的幾隻 agent 與人會寫進同一份。改放 `X/eca/claude/memory/` 一隻一份。repo 自己的規矩也是不寫自動記憶 |
| `CLAUDE.md`、`AGENTS.md` | 不管 | 是專案的，不是 agent 的 |
| system | 留 aos | 接在預設的後面；中途改了要叫 CLI 重讀 |
| agent 的工具 | 留 aos（aos-mcp） | 驗參數、before_tool、tool 事件都在這條路上 |
| 做法說明 | 交給 skill（原始碼帶） | 用到才讀全文，不像 system 每輪佔著；但換 CLI 就沒了 |
| 擋 CLI 自己的工具 | 交給 CLI 的 hook（原始碼帶） | agent 的 before_tool 本來就看不到；讀不成就不起 CLI |
| CLI 的事 → aos 事件 | 接起來 | `eca_session`、`eca_stop`、`eca_compacted`，只通知 |
| 壓縮 | 交給 CLI（`compact` 項目） | 現在兩邊各壓各的：`X agent compact` 只縮 agent 這邊的 history，還多問一次；CLI 那段照樣長、自己再壓 |
| 同一個對話 | 接起來 | aos 記是哪段，內容在 CLI 的設定夾；接不上要另起、寫 log、帶前情 |
| 畫面開著接話 | 照舊 eca-a2a | 收件口就是 session 傳訊 |
| agent 之間的信 | 留 aos | session 傳訊：對方要開著、沒 status、不留紀錄、別種 CLI 收不到 |
| 目標 | 留 aos goal | CLI 的 `/goal` 整個跑在一輪裡，aos 看不到、暫停不了 |
| 定時 | 留 aos timer | CLI 的排程只在 CLI 開著閒著時到點；畫面外那一輪一答完就結束，排了永遠不到點 |
| subagent、agent team | 不管 | 算 CLI 自己的工具，不是 aos 的 agent |

## 挖到的邊緣狀況

- 自動記憶會跨 agent、跨人混在一起（同 repo 同設定夾）。
- CLI 過期會清舊對話紀錄（`cleanupPeriodDays`）：睡很久的 eca 那段就沒了。現在程式遇到「No conversation found」是不出聲地用同一個識別重開。
- 換設定夾（換帳號）、搬機器，對話也接不上。
- 畫面外那一輪 CLI 排的定時不會到點，模型卻以為排了。
- 畫面外那一輪也有收件口，別的 session 投得進來。
- session 傳訊短時間內一模一樣的話會被丟：eca-a2a 再送同一句可能等到 T 秒才知道。
- agent team 分窗格會另開 tmux 伺服器，eca 關畫面收不到。
- 同一段對話中途改 system，Claude Code 會重用第一次記下的系統提示。
- CLI 的 `/goal` 一輪可能跑很久，會撞上 llm 的三小時上限。

## 暫定的名字（都是使用者的）

- 擴充名 `claude`（eca 那一級）；請求 `X eca claude ext ls|add|rm`；項目 `memory`、`compact`。
- 原始碼：`S/eca/claude/meta.json`、`S/eca/claude/skills/<名字>/`、`S/eca/claude/hooks.json`。
- 本體：`X/eca/claude/`、`X/eca/claude/memory/`。
- 事件：`eca_session`（鍵 `session`、`source`、`lost`）、`eca_stop`（鍵 `error`；程式裡已有這個名字）、`eca_compacted`（鍵 `trigger`）。
- 檔名：memory、skills、hook、compact、session、keep。

## 還沒實測的（規範裡寫成做法的例子）

- `claude -p` 接同一段對話時交 `/compact <指示>` 會不會真的壓。
- `PostCompact` hook 拿不拿得到摘要全文。
- `--system-prompt-snapshot off`、`CLAUDE_CODE_PROJECT_DIR_NAME`、`--allow-account-switch` 的實際行為。
- `--settings` 裡的 `autoMemoryDirectory`、`crossSessionInbound: refuse`、`teammateMode` 在 `-p` 與畫面上都生效。
- `--plugin-dir` 交 skill 時名字與 MCP 工具名怎麼變。

文件上查到的（code.claude.com/docs，12-16）：自動記憶的位置與兩個設定鍵、skill 的來源、hook 事件表、session 傳訊的收件口與 `crossSessionInbound`、`/loop` 只在 session 開著時到點與 `CLAUDE_CODE_DISABLE_CRON`、`/goal` 是 session 內的 Stop hook、agent team 是實驗功能、channels 是研究預覽。

## 程式還沒跟上的

沒有 `claude` 這個擴充與它那一級的 ext；沒關自動記憶；不讀 `S/eca/claude/`；`eca_stop` 只有帶 eca-a2a 的畫面發；沒有 `eca_session`、`eca_compacted`；只有帶 eca-a2a 的畫面設 `accept`，別處沒設 `refuse`；沒關畫面外的排程；接不上對話時不出聲。

## 以後可看的路

- channels（MCP 伺服器把事件推進開著的 session、CLI 用工具回話）比 session 傳訊更對 eca-a2a 的路，但還是研究預覽、要登入、自訂的要開危險旗標。
- `--permission-prompt-tool`：畫面外那一輪要人批准的那一步，可以交給 aos 的一支工具答。
- `--fork-session`：寫摘要、順手問一句這類，可以分一段出去不弄髒原對話。

## 要問使用者的

- 宣告的樣子：一個 `claude` 加自己一級的項目（寫的是這個）；還是平的 `claude-memory`、`claude-compact`；還是不宣告。
- 自動記憶預設：關（寫的是這個）、不管、預設就開在本體。
- 壓縮：項目自選（寫的是這個）、帶了 claude 就一律交、不交。
- CLI 自己的工具要不要接進 agent 的 `before_tool`：不接（寫的是這個）、接。
- CLI 自己去找別的 session 傳話：不管（寫的是這個）、整個關掉（subagent 之間傳話也會沒）。
- 畫面外那一輪關排程、拒收別的 session：關（寫的是這個）、不管。
- `hooks.json` 讀不成：不起 CLI（寫的是這個）、警告後照起。

## 使用者裁定（12-16 下午）

七題全照推薦：一個 `claude` 底下自己一級；自動記憶與壓縮都要帶項目才交；CLI 的工具不接 before_tool、跨 session 傳話不管；畫面外那一輪關 CLI 排程與拒收別的 session；hooks.json 讀不成不起 CLI；暫定名字都照用。
