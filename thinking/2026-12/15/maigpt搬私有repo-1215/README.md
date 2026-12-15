計畫（待審，未施工）：把 wca 裡 MaiGPT 頁面專屬的檔搬進公司本機的私有 repo `aos-maigpt`（WSL 一份、Windows 一份 clone、GitHub 私有），從 aos 刪掉、留一行指過去；照計畫 20 的審查 21 的裁定對齊。

← [2026-12-15](../README.md)｜線 `maigpt-move-1215`（只擬計畫，沒建 repo、沒搬、沒刪、沒 push）

## 依據（使用者 12-15，逐字）

- 「wca中，maigpt相關的東西，都放在公司本機。~/repo/aos-maigpt一份，複製一份到/mnt/c/code/mine/aos-maigpt。可以的話push到github弄成justty32 private repo」
- 選項框：aos 裡原本那幾份「搬走，從 aos 刪掉」；今天還沒 push 的「照常 push」；新版上到公司頁面「agent 自己上版」。
- 「然後不要硬指到桌面。」「允許存取檔案網址 <- 已經打開了」
- 「不允許再出現"把分頁切到前景"這樣的要求。多去試試看。我管你這的那的，他媽的給我想辦法」

## 結論

1. **搬 10 份**：`proto9/experiments/maigpt-1209/` 整夾 4 份（腳本、DOM 紀錄、hook、README），加 `wf/ws/cmain/p9-wca-1214/` 的 12、14、18、19、20、21（真頁面的單與紀錄、頁面那半的計畫與審查；12、14 交審查裁）。p9-wca 線正在 aos 工作樹做的 `deploy`、`maigpt-loader.user.js` 若在來源 commit 之前交進 aos，也一起搬。**22 以後**頁面那半的單、紀錄、計畫一律直接寫進 aos-maigpt，aos 的檔與 commit 訊息不寫頁面細節。
2. **留**：W 的程式、webchat／wca 規範、p9-wca-1214 其餘 51 份設計與施工紀錄、`thinking/` 34 份、原話 3 份。**改字**：`proto9/README.md` 那一列換成一行指過去（就是「留一行」）、agent-1207 README（起 W 的通用做法抄進來）、progress 一條；12、14 搬就多改 webchat/map 與 agent-1207 README 各一處路徑。
3. **新 repo**：本體 `maigpt.user.js` 釘在最上層，其餘收進 `notes/`；第一筆 commit 原樣搬入（只拿 aos 已 commit 的內容，訊息寫來源 commit），不帶 aos 歷史。
4. **Windows 複本**是 clone，只由 `deploy` 寫（只上已 commit 的、`pull --ff-only`、先查複本有沒有被動過）——這就是程式上到公司頁面的閘門。
5. **GitHub**：`--private` 建、push 前後各驗一次 PRIVATE；push 前用形狀與白名單掃，要找的字不落地。
6. **他動手總共 1 步**（裝殼那次貼上存檔）；搬家本身 0 步。
7. **先後**：等 p9-wca-1215 那一回收工、以它最後一筆 commit 為準才動手；下午五點 aos 照常推，跟搬家無關。
8. **要使用者拍板的方向題：沒有。**

## 分檔

| 檔 | 內容 |
|---|---|
| [01-範圍-搬與改字](01-範圍-搬與改字.md) | 搬的 10 份、18～21 與 22 以後怎麼裁、改字的檔 |
| [02-範圍-留的](02-範圍-留的.md) | 留的檔、不在 repo 的東西（W 的夾、桌面那份）、`$AOS_HOME` |
| [03-新repo](03-新repo.md) | 目錄、README 大綱與規矩、.gitignore、commit 怎麼交、前三筆 |
| [04-Windows複本與上版](04-Windows複本與上版.md) | clone、`deploy` 的步驟、日常 |
| [05-GitHub與push](05-GitHub與push.md) | 建 repo、驗 visibility、掃描、之後的 push |
| [06-aos這邊](06-aos這邊.md) | commit-request 那一筆、speccheck、install |
| [07-先後與他動手](07-先後與他動手.md) | 時間線、來源 commit、他的步數與兩個先講的例外 |
| [08-新名字與待裁](08-新名字與待裁.md) | 名字表、交審查裁的 10 題 |

## 這份自己的邊界

本計畫寫在公開的 aos 裡，所以只寫路徑與做法，不寫那個頁面的行為細節。沒讀他桌面那份腳本，沒碰活樹、W、分頁。
