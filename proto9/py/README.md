proto9/py：介面檢查程式 iface-check，照現行規範 iface-check 0.2.1 與介面通用規範 0.3.0 做（12-10 重做，線 p9-iface-redo-1210）。

# proto9/py：介面檢查程式 iface-check

← [proto9](../README.md)

照 [`../spec/aos/iface-check.md`](../spec/aos/iface-check.md)（0.2.1）與 [`../spec/aos/iface.md`](../spec/aos/iface.md)（0.3.0）做。使用者 12-10 第 342 段：做滿含 kind（①乙）、認種類先看登記再看實際（②丙）、只留 iface-check（③甲）、舊細則 `spec/iface.md` 不照（④丙）。舊的 `schema-check`、`iface-ls`、`iface-test`、`iface_lib.py`、`tool_lib.py` 還在這夾、照舊的 `spec/iface.md` 做，等安裝的測試跟上就照③甲搬進 [`../archive/py/`](../archive/py/)（`iface-test` 已改成用新的叫法叫 iface-check）；更早的舊程式與測試 12-09 就搬了，說明在 [`../archive/py/README.md`](../archive/py/README.md)。

| 檔 | 做什麼 |
|---|---|
| `iface-check` | 程式本身（根基 C，切法 `C iface <子指令>`）：`iface-check iface check [-t 秒] [--run=no] [--with=程式] 介面 target`，兩個都是絕對路徑；介面也可以是 `kind ls` 上的種類名。另有 `iface timeout`、`iface rules`、`iface readonly ls/add/rm`、`iface kind ls`。`iface-check --help` 有全文 |
| `ifacejudge.py` | 判的那半：介面通用規範第 1～5 條，一次 check 共用一個時限，到時整組收掉 |
| `ifacelayout.py` | 讀的那半：介面夾的 `.aosm`、它指的 iface meta 與 `"layout"`、入口、成員、叫不叫得動（只看型態與執行權） |
| `ifacekind.py` | 照種類判：先看 target 的登記（`.aosm` 的 `"meta"` 指的 meta.json 的 `"ext"`），沒登記才對 target 叫唯讀呼叫 |
| `ifacecall.py` | 照種類判時對 target 的那一次呼叫（基礎通用規範・呼叫第 2～6 條，從呼叫端這邊做） |
| `kinds/` | 認得的種類，一種一個 JSON 檔（現在 `agent`、`eca`、`kernel`）；加一種就加一個檔，程式不用改 |
| `test.sh`、`test-kind.sh` | 測試：`proto9/py/test.sh [工作夾]`，用 `HOME=工作夾/home` 跑，存的設定不碰自己的家目錄 |

- **存的東西**：預設時限與 readonly 名單存在 `~/.aos/iface-check/`（不在 `$AOS_HOME` 底下，安裝佈局規範第 12 條）。readonly 還沒 add／rm 過時，就是各種類要叫的那幾個。
- **誰在用**：[`../install/install`](../install/install) 把 iface-check 與它的模組、`kinds/`（還有上面那五支舊的）抄進 `$AOS_HOME/lib/checkers/`，`bin/iface-check` 連過去；[`../tool/test.sh`](../tool/test.sh) 直接叫 `../py/iface-check`；[`../iface/tools`](../iface/tools) 跑旁邊的 `tooldef`。
- **規範沒寫、這支自己定的**：寫在 `ifacejudge.py` 檔頭標 own 的那幾條，與 [`wf/ws/eca-aos/p9-iface-redo-1210/for-dispatcher.md`](../../wf/ws/eca-aos/p9-iface-redo-1210/for-dispatcher.md) 的「替使用者定的事」。
