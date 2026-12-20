Part 4 of 4 of facts-data: This file is a facts-only snapshot (taken 2026-12-20) of the data shape of wf/progress*.json and of the day-index / line-README files in ~/repo/aos, for line book-simple-1220.
## Day-index row vs README text
Row vs README first line, 8 sampled: none is a verbatim copy.
- mail-v2-1220 — ROW「他說信「只留下id,from,to,title作爲必要，剩下全部選填。status刪掉」…（c4a0c5a1f、938fa9654）；新測試 mail 21 過、test/run 433 過；…換版後 chores 的 timer_failed 掛鉤要重登記」 / README L1「這夾是線 mail-v2-1220 的紀錄：信只剩 id、from、to、title 四個必要鍵，status 整個拿掉，其餘鍵想加啥就加啥。」 Different wording; row carries hashes, test counts, pending state; README has no hashes.
- decl-proc-1220 — ROW「decl-all 第 1 波：proc、proc/kernel、…的唯讀 decl（散文旁），52 條 require、約 89 條規則；…」 / README L1「這夾是線 decl-proc-1220（decl-all 第 1 波第一批）的紀錄：proc、proc/kernel、…五個 spec 夾的唯讀 decl 檔…」 Row's first 14 chars occur in README L1; sentences differ; counts live in README body sections.
- eca-slot-1220 — ROW「他丟掉 kernel 一族計劃、自己給設計：eca kernel 寫在 eca 的 llm 那行…（85de59327）；…等換版，活樹哪幾隻寫上 K 要他說」 / README L1「…照他 12-20 的設計，eca kernel 改由 eca agent 的 llm 那行指名，`AOS_ECA_KERNEL` 整個拿掉。」 Paraphrase; no hash in README.
- cost-rm-1220 — ROW (Chinese) quotes 「1.收掉。2.cost先不管，整個cost體系都刪掉。」 / README (English) L3 has the same quote verbatim; rest differs in language.
- tree-draw-1220 — ROW「點子 #5 甲案兩步：wf/tools/tree-draw 只發讀的請求把樹畫成純 ASCII…；pictures.md 等換版」 / README L1「點子 #5（agent 畫架構與狀態圖）甲案的兩步，12-20 做完：不叫模型的 `wf/tools/tree-draw` 把一棵 aos 樹畫成 ASCII…」 Near-paraphrase; 「等換版」 only in row.
- chores-quiet-1220 — ROW Chinese「他選乙：雜事三支腳本加 -o…待他點頭」 / README L1 English "…write their page to a file and mail only when they find something wrong (option 乙 …)". Same content, different language.
- tg-line-1219 — ROW「Telegram 專線做了：平常接管家、/connect…、/over 回管家…晚上改成…搬進 ~/repo/aos-private/tg…」 / README L1 shares the 平常接管家／/connect／/over fragment; row summarizes the whole file (including evening sections), L1 only the opening.
- eca-kernel-1219 — ROW「eca-kernel 初版規劃（fable）與細節；他傍晚裁兩題…第 1～7 步當晚做完交了…」 / plan.md L1「eca-kernel 初版規劃（給使用者看了調整，還沒動工）：…」 Only the prefix 「eca-kernel 初版規劃」 is shared; row is later state, file's first line still says 「還沒動工」.
Row prefix (first 14 chars) occurs in README for 2 of 8 (decl-proc, eca-kernel). Many git commits titled "…：進度與日索引…" touch both progress and day index.

## Month index thinking/2026-12/README.md (25 lines)
```
# proto8 討論紀錄：2026-12
← [thinking](../README.md)
規矩見 [thinking/README](../README.md)。這個月的每天一份，一列一句：定了什麼、還有什麼未決。
| 日期 | 份數 | 一句話 |
|---|---|---|
| [2026-12-01](01/README.md) | 5 | 不要 inst 格式？（shebang 就好、aos-exec 只剩設變數），三個走法，未定；晚：全都選配、…；晚：v1 規範草稿（核心 K1～K3＋參考 R0～R8，全【擬】） |
| [2026-12-02](02/README.md) | 2 | 早（公司）：用一個物件三種方式（…）… |
| [2026-12-03](03/README.md) | 4 | 早（公司）：使用者一晚上的想法（…）… |
| [2026-12-04](04/README.md) | 18 | 早（公司）：使用者想法五段只記原話（…… |
```
Rows are one per day (date link → `NN/README.md`, a count of 份, then a long multi-clause summary of that day). 17 rows (2026-12-01 … 11, 14 … 19); there is NO row for 2026-12-20 although 20/README.md exists (18 day-index files).

Other: thinking/2026-12/20/ holds 24 entries (folders + files) while the day index has 22 rows.
Correction: eca-kernel-1219 folder contains detail.md and plan.md only (no README.md).
