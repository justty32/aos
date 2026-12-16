這份是 spec agent/eca/claude（claude 擴充）在原型 `proto9/experiments/agent-1207` 的實作筆記：做了什麼、自己定的、沒實測的、還沒做的。

# impl-eca-claude-1216：claude 擴充的實作

← [12-16](../README.md)

依據：規範 `proto9/spec-new/agent/eca/claude/`（中文 `spec-zh` 同名夾）與設計筆記 [eca-claude-1216](../eca-claude-1216/README.md) 末段的使用者裁定。沒有 commit、沒有裝進 `~/aos/home`。

## 做了什麼

| 檔 | 行數 | 內容 |
|---|---|---|
| `ecaclaude.py`（新） | 229 | claude 那一級的清單（`X eca claude ext ls/add/rm`，登記在 `X/eca/claude/meta.json`，第一次從 `S/eca/claude/meta.json` 抄）；每次起 CLI 的設定：自動記憶關／開在 `X/eca/claude/memory/`、收件口 refuse、teammateMode in-process、`S/eca/claude/hooks.json` 併在 eca 自己的 hook 後面（讀不成 → `Blocked`，不起 CLI）、skill 抄成 plugin `X/eca/claude/plugin/`、三個事件的 hook |
| `ecaclaudellm.py`（新） | 161 | eca-llm 那邊：設定檔 `settings-llm.json`、resume 加 `--allow-account-switch`、system 跟對話記下的不同時 `--system-prompt-snapshot off`、`CLAUDE_CODE_DISABLE_CRON=1`；接不上對話（另起、log、前情、`lost`）；compact 項目（`/compact <指示>`，摘要從 PostCompact 拿） |
| `ecaclaudehook.py`（新，可執行） | 60 | CLI 的 hook：SessionStart → `eca_session`、Stop/StopFailure → `eca_stop`（帶 eca-a2a 的畫面不發，eca-a2a-hook 已發）、PostCompact → `eca_compacted` |
| `eca-llm` | 240 → 272 | 帶 claude 時接上面那些 |
| `ecaa2a.py` | 265 → 270 | 畫面兩種設定檔都經 `ecaclaude.screen_merge` |
| `eca-a2a-hook` | 114 → 106 | `eca_stop` 在 StopFailure 多帶 `"error": true`；發事件改用 `ecaclaude.emit`（不重複） |
| `builtin/compact_auto` | 40 → 43 | 帶 compact 項目的不自動壓（compact.md「自動壓縮是 CLI 的」） |

## 測過的

在 `~/.aos/scratch/eca-claude-1216/`：整個原型抄一份、自己起一個 kernel、一隻帶 claude 的 eca，`claude` 換成假的（記 argv、照 `--settings` 跑 hook、回 JSON）。抄的那份另外補了三處不歸我的（見下面「還沒做的」）才叫得到 `X eca claude ext`。

- `eca claude ext ls/add/rm`、不認得回 1、沒帶 claude 回 2、help：對。
- 畫面外那一輪：設定檔內容、`CLAUDE_CODE_DISABLE_CRON=1`、`AOS_AGENT_SELF` 在、`eca_session`／`eca_stop` 收到。
- 第二輪起 `--resume` 加 `--allow-account-switch`；改 system 後加 `--system-prompt-snapshot off`。
- 刪掉對話紀錄：另起新 id、log 一行、前情（前 6 則）、`eca_session` 帶 `lost`；只記了 id 沒說過話的：同 id 重開、不帶前情。
- compact 項目：`agent compact keep the names` → CLI 收到 `/compact keep the names`，歷史換成 PostCompact 給的摘要，`eca_compacted` 有發；畫面開著時回 1 並說去畫面裡壓。
- `hooks.json` 寫壞、或不是物件：CLI 沒起（假 claude 一次都沒跑），那一輪算 llm 失敗；`eca open` 也不開（回 2，見下）。
- 拿掉 memory → `autoMemoryEnabled: false`；拿掉 claude → 不帶設定檔、照舊。
- 畫面兩種設定檔（有、沒 eca-a2a）的內容；畫面開時發現對話不見了：log、`lost` 標記、欠一份前情，下一輪畫面外帶上、只帶一份。
- `compact_auto` 對帶 compact 項目的直接結束。

真的 `claude` 2.1.348、不登入（`CLAUDE_CONFIG_DIR`、`HOME` 都是 scratch 的新夾，沒碰使用者的設定、沒抄登入資料）：沒登入時 hook 照跑、對話紀錄裡有送出的請求，所以能驗：

- `--settings` 收得下我們寫的檔；`autoMemoryDirectory` 生效（系統提示寫 memory 在那個夾、夾被建出來）；`autoMemoryEnabled: false` 時提示裡沒有記憶那段。
- 設定的 `env` 裡放 `CLAUDE_CODE_PLUGIN_DIRS` 跟 `--plugin-dir` 一樣有效，skill 名字變成 `aos:<名字>`。
- `CLAUDE_CODE_DISABLE_CRON=1` 時 CronList、CronDelete 不在工具裡。
- SessionStart、StopFailure 的 hook 真的跑、事件真的發到 agent。
- `claude --settings-schema`（隱藏旗標）列得到用到的四個設定鍵。

## 自己定的

- 有沒有帶 claude：讀 eca 那一級的登記 `X/eca/meta.json`（eca-llm 是另一個程序，看不到 agent 的記憶體）。
- S 怎麼拿：`aos req X src`（一個程序問一次）。
- skill 交法：設定檔的 `env.CLAUDE_CODE_PLUGIN_DIRS`（畫面的 argv 我改不到，兩邊用同一招）；plugin 名 `aos`。環境裡已經有這個變數就不蓋、寫一行警告。
- 事件 hook 用 `setsid -f` 放到 CLI 外面跑（PostCompact 除外）：實測 `claude -p` 在 StopFailure 後馬上結束，連帶收掉還在跑的 hook，python 的 hook 來不及發事件。
- 「從來沒存過」的判斷：`X/eca/claude/said.json` 記最後一個說完一輪的對話（Stop/StopFailure 寫、eca-llm 答完也寫）；記的 id 被 CLI 說找不到、而且 said 是它 → 算接不上。
- 畫面開時接不上：照 ecalib 原本的做法用同一個 id 重開（ecalib 不歸我），log 照寫、事件帶 `lost`（值就是同一個 id）、前情留到下一輪畫面外。
- 前情：agent 歷史裡這一輪之前最後 6 則、每則截 500 字。
- system 快照：`X/eca/claude/system.json` 記對話開頭交的 system 的雜湊；不認得的對話當作相同；壓縮後清掉重記。
- 設定檔 eca-llm 自己的叫 `X/eca/claude/settings-llm.json`；llm 那行自帶 `--settings` 時不交、log 一行警告。
- compact 項目、對話還沒有：回 1 `nothing to compact: …`（見下面「規範沒說清楚」）。

## 沒實測的

- `claude -p --resume <id>` 收 `/compact <指示>` 會不會真的壓、`-p` 時 PostCompact 是否等 hook 跑完、hook 輸入的鍵名 `compact_summary`、`trigger`（照文件寫，要登入才驗得到）。
- `crossSessionInbound: refuse`、`teammateMode` 在 `-p` 與畫面裡的實際效果。
- `--allow-account-switch` 真的換帳號時；`--system-prompt-snapshot off` 實際重新算提示。
- 畫面（互動模式）裡設定 env 的 `CLAUDE_CODE_PLUGIN_DIRS` 是否生效；`/aos:<名字>` 以外 `/名字` 叫不叫得到。
- 太舊的 CLI 不認 `autoMemoryDirectory` 時偵測不到（規範：偵測不到的不管）。

## 還沒做的（不歸我的檔，要別條線加）

- `agentext.py` 的 `DOMS`：`'eca': ('eca-a2a', 'claude')`。
- `agentcalls.py` 在 `if head == 'eca':` 之前一段：`rest[:2] == ['claude', 'ext']` 且 `ext_here('eca')` 時 `return ecaclaude.ext_call(self.proc, self.src, rest[2:], out)`。
- `agenthelp.py`：`('eca',)` 加一列 `claude`，新增一級 `('eca', 'claude'): [('ext', …)]`；`word_here` 要在沒帶 claude 時不列。
- `agentcompact.py`：帶 compact 項目時 `-k` 回非 0 不做事；不另留最後 K 則；畫面開著、沒有對話時要回 0 `nothing to compact`、不發事件（現在 eca-llm 只能回 1，agent 會發 `compact_failed`）。
- `agenteca.py`：`ecaclaude.Blocked` 現在被當 UsageError、回 2；規範只要求非 0，要回 1 的話在 `screen_make` 接住。
- `ecalib.screen_argv`：畫面要加 `--system-prompt-snapshot off`（設定檔沒有這個鍵）、接不上時換新 id。

## 規範沒說清楚或不對的

- compact.md「沒有對話可壓回 0」：壓縮的流程在 agent（agentcompact），llm 只能回答或失敗，回 0 的文字會被當成摘要。要嘛改成 agent 那邊先問，要嘛規範允許回 1。
- compact.md「畫面開著回非 0」：agent 那邊會照「compact 失敗」發 `compact_failed`；規範沒說這時發不發。
- session.md「畫面打開時接不上就另起一個」：畫面的 id 是 ecalib 定的，現在是同 id 重開，跟「記下新的那個」對不上。
- hook.md 說 eca_stop 鍵是 `error`；原本 eca-a2a-hook 的還多一個 `hook`（Stop／StopFailure）。兩邊現在都留著，規範沒列 `hook`。
- `claude -p` 在 StopFailure 後不等 hook，`S/eca/claude/hooks.json` 裡慢的 hook 也會被收掉，hook.md 細節可提一句。
