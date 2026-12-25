eca-kernel 與 eca-run 的模組：每支一句話，與它們怎麼疊。

# lib/agent/eca/kernel：模組

← [lib/agent/eca/kernel](../README.md)

上層用下層，不互相 import；入口最上，`ecakbase` 最下。

## K 那邊

- `ecakpart.py`：`EcaPart`，那一塊本身：`K/eca-kernel/`、`status`、每秒一次的 tick、起停；字由下面的 mixin 答。
- `ecakdom.py`：`eca-kernel` 後面的字分派到哪；加一個字＝這裡一個分支、`ecakhelp.HELP` 一列。
- `ecaktake.py`：`take`、`adopt`，與一個名額怎麼結束（還、變 `orphan`、K 停時關掉）。每條出口都還名額（`hold` 的 `finally`）。
- `ecakturn.py`：佇列的條目與輪到誰（`dispatch`）：照表、先到先給；同一列擋住的後面的也等，別列管的照走。
- `ecakline.py`：`queue` 的字、`drop`、`move_to`、`limit ls|set`。
- `ecakjudge.py`：一個來拿的人在表上怎麼判：讀數 `running`、`mem`、`cpu`，refuse 先、wait 次、warn 只記。
- `ecaklimit.py`：這個 kernel 的列檢查（`cost` 的 running、mem、cpu，`cli`、`how`）與 `Limits`；表的讀、`ls`、`set` 是 `base/aos_limit.py` 的 `LimitTable`，與 llm kernel 共用（照 `impl/std/limit`）。`num` 同 llm：大到變不成 float 的整數不算數。
- `ecakmeasure.py`：讀每個名額的 cgroup（`memory.current`、`memory.peak`、`cpu.stat`、`cgroup.procs`），看 orphan 空了沒。
- `ecakstat.py`: reads fresh scope and load snapshots for `readings` and projects booked ledger rows.
- `ecakledger.py`：帳本 `K/eca-kernel/ledger/<UTC 日期>` 的一行。
- `ecakhelp.py`：help 的列。

## eca-run 那邊

- `ecakhold.py`：拿名額（連不上重試 30 秒）、拿著、K 斷了就每 3 秒 `take --again`。
- `ecakconn.py`：對 K 的一條連線：送字、讀到 `slot` 那行或結尾、之後開著。
- `ecakspawn.py`：起 CLI：在 PATH 找、能放 scope 就放（帶記憶體上限）、不能就直接起。
- `ecakmem.py`：這個 CLI 的記憶體上限是多少（上限表的 `kill` 列，沒有就 8G）、頭上已有上限時怎麼辦、設不成時 `X/log` 的一行。
- `ecaktotal.py`（K 也用）：所有 eca 合起來的記憶體上限（選用）：K 自己的那個 slice 叫什麼、現在上限多少；K 那邊讓它跟 `limits.json` 一致，eca-run 那邊問 CLI 的 scope 要放哪個 slice。
- `ecakmemkill.py`：上限底下被殺了幾次（eca-run 用 inotify 等 scope 的 `memory.events`）、記在 `X/eca/mem-kills`、常發生時要對 agent 說的那段話；次數與間隔的數字都在檔頭。
- `eca-mem-hook`：Claude Code 的 hook（一輪開始、工具做完），`X/eca/mem-tell` 在才跑，把那段話放進對話。
- `ecakslotfile.py`：`X/eca/slot` 與等太久時 `X/log` 的一行。

## 兩邊共用

- `ecakbase.py`：名字、返回碼、時間、字的規則、`say()`。
