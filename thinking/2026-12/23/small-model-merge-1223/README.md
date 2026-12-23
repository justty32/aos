small-model-merge-1223：Duet 的八份小模型補丁全併進 main 了，一份一個 commit；沒有一份動到現有的成本、上限、帳本；真的 1.5B 小模型這邊沒試。

← [2026-12-23](../README.md)

補丁與量測的原文在 hub 私有 repo 的 `duet/reports/2026-12-23/small-model-v2/`（README、DETAILS）。

## 併了什麼

| 份 | commit | 一句話 |
|---|---|---|
| 1 | `18a8c82c0` | `goal set` 把目標全文放進 `goal_done` 的說明 |
| 2 | `67796be6a` | `goal set --check`：檢查退 0 才標完成；`goal done --force` 跳過 |
| 3 | `4774dbfec` | 還沒用過別的工具就叫 `goal_done`，退回一次（`SEND_BACKS = 1`） |
| 4 | `ec9a1aa3c` | 直接對端點的 llm 多 `--tell-cwd`，預設關 |
| 5 | `b8dbd2521` | `[mail]` 那行改寫工具名 `mail_show`、`mail_send` |
| 6 | `fa148e046` | `--response-format`、`--tool-choice` |
| 7 | `77429ca6a` | 新的 llm 程式 `openai-step` |
| 8 | `48c5ea1e2` | 接模型的說明加「本機小模型」一段 |

## 比 Duet 的原文多改的

- 第 1 份：fork 只拿掉 `goal set` 寫的那句說明；別人自己的 `goal_done` 用 `--desc` 給的字留著（原本會一起丟）。`p-fork.sh` 加一項。
- 第 2 份：`goal_set` 的說明太長，折行。
- 第 5 份：`mail_gate` 檔頭的註解跟著改；少一行空行。

## 成本與上限

照他 12-23「現有的成本、上限那些東西，我都還沒仔細看過，我必須多想想」逐份看過，沒有一份要留下。會碰到邊的，都是新的或預設關的：

- `openai-step` 自己的預設（一次 400 token、一輪 14 次工具）只管它自己；`openai-text` 仍不設上限。
- `--tell-cwd` 開了每次多約 40 token，預設關。
- 第 3 份：每個目標最多多一次模型呼叫。

## 試過

- 每份 commit 各跑蓋到它的測試，全過（數字在各 commit 的訊息）。八份都進 main 後，在 main 的複本上再跑蓋到的測試檔，全過。
- 真的 haiku eca（暫存樹，6 輪）：`[mail]` 寫短名，它都叫對 `mcp__aos__mail_show`、`mcp__aos__mail_send`，參數也對；兩封一起來時 `<n>` 自己填對；不用回的信沒回。`--check` 沒過時，它讀到缺什麼、補好、再叫一次就過。eca 沒有被「還沒用過工具」那句退回。

## 沒試

- 真的小模型配 `openai-step`（分數是 Duet 量的，只有一個模型、一種伺服器）；luna；codex、pi、agy 的 eca 看到新的 `[mail]` 行。
- 全套測試；`fit` 的 `tree-agent-goal`（不能單獨跑）。

## 知道但沒動

- 藍圖的 `goal=` 還帶不了 `--check`。
- `compact_auto` 檔頭註解列的直接 llm 少了 `openai-step`；程式本身走 `agentcompact.py`，沒錯。
- `openai-step` 一輪問模型兩次而第二次失敗時，第一次的用量不會回報。這是用量帳，留給他想完成本那塊再定。
- `scratch down` 在活樹有 eca 自己結束時會誤報「少了行程」。
