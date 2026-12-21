wca-sandbox-1221：wca（test、新的 test-2）關進 ns 沙盒的三段做法：第一段（只有工具）暫存樹 13 條驗過、不用換版；第二段改 repo 檔走「複本進、檢查過出」；第三段 shell 在箱子裡再關一層（f518db5a7）、hook 改 python3 -I（06ae3fa7d），要換版；活樹指令交 alt。

← [2026-12-21](../README.md)

線 wca-sandbox-1221，12-21，alt 派。依據：他 12-21「wca感覺也是能派上用場了。還算可靠，盡量用吧…可以再掛一隻wca。試試看讓他改檔案吧」「namespace啥的記得設。這條路的最後一步是給他shell，和執行python的能力。相關bwrap啥的記得弄好。名字的話用test-2就好」。流程：sonnet 蒐集、opus 匯總、fable 設計、opus 細化、沒參與的 opus 審、採納表；程式 sonnet 寫、opus 審；記錄一部分由 sol9 寫。活樹沒碰。

| 檔 | 是什麼 |
|---|---|
| [01-collect](01-collect.md) | 蒐集來的事實（活樹現況、ns 程式、這台的 bwrap、金鑰在哪、逃出路線） |
| [02-design](02-design.md) | fable 的設計：三段 |
| [03-plan](03-plan.md) | opus 細化：R1（工作夾裡的 json.py 會被 hook 的 `python3 -c` 載入）、R2、R3 |
| [04-review](04-review.md) | 沒參與的 opus 審查與採納表 |
| [05-stage1-results](05-stage1-results.md) | 第一段在暫存樹的 13 條結果 |
| [06-stage2](06-stage2.md) | 第二段：改 repo 檔的流程與驗證（sol9 寫，opus 看過） |
| [stage2/](stage2/) | `handin.sh`、`takeback.py`：交進去與拿回來 |
| [07-live](07-live.md) | 給 alt 的活樹指令（第一段、第三段）與各步風險 |

要他看的：test-2 的工作夾 `~/aos/scratch/wca-work-1221-test-2` 與備份夾 `~/aos/scratch/wca-test-bak-1221` 兩個名字；`kernel rm --kill test`（刪活樹實例，有備份）要他點頭；交進去的 repo 檔會送到 MaiGPT 網頁。
