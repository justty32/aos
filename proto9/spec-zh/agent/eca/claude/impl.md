這份是擴充 claude 的實作檔：標準的轉接替每一條用了 Claude Code 的哪些旗標、設定、env 與 hook 事件；每一節的標題就是那一條的標題。

# claude：實作

← [claude](readme.md)

這個檔裡的規範都不要求：它寫標準的轉接（eca-llm）怎麼讓 Claude Code 做到各條要的。別的轉接、別版的 CLI 可以用別的做法。

## 跑 Claude Code 的 eca 預設帶 claude

- 跑 Claude Code 的 eca：llm 那一行把 `$AOS_…` 字換掉以後（這時換不掉就照寫的那一行）是 `eca-llm claude`。
- 拿掉了：`X/eca/meta.json` 的 `"ext-deleted"` 有 `"claude"`。
- 這件事由 agent 在叫 eca-llm 時算好，用 eca-llm 自己的旗標放在 CLI 名字後面告訴它：`--claude-carried`（帶著 claude）、`--cli-compact`（這一通跑 `/compact`；只有 `X agent compact` 會給）。eca-llm 不讀清單來判斷，沒給旗標就是一般的 eca。只有 agent 給：llm 那一行手寫的會拿掉。沒有 `AOS_AGENT_SELF` 跑的 eca-llm 不理 `--claude-carried`；這時給了 `--cli-compact`，返回碼 1，不起 CLI。這兩個跟 `--a2a-unlisted` 一樣不寫在 eca-llm 的用法那一行。

## 不動使用者自己的設定

- 使用者的設定夾：env `CLAUDE_CONFIG_DIR` 指的那個，沒設是 `~/.claude`。登入資料也在裡面，轉接不讀、不抄。
- 轉接交設定的做法：`--settings <本體裡的一個檔>`。同一個鍵它蓋過使用者與專案的設定檔，清單型的鍵（例如 hook）是併在一起。
- 「自己帶了設定檔」指 llm 那一行有 `--settings`。

## system 接在後面

- 做法：`--append-system-prompt`。
- Claude Code 在對話第一次問模型時把系統提示記在對話上，之後每次問、每次續接都送記下的那份，後來起 CLI 給了別的字也一樣，直到對話被壓縮。帶 `--system-prompt-snapshot off` 起的那一次重新算，什麼都不記。
- 所以轉接自己記著對話記下的是哪一份。system 跟它不一樣時，每一次起 CLI 都帶 `--system-prompt-snapshot off`。轉接不知道記下的是哪一份時（對話在轉接開始記之前就有了，或人在畫面上換過去的），算不一樣。對話壓縮過，下一次起 CLI 交的那份就當成記下的。

## 預設關掉自動記憶

做法：轉接交的設定裡 `"autoMemoryEnabled": false`。

## memory 項目

做法：轉接交的設定裡 `"autoMemoryEnabled": true`、`"autoMemoryDirectory"` 是 `X/eca/claude/memory` 的絕對路徑。夾不在就先開。

## skill 由原始碼帶

怎麼交是實作。例：轉接在 `X/eca/claude/` 底下編一個只給這一次用的 plugin 夾，用 `--plugin-dir` 交；這樣交的 skill，名字前面會帶 plugin 的名字。

## CLI 自己的工具用 CLI 的 hook 擋

- 交的做法：寫進轉接交的設定的 `"hooks"`。
- 擋與改參數怎麼回，照 Claude Code 的 hook：叫工具之前那個事件是 `PreToolUse`。
- `claude -p` 結束時不等還在跑的 hook：畫面外那一輪結束時，慢的 hook 可能被收掉。

## CLI 的三件事轉成 aos 事件

對到 Claude Code 的 hook 事件：`eca_session` 是 `SessionStart`；`eca_stop` 是 `Stop` 與 `StopFailure`；`eca_compacted` 是 `PostCompact`。

## compact 項目

- 叫 CLI 壓的做法：畫面外起一次 CLI、接同一個對話，交 `/compact <指示>`。
- 摘要從 CLI 的 `PostCompact` hook 拿。
- 拿掉了：`X/eca/claude/meta.json` 的 `"ext-deleted"` 有 `"compact"`。那裡的 `"ext"` 列了它的，算帶著。
- CLI 壓不壓，用 `--cli-compact` 告訴 eca-llm（見上面「跑 Claude Code 的 eca 預設帶 claude」）。

## 對話的內容在 CLI 那邊

- 紀錄的位置：設定夾底下 `projects/<專案>/<那一段的識別>.jsonl`；`<專案>` 預設照 cwd 取。
- 轉接可以讓一隻 agent 的紀錄都放同一個 `<專案>` 底下，不跟著 cwd 換（env `CLAUDE_CODE_PROJECT_DIR_NAME`）；用不用是實作。
- 舊紀錄多久清掉，是使用者設定的 `cleanupPeriodDays`。

## 接不上時換一段

只是換了登入的帳號時照樣接那一段的做法：`--allow-account-switch`。

## 收件口只給 eca-a2a 用

做法：轉接交的設定裡 `"crossSessionInbound"`，收是 `"accept"`，拒收是 `"refuse"`。

## subagent 與 agent team 不是 agent

agent team 的隊員可以各開一個 tmux 窗格，那是另一台 tmux 伺服器，eca 關畫面時收不到它。轉接起 CLI 時把隊員設成跑在同一個行程裡（`"teammateMode": "in-process"`）。

## 定時照舊用 aos 的 timer

關掉的做法：畫面外那一輪的 env 帶 `CLAUDE_CODE_DISABLE_CRON=1`。
