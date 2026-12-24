`aos-ping`：把清單上的 proc 各問一次，不回的寄信給指定的 agent，回了再寄一封；不起也不殺任何東西。

# lib/proc/ping

← [lib](../../README.md)｜這份安裝自己的工具，不在任何規範裡。當掉的 proc 由 kernel 重起（`kernel exec --end-behavior`），這支只管問與說。

## 用法

```
aos-ping ROOT LIST [--from AGENT]
```

- `ROOT`：最上層 kernel 的根（絕對路徑）。
- `--from`：用哪隻 agent 的信箱寄。沒給就用 `$AOS_AGENT_SELF`（agent 的 timer 會設）；都沒有就退 2。
- 退出碼：0 這一趟做完了（有人沒回也是 0），1 有信沒寄出或狀態檔寫不下，2 參數或清單不對（一個都不問）。
- stdout 每隻一行 `<名>\t<ok|no answer (n of N)|told|stopped on purpose>`。

## 清單檔

```json
{"tell": "/abs/root/of/agent", "procs": ["user", "llms/api-proxy", {"repo/x": "/abs/root/of/another/agent"}], "fails": 3, "wait": 5}
```

- `procs`：字串是名字，`a/b` 指 `ROOT/kernel/procs/a/kernel/procs/b`；`{名: 根}` 表示這隻改告訴那隻 agent。
- `tell`：預設收信的 agent（每隻都自帶收信人時可省）。
- `fails`：連續幾趟沒回才寄信（預設 3）。`wait`：一次問等幾秒（預設 5）。

怎樣算回了：對它發 `state`，退出碼 0。沒回時看它上一層 kernel 的 `ls -j`：被 `kill`、`sleep` 停掉的、`--boot-behavior stay` 沒叫醒的、從沒跑過的算故意停的，不計次。
kernel 試著叫醒但叫不起來的（`unwoken`）照算。

## 狀態檔

`LIST.state.json`：`{名: {"fails": n, "told": true}}`，只留有事要記的；從清單拿掉的名字跟著丟。整個換寫、有變才寫；讀不懂就在 stderr 說一行、從空的開始；寫不進去就數不到三，退 1。
寄失敗的信下一趟再寄。不上鎖（timer 上一趟還沒完就跳過這次）。

## 掛在 timer 上

```
aos req <chores 的根> agent timer add --name ping --every 1m -t 50 -- $AOS_HOME/bin/aos-ping <ROOT> <LIST>
```

`-t` 是秒數。清單裡放掛 timer 的那隻自己沒有用：它倒了 timer 也跟著停，這件事靠它 kernel 的 `--end-behavior`。
