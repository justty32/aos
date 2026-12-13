家機 repo-aos 樹裡頂層 agent `main` 的私有地盤（家機工作室的負責人；它的筆記、任務書、自己做的定義夾）。

← [地盤規矩](../README.md)｜分工 [wf/org](../../org/README.md#成員表)

- 家機 `main` 在公司那台的對應是 `eca-aos`（使用者 11-24 晚答「1.a」：家機沿用 `main` 當負責人）。它掛的三個位子 `eca-aos-kb`、`eca-aos-templates`、`eca-aos-core` 跟公司共用地盤與筆記，在 [`wf/ws/eca-aos/`](../eca-aos/README.md) 底下（「4.a」）。
- `notes.md`：`main` 的筆記入口（8 KB 內：現在的狀況＋目錄）。compact 後由 `notes_path` 指過來。分檔在 `notes/`：`01-怎麼做事.md`、`02-還開著的事.json`、`02b-等別人的.json`、`03-學到的.json`、`04-東西在哪.json`、`log/<日期>.md`。12-13 照使用者第 593 段整理（超過 8 KB 就拆、清單放 json、每天收工時清一次）；整理前的全文在 `git show 3a3de2ba1:wf/ws/main/notes.md`。
- `user-seen.json`：壓縮後重讀使用者偏好的那支（`wf/tools/compact_reload.sh`）記它上次看到哪一筆。
- proto8 時代 `main` 自己做的定義夾 `def/` 12-13 拿掉了（沒有程式在用，只有兩篇舊的思考稿提到；要看用 `git show 4a49a19bc:wf/ws/main/def/README.md`）。
- `temp/`（不進 git 的舊東西：11-24 的 aos-goals、12-12 的管家總表與進度操作檔）12-13 搬到 `~/aos9/scratch/main-desk-old-1213/`，那裡隨時可刪。
