# `knowledge/aos/definition.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/definition.md`，跟到正本 commit `10a3456ec`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/definition.md#/…` 對的就是它。改請改正本，再照 [README](../README.md) 的做法跟上這份。

---

**`#/What is in a definition folder`**

# 定義夾裡有什麼

定義是一個資料夾，說明一個 agent 是什麼（它的原始碼）。它的 `interfaces.json` 指出其他檔案在哪裡，所以別的定義可以把它們取不同的名字。下面是兩個內建範本 `agent-fsm` 和 `eca-claude` 裡的名字（用 `agent_def` 複製一份）。

- 兩個範本都有的檔案：`aos/definition.md#/Files in both templates`。
- 只有其中一個有的檔案：`aos/definition.md#/Files only one template has`。
- 哪些檔案你在自己的 stack 裡有自己的一份：`aos/definition.md#/Your own copy (overlay)`。
- 兩種身體差在哪裡：`aos/body.md`。

**`#/Files in both templates`**

# 兩個範本都有的檔案

- `interfaces.json`：其他檔案在哪裡（鍵 `tools`、`llm`、`llm_keys`、`history`、`system`，以及 `aos-agent` 底下的 `entry` 或 `screen`；最上層的 `hookeds` 和 `hooks`）。aos-agent 只讀這個來找它們。
- `_entry`：直接執行這個資料夾時跑的東西。
- `loop.json`：loop：每一拍跑什麼、拍與拍之間的停頓（`interval_ms`），以及 `on_start`／`on_stop`（它們觸發 `after_start`／`after_stop` hook）。
- `tools.json`：工具：列在 `"$override"` 裡的工具包，加上幾個 cell（`aos/packs.md`）。
- `llm.json`：腦的設定，像 `{"model": "sonnet"}`；interfaces.json 裡的 `llm_keys` 說哪些鍵算數。
- `system.txt`：系統文字。在 eca-claude 和 eca-pi 裡是兩小段（aos 是什麼、知識庫在哪裡），加在 CLI 自己的系統提示之後。
- `hookeds.json`：掛了哪些 hook（由 `interfaces.json` 最上層的清單 `"hookeds"` 指名；那裡的 `"hooks"` 指名 hook 點宣告，只供閱讀）。兩個都有 `timer`（on_clock 每 5 分鐘，什麼都不做）、`mail_notify`（on_clock 每分鐘：有新信來時發一則訊息；`aos/mailbox.md#/Hearing about new letters`）、`brain_notify`（brain_failed：把 BLOCKED 信送到 `AOS_NOTIFY_BOX`）和 `context_wrap`（on_clock：context 夠滿時 /compact；`aos/me/compact.md`）；eca 還有 `screen_linger_start`／`screen_linger_stop`（`aos/cli/eca.md#/Delayed screen closure`）。
- `_metainfo.json`（摘要、花費）和 `README.md`：給人看和給檢查用。
- `.env`（選用；範本裡沒有）：agent 啟動時從定義夾讀。它不會蓋掉已經設定的名字（PATH、AOS_*），除非是用 `aos-agent ctl add --dotenv-override` 加的；例如 `PATH=${HOME}/repo/aos/wf/tools:${PATH}`。

**`#/Files only one template has`**

# 只有一個範本有的檔案

只有 agent-fsm：

- `body.json`：身體，`aos-loop loop.json`。
- `fsm.json`：四個 cell：`idle`（從佇列拿信）、`think`（問腦）、`wait`（等它的回覆）、`act`（執行工具呼叫）。每個 cell 的 `argv` 把它的程式寫成 `{"$env": "AOS_HOME", "$path": "/lib/aos/apps/agent_fsm/idle.py"}`。
- cell 的程式不在定義裡：它們放在 `$AOS_HOME/lib/aos/apps/agent_fsm/`，所有 agent-fsm 共用一份（範本、agent.py 裡的 `fsm=std.fsm()`、start-api 起手包的 `ann` 都指向那裡；範本只是拿來複製的）。`idle.py`、`brain.py`、`wait.py`、`act.py`、`llm_settings.py`：那些 cell 的程式；`atomic_file.py`：idle 和 wait 共用的原子寫檔；`cell_common.py`：brain 和 act 共用的開頭幾步（讀對話歷史、選工具登記表）；`compact.py`：`/compact` 信怎麼處理，含 `before_compact`／`after_compact` hook 的規則，以及 `/clear` 信怎麼清空對話歷史（`aos/me/compact.md`）；`slash.py`：`/status`、`/usage` 和 `/exit` 信的回答；`hooks.json`：cell 會觸發的 hook 點（`interfaces.json` 的 `hooks` 指向它）。
- `subagents.json`：`max_subagents`，你同時最多能有幾個子 agent（工具 `subagent`）。
- 定義也可以改帶自己的一份：把那九個檔複製進去，每個 cell 的 `argv` 寫 `["python3", "idle.py"]`（相對於定義的名字），`interfaces.json` 的 `hooks` 寫 `"hooks.json"`。它的那幾份從此不跟著 `$AOS_HOME` 走；它們仍從 `$AOS_HOME/lib` import `aos.*`。

只有 eca-claude（以及 eca-pi，一樣但少最後兩項）：

- `cli.json`：由哪個外部 CLI 跑你的回合（`kind` claude、codex 或 pi）、它的旗標，以及 `timeout_ms`（0 = 不限時）。aos 自己會加一些旗標；把其中一個寫進 `flags` 或 `print_flags` 是 `CfgBad`（codex：`--skip-git-repo-check`、`--json`、`-o`、`--output-last-message`；claude：`-p`、`--print`、`--output-format`、`--session-id`、`--resume`、`-r`、`--continue`、`-c`、`--settings`；pi：`aos/cli/eca.md#/The pi body (kind pi)`）。
- `screen/`：人用 `aos-agent open` 打開的終端機畫面。
- `compact_hook`：Claude Code 自己包在壓縮前後的 hook，觸發 aos 的 `before_compact`／`after_compact`。
- `tools_sub.json`：claude CLI 用它的 Agent 工具啟動的幫手所拿到的 aos 工具（唯讀：peek_clock、peek_now_time、math、唯讀的 json 工具、index_view）。

**`#/Your own copy (overlay)`**

# 你自己的一份（overlay）

有些檔案在你的 stack 裡有一份同名的。有的話，它會疊在定義的那份上面使用。定義本身永遠不變。

| 檔案 | 你那份放的是 | 用什麼改 |
|---|---|---|
| `tools.json` | 只放差異（拿掉的工具 = null） | `self_tools` |
| `llm.json` | 只放你改過的鍵 | `self_llm` |
| `system.txt` | 整篇文字；取代定義的那份 | `self_system` |
| `hookeds.json` | 依名字列的 hook（null = 關掉） | `self_hook` |
| `subagents.json` | 只放改過的鍵 | 人 |

`reset` 會刪掉你那份，讓定義的那份重新算數。`history.jsonl` 只存在你的 stack 裡。其他檔案（`interfaces.json`、`loop.json`、`fsm.json`、`cli.json` ...）沒有你的一份：要改它們，用 `agent_def` 做一個新的定義。
