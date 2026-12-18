這份寫執事這一側「下班前出港」三支程式（`leave_set`、`leave_sail`、`leave_ask`）的檔、設定、規則與掛 timer 的那一行。

# 下班前出港

← [lib/agent/butler](README.md)｜計畫：[19-下班前出港](../../../../thinking/2026-12/17/user-butler-1217/19-下班前出港.md)｜港口：`spec/other/peer`

下班時間＝使用者設定了何時會關機離開（使用者 12-18），只有使用者設：`me leave HH:MM`，或跟執事說。提前五分鐘，執事身上的一個 timer 叫每個港口出港一次，結果經 attention 告訴使用者。模型只做一件事：聽懂時間、叫工具 `leave_set`。


- 檔都在執事的夾：`leave.json`（今天的：`date`、`time`、`leave_at`、`sail_at`、`asked`、`sailed`；隔天的不算）、`leave-log.jsonl`（每次出港一行）、`leave-conf.json`（可以沒有）：`ports`（港口節點的路徑；沒寫就是 `~/aos/peer/*`）、`before`（秒，預設 300）、`ask_after`（秒，預設 3600）、`user`。
- 叫港口只在 `sail_port` 一處：`aos exec <港口>/peer sync`（港口規範的 `sync`），帶著 `AOS_TIMER`，所以港口照它 timer 的那條路先問自己的模型。一個港口最多等 700 秒。
- 結果那一行有 `sending held by` 就是扣著：不硬開，寄使用者一則急的通知（誰扣的、要出港打哪兩行）。退的不是 0 是失敗，也寄急的。全部出港寄一則低的；剛好有一班在開（`already running`）也算，標題寫明沒有另外開。user 節點沒帶 attention 就改寄一封主題 `butler` 的信。
- 時間已過的不設（退 1）；提前的那個時刻已過、下班還沒到的，一秒後就出港。再說一次換掉舊的；`clear`（`none` 同義）清空：拿掉 timer、今天也不再問。`me leave` 不給字是看今天設的。
- `leave_ask` 只在今天沒說過、沒問過、user-state 是今天設的 `back` 且滿 `ask_after` 才問（`attention ask`，topic `leave`）；答案是一封信寄到執事，執事讀了叫 `leave_set`。掛它的那一行：

```sh
aos req $B agent timer add --name leave-ask --every 30m -- '$AOS_HOME/lib/agent/butler/leave_ask'
```

## 怎麼試

暫存樹、假的港口程式（`<夾>/peer/.exec` 印一行 `sync …`）、`src/human` 頂替執事：12-17 試過的在 `~/aos/scratch/butler-attn-1217/attn/t30.sh`。
