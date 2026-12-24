eca 畫面的護欄：Claude Code 的 PreToolUse hook，在 Bash 指令跑之前擋三種失手。

# lib/agent/eca/guard

← [lib](../../../README.md)｜規範：[guard.md](../../../../spec/agent/eca/guard.md)，做法 [impl/guard.md](../../../../spec/agent/eca/impl/guard.md)

## 入口

- `eca-guard-hook`：`eca-guard-hook X [--mode off|log|block]`，hook 的 JSON 在 stdin。`matcher "Bash"`，指令是 `test -e X/eca/guard/mode && exec eca-guard-hook X || :`：沒有 mode 檔時連 Python 都不起。畫面：`ecaa2a.guard_hooks` 掛進畫面的兩種 settings 檔，接在 steps 那組後面。不在畫面的一輪（eca-llm 起 `claude -p`）：那次起動時 mode 是 log 或 block 才掛，帶 claude 掛進 `X/eca/claude/settings-llm.json`，不帶 claude 給一個只有護欄的暫時 settings 檔。codex／pi／agy、llm 那行自己帶 `--settings`、或 block 時帶 `--env` 就掛不上：mode block 不起 CLI、log 在 X/log 記一行 warning（畫面也一樣）；agent 沒帶 llm-self、一輪要在沒有 `AOS_AGENT_SELF` 的情況下叫 eca-llm claude 時也掛不上，由 agent 照 mode 擋或記（`selfless`，不分 CLI）。不是人打的。

## 模組

- `ecaguardstart.py`：護欄怎麼掛到 Claude Code 的一次起動：hook 那一組、起動時讀到的 mode、掛不上時怎麼辦（`offscreen` 給 eca-llm，`unattached` 給畫面，`selfless` 給 agent：llm 呼叫沒帶 `AOS_AGENT_SELF` 時）。
- `ecaguardrules.py`：`conf.json` 的讀法、規矩名、哪幾條關了。
- `ecaguard.py`：判一條 Bash 指令（用 `steps/ecastepsrun.bash` 讀），三條規矩各說 allow、deny、unsure 或 note，附理由。
- `ecaguardscan.py`：`ecaguard.py` 的小幫手：先換掉 `$HOME`、`env -C` 的夾、git 的 `--work-tree`／`--git-dir`、括號與 `$( )` 的巢狀、規矩一三的字表。什麼都不跑。

## 這夾自己的做法

- **三條規矩**（只判 Bash，別的工具與事件一律放行、不記）：`no-destroy-outside-scratch`（`rm -r`、`find -delete`、`git reset --hard`、`git clean -f` 之類的，目標在暫存夾外）、`no-heredoc-into-repo`（`cat`／`echo`／`printf`／`tee` 等把內容寫進 repo 的檔，該用 Write 工具）、`no-bare-ls`（裸的 `ls` 在 `$( )`、管線左邊等處；單獨一條只記 note）。
- **暫存夾與 repo**：預設暫存夾 `~/aos/scratch/`、`/tmp/`、`$TMPDIR/`，repo 是 `~/repo/` 底下；`X/eca/guard/conf.json` 寫 `{"scratch": […], "repos": […]}` 就換掉那張清單（讀不懂用預設，log 那行多 `conf_error`）。
- **關掉一條**：同一檔寫 `{"rules": {"no-bare-ls": false}}`，那條不擋不記。寫錯整檔當壞的，三條全開。
- **mode**：`--mode` 優先，否則 `X/eca/guard/mode` 的第一個字；沒這檔、不是一般檔、或不是這三個字都是 `off`。`off` 什麼都不做；`log` 照判不擋，判到的（deny、unsure、note）寫一行進 `X/eca/guard/log.jsonl`（指令只留前 512 字、先遮金鑰；過 8 MiB 改名 `log.1.jsonl`）；`block` 一樣記，deny 照 `DENY_STYLE`（預設 `json`：stdout 印 `permissionDecision: deny` 與給模型的一句英文、退 0）擋下。改 mode 檔下一次 Bash 就生效；settings 是開畫面時寫的。
- **`$TMPDIR` 與連結**：`$TMPDIR` 沒設時當 `''`（像 bash；`rm -rf $TMPDIR/*` 是 deny），設了換成它的值再折 `..`。文字上在暫存夾底下的目標再 `realpath`（暫存夾自己也解）：經連結落到暫存夾外就照實際位置判；`rm`／`find` 的目標沒尾端 `/` 時最後一個名字不跟（刪連結本身可）。
- **unsure 現在一律放行**（記一行）。
- **自己壞了就放行**：輸入讀不懂、太大（stdin 過 8 MiB）、任何例外、超過 1.8 秒，都退 0、記一行 `verdict: "error"`。讀資料夾的那段沒在動時，規矩一、二判 unsure，理由 `folder tracking not active`。
- **擋不到的**：寫進腳本檔再跑、變數組出來的指令、`cp`／`mv`／`sed -i` 等改 repo、Write／Edit 工具（那是對的做法）。
