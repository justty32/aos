規範夾的檢查工具：一支命令列程式 `speccheck`，只讀，檢查 `proto9/spec/aos/` 的版號、需要、條號、map、連結，與 proto9 底下各處引用的條號，印出問題清單；只用 Python 標準庫。

# proto9/tool/speccheck：規範檢查

← [proto9/tool](../README.md)｜規範夾：[proto9/spec/aos](../../spec/aos/README.md)

12-12 任務 006（規範整理）做的：整理規則第 4 條「版號只有一個來源：各份規範檔頭……之後由檢查工具 `proto9/tool/speccheck` 對」，與第 5 步品管要驗的幾項（任務夾 `persist/company/tasks/006-spec-refactor/plan.md`，不在 repo 裡）。

## 夾裡有什麼

```
proto9/tool/speccheck/
├── speccheck            命令列程式
├── names.tsv            規範的別名、舊名（引用時要警告的）、哪些分件各自編號（base 的概念、操作、版本號）
├── allow-dup.tsv        准許重號的條（檔、條號、理由）；現在只有 base/01-概念.md 的 1、2
├── lib/aosspeccheck/    model.py（讀檔頭、需要、條號）、c_versions.py（versions、needs）、c_numbering.py、
│                        c_map.py、c_links.py、c_cites.py（citations）、report.py、text.py
└── test.sh              在暫存夾造小的假規範夾測每一類的對與錯，最後對真的規範夾跑一次（只看跑得完、格式對）
```

## 怎麼用

```sh
S=~/repo/aos/proto9/tool/speccheck/speccheck
$S                                  # 檢查 proto9/spec/aos，引用掃 proto9/；有 error 退 1，沒有退 0（warning 不算）
$S --only versions,needs            # 只跑某幾類；--warn citations（或某個代號，如 --warn numbering.gap）把它降成 warning
$S --strict                         # map 類也算 error（預設 warning：規範還在整理）
$S --all                            # citations 全印（預設每個代號最多 20 行，後面一行說還有幾筆）
$S --json                           # 給機器讀：root、scan、errors、warnings、counts、notes、issues（每筆 category、code、severity、file、line、message）
$S --root DIR [--scan DIR]          # 別的規範夾（測試用假的）；引用掃哪一夾預設是 root 往上兩層（root 是 …/spec/aos 時），不然就是 root
```

輸出一行一個問題：`<error|warning> <代號> <檔>:<行> <英文說明>`，檔的路徑從掃描夾（proto9/）算起；最後每類一行 `summary <類>: …`，再一行 `TOTAL: N errors, M warnings`。參數錯、夾不在退 2。

## 檢查什麼（代號）

| 類 | 代號 | 預設 | 意思 |
|---|---|---|---|
| versions | `no-header` | error | 入口檔前 15 行沒有 `aos <名字> x.y.z（需要 …）：` 這樣的檔頭 |
| | `table` | error | README.md、ext/README.md 表裡（第一欄叫「檔」、有「版號」或「最後一版」欄的表）的版號跟檔頭不一樣 |
| | `table-needs` | error | 同上，「需要」欄跟檔頭的需要不一樣（括號裡的說明不算） |
| | `table-unknown` | error | 表的一列連到的不是規範檔 |
| | `not-in-table` | warning | 有這份規範，表裡沒列 |
| | `stale-copy` | error | 夾裡別處（map/history/ 不看、表與檔頭不看）抄了「<名字> x.y.z」而不是現行版號 |
| needs | `unknown` | error | 需要的名字找不到規範 |
| | `removed` | error | 需要一份已拿掉的 |
| | `unmet` | error | 需要 X ≥ a.b.c，X 現行比它舊 |
| | `cycle` | warning | 互相需要繞成圈（每個圈一行） |
| numbering | `gap` | error | 條號跳號，缺的號沒寫成「N.（已拿掉…」、也不在「已拿掉的條」一節 |
| | `dup` | error | 重號（allow-dup.tsv 列了的不算） |
| | `order` | error | 條號倒退 |
| | `part-range` | error | 分件第一行「aos … 第a～b條」跟檔裡實際的條號不一樣 |
| | `allow-unused` | warning | allow-dup.tsv 有一列沒用上 |
| map（預設全是 warning，`--strict` 才是 error） | `bad-key` | | 「每條的出處」一節的鍵（表的第一欄裡的「第N條」）不是現行的條號 |
| | `removed-key` | | 鍵是已拿掉的條（寫在範圍中間的不算；「每條的出處」底下標題含「已拿掉」的小節不查：那裡記的是拿掉的條去了哪） |
| | `old-axis` | | 以舊版號為軸：標題或檔名帶版號、表的第一欄叫「UA 版・條」之類 |
| | `no-source-section` | | 這份的 map 沒有「每條的出處」一節 |
| | `history-not-frozen` | | map/history/ 的檔開頭沒寫「凍結」 |
| | `copies-version` | | map 抄了現行版號（新規則：map 指回檔頭，不抄） |
| | `orphan` | | map 檔對不到規範 |
| links | `missing-file` | error | 相對連結指到不在的檔或夾 |
| | `missing-anchor` | error | `#錨點` 在那個 .md 裡找不到（標題照 GitHub 的寫法換成錨點，也認 `id=`、`name=`） |
| citations | `missing` | error | 引用的條號那份沒有 |
| | `removed` | error | 引用的條已拿掉（範圍中間經過的不算，寫出來的號才算） |
| | `removed-spec` | error | 引用一份已拿掉的規範 |
| | `old-version` | warning | 帶的版號不是現行 |
| | `old-name` | warning | 用舊名（names.tsv 的 old 列，例如「call rule N」「呼叫第N條」），說明裡附現在叫什麼 |
| | `legacy-number` | warning | 「agent舊第N條」「llm舊第N條」這種切檔前的條號 |
| | `ambiguous` | warning | 一份分件各自編號（base），引用沒說哪一件；或一個名字對到兩份 |

citations 認的寫法：`<名字> rule N`、`<名字> rules N-M`、`<名字> x.y.z rule N`、`<名字> spec/interface rule N`、`<名字>第N條`、`<名字> 第N、M條`、`<名字> x.y.z 第N條`（N 可以是 `5～7`、`2、4`、`第 5 條`）。名字是檔頭的系列名（`agent・執行中的本體`、`llm kernel`、`hook介面`…）、檔名（`agent`、`req`、`compact`）、`擴充 X`／`extension X`，加 names.tsv 的別名。帶 `v` 的版號（`proc v0.1.4 第3條`）是 UA 的號碼，不檢查。map/ 裡找到的引用問題一律降成 warning（map 記的是出處，提到舊條是正常的）。

掃哪裡：掃描夾底下的文字檔（程式、測試、文件、規範本身），不看 `archive/`、`user-advice/`（UA 已凍結，號碼是 UA 的）、`aos-原話/` 與 `aos-原話.md`、`*out*.txt`、`*.log`、`scratch*` 夾、`.aos/`、`map/history/`、這支工具自己的夾、二進位檔；`--exclude GLOB` 再排掉。

## 是猜的、可能誤報的

- 條的定義處：預設是一行開頭空白＋`N.`（`--rule-re` 可換），同一份裡取最淺的那層縮排當條（compact 的條縮 8 格）。條文裡若有更淺的編號清單會被當成條。
- 「已拿掉的條」一節：標題含「已拿掉的條」的二級節，裡面寫的「第N條」都算已拿掉。
- `stale-copy`：「<名字> x.y.z」後面接 起、以前、之後、的、才、第、rule… 或前面有 承襲自、最後一版、從、自、由 的，當成講歷史、不報；其餘抄舊版號的都報，map 裡引述舊檔頭的句子（例如「檔頭照任務書寫『aos hook介面 0.1.0』」）也會報。
- map 的鍵：「每條的出處」一節裡表的第一欄；`### ext/goal.md` 這種小節標題會把後面的鍵換到那份。
- citations：英文單數 `rule 5, 0` 只取 5；名字前面緊貼英數字或 `-` 的不算（`eca-a2a` 不會被當成 `eca`）。沒寫系列名的「第N條」「rule N」不檢查。

## 怎麼測

```sh
proto9/tool/speccheck/test.sh [SPEC [SCRATCH]] > out.txt 2>&1     # 預設 SPEC＝proto9/spec/aos，SCRATCH＝~/.aos/scratch/speccheck-1212
```

把工具抄進暫存夾，造小的假規範夾測每一類的對與錯與各選項，最後對真的規範夾跑一次（只驗跑得完、每行格式對、六行 summary、`--json` 是 JSON；不驗問題數，規範正在被整理）。12-12 跑：82 PASS、0 FAIL，約 2 秒。
