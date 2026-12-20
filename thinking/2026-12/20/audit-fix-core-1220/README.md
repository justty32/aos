audit-fix-core-1220：top.md 第 6、27、7、26、5、15、23 項已修並交；21 除 timer 名與來源端 tools get 外已交；22 由 updatable-1220 做；本線四個 harness 已登記進 test/run。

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

## 測試

本線四個 harness（`base/kernel-race.sh`、`base/hook-robust.sh`、`base/agent-cli.sh`、`base/agent-save.sh`）已登記進 `proto9/test/run`；交前全套 2026 過、0 不過。
