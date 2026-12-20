audit-fix-core-1220：kernel 的 kill‖start 競態、kill 途中停下、proc id 不叫 help 已修；hooks、ext add、ask／mail 碼與第 5 項待交（進行中）。

# audit-fix-core-1220

來源：[alt-audit-1220/top.md](../alt-audit-1220/top.md) 第 6、27、26、7、5、22、15、21、23 項。每項先在 scratch 重現（只疊本線的檔），再修，各加一個 `proto9/test/base/` 的 harness。

## 各項

| 項 | 狀態 | 測試 |
|---|---|---|
| 6、27 kill‖start | 已交 | `base/kernel-race.sh` |
| 7 前半 kill 途中 kernel 停 | 已交 | 同上 |
| 26 前半 wake_all 中被停 | kernlib 已交；`lib/proc/kernel/kernel` 那一行（`k.wake_all(top.done)`）在工作樹，該檔有 updatable-1220 未交的改動，隨它一起交 | 同上 (d)，要那一行 |
| 21 help 當名字 | kernel 已交（id 不能是 help） | 同上 |
