audit-fix-core-1220：kernel 的 kill‖start 競態、kill 途中停下、proc id 不叫 help、hooks 檔讀不了與被殺 agent 的 hook、ext add 失敗留半套、ask -t／mail send 的碼、llm preset 的 -- help 已修；第 5 項與 kernel 主程式一行待別線交了再交（進行中）。

# audit-fix-core-1220

來源：[alt-audit-1220/top.md](../alt-audit-1220/top.md) 第 6、27、26、7、5、22、15、21、23 項。每項先在 scratch 重現（只疊本線的檔），再修，各加一個 `proto9/test/base/` 的 harness。

## 各項

| 項 | 狀態 | 測試 |
|---|---|---|
| 6、27 kill‖start | 已交 | `base/kernel-race.sh` |
| 7 前半 kill 途中 kernel 停 | 已交 | 同上 |
| 26 前半 wake_all 中被停 | kernlib 已交；`lib/proc/kernel/kernel` 那一行（`k.wake_all(top.done)`）在工作樹，該檔有 updatable-1220 未交的改動，隨它一起交 | 同上 (d)，要那一行 |
| 21 help 當名字 | kernel 已交（id 不能是 help）；hook、agent tools、llm preset 已交（`-- help`）；timer 名（misc 的檔）、來源端 `S agent tools get`（agent-src 有別線未交的改動）沒動 | 同上；`base/hook-robust.sh`、`base/agent-cli.sh` |
| 7 後半 hooks 檔讀不了 | 已交：proc 不啟動、點名那檔、不動它 | `base/hook-robust.sh` |
| 26 後半 被殺的 agent 的擋路 hook | 已交：agent 開始停就收掉擋路 hook 的程序群 | 同上 |
| 15 ext add 失敗留半套 | 已交（kernel、attention） | `base/agent-cli.sh` |
| 23 ask -t nan/inf、mail send 124–127 | 已交 | 同上 |

## 測試怎麼跑

本線三個 harness（`base/kernel-race.sh`、`base/hook-robust.sh`、`base/agent-cli.sh`）還沒登記進 `proto9/test/run`：那檔與 `test/README.md` 有別線未交的改動。驗時登記在 scratch 複本的 `run` 裡跑全套：2021 過、1 不過，不過的是 kernel-race 的 `wake-stop-quick`，要 kernel 主程式那一行。
