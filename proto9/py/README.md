proto9/py：安裝程式還在用的 6 支介面檢查器（照舊的 spec/iface.md 做）；等照現行規範重做完，再一起進 archive。

# proto9/py：介面檢查器

← [proto9](../README.md)

這夾只剩安裝程式還在抄的檢查器。12-05～12-07 的舊 kernel、舊 agent、`alice/`、`aos-call`、`tool-ls`、`tool-call`、`fake-llm` 與全部測試，12-09 搬進 [`../archive/py/`](../archive/py/)；當時的長說明原樣在 [`../archive/py/README.md`](../archive/py/README.md)（使用者第 276 段「除去符合規範的實作外，全都可以丟進archive」，第 279 段第 1 題選甲）。

| 檔 | 做什麼 |
|---|---|
| `schema-check` | aos 介面檔背後的程式：`schema-check 介面檔 物件`，0 合（印 `ok`）、1 不合、2 用錯或介面壞 |
| `iface-check` | 通用介面檢查：`iface-check [--run=no] [--wait=秒] [--with=程式] A 物件`，照介面規則 v0.1 判斷物件合不合 A |
| `iface-ls` | 列出 `iface-check` 會怎麼讀一棵介面樹，一行一個節點；什麼都不執行 |
| `iface-test` | 拿一個 `ok/`、`bad/` 案例夾跑介面 A，全照預期退 0 |
| `iface_lib.py` | `iface-check` 與 `iface-ls` 共用的那半（讀 `.aosm`、找入口、佈局成員） |
| `tool_lib.py` | tool 介面（[`../iface/tool`](../iface/tool)）用的那半：工具的 JSON 描述在哪、長怎樣、JSON Schema 檢查 |

- **誰在用**：[`../install/install`](../install/install) 把這 6 支抄進 `$AOS_HOME/lib/checkers/`，前 4 支在 `bin/` 放連結；[`../tool/test.sh`](../tool/test.sh) 直接叫 `../py/iface-check`；[`../iface/tool`](../iface/tool) 找 `../py/tool_lib.py`。
- **照什麼做**：舊的介面細則 [`../spec/iface.md`](../spec/iface.md)。現行規範 [`../spec/aos/`](../spec/aos/README.md) 的 iface、iface-check 還沒照著重做（agent-1207 README 列在「還沒排的」）。
- **測試**：這夾自己的測試跟著舊程式進了 archive（它們要用的 `iface-modules-1205`、`iface-dir-1206` 也在 archive）；檢查器現在由 `install/test.sh` 與 `tool/test.sh` 間接量到。
