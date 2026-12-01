# `knowledge/aos/cli/parts/daemon.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/cli/parts/daemon.md`，跟到正本 commit `9c806049f`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/cli/parts/daemon.md#/…` 對的就是它。改請改正本，再照 [README](../../../README.md) 的做法跟上這份。

---

**`#/aos-daemon: the daemon itself`**

# aos-daemon：daemon 本身

它照顧 `daemon.json` 裡的 proc，以及後來透過它的 `procs_requests` 信箱加進來的 proc；可選的自己的 `exec` 身體像 aos-loop 那樣跑。從一個 `_entry` 會跑它的定義啟動 daemon：

```sh
unset AOS_CLOCK AOS_DAEMON AOS_STACK      # a set AOS_DAEMON makes a new root think it is a child
aos-exec --stack stacks/root defs         # defs/_entry: {"argv": ["aos-daemon", "--enable-logs", "daemon.json"]}
AOS_STACK=/tmp/st aos-daemon --max 10 daemon.json   # a short test: 10 rounds, then its procs sleep
```

範本：樹的根用 `$AOS_HOME/templates/daemons/daemon-root`；掛在別的 daemon 底下的用 `$AOS_HOME/templates/daemons/daemon-sub`。複製一份，再把那份掛成上一層 daemon 的一列：`aos-daemon-ctl -d <upper stack> add --auto-restart -n NAME -w WS <copy>`。它的 README 有說怎麼在它底下掛 agent、怎麼停它。

從 agent 的 shell 啟動 root（它帶著 `AOS_STACK`、`AOS_WS` 等等）：先清掉所有 `AOS_*`，再只把 `AOS_HOME` 設回來。留下任何一個，新的 root 就會用錯資料夾。

旗標跟 aos-loop 一樣（`--max`、`--interval-ms`、`--ctl`、`--state`、`--state-flux`、`--enable-counters`）。它需要 `AOS_STACK`（`StackMissing`）。daemon.json 像 aos-loop 一樣收 `on_start` / `on_stop`（aos/cli/parts/loop.md）：on_start 失敗表示 daemon 不啟動，它的 proc 一個都不啟動；on_stop 失敗會在結束碼本來是 0 時改掉它。`on_before_run`、`on_after_run` 和它們的 `_if` 鍵在 daemon.json 裡是 `CfgBad`。daemon.json 像 aos-loop 一樣收 `gate` / `gate_timeout_ms`（aos/cli/parts/loop.md）：daemon 每次跑它自己的 `exec` 身體之前先問 gate；`aos-daemon-ctl poke --all` 不問它；沒有身體的 daemon 從來不問。表、信箱和 proc 不管怎樣每一輪都照顧。`--enable-logs` 每次 proc 變動印一行 JSON。用 aos-daemon-ctl（`aos/cli/daemon.md`）控制它，用 `aos-daemon-ctl shutdown` 停它。proc 以 0 結束會移除它那一列；已知的非 0 結束會留著、停止狀態；shutdown 讓每個活著的 proc 睡著，下次啟動時把它們叫醒。每個 proc 各自用 `stuck_after_cycles` / `stuck_after_ms` 和 `restart_on_stuck` 處理不回應它 ctl 時窗的 proc。

更多旗標：跑 `aos-daemon --help`。
