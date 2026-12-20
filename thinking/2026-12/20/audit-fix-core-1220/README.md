audit-fix-core-1220：top.md 第 6、27、7、26、5、15、23 項已修並交；21 除 timer 名與來源端 tools get 外已交；22 由 updatable-1220 做；本線 harness 還沒登記進 test/run。

# audit-fix-core-1220

來源：[alt-audit-1220/top.md](../alt-audit-1220/top.md) 第 6、27、26、7、5、22、15、21、23 項。每項先在 scratch 重現（只疊本線的檔），再修，各加一個 `proto9/test/base/` 的 harness。

## 各項

| 項 | 狀態 | 測試 |
|---|---|---|
| 6、27 kill‖start | 已交 | `base/kernel-race.sh` |
| 7 前半 kill 途中 kernel 停 | 已交 | 同上 |
| 26 前半 wake_all 中被停 | 已交（kernlib 與 kernel 主程式那一行） | 同上 (d) |
| 21 help 當名字 | kernel 已交（id 不能是 help）；hook、agent tools、llm preset 已交（`-- help`）；timer 名（misc 的檔）、來源端 `S agent tools get`（agent-src 有別線未交的改動）沒動 | 同上；`base/hook-robust.sh`、`base/agent-cli.sh` |
| 7 後半 hooks 檔讀不了 | 已交：proc 不啟動、點名那檔、不動它 | `base/hook-robust.sh` |
| 26 後半 被殺的 agent 的擋路 hook | 已交：agent 開始停就收掉擋路 hook 的程序群 | 同上 |
| 15 ext add 失敗留半套 | 已交（kernel、attention） | `base/agent-cli.sh` |
| 23 ask -t nan/inf、mail send 124–127 | 已交 | 同上 |

## 測試怎麼跑

本線四個 harness（`base/kernel-race.sh`、`base/hook-robust.sh`、`base/agent-cli.sh`、`base/agent-save.sh`）還沒登記進 `proto9/test/run`：那檔與 `test/README.md` 有別線未交的改動。驗時登記在 scratch 複本的 `run` 裡跑全套：2026 過、0 不過（四個都登記）。
| 5 收下未進回合的訊息 kill -9 後遺失 | 已交：save.json 多存 inbox | `base/agent-save.sh` |
| 22 壞掉的存檔 | 沒做：save.json 這條 updatable-1220 已在做（規範 restart.md 那條與它的 follow-more.sh 第 9 項，未交）；timer 名單、webchat sessions.json、attention state.json 是 misc 的檔 | — |

kernel 主程式與 agentsave.py 工作樹裡有 updatable-1220 未交的改動：本線交的是「HEAD 加本線那幾行」，交完把工作樹放回「別線改動加本線那幾行」。
