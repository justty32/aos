# aos-idle：閘——這一拍要不要起 Python

← [cpp](../README.md)

idle-polling 第 2 刀（11-25）。使用者 11-24「閒置輪詢這塊就是乖乖用C++重寫，並且考慮各種優化方向」，答題「1.a」＝C++ 閘＋小程式、「2.收」＝閒著時的行為差異接受、保底拍 60 秒。規劃：[thinking/2026-11/24/閒置輪詢C++重寫-1124](../../../thinking/2026-11/24/閒置輪詢C++重寫-1124/README.md)。

閒著的 agent 每 300 ms 起一支 Python（eca 的 `aos-eca-turn`、agent-fsm 的 `idle.py`），一拍幾十到一百多 ms CPU，整棵樹閒著也吃掉 4 核上下（[report-1124](../../../wf/ws/eca-aos/eca-aos-core/report-1124.md) 第 3 節）。`aos-idle` 掛在 loop.json 的 `gate`（[aos-loop](../aos-loop/docs/01-用法.md) 第 1 刀加的鍵），每拍先問它；它確定沒事就退 10，aos-loop 這拍不起身體。一次約 1.3 ms CPU。

```json
{"exec": {"argv": ["aos-eca-turn", "--on-empty", "idle", "--on-busy", "yield", {"$env": "AOS_CD"}], "timeout_ms": 0},
 "gate": {"argv": ["aos-idle", "eca"]}, "interval_ms": 300}
```

```
aos-idle eca [--max-skip-ms N] [--explain]
aos-idle fsm [--idle STAGE] [--max-skip-ms N] [--explain]
```

- 結束碼：0＝這拍要跑；10＝確定沒事，跳過；1＝自己的錯（`aos-idle: error: 代號 原因`；aos-loop 當成閘壞了＝一行 warning、照跑）。
- 要 `AOS_STACK`。只讀 stat、資料夾名字與幾個小 JSON；放行之前寫 `$AOS_STACK/idle_gate.json`（記下這次看到的，下一拍比），跳過的拍一個檔都不寫。
- **原則：只擋確定沒事的**。讀不懂、不在、沒想到的一律放行，Python 說了算。

## 判斷順序（第一條成立就停）

1. 這次 loop（`state.json` 的 `boot_id`、`pid`、`started_at_ticks`）還沒放行過 → 跑。
2. fsm：`stage.txt` 不是 idle 那格（`--idle`，預設 `idle`）、或不在 → 跑。
3. `queue/{tmp,new,cur}` 少一個 → 跑。
4. on_clock：`on_clock_next.json`（agent 自己每拍看時鐘時寫的摘要，`py/aos/agentlib/hook_clock.py`）不在、讀不懂、不是這次 loop 寫的、哪個時鐘到了它記的 `due`、哪份 hook 清單或定義的 `interfaces.json` 變了 → 跑。
5. eca：`cooldown.json` 照 Python 的讀法是好的、而且還沒到 `until` → 跳過（Python 冷卻中也一封都不收）。
6. `queue/new` 或 `queue/cur` 有信（`.` 開頭的不算；slash 信也是信）、eca 的 `retry.json` 在 → 跑。
7. 離上次放行超過 `--max-skip-ms`（預設 60000；0＝不保底）→ 跑。
8. 記號跟上次放行時記的一樣 → 跳過；不一樣 → 跑。記號（`[inode, 大小, mtime_ns, ctime_ns]`，不在＝null）：eca＝冷卻三態（沒有／到了）、`goal.json`、`history.jsonl`、`retry.json`；fsm＝`goal.json`、`history.jsonl`、`compact.json`。

記號取在放行**之前**：取完到 Python 讀之間寄來的信 Python 看得到；Python 讀完之後寄來的，下一拍信箱就不空。Python 那拍改了檔（收信、答完、丟 goal 提醒），下一拍記號不同，會再放行一次確認，之後才開始跳過。

## 跟沒有閘時不一樣的地方

掛上之後，閒著的 agent（最晚一個保底時間內）：`cli.json` 壞了不會在 300 ms 內就停下；`before_run`／`after_run` 兩個點只在真的跑時發；`state.json` 一直是 `waiting`；`counter_runs.txt` 只數真的跑的。細節見規劃 02「跟現在不一樣的地方」。

## 先只看不擋：`AOS_IDLE_DRY=1`

照常判斷，但一律回 0（照放行寫記號），本來會跳過的拍在 `$AOS_STACK/idle_gate.log` 記一行 `<UTC> would skip: <為什麼>`。給活樹上先觀察用；這個檔不會自己清，看完就關掉。

## 程式

| 檔 | 做什麼 |
|---|---|
| `include/aos/idle.hpp` | `Options`、`Verdict`、`decide`、`write_memo`；判斷順序的完整說明 |
| `src/idle/idle.cpp` | 判斷本體（記號、冷卻三態、on_clock 摘要、信箱） |
| `src/main.cpp` | 命令列、`AOS_IDLE_DRY`、寫 `idle_gate.json` |
| `tests/test_parity.py` | 對等測試：每個樣本 stack 先比閘的答案；閘說跳過時，在同一份 stack 上照舊跑真的 Python 那拍，斷言它退「沒事」的碼、白名單以外一個位元組都沒變（eca 15、fsm 17 條） |

還沒做的：`aos-idle kernel`（第 4 刀）、fsm 的 wait 格（第 5 刀）。範本掛 `gate` 是第 3 刀。
