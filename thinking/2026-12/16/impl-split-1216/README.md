這份是 12-16 把規範裡「實作自己的事」分出去的工作筆記：std-impl 併進規範樹、各領域的 impl.md、什麼搬了搬去哪、邊界上自己定的，加上同一趟補的 webchat 四條與 Windows 的 net。

# impl-split-1216：規範與實作分開

← [12-16](../README.md)

依據：使用者 12-16「其實std-impl不用獨立出來…std-impl其實就直接納入，變成impl/std.md這樣就好(或std/)。除此之外spec裡面很多與實作相關的，其實應該弄成impl.md或impl/」，選項框「各領域的 impl」「別人可以不同的就搬」（經協調者轉述）。只改 `proto9/spec-new` 與 `proto9/spec-zh`，兩棵同改；沒動程式、沒 commit。兩支檢查都 ok。

## 規矩寫在哪

新檔 `spec/structure-impl.md`（中文同名），四節：

- **Spec and implementation／規範與實作**：四塊只放每個實作都要做得一樣的（叫得到什麼、回來什麼、東西怎麼擺）。判法一句：別的實作這裡不一樣，每個呼叫還答得一樣嗎？是就搬。列了搬的四種（裡面怎麼決定、用哪些工具、只是調整用的預設、其他自己選的）與留的幾種。
- **Implementation files／實作檔**：`impl.md`（大了是 `impl/`）；各節標題跟細項一樣對那一條的標題；列在「夾裡有什麼」最後、自己一組「實作」；`impl` 這個名字只給它用（樹頂的 aos規範/impl 是例外）。
- **When a heading moves／標題搬走時**：整條搬走，原地留標題加一句指路；搬一部分，原地不另留；細項某一節搬空就拿掉。
- **impl/std**：標準實作裡好幾個領域共用的選擇；kernel 裡面怎麼判斷是自由的，這只是我們提供的一份。

跟著改：`structure.md`（檔名表多 `impl.md` 一列、`impl` 保留、最大的樣子多一行）、`writing.md`「作業系統」（實作用哪個工具放實作檔；例子拿掉 tmux）、`main.md`（四塊都不放的那一句）、`spec/readme.md`。`spec/.exec` 沒改：`impl.md` 與 `impl/` 它本來就收，兩棵樹都驗過。

## std-impl 併進來

| 原本 | 現在 |
|---|---|
| `proto9/std-impl/readme.md` | `spec-new/impl/std/readme.md`（改寫成 impl 的子領域 std） |
| `std-impl/limit/readme.md`、`main.md`、`ways.md` | `spec-new/impl/std/limit/` 同名三檔，內容照舊；readme 拿掉 llm.md 那一列、加一句指到 llm kernel |
| `std-impl/limit/llm.md` | `spec-new/llm/kernel/impl.md`（標題照舊，開頭改成實作檔的樣子） |

中文 `std-impl-zh` 一樣併進 `spec-zh`。兩個舊夾已從工作樹刪掉（沒動 index）。`impl/readme.md`、`llm/kernel/readme.md`、樹頂 readme 各加一列。llm kernel 主線照舊不提上限。

## 各領域搬了什麼

| 領域 | 新檔 | 搬過去的 | 原地 |
|---|---|---|---|
| proc/ns | `impl.md` | 各組件在各系統上靠什麼（bwrap、namespace、cgroup v2 與 systemd、AppContainer、job object）；Linux 上「看不到」的實際樣子；巢狀 mem／cpu 在 systemd 下的實況與遮 `/run/user/<uid>` | 細項改成三種「看不到」的樣子都算、不點名工具；巢狀那條只留「看系統與實作的做法」 |
| agent/eca | `impl.md` | 畫面是 tmux（自己一台伺服器、`tmux -L xxx attach`、怎麼算還在、close 收整台）；`--wait` 600 秒；CLI 轉接上限 10800 秒；Claude Code 的 `claude -p --output-format json`、`"result"`、`usage.iterations`；eca-llm 的 `--fresh` | readme 與各條改成「一個一直開著、人接得上的終端機」；要接上寫 `open -a`；秒數寫「有預設」 |
| agent/eca/claude | `impl.md` | 七個檔「細項」裡的旗標、設定鍵、env、hook 事件名（`--settings`、`--append-system-prompt`、`--system-prompt-snapshot off`、`autoMemory*`、`--plugin-dir`、`PreToolUse`、`SessionStart` 等對應、`/compact`、`PostCompact`、紀錄位置、`crossSessionInbound`、`teammateMode`、`CLAUDE_CODE_DISABLE_CRON`、`--allow-account-switch`、`claude -p` 不等 hook） | main、memory、skills、hook、keep 的「細項」整段搬空拿掉；session、compact 留行為那幾條 |
| agent/eca/eca-a2a | `impl.md` | 「投到了」的 T 預設 30 秒 | 寫「T 有預設」 |
| agent | `impl.md` | 問模型一次預設 300 秒、`ask` 預設 600 秒 | 寫「有預設」 |
| base/hook | `impl.md` | hook 逾時預設 60 秒（兩處） | 寫「有預設」；agent/source 那句跟著改 |
| base/iface/check | `impl.md` | T 預設 3 秒 | 寫「有預設」 |
| llm/kernel | `impl.md` | 來自 std-impl 的上限那一份 | 主線沒動 |

沒有整條規矩搬走，所以沒有「標題加一句指路」的地方；搬空的都是細項的節，那一條的標題還在主線或支線。舊標題一個都沒改名。

## 邊界上自己定的

- **預設的秒數搬、其他預設留**。時間上限的預設（60、3、300、600、10800、30 秒）算調整用的，搬；「清單預設列最後 20 則」「預設不寫 log」「自動記憶預設關」這種會改變呼叫回什麼的留著。結果 base/hook、base/iface/check、agent、eca-a2a 四個 impl.md 都只有一兩行；嫌碎可以併回。
- **屬於檔怎麼擺的上限留著**：log 1 MiB 截成 64 KiB、steps 事件檔 4 MiB、usage.jsonl 1 MiB、`X log` 印 20 行。讀檔的人要靠它。
- **kernel kill 等 5 秒留著**：原文不是寫成預設，別處（agent、llm kernel、mail）也引它。
- **eca 不再說自己要 tmux**：規範只要「開著、接得上的終端機」，tmux 全進 impl.md。`writing.md` 原本拿 tmux 當「少了它做不成」的例子，一起拿掉。
- **eca/claude 還是點名 Claude Code**：這個擴充本身就是替它做的，名字、它讀的檔（`CLAUDE.md`、`.claude/`）、事件 JSON 裡的值留在規範；旗標與設定鍵才搬。
- **各系統看到的不一樣留在細項**：`/dev`、`/proc` 在 rest 各值下是什麼、Windows 的 net，是叫的人看得到的，沒搬。
- **base/cmd 整份沒動**：它是出廠的 `aos` 指令的規範（含 sub-zsh），別人可以另做一支，但這份寫的是看得到的行為。要搬就是整夾的事，留給使用者定。
- **readme 裡「實作在夾外，是 agent-1207 的…」那幾行、出廠的東西（自動壓的 hook、`mail_notify`、工具夾）沒搬**：前者只是指路，後者在規範裡是當擺法寫的。
- **只寫「這是實作」的句子留著**（「怎麼存是實作」）：它說的是哪裡沒定，本來就該在規範。proc/kernel、webchat、wca、mail、timer、goal 幾乎都是這種，所以沒有東西可搬、沒開 impl.md。

## 同一趟補的（使用者 12-16 另外裁的）

webchat（程式那邊另一隻在跟）：

- 停時：話還沒送進頁面的回 1，送進去了的才按停、回 3（main-queue「When W stops」拆成兩條）。
- `queue` 的「已經幾秒」從 W 收到呼叫算起，在送的也一樣。
- 頁面斷線時已經排著的 send 繼續排；接回來就送，`-t` 到了回 1（「Queue」多一條）。
- `W webchat send help` 答 help、不送話；要送 `help` 這個字走 stdin 或寫在 `--` 後面（main-detail「The message」；main-send.md 只剩 60 多 byte 的空間，所以放細項）。

proc/ns 的 net（comp-wsl 轉述）：Windows 上 `"net": "off"` 留著本機的連線（指標檔的請求與叫 proc 停都要走本機 TCP），所以本機別的服務也連得到，只切掉這台機器以外的。「別人開的埠連不到」改成只在 unix 上講；原本「留不了位址就不起」那句拿掉。

## 還要別人接的

- `wf/HANDOFF.md` 還寫著 `proto9/std-impl`。
- agent-1207 程式註解裡的「memory.md details」「compact.md details」這類出處，現在對到 eca/claude 的 `impl.md`。
- base/call「動作字不是一級」跟 webchat `send help` 並存：前者說動作字不必收 help、它自己的規範寫了要收的除外，後者正是寫了要收的那種。
- 現有檔是照關鍵字掃（工具名、旗標、預設、秒數、「實作」）再逐條看的，沒有逐字重讀全部 130 個檔，漏網的碰到再搬。
