計畫（審過、照 09 改完，未施工）：把 wca 裡 MaiGPT 頁面那半的檔搬進公司本機的私有 repo `aos-maigpt`（WSL 一份、Windows 一份 clone、GitHub 私有），從 aos 刪掉、留一行指過去；動手等 wca 那一回收工、窗口通知。

← [2026-12-15](../README.md)｜線 `maigpt-move-1215`（只改計畫，沒建 repo、沒搬、沒刪、沒 push）

## 依據（使用者 12-15，逐字）

- 「wca中，maigpt相關的東西，都放在公司本機。~/repo/aos-maigpt一份，複製一份到/mnt/c/code/mine/aos-maigpt。可以的話push到github弄成justty32 private repo」
- 選項框：aos 裡原本那幾份「搬走，從 aos 刪掉」；今天還沒 push 的「照常 push」；新版上到公司頁面「agent 自己上版」。
- 「然後不要硬指到桌面。」「允許存取檔案網址 <- 已經打開了」
- 「不允許再出現"把分頁切到前景"這樣的要求。多去試試看。我管你這的那的，他媽的給我想辦法」
- 「沒關係的，真的，沒關係的。未來我會新開一個aos repo，用於公開展示，然後我們內部的開發我會用另一個private repo。」→ 範圍用「讀不讀得通、好不好維護」裁；主機名、網址、公司名、對話內容不寫的規矩照舊。

## 結論

1. **搬**：`proto9/experiments/maigpt-1209/` 整夾 6 份（本體 0.3.9、載入殼、`deploy`、hook、DOM 紀錄、README），加 `wf/ws/cmain/p9-wca-1214/` 的 18～22。**12、14 留在 aos**（規範出處、15～17 的來由）。之後頁面那半的紀錄寫在 aos-maigpt 的 `notes/`，為了好找，不是他定的規矩。
2. **留**：W 的程式、webchat／wca 規範、p9-wca-1214 其餘 53 份、`thinking/` 34 份、原話 3 份。**先補進 aos**：W 跟分頁之間的協定、起 W 的做法、U3（原本只寫在要搬走的 README）。**改指路**：`proto9/README.md` 那一列（就是「留一行」）、`wcreload.py` 那列與檔頭、17 檔尾、user.md 一格、progress 一條。
3. **新 repo**：本體釘在最上層，其餘收進 `notes/`；第一筆原樣搬入（只拿來源 commit 的內容、`cmp` 與執行位都比），不帶 aos 歷史；直接 `git commit`，同時一條線。
4. **Windows 複本**是 clone，只由 wca 線寫的 `deploy` 寫：只上已 commit 的、沒 `VERSION` 常數就擋（所以來源 commit 要含 0.3.9）、先查複本有沒有被動過；日常 `./deploy --w <W>` 連重載一起做。
5. **GitHub**：`gh api` 回 404 才建、`--private`、push 前後各驗 PRIVATE；形狀掃寫進 `pre-push`，主機名比對是 push 前手動一步、字不落地。第一次照他已給的授權推，之後先不推，等窗口帶回答案。
6. **他動手總共 1 步**（裝殼那次貼上存檔）；搬家本身 0 步。
7. **先後**：wca 線照[交接條件](10-動手任務書與交接.md#二交接條件原樣轉給-wca-線)收工 → 窗口通知 → 照[任務書](10-動手任務書與交接.md)做（第 0 步與第 5 步會停下來等窗口）。下午五點 aos 照常推，跟搬家無關。
8. **要使用者拍板的方向題：沒有。**

## 分檔

| 檔 | 內容 |
|---|---|
| [01-範圍-搬與改字](01-範圍-搬與改字.md) | 搬哪些、22 以後寫哪、aos 要補與改的字 |
| [02-範圍-留的](02-範圍-留的.md) | 留的檔、不在 repo 的東西、`$AOS_HOME` |
| [03-新repo](03-新repo.md) | 目錄、README 大綱與規矩、.gitignore、commit、前三筆 |
| [04-Windows複本與上版](04-Windows複本與上版.md) | clone、`deploy` 的行為（以程式為準）、第一次、日常 |
| [05-GitHub與push](05-GitHub與push.md) | 建 repo、驗 visibility、兩種掃描、之後的 push |
| [06-aos這邊](06-aos這邊.md) | aos 兩筆交件、speccheck、install |
| [07-先後與他動手](07-先後與他動手.md) | 時間線、他的步數、T4 選項框的題 |
| [08-新名字與待裁](08-新名字與待裁.md) | 名字、10 題裁定、必修落點 |
| [09-審查](09-審查.md) | 審查（改完再過，不必再送審） |
| [10-動手任務書與交接](10-動手任務書與交接.md) | 動手那輪的任務書、wca 線的交接條件 |
