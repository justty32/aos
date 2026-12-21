這個檔記 w2-harness 子線（decl-wave2-1221 的第 0 步）：fit-test 改成只跑 tests-*.tsv 列出的格子，做了什麼、怎麼證明。

# w2-harness 筆記

← [plan](plan.md) §2

## 改了什麼

- `proto9/test/fit/fit-test.sh`：重寫。用法 `fit-test.sh <home> <work> [--real] [--spec Y]...`（`test/run` 的呼叫 `<script> <home> <work>` 不動）。規格由 `Y/test/*.json` 找；格子 = `tests-*.tsv` 的 `spec<TAB>object`，去重，一次一格，`aos-decl-check --test`，必須 fit。
- FAIL 三種：有 test/ 沒列（`fit-test <spec>: no object listed to test`）；列了但沒有 test/*.json、或物件不認得（訊息帶表檔名與行號）。`--spec Y` 時只跑、只檢查那些 spec；Y 沒有 test/*.json 也 FAIL（防打錯）。
- 每格後印 `TIME cell <spec> <object> <秒>`；總 TIME 行照舊（含 boot+build）。
- `fitlib.sh`：`fit_setup` 跳過 `tree-test-*`（與 `tree-real-*` 同樣）；新 `fit_tree_test`：只有 fit-test 呼叫，排序、在其他 tree 之後 source，沒有檔也行。`fit` 行為不變。
- `tests-core.tsv`（新）：`agent/timer	agent`。`fit/README.md` 與 `test/README.md` 的 fit-test 句子已改。

## 前後（scratch run 下 `test/run --only fit fit-test`，工作樹）

- 前（HEAD）：fit-test 19 格（全是 agent/timer × 各種 agent），23.1 s，其中 boot+build 18.2 s；191 pass。
- 後：1 格（agent/timer agent，1.2 s），boot+build 17.4 s；173 pass 0 fail（少的 18 行是不再跑的 PASS fit 行）。
- 同次跑的 `fit`：1592 pass 20 fail（`agent`×各 agent 的 decl 在 2 s timeout，`proc/portable port-badkept` 該不 fit 卻 fit）。不是這條線的改動（fit 只多一個 tree-test 跳過）：機器同時有別條線在跑、工作樹的 spec/agent/decl 也被別人改著；未重驗。

## 突變檢查（scratch 外的複本，已刪）

- spec 有 test/ 沒列 → `FAIL fit-test proc: no object listed to test`；同狀態加 `--spec agent/timer` → 不 FAIL。
- 雜列 `proc/portable agent` → `FAIL table tests-zz.tsv:2: spec proc/portable has no test/*.json`；`agent/timer nope` → `tests-zz.tsv:3: unknown object nope`；`--spec proc/portable` 沒 test/ → FAIL。
- 重複列（tests-core 與 tests-zz 同一對）→ 1 格。
- `tree-test-zz.sh` 登記的物件：fit-test 建了（49 objects，可當格子物件），`fit` 沒建（48 objects，沒有 sourced 記號）。
- `--spec agent/timer` 只跑 timer 一格。

## 踩到的

直接在帶活樹 `AOS_*` 的 shell 跑了一次突變（沒走 scratch run；根都在 scratch 工作夾內，沒碰活樹；pgrep 與起始相比活樹部分無差異，其餘是別人的）；重跑已全走 scratch run。fit-test 在 `aos req` 讀 stdin 時，stdin 不是 /dev/null 會卡住（test/run 本來就給 DEVNULL）。
