aos 自己的介面放這裡（`$AOS_HOME/iface/`，proto9 的 home 裡 `iface -> ../iface`）：目前是 tooldef 介面（12-09，線 tooldef-iface-1209，照 tooldef 0.2.0；同天第十五輪跟上 0.3.0），與 12-06 舊格式的 tool 介面、tools 介面（線 tool-iface-1206）。

# proto9/iface：aos 自己的介面

← [proto9](../README.md)｜條文：[spec/tool.md](../archive/spec/tool.md)｜介面怎麼判：[spec/iface.md](../spec/iface.md)

跟 `$AOS_HOME/bin/`（指令與檢查器）並排的標準位置（12-06【擬】；12-07 agent 第 113 段 `$AOS_HOME` 照 apt 佈局，`iface/` 就是其中一格）：agent 與工具要「拿 aos 的介面量」時，到 `$AOS_HOME/iface/<名>` 找。

| 檔 | 是什麼 | 用法 |
|---|---|---|
| `tooldef` | tooldef 介面，照 [tooldef 0.3.0](../spec/aos/tooldef.md)（規則 1 的可執行檢查程式）：資料夾 X 要有 `X/tooldef.json`（一個 JSON 物件：`name` 只用英文字母、數字、`_`、`-`，1～64 字；`description` 字串，可以是空的；`inputSchema` 物件，別的鍵不管）而且叫得動（`.exec` 可執行、`.sock`、`.in`＋`.out`，或旁邊的 `X.sock`、`X.in`＋`X.out`，只看型態與執行權）；X 是可執行檔時跑一次 `X tooldef`（stdin 空、2 秒內）只讀它的 stdout（stderr 分開、丟掉）；沒有執行權的純文字檔不算工具 | `iface-check iface/tooldef <工具>`，或直接 `iface/tooldef <工具>`；stdout 第一行 `ok`＋0 合、一行一個 `路徑: 原因`＋1 不合、`error: …`＋2 判不了或用錯（X 是 socket、`X tooldef` 超過 2 秒）。**這份只量形狀**：參數 JSON 走 stdin、結果走 stdout、返回碼（tooldef 第 2 條）是行為，要真的叫才知道，不量；`inputSchema` 只量是物件，不驗它是不是一份對的 JSON Schema。用法例：`proto9/tool/test.sh` 第 2 節 |
| `tool` | **12-06 的舊格式**（認 `NAME.json`、參數走 argv，不合現在的 tooldef；新的量法用上面的 `tooldef`）。tool 介面（規則 1 的可執行檢查程式）：叫得動＋旁邊一份好的 `NAME.json`（`name`、`description`、`inputSchema` 是 JSON Schema） | `iface/tool tools/upper`；0 合（不印）、1 不合、2 用錯或判不了（判不了時 stdout 第一行 `error: …`）；資料夾工具只認 `.exec` 入口（12-07） |
| `tools` | tools 介面：一個工具夾，裡面每支都合 `tool` | `iface/tools alice/tools` |
| `tools-cases` | `tools` 的 `iface-test` 夾具（腳本，造 ok/bad/why；6 好例、23 壞例） | `iface-test iface/tools iface/tools-cases` |

在自己的殼裡試：`proto9/install/install <新的空夾>` 裝一份、`export AOS_HOME=<那個夾>`，再 `$AOS_HOME/iface/tool <某工具>; echo $?`（12-09 前是指到 `proto9/home`，已退場；`tool` 照自己的位置找 `tool_lib.py`：裝出來的樹在 `lib/checkers/`，repo 裡在 `py/`）。也可以不裝，直接 `proto9/iface/tool proto9/py/alice/tools/upper`。測試在 `py/tests/tool.sh`。

**退場中（12-07）**：這兩塊是 12-06 的 tool 介面（`NAME.json`、參數走 argv）。12-07 的 tooldef（[spec/tool.md](../archive/spec/tool.md)：只認 `tooldef.json`、參數 JSON 走 stdin）跟它不一致，照 tool.md 第 7 節列著、還沒改；12-07 只小改了入口（只認 `.exec`）與判不了時印 `error: …`。照新規範做的在 [`experiments/agent-1207`](../experiments/agent-1207/README.md)。
