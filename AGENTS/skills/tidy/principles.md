← [入口](SKILL.md)｜涵蓋：六條原則 ／ Done when

## 六條原則

<!-- wf-nav -->
1. **過時的就封存，把指向它的連結清乾淨，當做它不存在**：活文件裡的連結是**拿掉**（改純文字或整句刪），不是改指到 `archive/` 路徑；只有 `archive/README.md` 的索引表可以連過去。「過時」的判準：文件自述歷史／被取代／前提作廢；文件描述的目標（計畫、批次、環境配置）已不存在；結論已整份被某現役文件吸收。
2. **一個資料夾別擠太多檔，但同類檔案可以放鬆**：同一系列 log／報告／記錄不必為了檔數硬拆；不同用途混放才拆。
3. **一個資料夾下太多小檔案（<1 KB）就適當合併**：同一批零散記錄併成一個檔或一張表；內容保留、原檔消失。找法：`find <dir> -type f -size -1024c | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn`。
4. **考慮使用者——給人點的留 md、給 AI 讀的進資料檔**：條列抽資料檔（走 `AGENTS/tools/tidy/tabledb.py`）與整檔按語意拆資料夾，兩個門檻各自觸發，門檻在 [STRUCTURE 觸發 A](../../structure.md)，契約與拆法在 [common/data-files.md](../../library/wf-table/contract.md)。掃描：`AGENTS/tools/tidy/find_big_lists.py`、`find … -size +8192c`。
5. **檔內只留現行結論、寫精簡，使用者原文逐字留**：決策過程、改過幾版、為什麼這樣定、作廢方案、演變史都刪，靠 git 歷史找；日誌每日檔、報告、`archive/` 不適用。判準、原文認法、適用範圍與驗法在 [content-trim.md](content-trim.md)。 使用者 2026-12-09 講明（整理 `proto9/spec/` 時，原話檔第 273、274 段）：「所謂tidy，就是把那些過去的什麼11-27改了啥，通通砍掉，只留下最後結果。我說的原話另外存放。」——過去的經過不分檔的大小都刪；使用者的話集中放兩處（12-14 晚「只記錄那種類似深聊的」）：深聊逐字在 `thinking/quotes/aos-原話/`，決策與指令不逐字、在 `thinking/quotes/aos-濃縮版原話/` 各階段的總結。別的檔不嵌大段原文，只留「使用者第 N 段」或「使用者 MM-DD「關鍵字」」這種短指標（關鍵字照抄他的原字，可以寫）；嵌著的原文是深聊的，別處有全文就拿掉、沒有就搬進逐字檔，不是刪；是決策或指令的，縮成日期加關鍵字。
6. **收斂優先於拆檔**（使用者 2026-11-03：「檔案太大要拆...不如說，我覺得可以開始收斂了」）：檔太大先減總量——合併重複、把「原句＋逐日改口」摺成現行條文、拿掉被推翻的歷史、同一件事散在多處的收成一處（別處只留連結）、已結案的舊紀錄封存；收斂完仍超標才照 [structure](../../structure.md) 拆。摺法與超標怎麼辦在 [content-trim](content-trim.md#收斂改口摺疊與超標2026-11-03-定)。

## Done when

- 目標資料夾根層只剩入口 README ＋ 語意子資料夾（或同類檔案集合），每個子資料夾有 `README.md`。
- 每個被封存檔：`grep -rn --include='*.md' '<檔名>' <repo> | grep -v archive/` → 0 行；`archive/README.md` 有它那一列。
- 精簡過的檔：[content-trim](content-trim.md) 的原文檢查 → 0 行 `LOST`；報告列每檔精簡前後 bytes。
- `AGENTS/tools/end-check` 或 `find <repo> -name '*.md' -not -path '*/archive/*' -size +8192c` 列出的檔逐個處理：給人看的（中文文件、thinking、規範）超過上限一定拆或收斂，不留超標（他 12-20「檔案大小上限這塊不能退讓」）；給 agent 的英文文件與程式檔照三倍，見 [STRUCTURE 觸發 A](../../structure.md)。
- 報告附 `moves.tsv`（`舊路徑<TAB>新路徑`）。
- 推薦（不是硬條件，開發階段不設行數上限；這句原本在 `common/user/02`，12-17 併檔時沒留，看 git 歷史）：子資料夾 `README.md` 300 行內、入口 `README.md` 100 行內；名冊／登記表 8 KB 左右；`AGENTS/progress.json` 只列 open。
