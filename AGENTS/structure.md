# AGENTS/ 的結構

規定這個資料夾怎麼擺。內容上的規則在 [rules.md](rules.md)。這套結構來自 cultist 與 rimworld 兩個專案，12-25 由 `wf/` 轉過來。

## 頂層有什麼

| 項目 | 角色 |
| --- | --- |
| `index.md` | `AGENTS/` 直接底下每一項的一句話描述 |
| `user.md` | 他的偏好與確認邊界，加上被派出去的 agent 要守的規矩。每個 session、每隻被派的 agent 都讀，所以整份一頁、不拆 |
| `handoff.md` | 交接，只留一條 |
| `structure.md`、`rules.md` | 本檔；內容規則與大小上限 |
| `skills.md`、`skills/` | 他一句話背後的整套流程。單層，索引開場就讀 |
| `memory.md`、`memory/` | 不知道就會做錯的事，一件一則，很短。單層，索引開場就讀 |
| `notes.md`、`notes/` | 分類別的筆記，`.md` 之間用連結走 |
| `library.md`、`library/` | 用查的資料，JSON 索引，葉子是 `.md` |
| `tools.md`、`tools/` | 指令與腳本 |
| `ws/<impl\|keep\|main>/` | 工位：`README.md` 管什麼與守哪幾條、`now.md` 手上那件、`map.md` 檔案地圖（`tools/codemap` 產生，不手改） |
| `progress.json`、`progress/`、`inbox/` | 活狀態，見 [rules.md](rules.md#活狀態)。是資料，格式歸讀寫它的程式管 |
| `source/` | aos 的 agent 定義，格式照 aos 的 source |

## 東西該放哪

| 放哪 | 判斷 |
| --- | --- |
| `skills/` | 一整套步驟，他一句話就會要你做 |
| `user.md` | 他的偏好、確認邊界 |
| `memory/` | `user.md` 沒有、不知道就會做錯、十行左右講得完 |
| `notes/` | 某類工作用得到、比 memory 長的整理；或機器與隊伍的現況 |
| `library/` | 要查才用得到：踩過的坑、格式契約、測試數據 |
| `tools/` | 手動做過兩次以上的指令 |
| repo 的 `thinking/` | 哪天討論、決定、規劃、調查、實測了什麼。`AGENTS/` 只放在這個 repo 做事的規矩、做法與還沒完的事 |
| `proto8/knowledge/`、`proto9/install/handbook/` | 出廠給樹裡 agent 讀的 |
| `proto9/spec/` | 條文 |

一份檔同時有規則、流程和知識，就是該拆的訊號。`user.md` 是例外，原因寫在上面。

## 索引

- 每個檔案都要能從 `index.md` 順著導航走得到，JSON 索引也算。`progress/`、`inbox/`、`source/` 是資料，只列到資料夾。
- 新增、改名、刪除時，同一次修改就更新對應的索引。
- 下層檔不往上連 `../AGENTS.md`，除非在講那裡的規則。

## skills 與 memory

單層：一個東西一個資料夾，底下不再分類。

| 檔案 | 內容 |
| --- | --- |
| `index.md` | 每項剛好一行：`- [名稱](名稱/主檔)：短短一句`，整份不超過 4 KB |
| `index-detail.md` | 每項一節 `## 名稱`：他可能怎麼說、會做什麼、做到哪、要先問的 |
| `<名稱>/SKILL.md` 或 `<名稱>/memory.md` | 主檔；細節與範本放旁邊，由主檔連過去 |

主檔開頭有 frontmatter：`name`（跟資料夾同名）、`description`；skill 另有 `walked`；memory 另有 `type`：`user`、`feedback`、`project`、`reference`。

skill 裡寫「做完的樣子」只用看得到的條件：檔案存在、指令回傳什麼、表格填滿。

## library

每個資料夾一份 `_index.json`（aos 的索引格式，`index_view` 讀得懂），一項寫成一行：

| 欄位 | 用在 | 意思 |
| --- | --- | --- |
| `description` | 全部 | 一句話，看得出該不該打開 |
| `index` | 子資料夾 | 下一層索引的路徑 |
| `keywords` | 葉子 | 會拿來搜的詞 |
| `basis` | 葉子 | 對照哪個版本，寫 `aos@<commit>` |
| `verified` | 葉子 | 最後一次查證的日期；搬來時沒重驗的是舊檔最後一次修改的日期 |
| `evidence` | 葉子 | 證據等級，見 [rules.md](rules.md#library-的證據標記) |

一份索引超過 15 項或 6.5 KB，就再分子資料夾（`tools/_index.json` 不受 15 項限制）。不要用 `$ref` 當鍵，它在 aos 有特殊意義。

## notes

`notes/<類別>/<檔名>.md`：`dev/`（開發）、`team/`（派工與隊伍）、`deploy/`（機器與部署）、`aos/`（aos 的安裝與活樹）、`history/`（舊事，不維護）。導航寫在 `notes.md`；某類超過 8 篇可以有自己的 `index.md`。

## tools

- 平放在 `tools/` 的是互相 import 的一群（交件、進度、檢查、暫存樹）加最常用的指令，不拆開。
- 自成一塊的各一夾：`tidy/`（搬檔、改連結、表格）、`codemap/`、`spec-zh/`。
- `agent/`：照 aos 工具格式的，一支一夾：`tooldef.json` 加可執行的 `.exec`。`normal/`：其他小工具，一支一夾。
- 每層一份 `_index.json`：指令那項寫 `description` 與 `writes`（會寫到哪，不寫填 `none`），它的模組與測試用 `parts` 列。

## 太大怎麼拆

上限在 [rules.md](rules.md#大小上限)。`X.md` 快到上限時：

1. 建同名資料夾 `X/`，把細節照主題搬進去，一個主題一個檔。
2. `X.md` 留必要的簡介，加上 `X/` 每個檔案一行的導航。
3. 導航又太長，就搬成 `X/index.md`。

搬檔會斷什麼、怎麼驗，見 [splitting-files](notes/dev/splitting-files.md) 與 skill [refactor](skills/refactor/SKILL.md)。

## 命名與連結

- 檔名用小寫英文與連字號。例外：`SKILL.md`、`README.md`（`source/`、`ws/`、工具夾）、aos 規定的 `_index.json`、`tooldef.json`、`.exec`，以及程式檔。
- `X/` 內的檔名不重複 `X` 當前綴。
- 文件之間用相對路徑連結；搬檔用 `tools/tidy/fix_moved_links.py` 一起改。
