精簡工人 C（線 wf-tidy-1214）的報告：wf/public/ 24 份 .md 做內容精簡，改了 19 份，總量從 132205 B 降到約 124.3 KB，沒丟任何使用者原話。

# 精簡 C：wf/public/

← [README](README.md)｜交接書 [02](02-交接書.md)

範圍是 `wf/public/*.md`（不含 `tools/`）。沒 commit、沒 add、沒跑 index_gen，也沒刪檔或新增檔。`wf/public/入庫紀錄.md` 開工前就已經是刪除狀態，不是本批刪的。

## 每檔前後 bytes

| 檔 | 前 | 後 | 刪了什麼 |
|---|---|---|---|
| README | 8206 | 8054 | 主題表裡的沿革括號（`_main` 11-17、11-18 起）；投稿第 2 步「部長」沿革；user-zone-mail 那一列改寫 |
| pitfalls | 8982 | 8778 | 工作區 11-22 沿革；`_main` 段改成現在式；11-15／11-18 S3／S6 起 |
| recipes | 8477 | 8249 | `~/aos-home` 子句；整列「寄信問使用者（aos-user send／verify）」；「寄 decide」改成「拿去問他」 |
| patch-and-commit | 8903 | 8876 | 「11-23 起沒有部長」；「別部」改成「別線」 |
| sol-crew | 8459 | 8107 | `~/aos-home` 掛法改成現在式；兩處「11-14 那時 sol-high」；必讀清單的代價段（決策理由）；第 6 點的踩坑經過 |
| 活樹旁邊 | 9548 | 8033 | 開頭整段 `~/aos-home`／`.old-1122`／兩台起樹日期；11-17、11-18 S3、12-04 沿革；指向 `proto8/archive/aos-home`、`archive/tree-swap` 的連結與句子；清單裡的 `~/aos-home`；「各部」改成「各線」 |
| 派線與任務書 | 7822 | 7707 | `~/aos-home` 踩坑經過改成條件句；「當時是 codex 線」；codex 段的「已被取代」與舊改寫說法；標題「codex 年代」改成「codex 隊員」 |
| user-zone-mail | 4573 | 1876 | 專區機制全刪：aos-user send、schema、每小時 10 封、公告、mailbox_read archive、verify、via cli。留下寫題目心得、讀留言、回「好」不等於做完、授權只蓋那個檔 |
| 行程與環境 | 5767 | 4459 | `~/aos-home` 起樹整條、11-23 舊做法留底；踩坑經過（4 分 20 秒、4.5 小時、35 秒、test_rm_keep） |
| 整理與拆檔 | 4271 | 3908 | 整節「需要裁示要寄使用者專區」；simple_tools submodule 沿革 |
| 審查與實測 | 6588 | 6485 | 「報表」踩坑經過；「當時是 codex」 |
| 改文件與知識庫 | 6408 | 6375 | 「抓到過」改成「例」（原話留著）；「12-09 拆檔那次」 |
| 設計與查證 | 5166 | 5018 | 專區、decide、11-22 搬家沿革；「轉述錯過一次」；「decide 信放專區」 |
| 共用工作樹與git | 4430 | 4235 | 三處踩坑經過括號 |
| team-patterns | 2988 | 2822 | 專區信、decide／verify／chore、done_when、schema 鍵、aos-user verify |
| 建置與相依 | 1812 | 1707 | 三處「11-17 起改 Makefile」改成現在式；踩坑經過 |
| 發佈前檢查 | 3845 | 3782 | vcpkg 舊例與 11-17 括號 |
| 等隊員與讀信 | 4068 | 4011 | 一句決策理由 |
| model-notes | 5904 | 5873 | 「（11-19 線 aosgdb-lib-1119）」 |

沒改的 5 份：Windows與WSL、claude子agent、gate與鎖、定義與換定義、權限與沙箱。

## 驗收

- **LOST**：10 條，都不是使用者原話，所以沒有刪到任何原話：
  - user-zone-mail 的「留言」：這是專區 answer_line 的格式範例。
  - 審查與實測的「報表」：AI 寫的踩坑敘述。
  - 整理與拆檔的「等使用者」「需要裁示」：progress 標記與術語，跟著專區那一節刪掉。
  - 活樹旁邊的「存檔即生效／要重抄」「活樹的 `lib`／`templates`／`knowledge` 是複本、重抄才生效」：已作廢的舊做法。
  - 派線與任務書的「不碰 `~/aos-home`、跑完把起的行程收掉」「程式品質與正確性審查」「中斷後恢復」：AI 寫的引語與舊繞法。
  - 行程與環境的「起樹、停樹」：被刪連結的節名。
- **殘留 grep**：剩下的每一筆都是現在式結論（「改成絕對路徑」「原本就紅的另列」「後來被推翻的」這類）。
- **`check_anchors.py wf AGENTS.md`**：退 1，有兩條。一條是 `CLAIMS.md:41`，原本就壞。另一條 `tree/README.md:15 -> workflows/dev-env/03-換機.md#家機照做…` 不是本批弄壞的：`dev-env/03-換機.md` 工作樹裡有別人未交的改動，不在我的清單。
- 被錨定的標題都沒動。

## 拿不準（沿革句已刪、內容留著）

- README 第 5 行的「各 ok-* eca、sol／astra fsm、頂層 repo-aos」，以及投稿流程（寄 eca-aos、`wf/org`）。
- sol-crew 整份、recipes「隊員」段、等隊員與讀信：講 agent-fsm／sol 打雜工、`kits/`、`subagent`、`clock_register`、`mailbox_peek`、`peek_now_time`。
- **活樹旁邊整份**講的是 proto8 那一代的活樹（install.py、knowledge／frontend 即時生效、`.stack`、`wf/tree/`、eca-aos 點名）。現行的 `~/aos9` 不適用，公司那台的 `~/aos-home` 沒查過，所以也列為整份過時候選（見下）。
- 行程與環境「在 agent 的 shell 裡起活樹」一節（proto8 的 `aos-exec root`）；pitfalls「暫存樹編 cpp」「試真東西別碰原件」（`aos-daemon-ctl`）；定義與換定義、gate與鎖、權限與沙箱（`aos-asuser`）、審查與實測的 daemon 表：都是 proto8 指令。
- Windows與WSL 的 `/mnt/c/code/mine/simple_tools/aos`（公司那台的舊設定）。
- user-zone-mail 的「使用者多半在看全景頁」。
- 派線與任務書「codex 隊員的坑」：12-09「點名用 codex CLI」是現行規矩，所以留著，標題改成「平常不走 codex，留作參考」。
- **pitfalls 標題「暫存樹編 cpp 的 C++：make 目標要用 `<名字>_main`」**被活樹旁邊錨定，照規矩保留原文，但內文現在寫的是「目標名不用加 `_main`」，標題跟內文相反。建議下一批把標題和活樹旁邊那個錨點一起改。

## 整份過時候選

- `wf/public/活樹旁邊.md`
  - 為什麼：整份講 proto8 活樹，`~/aos9` 不適用。
  - 誰還連著它：aos-teams.md、aos-teams/06、pitfalls、recipes、行程與環境、派線與任務書、patch-and-commit、設計與查證、README。
- `user-zone-mail.md` 不算候選：刪完還有約 1.9 KB 現行的寫題目心得。
  - 檔名與 `_index.json` 還寫著「專區」，檔頭一句已改，生成物由排隊重生。
  - 建議拆檔那一批改檔名。
  - 還連著它的有：README、team-patterns、設計與查證、活樹旁邊、`wf/workflows/dispatch/kits/card.md`。

## 講地盤 `wf/ws/<上層>/<名字>/` 的地方（沒改寫）

- `README.md:43`（投稿第 1 步）
- `改文件與知識庫.md:9`、`:44`
- `發佈前檢查.md:37`

## 清單外看到要改的

- `wf/workflows/dispatch/aos-teams.md:19` 與 `:39`「### 2. 問使用者：寄專區，題目會出現在全景頁」：專區已退場。
- `wf/workflows/common/user.md` 的子 agent 模型那格：還有「專區」「11-23 改」這類沿革。這一批照交接書不動。
- `wf/workflows/dispatch/kits/card.md:14`：還寫著「`aos-user send --kind decide` 寄進使用者專區、做法照 user-zone-mail」，那些做法本批已從 user-zone-mail 刪掉。
- `tree/README.md:15` 的壞錨點：`dev-env/03-換機.md` 的改動造成的，交給改那份的工人。
