aos 自己的介面放這裡（裝好後在 `$AOS_HOME/iface/`）：tooldef 介面與 tools 介面，用 `iface-check iface check` 量，也可以直接執行。

# proto9/iface：aos 自己的介面

← [proto9](../README.md)｜條文：[tooldef 0.4.0](../spec/aos/tooldef.md)｜介面怎麼判：[介面通用規範](../spec/aos/iface.md)｜檢查程式：[`../py/`](../py/README.md)

跟 `$AOS_HOME/bin/`（指令與檢查器）並排的標準位置（安裝佈局規範第 6 條）：agent 與工具要「拿 aos 的介面量」時，到 `$AOS_HOME/iface/<名>` 找。

| 檔 | 是什麼 | 用法 |
|---|---|---|
| `tooldef` | tooldef 介面，照 [tooldef 0.4.0](../spec/aos/tooldef.md)（介面通用規範第 1 條的可執行檢查程式）：資料夾 X 要有 `X/tooldef.json`（一個 JSON 物件：`name` 只用英文字母、數字、`_`、`-`，1～64 字；`description` 字串，可以是空的；`inputSchema` 物件，別的鍵不管）而且叫得動（`.exec` 可執行、`.sock`、`.in`＋`.out`，或旁邊的 `X.sock`、`X.in`＋`X.out`，只看型態與執行權）；X 是可執行檔時跑一次 `X tooldef`（stdin 空、2 秒內）只讀它的 stdout；沒有執行權的純文字檔不算工具 | `iface-check iface check $AOS_HOME/iface/tooldef /絕對/路徑/工具`，或直接 `iface/tooldef <工具>`；stdout 第一行 `ok`＋0 合、一行一個 `路徑: 原因`＋1 不合、`error: …`＋2 判不了或用錯。**只量形狀**：參數 JSON 走 stdin、結果走 stdout、返回碼是行為，要真的叫才知道，不量；`inputSchema` 只量是物件 |
| `tools` | tools 介面：T 是資料夾，裡面每個不以 `.` 開頭的成員都合旁邊的 `tooldef`；空夾算合 | `iface-check iface check $AOS_HOME/iface/tools /絕對/路徑/工具夾`，或直接 `iface/tools <夾>`；答法同上，有一支判不了整個就是 `error: …`＋2 |

用法例：`proto9/tool/test.sh` 第 2 節、`proto9/py/test.sh` 第 9 節。12-06 舊格式的 `tool`（認 `NAME.json`）與 `iface-test` 的夾具 `tools-cases` 還在這夾、不再維護，等 `tool_lib.py`、`iface-test` 照使用者第 342 段③甲進 archive 時一起搬（`tools-cases` 造的是舊格式，對新的 `tools` 不準）。
