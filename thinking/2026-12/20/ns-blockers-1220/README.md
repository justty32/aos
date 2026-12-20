沙盒擋路 1（清單裡別的 proc 的 sock 被拒）與擋路 3（外層 `rest: "ro"` 時裡面不能再 `--ns`），12-20 修好，加兩個測試。

← [2026-12-20](../README.md)

線 ns-blockers-1220，12-20。依據：他 12-17「沙盒這塊都按推薦」（[link-sandbox-1217/08](../../17/link-sandbox-1217/08-裁決.md)；擋路 3 是第 8 題甲），12-20「點子清單能派就派」（[ideas-plan-1220](../ideas-plan-1220/README.md) 的 A3）。擋路的原文在 [link-sandbox-1217/04](../../17/link-sandbox-1217/04-沙盒-現況.md)「三個擋路」，修法照 [05](../../17/link-sandbox-1217/05-沙盒-做法.md) 第 1 步。只動 proto9 程式與測試，活樹沒碰；要等下次換版才上線。

## 擋路 1：別隻的 sock

- 規範（`proc/ns/kernel.md`）：給了別隻的 sock，就是讓這隻能對它發請求，給不給由寫清單的人負責。程式卻在 proc 的根裡面只收夾與普通檔。
- 改：`proto9/lib/proc/kernel/kernfd.py` 的 `_step` 加 `sock`；`open_path`（只有清單的路徑與 cwd 走它）的最後一段可以是 socket。`walk`（kernel 自己要寫、要綁的地方：信門、`ns/`、暫存夾）照舊不收 socket。
- 照舊拒的：列別隻的整個本體（規範只說「本體裡面的」）、FIFO 等其他特殊檔。拒絕的字改說「not a folder, a plain file or a socket」。

## 擋路 3：外層 `ro` 裡面再關

- 原因照 04 推的：`--ro-bind / /` 把 `/proc` 也綁成唯讀，裡面的 bwrap 寫不了 uid map。規範 `main-detail.md`：`ro` 時 `/proc` 照外面。
- 改：`proto9/lib/proc/ns/nsbwrap.py` 的 `command`，`rest` 是 `ro` 而且沒寫 `"ps": "own"` 時多綁一次 `--bind /proc /proc`（可寫，跟外面一樣）；寫了 `ps` 照舊是自己的 `/proc`。`/sys` 沒動（裁的只有 `/proc`）。
- 這檔 8182 bytes，貼著 8 KB；再加東西要先拆。

## 測試

新 harness（sonnet 隊員寫、我審過、自己重跑過）：

- `ns-sock`（`proto9/test/ns/sock.sh`）：`sock-given`（清單只給別隻的 `svc.sock`，連得上、拿到回答）、`instance-refused`、`fifo-refused`。
- `ns-nest-ro`（`proto9/test/ns/nest-ro.sh`）：`nest-ro`（kernel 用 `{"fs":{"rest":"ro"}}` 關在 kernel 底下，對它 `exec --ns`）、`nest-hidden`（對照：`rest: hidden` 給 `/usr` 與工作夾）。

舊碼（HEAD，沒疊）：`sock-given` 不過（`... svc.sock is a socket, not a folder or a plain file`）、`nest-ro` 不過（`bwrap: setting up uid map: Read-only file system`），其餘三條過。改後（只疊這兩個檔）：`proto9/test/run` 58 過、0 不過、0 略過。

## 剩的

- 04「還缺的」照舊：`env` 沒寫時 kernel 整份環境變數（金鑰也在）都帶進去；`net` 只有全關；現成的清單第 12 題甲先不出廠。
- 換版後可看：spec-translator 那種關著的 fsm 若要拿同一個 kernel 底下 llm kernel 的 sock，現在能列了。
