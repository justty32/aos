這份是 12-16 把 spec-new／spec-zh 的檔重新擺的工作筆記：收夾的規矩怎麼改、哪些檔搬了、哪些沒動、還要問使用者的。

# spec-fold-1216：規範的檔收成夾

← [12-16](../README.md)

兩棵樹（`proto9/spec-new` 英文正本、`proto9/spec-zh` 中文）搬法一樣，都用 `git mv`，沒有 commit。

## 使用者的裁定（12-16，前後四次，以最後一次為準）

1. 一開始：`<名>.md` 一有拆出來的檔就變夾；`base/cmd*` 變 `base/cmd/`；`main` 有 `main-*` 就收成 `main/`（沒有 readme，入口是上一層的 readme）。
2. 接著：既然拆的檔都在夾裡，連字號不再代表「拆出來的」，`as<名>.md` 改回 `as-<名>.md`。
3. 接著：只有 `-detail` 不算，不用變夾。
4. 最後（蓋掉 1、3 的硬規定）：「各隨所好」。拆出來的 `<名>-*` 可以放同一層，多了才收成夾，「超過五個」留著當建議。`base/cmd/` 照做（他明講要）。`main/` 只在拆的檔多的地方留。別的 `<名>-*` 不多就不動。`as-<名>.md` 改名照做。

## 搬了什麼

| 組 | 原來 | 現在 |
|---|---|---|
| cmd | `base/cmd.md` | `base/cmd/main.md` |
| cmd | `base/cmd-detail.md` | `base/cmd/main-detail.md` |
| cmd | `base/cmd-req.md` | `base/cmd/req.md` |
| cmd | `base/cmd-shell.md` | `base/cmd/shell.md` |
| cmd | （新檔） | `base/cmd/readme.md` |
| agent 主線 | `agent/main.md` | `agent/main/main.md` |
| agent 主線 | `agent/main-ctl.md`、`main-llm.md`、`main-restart.md` | `agent/main/ctl.md`、`llm.md`、`restart.md` |
| agent 主線 | `agent/main-detail.md` | `agent/main/detail.md` |
| mail 主線 | `agent/mail/main.md` | `agent/mail/main/main.md` |
| mail 主線 | `agent/mail/main-send.md`、`main-event.md` | `agent/mail/main/send.md`、`event.md` |
| mail 主線 | `agent/mail/main-detail.md` | `agent/mail/main/detail.md` |
| as | `agent/eca/aseca.md` | `agent/eca/as-eca.md` |
| as | `agent/wca/aswca.md` | `agent/wca/as-wca.md` |
| as | `proc/kernel/askernel.md` | `proc/kernel/as-kernel.md` |

`main/` 只收了兩處，理由是 `main-*` 有三個以上：agent（四個）、agent/mail（三個）。

## 沒動的

- `main-*` 只有一兩個的留在原地：base（`main-detail`、`main-metatable`）、proc/kernel（`main-detail`、`main-restart`）、agent/eca（`main-screen`）、agent/wca（`main-session`），與只有 `main-detail.md` 的九夾（agent/compact、agent/timer、base/ext、base/home、base/hook、base/iface、base/req、llm/kernel、proc）。
- `agent/hook.md` 與 `agent/hook-tool.md`：只拆出一個，留在同一層。

## 跟著改的字

- `spec/structure.md`「什麼時候變成夾」：改成拆的檔可以放旁邊、多了才收（建議超過五個）；加一張表寫收成夾後的檔名（支線夾是 `main.md`、`main-detail.md`、`<字>.md`；`main/` 是 `main.md`、`detail.md`、`<字>.md`、`<字>-detail.md`）；`main/` 沒有 readme、它的檔列在上一層的「夾裡有什麼」；檔名表寫支線名字可以帶連字號；最大的樣子那張圖加 `main/`。
- `base/ext/as.md`「能被帶上的領域要寫自己被帶上時怎樣」：檔名從 `as<名>.md`（不帶連字號）改成 `as-<名>.md`，例子跟著改。
- `base/readme.md` 的 cmd 四列併成一列指到 `cmd/readme.md`；`agent/index.md`、`agent/mail/readme.md`、`agent/eca/readme.md`、`agent/wca/readme.md`、`proc/kernel/readme.md` 的表跟著新檔名。
- `base/cmd/` 四個檔的回上一層連結改指 `cmd/readme.md`；第一句與內文提到的 `cmd.md`、`cmd-req.md`、`cmd-shell.md` 改成新名；`cmd/main.md` 裡「base 的主線（main.md、main-metatable.md）」加「上一層的」。
- `agent/ext.md`、`agent/main/restart.md` 內文的「askernel」改成「as-kernel」（那條支線本來就叫 as-kernel）。
- 樹外：`proto9/experiments/agent-1207/README.md` 第 69 行的 `eca/aseca.md`、`wca/aswca.md` 改成新名。

## 檢查

- 標題：兩棵樹各 990 個原樣都在，只多 `cmd/readme.md` 的兩個（中文 `# cmd：aos 指令`、`## 夾裡有什麼`；英文 `# cmd: the aos command`、`## Contents`）。沒有標題帶著舊檔名。
- 連結：兩棵樹各 318 個、0 壞。
- 兩棵樹的檔一樣，各 116 個。大小都在上限內（英文 `spec/structure.md` 7997 位元組，貼著 8 KB）。

## 樹外還指著舊名的（沒改）

- `proto9/iface/other/aos-cmd/README.md` 第 1 行：「已搬到 proto9/spec-new/base/cmd.md」。iface 凍結，沒碰。
- `proto9/iface/kernel/as-kernel.md` 第 1 行：「已搬到 proto9/spec-new/proc/kernel/askernel.md」。同上。
- `proto9/experiments/agent-1207` 的程式註解：`agentwca.py`、`agentext.py`、`agenteca.py`、`agentscreen.py` 寫 `aos-spec/agent/eca/aseca`、`aos-spec/agent/wca/aswca`、`askernel`。是程式，沒碰。
- `wf/progress.json` 第 269 行：「新名字待審：cmd-shell、proc／kernel 的支線檔名」。是進度，沒碰。

## 要問使用者的

1. 支線夾裡的細項叫 `main-detail.md`（`cmd/` 照他說的），`main/` 裡的細項叫 `detail.md`，兩種夾不一樣。要不要統一？建議不動：兩邊都是他明講的，structure.md 已經用一張表寫清楚。
2. `main/` 收的門檻我取「`main-*` 三個以上」，所以只有 agent 與 agent/mail。base 與 proc/kernel 各有兩個（一個細項、一個拆檔），要不要也收？建議不收。
3. iface 那兩行「已搬到…」與 agent-1207 的程式註解還寫舊名，要不要改？建議改：註解那幾處下次動到那些檔時順手改，iface 兩行現在就能改（只是指路的字）。

## 使用者裁定（12-16 下午）

- 細項檔名不統一：`cmd/main-detail.md` 與 `main/detail.md` 都留。
- `main/` 門檻維持三個以上：base、proc/kernel 不收。
- 樹外舊名：`proto9/iface` 凍結不改；agent-1207 程式註解下次動到時順手改。
