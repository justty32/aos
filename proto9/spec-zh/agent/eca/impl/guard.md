這份是 eca 規範實作檔的支線「guard」：Claude Code 每一次起動時護欄怎麼掛、判到的每一步記在哪些檔。

# eca：實作（護欄）

← [實作](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式掛護欄、選別的數字。護欄、它的 mode、CLI 的每一次起動見規範的支線 guard。下面的 X 是一隻 eca 的根基。

## CLI 的每一次起動

Claude Code 上的護欄（護欄）：`eca-guard-hook X`，`PreToolUse` 的 hook，matcher `Bash`，指令是 `test -e X/eca/guard/mode && exec eca-guard-hook X || :`（沒有 mode 檔時不起程式）。

- 畫面：settings 檔裡一律有，接在 steps 的 hook 後面。
- 不在畫面的一輪：只在那次起動時 mode 寫 `log` 或 `block` 才掛。帶 claude：掛進那次起動 claude 的 settings 檔，在 claude 的 hook 前面。不帶 claude：為那次起動做一個只有護欄的 settings 檔，用完就刪。mode `off` 或沒有 mode 檔又不帶 claude：完全沒有 `--settings`。
- 誰受護：在 Claude Code 上跑 CLI 轉接、有 `AOS_AGENT_SELF` 的 agent；mode 檔就是開關，不再問別的。

## 判到的步驟記一行

- 檔：`X/eca/guard/mode`、`X/eca/guard/conf.json`（`{"scratch": [...], "repos": [...]}`；讀不懂用預設，那行多 `conf_error`）、`X/eca/guard/log.jsonl`（過 8 MiB 改名 `log.1.jsonl`；指令只留前 512 字、先遮金鑰）。
- 預設暫存夾：`~/aos/scratch/`、`/tmp/`、`$TMPDIR/`；預設 repo：`~/repo/` 底下。`~` 是 `$HOME`，沒有就用 hook 的 `transcript_path` 裡的家目錄。
- hook 自己的上限 1.8 秒；stdin 過 8 MiB 放行。壞掉的那行 verdict 是 `error`。
- deny 印成 Claude Code 的 JSON（`permissionDecision: deny` 加給模型的一句），退 0。
