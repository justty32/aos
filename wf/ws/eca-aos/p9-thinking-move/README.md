p9-thinking-move 線的工作區：proto8/thinking 整夾搬到 repo 頂層 thinking/（改版後的做法、commit 怎麼交、進度、要調度者親手改的清單）。

# p9-thinking-move：proto8/thinking → thinking/

← [eca-aos 工作區](../README.md)

**接手的人先看「進度」一節**（這台機器 17:00 關機）。codex 的畫面在 `tmux -L p9move attach -t codex`；任務書與 log 在 `~/.aos/scratch/p9-thinking-move/`（`task2.md` 是現行的）。

## 依據

- 使用者 12-09 11:34：派 opus 當指揮、管一隻 codex CLI，把 proto8/thinking 裡屬於 proto9 的搬到 proto9/thinking；一定要設 goal；少寫測試、少跑測試。11:40：派線照「opus 帶隊指揮 sonnet」，sonnet 的位子換成 codex 的 sol（`gpt-6.2-sol`），要 opus 級另一雙眼睛用 astra（`gpt-6.2-astra`）。
- **使用者 12-09 11:44 改了**：「啊，proto8/thinking乾脆直接拉到repo頂層好了」「repo/aos/thinking就好。」→ 不分 proto9、不建 `proto9/thinking/`，整夾原樣搬到 `thinking/`。先前的盤點（判準、[move-table.tsv](move-table.tsv) 166 列）作廢，留著當紀錄。

## 做法

1. 準備（現在）：codex 寫一次性工具 `move2.py`（`--dry-run`／`--apply`），乾跑一次，出報告（夾外連進來的、夾內連出去的、寫死路徑的程式、要調度者手改的）。
2. 等調度者說「可以搬了」：`move2.py --apply`（整夾 rename＋改連結＋改程式裡寫死的路徑）→ 指揮驗收 → 一筆 commit 交掉。
3. 收尾：全庫殘留搜尋一次、連結存在性檢查一次、短報告。

## commit 怎麼交（已讀 `wf/tools/commit_queue.py` 確認）

- commit-request 沒有整夾／改名的交法：`--files` 要逐檔列（給資料夾會被擋），`--rm` 也逐檔。
- 一筆 submit 就夠：`--files` 列 `thinking/` 底下全部檔（2341 個，**去掉 30 份 `_index.json`**，生成物不准點名）＋夾外改過的檔，`--rm` 列 `proto8/thinking/` 全部 2341 個（含 `_index.json`）。路徑總長約 26 萬 bytes，在 argv 上限內；最大的檔 413 KB，沒超過 1 MB 門檻；新路徑沒有被 `.gitignore` 擋的。git 看內容一樣，會自己認成改名，歷史接得上。
- 同一筆要一起改：`wf/tools/index_gen.json` 範圍 `proto8/thinking` → `thinking`（排隊在快取樹裡跑的是這筆的版本，`thinking/**/_index.json` 會在新位置重生）、`wf/tools/commit_queue.py` 的共用索引路徑（`SHARED_RE`、`day_path`、`month_path`、新日索引的深度判斷）、`wf/tools/index_gen_desc.json` 的路徑鍵。
- 擋得住這筆的：任何 `proto8/thinking/` 底下的檔被別線 claim（現在 `2026-12/09/跑到一半多長出一個領域-1209.md` 被 rec-domain-1209 佔著）、交件時工作樹裡 thinking 底下有別人沒交的改動。
- `wf/progress.json` 是共用檔，只收 `progress_upsert` 操作；裡面有連到 thinking 的就另外一筆 op 交。

## 要調度者親手改的

乾跑報告出來後整理到 [for-dispatcher.md](for-dispatcher.md)。

## 進度

- 11:41 盤點（舊任務）完；11:44 任務改版，codex 當時只讀了檔、沒動 repo，工作樹乾淨。
- codex：thread `01a258e6-b11c-7f23-b26e-b6e3d7059e40`（gpt-6.2-sol，`--approve-for-me`）。goal 用畫面裡打 `/goal …` 設、`~/.codex/goals_1.sqlite` 唯讀查到 status=active；改版時再打一次 `/goal` 選「Replace current goal」換成準備段的完成條件。停了 0 次（改版那次是指揮按 Esc 叫停的）。
- 11:54 準備段做完（codex 自己報 goal achieved，約 8 分鐘）：`~/.aos/scratch/p9-thinking-move/move2.py`（`--dry-run`／`--apply`）、`dryrun-report.md`、`move2-plan.json`。之後在畫面打 `/fast`，畫面回「Service tier set to priority」、狀態列變「high fast」（使用者 11:50 要的）。
- 乾跑數字：要搬 2346 個（比早上多 5 個，別線今天新加的）；工具會自動改 1023 個檔——夾外連進來的連結 385 檔 2362 處、夾內連出去的 558 檔 1644 處、程式與設定裡寫死的 99 檔 477 處（其中 91 處只列不自動改，見下）、其他文件裡的字樣 45 檔 459 處。不自動改：thinking 自己裡面的舊字樣 154 檔 879 處（B-hist）、規矩文件 25 處＋紀錄類 198 處（B-rule）、指定不准改的 17 檔 71 處（HOLD）、`wf/progress.json` 5 處；生成物 6 處交給排隊重生。清單在 [for-dispatcher.md](for-dispatcher.md)。
- 程式要手改的（搬的那次一起做）：`wf/tools/commit_queue.py` 六處（`SHARED_RE`、`day_path`、`month_path`、`ls-files` 兩個 pattern、新日索引深度 4→3）；`proto8/templates/tests/test_daily.py:28` 的 `REPO / "thinking"` 改 `REPO.parent / "thinking"`（REPO＝proto8）；`proto8/frontend/aos-user/zone.py:2` 註解。其餘 79 處是程式註解裡從 proto8 算的 `thinking/…`，搬後讀成從 repo 根算也對，不改。`index_gen.json` 的 `codemap.skip_top` 那個 `"thinking"` 搬後沒作用，留著不動。
- **下一步：等調度者說「可以搬了」**。搬前確認：`git status` 在 `proto8/thinking/` 底下乾淨、`commit-request claims` 沒有 `proto8/thinking/` 的檔；然後在同一個 codex session 換 goal 跑 `--apply`。
