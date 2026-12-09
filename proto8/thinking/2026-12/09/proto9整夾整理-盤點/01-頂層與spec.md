proto9 頂層每一項與 `spec/` 根層每一檔的去留表：是什麼、多大、最後實質改動、符合規範的實作有沒有實際用到它（附 檔名:行號）、建議、搬走會斷什麼。
← [入口](../proto9整夾整理-盤點.md)｜下一份 [02-experiments](02-experiments.md)

## 欄位怎麼讀

- **大小**：git 追蹤的檔數／位元組（`git ls-files` 加總；不含被 `.gitignore` 擋的 `build/`、`__pycache__`）。
- **最後改**：最後一筆碰到它的 commit 日期；括號是「那筆只改了說明，再往前一筆有實質改動」的日期。
- **被用到**：`experiments/agent-1207`、`install/`、`tool/` 的**程式與測試**有沒有 import、叫、讀、複製它。只出現在 README、註解的不算。
- **斷什麼**：搬進 archive 後，有路徑或連結指到它的檔數。K＝留下來的 proto9 檔（`README.md`、`spec/aos/`、原話、agent-1207、install、tool、user-advice、iface）；A＝一起進 archive 的 proto9 檔；T＝`proto8/thinking/`（之後大多會搬進 `proto9/thinking/`）；W＝其他地方（多是 `wf/ws/` 的筆記）。K 裡如果是程式，就逐條列出來。

## proto9 頂層

| 項 | 是什麼 | 大小 | 最後改 | 被用到（證據） | 建議 | 斷什麼 |
|---|---|---|---|---|---|---|
| `README.md` | proto9 的入口；現在大半是 11-25～12-07 各實驗的長說明 | 1／31,794 | 12-09 | 入口 | **留，改寫成短的**（03 有大綱） | — |
| `spec/` | 規範夾（細項見下一節） | 79／510,282 | 12-09 | install 複製 `spec/aos/home.md`（`install/install:176`） | 分檔看 | — |
| `experiments/` | 試驗夾（細項見 [02](02-experiments.md)） | 718／7,138,782 | 12-09 | — | 分夾看 | — |
| `install/` | 安裝程式：把 agent-1207、檢查器、工具包、iface 抄成一棵 `$AOS_HOME` | 7／63,917 | 12-09 | 本身就是實作（`spec/aos/home.md`） | **留** | — |
| `tool/` | 最小工具包七支（照 tooldef 包好） | 24／103,970 | 12-09 | install 抄它（`install/install:20,71-73`）；agent-1207 的測試叫它的 `lib/aostool/call.py`（`experiments/agent-1207/tests/22-round17.sh:130-135`） | **留** | — |
| `user-advice/` | 三份：他 12-06 親手寫的核心規範與 kernel 規範 v0.1.0，以及 AI 照他口述擬的呼叫格式大檔（12-08 起凍結，第 1～215 段原話在裡面） | 3／426,604 | 12-08 | 沒有程式用；規範的原話與 `spec/aos/map/` 指它 | **留**（原話的一處；核心規範一字不動） | — |
| `py/` | 12-05～12-07 的 Python 實作：舊 kernel、舊 agent、`alice` 等 19 個程式檔（已被 agent-1207 取代）、檢查器六支 `schema-check iface-check iface-ls iface-test iface_lib.py tool_lib.py`、README、63 個測試檔 | 89／317,912 | 12-09 | **檢查器在用**：install 抄六支（`install/install:18,61-63`，連進 `bin/`：`:168-170`）；`tool/test.sh:71-72` 直接叫 `py/iface-check`；`iface/tool:19-24` 找 `../py/tool_lib.py`。**舊 kernel、agent 沒人用** | **拿不準**（[04 第 1 題](04-拿不準.md#第-1-題-py-與-iface)；推薦：檢查器六支與 README 留，其餘 82 檔進 archive） | K 7（程式：上面三處，另 `install/test.sh:105` 是註解）、A 31、T 29、W 8 |
| `iface/` | 介面檔四支：`tooldef`（現行）、`tool`、`tools`、`tools-cases`（12-06 舊 tool 介面） | 5／20,516 | 12-09 | **在用**：install 整夾抄成 `$AOS_HOME/iface/`（`install/install:19,77`）；`install/test.sh:60,74,109-114` 量 `iface/tool`、`tools`、`tooldef`；`tool/test.sh:72` 用 `iface/tooldef` | **留**（第 1 題一起問要不要拆掉舊三支） | K 5（程式：`install/install:19,76`、`tool/test.sh:72,103`） |
| `home/` | 12-06 的固定 `$AOS_HOME`；12-09 已退場，只剩一份說明 | 1／2,382 | 12-09 | 沒有 | **進 archive** | K 4（`install/README.md:7`、agent-1207 README、`spec/aos/map/home.md` 純文字）、A 9、T 9、W 4 |
| `cpp/` | C++：`aos-procfs`、`aos-daemon`、`aos-exec`、`third_party/nlohmann/json.hpp`（11-25～12-06，照 11-26 的 daemon 想法） | 111／2,798,865（另有被擋的 `build/` 約 14 MB） | 12-06 | 沒有 | **進 archive** | K 1（README）、A 24、T 12、W 2 |
| `docs/` | 11-25 介面草稿、可抄的做法、12-03～12-04 的 artifact 源檔與 `refs/` 報告 | 48／1,910,164 | 12-08 | 沒有 | **進 archive** | K 1、A 3、T 30、W 11（其中 5 份是凍結的 `wf/workflows/tidy/reports/`） |
| `mini-sandbox/` | 11-27 的最小沙箱原型（`systemd-run`＋`unshare`、網路／llm kernel） | 33／579,035 | 12-06（12-02） | 沒有 | **進 archive** | K 1、A 2、T 5、W 1：`proto8/kernels/README.md:5` 有一條連結 |
| `pi-sandbox/` | 11-27 pi 住進 aos-daemon 沙箱的原型 | 10／121,349 | 12-06（12-05） | 沒有 | **進 archive** | K 1、A 7、T 1、W 0 |
| `thinking/` | 還不存在；p9-thinking-move 線正在把 proto8/thinking 的 proto9 討論搬來 | — | — | — | **留** | — |

## `spec/` 根層

| 檔 | 是什麼 | 大小 | 最後改 | 被用到（證據） | 建議 | 斷什麼 |
|---|---|---|---|---|---|---|
| `spec/aos/` | 現行規範（tag `spec-1209` 起） | 62／290,060 | 12-09 | install 抄 `home.md`（`install/install:176`） | **留** | — |
| `spec/aos-原話.md`＋`spec/aos-原話/` | 他對規範說的話（第 216 段起）的入口與分件 | 12／102,868 | 12-09 | 沒有程式用 | **留** | — |
| `spec/README.md` | 12-01～12-06 舊規範的入口，兼 `spec/` 夾的入口 | 1／27,120 | 12-08 | 沒有程式用；`spec/aos/README.md:3`、`spec/aos-原話.md` 的「上一層」連結指它 | **留路徑、換成短入口**（spec-tidy 交接書 09 已排好全文） | 換內容不斷連結；直接搬走會斷 K 2、A 11、T 21 |
| `spec/iface.md` | py 檢查器照著做的介面細則與 schema-check 格式；第 1 節是他寫的介面通用規範 v0.1 原字 | 1／62,553（工作樹有 spec-tidy 未交的改動） | 12-08 | 沒有程式讀它；**py 檢查器照它做**（檔頭第 1 行）；`spec/aos/map/iface.md:6` 指它是 v0.1 原字所在 | **拿不準**（第 1、2 題；推薦：照 spec-tidy 精簡後留，跟檢查器同去留） | K 4、A 25、T 35、W 2 |
| `spec/obey.md` | 舊 `py/aos-kernel` 照著做的 obey（12-05）；現行 `aos/kernel.md` 沒有 obey | 1／4,075（工作樹有未交改動） | 12-08 | 只有舊 kernel（`py/aos-kernel:2,8`、`py/aos-kclient:6`）用；agent-1207 不用 | **拿不準**（第 2 題；推薦：跟舊 kernel 一起進 archive） | K 1（`spec/aos/README.md:23`）、A 3、T 8 |
| `spec/concept.md` | proto9 概念 8 條（12-01～12-06），沒搬進 `aos/`，「不算現行也不算作廢」 | 1／6,893 | 12-08 | 沒有 | **拿不準**（第 2 題；推薦：原樣進 archive） | K 1（`proto9/README.md`）、T 6 |
| `spec/tool.md` | 12-06 舊 tool 介面條文；§1 已被 `aos/tooldef.md` 取代，§2～§4、§7 是舊程式的細則 | 1／16,713 | 12-08 | 沒有 | **拿不準**（第 2 題；推薦：原樣進 archive） | K 1、A 5（`iface/README.md`、`py/README.md` 等）、T 6 |

數字出處：計數由 sonnet 蒐集員掃 `git ls-files` 的文字檔（proto9 裡的相對連結照所在夾解開），T、W 兩欄我用 `git grep -l -E 'proto9/<項>([^A-Za-z0-9_.-]|$)'` 重數過（蒐集員的 T 欄漏算很多，例如 cpp 它數 1、實際 12）。只寫名字、沒寫路徑的提及不算。
