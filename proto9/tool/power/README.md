# power

電力部門的第一支工具：`can-open`，派子 agent 或再跑一套測試之前先問「現在還能不能再開」。Python 標準庫、只讀。

## 用法

```
can-open [--account main|alt|<eca 的根>] [--what agent|suite] [--json]
         [--max-5h 80] [--max-week 95] [--max-agents 4] [--max-suites 1]
```

一行輸出，exit code：0 可以、1 不行、3 量不到（2 是叫法不對）。

```
yes: can open 3 more (5h 31%, week 71%, 2 agents, 0 suites, load 1.2/16)
no: 5h window at 85% (resets 12:30pm)
unknown: usage not readable (no screen open); agents 2, suites 0 — decide yourself
```

`--json` 給同樣的欄位（verdict、exit、can_open_more、reason、usage、agents、suites、load1、cpus、limits）。

## 它看什麼

- **用量**：一次 `eca-usage <eca 根>`（`proto9/experiments/agent-1207/eca-usage`，裝後在 `~/aos9/home/lib/agent-1207/`，不在 PATH 上；工具會自己找）。它對那隻 eca 的 tmux 畫面打 `/usage` 讀面板再 Escape，不叫模型。`--account main|alt` 對到 `~/aos9/run/<main|alt>/kernel/procs/eca-claude`，也就是各帳號那隻專門給量用量的 eca（`--run-dir` 可改 `~/aos9/run`）。取面板裡 `Current session`（5 小時）與 `Current week (all models)`；`Current week (<某模型>)` 不看。**限制**：那隻 eca 的畫面要開著（`aos req <根> eca open`）、Claude Code 閒著、輸入框是空的，否則它拒絕（一個鍵都不送）→ 這裡就是 unknown，不猜。一次約 3 到 5 秒。百分比是整個帳號的，別處的用量也算。
- **agent 數**：`/proc` 裡 argv[0] 的檔名是 `claude`（排除 `--chrome-native-host`）而且父行程不是 `claude` 的行程數。粗數：包含呼叫它的這個 session 自己、也包含腳本裡 `claude -p` 的一次性行程；分不出「主畫面」與「子 agent」，也不分帳號。
- **測試套數**：命令列前三個字有 `run.sh`、`test.sh`、`test-*.sh`、`run-*.sh`、`pytest`（或 `python -m pytest`）的行程，同一個行程群（pgrp）算一套。
- **負載**：`/proc/loadavg` 的 1 分鐘值對 CPU 核數。

`--what agent` 檢查用量與 agent 數；`--what suite` 檢查用量、套數與 load。可以開幾個：agent 是 `max-agents` 減現在數、suite 是 `max-suites` 減現在數。數量或負載已經說「不行」就不需要用量，直接回 no，所以用量量不到時，可能看到的是 no 而不是 unknown。

## 門檻怎麼來的

5 小時 ≥ 80%、每週 ≥ 95%、同時 4 隻 agent、同時 1 套測試、load ≥ 核數：都是 12-13 的經驗值（同時派太多撞頂、同時跑太多套測試吃滿 CPU），不是精算；都能用旗標改。

## 它看不到

- 別的機器、別的帳號、別的畫面的用量只以帳號整體百分比間接反映，分不出是誰用的。
- 一隻 agent 正在跑的那一輪還會再吃多少（一個子 agent 可能吃 1% 也可能吃 20%）。
- 已決定要開、但還沒起來的 agent（兩個人同時問都得到 yes）。
- 測試套之間的輕重（一套 pytest 與一套整機 run.sh 都算一套）。
- 面板格式改版（Claude Code 改了 `/usage` 的字）：讀不到就是 unknown。

## 測試

`sh proto9/tool/power/test.sh`：用 `POWER_USAGE_CMD` 指到假的 eca-usage、`--proc-root` 指到造的假 `/proc`，不碰真的畫面與行程。
