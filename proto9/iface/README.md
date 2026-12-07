aos 自己的介面放這裡（`$AOS_HOME/iface/`，proto9 的 home 裡 `iface -> ../iface`）：目前是 tool 介面與 tools 介面（12-06 晚，線 tool-iface-1206）。

# proto9/iface：aos 自己的介面

← [proto9](../README.md)｜條文：[spec/tool.md](../spec/tool.md)｜介面怎麼判：[spec/iface.md](../spec/iface.md)

跟 `$AOS_HOME/bin/`（指令與檢查器）並排的標準位置（12-06【擬】；12-07 agent 第 113 段 `$AOS_HOME` 照 apt 佈局，`iface/` 就是其中一格）：agent 與工具要「拿 aos 的介面量」時，到 `$AOS_HOME/iface/<名>` 找。

| 檔 | 是什麼 | 用法 |
|---|---|---|
| `tool` | tool 介面（規則 1 的可執行檢查程式）：叫得動＋旁邊一份好的 `NAME.json`（`name`、`description`、`inputSchema` 是 JSON Schema） | `iface/tool tools/upper`；0 合（不印）、1 不合、2 用錯或判不了（判不了時 stdout 第一行 `error: …`）；資料夾工具只認 `.exec` 入口（12-07） |
| `tools` | tools 介面：一個工具夾，裡面每支都合 `tool` | `iface/tools alice/tools` |
| `tools-cases` | `tools` 的 `iface-test` 夾具（腳本，造 ok/bad/why；6 好例、23 壞例） | `iface-test iface/tools iface/tools-cases` |

在自己的殼裡試：`export AOS_HOME=~/repo/aos/proto9/home`，再 `$AOS_HOME/iface/tool $AOS_HOME/bin/alice/tools/upper; echo $?`（home 的 `bin` 連到 `py/`，`alice` 順便在裡面）。測試在 `py/tests/tool.sh`。

**退場中（12-07）**：這兩塊是 12-06 的 tool 介面（`NAME.json`、參數走 argv）。12-07 的 tooldef（[spec/tool.md](../spec/tool.md)：只認 `tooldef.json`、參數 JSON 走 stdin）跟它不一致，照 tool.md 第 7 節列著、還沒改；12-07 只小改了入口（只認 `.exec`）與判不了時印 `error: …`。照新規範做的在 [`experiments/agent-1207`](../experiments/agent-1207/README.md)。
