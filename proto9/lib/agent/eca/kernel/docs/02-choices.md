eca-kernel 與 eca-run 自己定的（規劃沒說死、照慣例定的）、`X/eca/slot` 的格式、K 底下的檔。

# lib/agent/eca/kernel：自己定的

← [lib/agent/eca/kernel](../README.md)

## K 底下的檔

- `K/eca-kernel/limits.json`：上限表，照 `impl/std/limit`；讀數 `running`、`mem`、`cpu`（都是 held、`per` 只收 `now`），列上可多 `"cli"`、`"how"`。`running` 收 wait、refuse、warn，`max` 至少 1；`mem`、`cpu` 只收 wait、warn，`"who"` 只收 `"all"`。
  另一種列 `"then": "kill"`（只有 `mem`）不判人，是每個 CLI 的 scope 的記憶體上限：`"who"` 是 `"each"` 或一個名字，`"max"` 照 ns 清單的寫法（`"8G"`、位元組數）或 `null`（不設）；寫名字的先於 `"each"`，同級取小的，都沒有就 8G（他 12-25 對「每個 eca 預設給 8G 記憶體上限，可以個別調高」回「可以。」）。
- `K/eca-kernel/status`：`idle`、`busy`、`stopping`。
- `K/eca-kernel/ledger/<UTC 日期>`：一個名額還回來一行，沒拿到就走的也一行（`sec` null）。還回來的 `rc` 是 null（K 不知道 CLI 怎麼結束）；被拒的是 K 的碼（1、5）；排隊中走掉的是 null。拿到了卻沒收到 `scope` 那行的多一個 `"measured": false`。
- `K/meta.json`（自己的清單，同 llm kernel）。

## `X/eca/slot`

`AOS_AGENT_SELF` 是個夾時 eca-run 寫（暫存檔 `.slot.<pid>.tmp` 一開就是 0600，再改名；裡面有 key），結束時刪（只刪 pid 與 start 是自己的）。一行 JSON：

```
{"state": "waiting"|"held", "number": <號碼或 null>, "key": <key 或 null>, "since": <這個狀態開始的 unix 秒>, "cli": "claude", "how": "turn"|"screen",
 "kernel": "<K>", "pid": <eca-run 的 pid>, "start": "<eca-run 的開始時間，aos_kill.proc_id 那個字串>"}
```

等的時候 `number`、`key` 是 null（K 給了才說號碼）。K 重起後 `take --again` 換了號碼：`number`、`key` 改新的，`since` 不變。

## 照慣例定的

- 號碼在進佇列時就給（等的人也有，`queue`、`move_to`、`drop` 用它）；key 只在 `slot` 那行。
- 先到先給：前面有人在某一列上等，後面「同一列也算到」的跟著等；別列管的（別種 CLI）照走。
- 表壞了：新來的與排隊的都 1；`--again` 不看表，表壞了、超過上限都收。`warn` 只在判一個新來的人時記（limit 規範的「判」）。
- `mem`、`cpu` 的總數是 K 自己這些名額的 scope 加起來，不讀整個 `aos-eca.slice`（同一台可能有別的 K 共用它）。
- 量：`scope` 那行到時讀一次、之後每 10 秒、還的時候 scope 還在就再讀一次（scope 多半跟著 CLI 結束，很少還在）：所以 CLI 最後那幾秒不算進去，比 10 秒短的 CLI 只比它第一次讀到的多一點。orphan 每秒看一次空了沒。
- `take --again` 的名額：cpu 從它第一次讀到的算起（scope 的 cpu 是整個 CLI 一生的），所以同一支 CLI 的幾行 `cpu_sec` 加起來不超過它真用的，K 不在時用的哪行都不算；`mem_peak` 照 scope 說的（一生的最高值減不掉）。`queue` 每列的 cpu 秒數同樣算法。
- K 停：排隊的與新來的回 1 `stopping`；佔著的連線由 K 關掉（1），每個名額記一行；orphan 在收尾記。重起號碼從 1。
- `adopt` 成功：原本那條連線由 K 結束、退 0（交棒成功的訊號）；只收 `held`。`--how` 換了的那次判，`warn` 也記。eca-run 的 `adopt` 被拒一律 125。
- eca-run：先在 PATH 找指令，找不到 127、不能跑 126，都不向 K 拿；拿名額時連不上每 1 秒重試，連續 30 秒才放棄；CLI 跑著時 K 斷了每 3 秒 `take --again`；K 結束連線且退 0（被 adopt 走）就不再拿。`AOS_AGENT_SELF` 是 K 會拒絕的名字時不帶 `--from`（K 那邊顯示 `-`），免得每一輪都被拒成 125，並且講一聲；agent 端 `slot_take` 同一條（`ecakbase.unnamed`），寫進它的 log。
- 訊號：SIGTERM、SIGHUP 一定轉給 CLI；SIGINT、SIGQUIT 只轉別的行程送的（`si_code` 不是 SI_KERNEL）：終端機的 Ctrl-C 已經送到同一組的 CLI，再轉一次 Claude Code 會當成按兩次而退出。CLI 被訊號 N 結束，eca-run 退 128+N。
- scope：`systemd-run --user --scope --quiet --collect --slice=aos-eca.slice --unit=aos-eca-<號碼>-<pid>`（systemd 254 起加 `--expand-environment=no`，CLI 參數裡的 `$` 原樣傳），中間夾一小段 sh：在 fd 3 說「進去了」、把真的 stderr（fd 4）還給 CLI；systemd-run 自己的字丟掉。沒說「進去了」＝沒 scope，直接起、不量。上限是 `-p MemoryMax -p MemorySwapMax=0 -p OOMPolicy=continue`（同 `nsbwrap.scope_prefix`）；帶著它失敗就不帶再試一次。設不成照樣起，`X/log` 記一行，同一個原因只記一次（`X/eca/mem-note`）。
- 所有 eca 合起來的上限（他 12-25「總上限？可選吧，選不的話就是讓cpu/mem去限制。」）：`mem`、`"who": "all"`、`"then": "kill"` 的那一列，沒寫就沒有。`aos-eca.slice` 整個帳號共用（別的 K、測試的樹），所以不設在那裡，設在底下 K 自己的 `aos-eca-<K 路徑的 sha1 前 10 碼>.slice`，而且有設才用：一直用的話，並排的 slice 平分 cpu，小樹一個 CLI 會分到跟大樹全部一樣多。
  狀態只讀 cgroup，不另外記；K 起來、每次 `take`、`limit set`、每 10 秒對一次表。是不是撞到總上限，看那個 slice 的 `memory.events.local` 的 `oom`（實測：CLI 自己的上限不會加到它；撞到時先加它再殺）。
  設上限走 `systemctl --user set-property --runtime`，不用 `revert`（會讓整個 user manager 重讀）、也不停 slice（停 slice 會殺掉裡面的 CLI）：拿掉時改成 infinity，空的 slice 留到登出。
- 超過上限時系統挑 scope 裡佔最多的那個行程（實測，核心 6.18：一個大的子行程被殺，CLI 續跑；十二個 12 MB 的小行程配一個 40 MB 的假 CLI，被殺的是 CLI）。沒有管理權限的行程不能把自己的 `oom_score_adj` 調得比子行程低（子行程照抄），所以沒辦法另外保住 CLI。
- 被殺的次數：同一小時第二次起才跟 agent 說，說過之後至少隔 10 分鐘、有新的才再說（他 12-25「如果他經常這樣，要給他發一個訊息」）。用自己的 hook，不借 `eca-steps-hook`：那支照舊什麼都不印，`X/eca/steps/off` 也關不掉這件事；沒事時每次工具只多一個 `test -e`。
  核心把 `memory.events` 的通知壓在 10 ms 一次，所以失敗的工具那次 `test` 不在就等 0.1 秒再看一次。CLI 自己被殺時 scope 可能比 eca-run 讀數字還早消失（實測約十分之一），那時看 `aos-eca.slice` 的總數有沒有多。
- 頭上已有 `mem`／`cpu` 上限（`aos_cgcap`）：比 CLI 的上限小就留在原地；比較大或只有 cpu、而且是這個 agent 自己的清單（`X/ns/list.json`，只有 `mem`、`cpu`）就另開 scope，記憶體用 CLI 的上限、cpu 照帶；別的情形留在原地、記一行。留在原地而不是一律搬出來：上限可能罩著整棵樹，搬出來就各算各的。環境沒有 `XDG_RUNTIME_DIR` 時只給 systemd-run，CLI 拿不到（同 `nsbwrap`）。
- 沒有 `--eca-kernel`：不拿名額、不寫 `X/eca/slot`，scope 名字的號碼是 0；上限讀 `X/ns/list.json` 的 `mem`，沒有就 8G。
- `<cli>`：小寫英數與 `-`，1～64 字。`--from` 照 llm kernel（`aos_args.caller_why`）：1～3840 bytes、不能有 TAB、換行、控制字元；eca-run 用 `AOS_AGENT_SELF`。
- K 的拒絕第一行 `eca kernel <K>: …`，不加 `error: `（所以不用 `proclib.reply`，自己的 `say()`）。
