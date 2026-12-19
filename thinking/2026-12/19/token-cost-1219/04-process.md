流程上的固定開銷：被派出去的 agent 每次照規矩手做的步驟、自己寫的一次性腳本、已經有的工具用了多少（線 token-cost-1219）。

# 04 流程開銷

← [README](README.md)

樣本：12-15 到 12-19 的 124 個子 agent。腳本 `scratchpad/token-cost/c5/an.py`，一次性腳本清單 `c5/scripts.json`。用正規式比對指令字，大的幾列會多算，當上限看。

## 每次都手做的步驟

| 步驟 | 幾個 agent 做過 | 呼叫次數 | 吐回字數 | 其中自己寫腳本做的 agent |
|---|---|---|---|---|
| 裝進暫存 home | 55 | 207 | 42 萬 | 36 |
| pgrep 前後對 | 51 | 242 | 49 萬 | 21 |
| 收自己記下的 pid | 43 | 122 | 15 萬 | 26 |
| aos-boot／shutdown | 40 | 134 | 17 萬 | 31 |
| 開暫存夾 | 43 | 72 | 10 萬 | 36 |
| git archive 抄複本 | 23 | 43 | 4 萬 | 16 |
| 清掉 AOS_* 的包裝 | 18 | 48 | 6 萬 | 16 |
| 規範檢查器（含中英對比） | 53 | 198 | 27 萬 | 35 |
| 大小規矩檢查（wc，上限） | 119 | 1,042 | 237 萬 | 74 |
| commit-request | 24 | 159 | 46 萬 | 22 |
| 寫 commit 訊息檔 | 19 | 46 | 6 萬 | 18 |
| 跑測試（fixtures） | 15 | 109 | 16 萬 | 12 |
| decl-same、cmds-same | 7 | 35 | 3 萬 | 7 |

- 「暫存樹起、驗、收」這一套是 user.md 被派出去的 agent 第 2～4、7 條規定的，40～55 個 agent 各自從頭做一遍。
- 換成背著走的花費（見 [02](02-context.md)）：測試 3%、commit-request 3%、pgrep 2%、裝與起 1%，合起來約一成。不是最大頭，但每件工作都付一次，而且做錯了要重來。

## 自己寫的一次性腳本

274 支，連同包著它的指令約 86 萬字。

| 用途 | 支數 |
|---|---|
| 裝、抄、archive | 75 |
| 測試、fixture | 38 |
| 清環境變數 | 28 |
| 規範、比對 | 26 |
| 起停行程 | 26 |
| 讀寫 json | 23 |
| 假 llm、假 server | 13 |
| 大小檢查 | 7 |
| 其他 | 38 |

## 已經有的工具用了多少

| 工具 | 呼叫 | agent |
|---|---|---|
| wf/tools/commit-request（含 commit_queue） | 116＋55 | 24 |
| proto9/tool/speccheck | 88 | 26 |
| aos decl --check | 72 | 14 |
| decl-same、cmds-same（只在暫存複本，不在 repo） | 32、31 | 7 |
| proto9/tool/p9ft | 29 | 15 |
| wf/tools/compact_reload.sh | 24 | 6 |
| scratch-sweep | 17 | 4 |
| hand-in | 15 | 5 |
| repo-check | 14 | 4 |
| waiting-reinstall | 7 | 5 |
| aos-blueprint | 6 | 4 |
| tree-check、aos-clean、tabledb 等 | 1～2 | 1～2 |

沒有工具、全靠手做的：暫存環境一鍵起與收（含記 pid）、大小規矩一次檢查改到的檔、中英規範成對檢查、一次跑完全部 fixture、commit 訊息的樣板。

## 任務書

124 份任務書合計 35 萬字，中位 2.1 千字；三份以上逐行相同的只有約 1%。重複的規矩都在 user.md，任務書本身大多是各自的內容。
