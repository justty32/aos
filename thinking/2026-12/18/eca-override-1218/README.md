eca 預設覆寫（使用者原則「子類的實現會覆蓋掉父類」）的接手夾：A、D、C 已 commit（4c47e67e1、97b57760d、0b3775f0f），B 段（歷史與取消對齊）未完，patch 與筆記放這裡，給家機週末接手。

# eca-override-1218：接手

← [thinking/2026-12/18](../)

- **狀態與怎麼續做**：[STATUS.md](STATUS.md)（fable 收工時寫的，末尾附 astra #251 對 A/D/C 的兩項必改，下週或週末一起修）。
- **B 段**：[BRIEF-B.md](BRIEF-B.md) 是派工書；[B-wip3.patch](B-wip3.patch)（37 檔，見 [B-wip3.files](B-wip3.files)）套在 `0b3775f0f` 之後的樹上，`patch -p1` 即可；[B-wip3-NOTES.md](B-wip3-NOTES.md) 是 worker 的筆記；兩份審查 [B-wip1-REVIEW.md](B-wip1-REVIEW.md)、[B-wip2-REVIEW.md](B-wip2-REVIEW.md) 都是 FIX-NEEDED，第三份 patch 還沒人審。
- **待他裁的十幾項細部決定**：列在 STATUS.md 的「Decisions for the user」一類段落（A、D、C、B 各自一組），他說週末在家做。
- STATUS.md 裡寫到 `~/aos/scratch/...` 的路徑只在公司那台；家機只看這夾。
