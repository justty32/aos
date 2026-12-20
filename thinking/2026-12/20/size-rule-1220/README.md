這夾記 size-rule-1220：照他 12-20 的話把檔案大小上限依「誰讀」分兩類，改規矩與 end-check、hand-in。

# size-rule-1220：大小上限看誰讀

← [12-20](../README.md)

## 他的原話（12-20）

「檔案大小上限這塊不能退讓，要給人類看的東西必須嚴格遵守這樣，如果是人類不看的，那可以放寬到三倍。」

背景（12-18）：「基本上人不太會再去碰code了」「中文是給我、給人類看的，ai agent的原生語言還是英文比較順。」

## 分類

| 類 | 有哪些 | 上限 |
|---|---|---|
| 給人看的，嚴格 | 中文文件（`wf/` 規矩與工作流、`AGENTS.md`、中文 README 與 docs）、`thinking/` 全部、規範（英文頁與 spec-zh 一頁對一頁）、`proto9/install/handbook/` | README／readme 4 KB、其他 `.md` 8 KB，不放行 |
| 人不看的，三倍 | 程式檔（含測試、腳本、`.exec`） | 900 行、24 KB（一行仍 200 字） |
| 人不看的，三倍 | 給 agent 的英文文件（提示、工具說明、英文 README 與 docs） | README 12 KB、其他 24 KB |
| 人不看的，三倍 | 工位 `wf/ws/<名>/` | README、now 12 KB；產生的 map 24 KB |

中英怎麼分：end-check 數字，中文字數 ×5 ≥ 英文字母數算中文。正本在 [STRUCTURE 觸發 A](../../../../wf/STRUCTURE/02-結構整理原則.md)。

## 改了什麼

- `wf/tools/end_check_rules.py`：`md_cap` 依類給上限；規範、spec-zh、thinking 不再跳過。`hand-in`：新 `.md` 照類查，給人看的 `--big-ok` 不放行。
- 規矩：user.md「交件」、conventions/01、STRUCTURE/02、tidy 三檔（「8 KB 是訊號不是上限」「導航表 16 KB」「仍超就接受」三處改成不退讓、仍超回報請他裁）、aos-teams/10、AGENTS.md、三個工位 README。
- 規範：`impl/main.md`、`impl/readme.md`、`spec/structure.md`（Suggested → Firm），中文頁用 spec-zh 產。

## 沒動的

- 規範檢查器 `.exec` 的大小仍只是 note（end-check 會對改到的頁查）；`decl.json` 8 KB、codemap 預設 8000 bytes、`repo-check` 的 8 KB 都比新上限嚴，照留。

## 要他裁的

1. thinking 的 README（日索引、線的 README）算 README（4 KB）還是一般頁（8 KB）？先照嚴的 4 KB；現在 thinking 有 268／430 個 README 超 4 KB，今天的日索引 8167 bytes。
2. 英文規範頁算給人看的（因為一頁對一頁出中文給他看），先照 8 KB。
3. handbook（英文、tldr 式，裝給 agent 讀）先照給人看的 8 KB。
4. 已超標、這次沒拆的：`proto9/tool/` 的 lualib、p9ft、quotes 等 README（中文，4 KB）、`thinking/README.md` 6640、`proto9/spec/agent/eca/kernel/main.md` 8211；改到時 end-check 會擋。
