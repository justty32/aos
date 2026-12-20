Part 3 of 4 of facts-data: This file is a facts-only snapshot (taken 2026-12-20) of the data shape of wf/progress*.json and of the day-index / line-README files in ~/repo/aos, for line book-simple-1220.
## Day-index files
`thinking/2026-12/{01..11,14..20}/README.md` exist (18 files; no 12, 13). Row counts (entries): 01:5, 02:2, 03:4, 04:18, 05:6, 06:8, 07:23, 08:10, 09:16, 10:1, 11:1, 14:18, 15:25, 16:30, 17:16, 18:11, 19:9, 20:22.

Format of 20/README.md (30 lines):
```
(blank)
# proto8 討論紀錄：2026-12-20
(blank)
← [2026-12](../README.md)｜[thinking](../../README.md)
(blank)
規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。
(blank)
| 份 | 一句話 |
|---|---|
| [verify-1220](verify-1220/README.md) | 換版後驗 decl-v1（活樹唯讀）、eca-override、eca-interject（暫存樹真 haiku），三條都過，拿掉等換版 |
| [decl-require-1220](decl-require-1220/README.md) | 他要把 .decl 改成像 C++ requires 的 {envs, requires, use}（原話第 727、728 段）：收料、fable 與 astra 各想、… 他裁了 v1 calls 整個退、… 中午玩過原型再裁：…加 use_way（shell 法）。原型在 proto/… |
```
(Row cells run long: the 12-20 rows are multi-clause paragraphs, one row often 300–700+ chars. Line 1 of the file is blank.) 18/README.md has the identical header/table layout (title `# proto8 討論紀錄：2026-12-18`, same `←` and 規矩 lines, same `| 份 | 一句話 |`), but rows link to folders for 6 and to single `.md` files for 5, e.g. `| [eca-interject](eca-interject.md) | eca 畫面關著時中途插話的可行性：…待一次 haiku 實測（opus 研究、只讀） |`, `| [llm-proxy-shape-1218](llm-proxy-shape-1218/README.md) | …`.

Link-target kinds per day (folder/README.md vs single file `x.md` vs other): 20: 21 folder + 1 other (`doc-tails-1220` → `../../../proto9/spec/agent/ext.md`); 19: 4 folder, 4 file, 1 other (`eca-kernel-1219` → `eca-kernel-1219/plan.md`); 18: 6 folder, 5 file; 17: 16 folder; 16: 29 folder + 1 other (`spec-en-1216/04-agent-plan.md`); 15: 23 folder + 2 other (`fsm-fix-1215/01-….md`, `spec-new-argon-1215/01-前半.md`); 14: 5 folder, 4 file, 9 other (wf/ws/…, proto9/install/…, proto9/spec/aos/kernel/…, with `#anchor`); 10: 1 other (`aos根基-1210/01-藍圖與aoslua視角.md`); 07: 17 folder, 5 file, 1 other (`../../../proto9/experiments/agent-1207/README.md`); 01–06, 08, 09, 11: mostly single files. Row link text is the line name; the 份數 column does not exist in day indexes (it is in the month index).

## Line READMEs (8 sampled)
No file has front matter (`---`), a `status:` / `狀態:` line, or any other structured header. The "← [12-20](../README.md)" back-link line is on all but tree-draw (uses `← [2026-12-20](../README.md)`).

| line | path / size | first line | headings (count) | status words | commit hashes |
|---|---|---|---|---|---|
| mail-v2-1220 | 20/mail-v2-1220/README.md, 7467 B | 這夾是線 mail-v2-1220 的紀錄：信只剩 id、from、to、title 四個必要鍵，status 整個拿掉，其餘鍵想加啥就加啥。 | 1 h1 + 6 h2 (他的原話／定下的做法／地圖／做完的樣子／換版後活樹要重做的／要重建什麼) | DONE ×4, 做完 ×1; no 等換版 | none |
| decl-proc-1220 | 20/decl-proc-1220/README.md, 6182 B | 這夾是線 decl-proc-1220（decl-all 第 1 波第一批）的紀錄：proc、…五個 spec 夾的唯讀 decl 檔與它們的 fixture、表，以及沒寫進去的規則清單。 | h1 + 8 h2 (…做了什麼／驗了什麼／規則數／實作沒做到的／散文沒說清的／留給窗口／檔) | none | none |
| eca-slot-1220 | 20/eca-slot-1220/README.md, 4314 B | 這夾是線 eca-slot-1220 的紀錄：照他 12-20 的設計，eca kernel 改由 eca agent 的 llm 那行指名，`AOS_ECA_KERNEL` 整個拿掉。 | h1 + 4 h2 (他的話／做了什麼／怎麼驗的／還剩) | none | none |
| cost-rm-1220 | 20/cost-rm-1220/README.md, 4047 B | English: "This file is the working brief of line cost-rm-1220: the map of the declared-cost system (`aos cost`…" | h1 + 5 h2 (What "the cost system" is／Removed／Kept／Checked／Left for the user) | none | 1 (ada71a8f8) |
| tree-draw-1220 | 20/tree-draw-1220/README.md, 3724 B | 點子 #5（agent 畫架構與狀態圖）甲案的兩步，12-20 做完：不叫模型的 `wf/tools/tree-draw` 把一棵 aos 樹畫成 ASCII（`--html FILE` 另寫一頁自含… | no h1; 4 h2/h3 (## (1) wf/tools/tree-draw／### 驗／## (2) …pictures.md／## 留著的) | 做完 ×2 | none |
| chores-quiet-1220 | 20/chores-quiet-1220/README.md, 4516 B | English: "Line chores-quiet-1220: the chores scripts write their page to a file and mail only when they find something wrong (option 乙 of ideas-plan-1220 review.md 「A1 edges」)." | h1 + 5 h2 (Why／What changes／Where the pages go／Done／Checked) | DONE ×1 (the "Done" heading context) | none |
| tg-line-1219 | 19/tg-line-1219.md (single file, not a folder), 8162 B | 12-19 線 tg-line-1219 的紀錄：把 Telegram 橋 `proto9/tool/tg` 做回來並加上專線（平常接管家、`/connect` 直接接一隻 agent、`/over`… | h1 + 7 h2 (…做成什麼樣／怎麼驗的／還沒做、要他知道的／新名字／12-19 傍晚…／12-19 晚…) | 交了 ×1 | none |
| eca-kernel-1219 | 19/eca-kernel-1219/plan.md (folder has README? — the day-index row links to plan.md; folder also has detail.md), 12905 B | eca-kernel 初版規劃（給使用者看了調整，還沒動工）：它是 root kernel 底下的一隻 proc，一個名額就是一條開著的請求；… 等他裁兩題、看一輪新名字。 | h1 + 13 h2 | 等他 ×1 | none |
Notes: the word 等換版 appears in none of the 8 sampled READMEs; it appears in day-index rows (e.g. eca-slot-1220 row「等換版，活樹哪幾隻寫上 K 要他說」, cost-rm-1220 row「等換版（db355c0fa）」, tree-draw row「pictures.md 等換版」) and in progress `next`. Hash detection used 8–10 hex chars with letters+digits.
Most 12-20 READMEs (sampled 6): the first line is a one-sentence summary ("這夾是線 X 的紀錄：…", or an English "Line X: …" / "This file is the working brief of line X: …" variant); this is a topic summary, not the same as the day-index row. In 19/, the README first line is also a "紀錄：" sentence (tg-line) or a plan abstract (eca-kernel).

