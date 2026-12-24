kernel：起、停、列 proc 的那支程式與它的模組，還有起停最上層 kernel 的 `aos-boot`、`aos-shutdown`。

# lib/proc/kernel

← [lib](../../README.md)｜規範：[spec/proc/kernel](../../../spec/proc/kernel/readme.md)（`aos-boot`、`aos-shutdown` 還沒有規範）

## 入口

- `kernel`：`kernel [--log <name>] K` 服務根 K；不帶參數、`AOS_PROC_SELF=K` 時是別的 kernel 起的 proc（出廠的 `src/kernel` 連到它）。開始前先鎖 `K/kernel/pid`、讀名冊。起來後寫 `K/meta.json`（見下「這夾自己的做法」）。裝好在 `bin/aos-kernel`。`-h`／`--help` 印用法；其他 `-` 開頭的退 2；`-` 開頭的根寫 `./-名字`。
- `aos-boot`：`aos-boot [--log <name>] [<root>]`（沒給 `<root>` 時預設 `~/aos/run/root`，那個夾要已經在），在背景起最上層 kernel，等到它答得出 `state`（最多 15 秒）。裝好在 `bin/aos-boot`。用法看 `--help`。是安裝自己的工具。
- `aos-link`：照 `kernel/links.json` 放連結。
- `aos-shutdown`：`aos-shutdown [<root>]`（沒給 `<root>` 時預設 `~/aos/run/root`，那個夾要已經在），對最上層 kernel 發 `ctl stop`（叫不到就送 SIGTERM；停之前樹裡有 webchat 在送話（`W/webchat/status` 是 busy）就在 stderr 印一行 warning，照停），等它與它起的都結束（最多 30 秒）；不殺東西，剩下的列出來（一行一隻：pid、哪個 `AOS_*` 讓它算在這棵底下、指令開頭，最後一行是全部的 pid）；算在底下＝env 裡 `AOS_PROC_SELF` 或 `AOS_KERNEL` 在根上或底下，或 `AOS_AGENT_SELF` 在那裡、旁邊又有 `AOS_KERNEL` 或 `AOS_TIMER`（只帶 `AOS_AGENT_SELF` 的是人自己的殼，不算；從畫面複製字時 CLI 起的剪貼簿小程式 wl-copy、xclip、xsel 也不算；`aos-boot` 同一條，`kernold.procs_under`）。裝好在 `bin/aos-shutdown`。

## 模組

- `kernlib.py`：一個根上的 kernel（`Kernel`）：服務 `K/kernel/.sock`、起一個 proc、收掉它。`kernel` 與 agent（帶 kernel 領域的，規範 proc/kernel 的 as-kernel）共用。
- `kerntop.py`：最上層 kernel 在 `K/.sock` 答的（state、log、ctl stop、ext）與寫在 K 的（`K/state`、`K/meta.json`）；`kernel` 用。
- `kerncalls.py`：kernel 答的呼叫（exec、kill、add、rm、ls、start、sleep、wake、procs、rename、help），`Kernel` 的 mixin。
- `kernwake.py`：kernel 起來時叫醒睡著的 proc；關起來的 proc 清單一時套不上（清單寫的東西別的 kernel 還沒起好）就在背景再試，最多 600 秒。`Kernel` 的 mixin。
- `kernexec.py`：`exec` 的旗標檢查與起動；被拒不留東西。
- `kernenv.py`：`exec --env` 的檢查；訊息裡只說名字，不說值。
- `kernreg.py`：名冊 `K/kernel/registry.json`（只有擁有者讀寫，因為存著 `--env` 的值）；起來時讀回，做到一半的 rename 在這時做完或退回。
- `kernrename.py`：`kernel rename`，全做或全不做，靠 `kernreg` 的紀錄。
- `kernuser.py`：`K/kernel/user.json`（使用者節點、誰回話）。
- `kernold.py`：根上的鎖（`take_root`），與上一次跑的 proc 還活不活著。
- `kernclean.py`：proc 結束時從本體拿掉收請求的入口（`.sock`、`.in`、`.out`）。
- `kernfd.py`：kernel 在 proc 的根裡不跟著連結走：一律經夾的 fd 開。關起來的那邊（`lib/proc/ns`）與寄信的 `mailput` 也用。

## 這夾自己的做法

- `kernel` 這支跑起來的（最上層的、kernel 底下的都一樣）跟別的物件一樣登記本體裡的清單：`K/kernel/.sock` 開好之後寫 `K/meta.json`，第一次是 `{"ext": ["kernel"], "ext-original": ["kernel"]}`，之後一樣就不動；`"ext"` 或 `"ext-original"` 缺了、或不是 list（手改過）就 log 一行警告、把兩個鍵重寫（`"ext-original"` 照第一次的寫法），別人寫的鍵留著；讀不成 JSON 物件的不覆寫（log 一行）；所以 `K/kernel` 是面向夾。`K ext ls` 固定印 `kernel`；`K ext add kernel` 回 0（已帶），`add agent`、`add eca` 回 1（跑著時帶不上），`rm kernel` 回 1。
- `K/state` 先寫 `K/kernel/.state.tmp` 再換過去（`aos_file.write_file`，`kerntop.Top.set_state`），暫存檔不放在最上層。
