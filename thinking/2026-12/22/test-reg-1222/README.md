test-reg-1222：fit 認得 decl/ 裡的可執行檢查：fitlib.sh 照 base/decl 的四個位置找規範夾（多了 cost 三個、llm/costs/tokens、eca 的 scope、load），新 tree-cost.sh 把裝好的五個型別夾登記成物件、kinds-cost.tsv 列誰該合；藍圖兩支測試 blueprint-cli、blueprint-tree 登記進 test/run。

# test-reg-1222：兩支藍圖測試登記、整套測試讀得到成本規範

← [12-22](../README.md)｜接 [blueprint-gaps-1221](../../21/blueprint-gaps-1221/README.md) 第 6 點、[cost-step1-1222](../cost-step1-1222/README.md)「留著沒做」（argon 提案 B2）

## 他的話

12-22 選了兩件：「兩支藍圖測試登記」「整套測試讀得到成本規範」。

## 做了什麼

1. **fit 找規範夾**（`proto9/test/fit/fitlib.sh`）：舊的 `find` 只認 `decl.json`、`.decl.json` 與 `decl/` 最上層的 `*.json`，所以只有可執行檢查的規範（`cost/money`、`cost/time`、`cost/type`、`llm/costs/tokens`）從沒被 fit 交叉跑過，只靠 `test/misc/p-cost.sh` 直接叫 decl-check。新函式 `fit_specs` 照 base/decl.md「Places of decl files」與 decl-detail.md 找：`Y/decl.json`、`Y/.decl.json` 是一般檔；`Y/decl`、`Y/.decl`（連結跟到底）是有執行位元的檔；或是夾，裡面任何深度有 `.json` 或有執行位元的一般檔（`.` 開頭的名字跳過，夾裡指向夾的連結不進）。在 `decl` 夾裡面的夾不算候選。新舊兩份清單比過：舊的全在，只多上面四個（工作樹裡還有 cost-step3 沒交的兩個，見下）。
2. **跑法不用改**：檢查本來就由 `test/decl/checker/decl-check` 跑，它早就照規範跑可執行檢查（沒有參數、stdin 是 `/dev/null`、自己的行程組、`AOS_OBJ`、`AOS_SPEC`、2000 ms、exit 0 才算過）。fit-test 只讀 `Y/test/*.json`（規範如此），跟這個找法無關，不動。
3. **物件與表**：`tree-cost.sh` 登記裝好的 `$H/spec/cost/money`、`cost/time`、`llm/costs/tokens` 為 `cost-money`、`cost-time`、`cost-tokens`（照 p-cost.sh 用安裝裡的型別夾）；`kinds-cost.tsv`：三個都合 `cost/type`，各合自己的型別規範。跑出來它們也合 `spec`（型別夾本身就是規範夾），照實列進表。
4. **藍圖兩支**（第二個 commit）：`test/run` 的 HARNESSES 在 blueprint-link 後加 `blueprint-cli`、`blueprint-tree`（`test/README.md` 早就列了，不用改）。`test/run` 原在 cost-step3-1222 手上，它交了才登記。
5. **eca 的兩個型別**（第二個 commit）：cost-step3-1222 在本線第一個 commit 之前交了 `spec/agent/eca/kernel/costs/scope`、`load`，也只有可執行檢查，第一個 commit 後 fit 會報它們「no object listed to fit」。第二個 commit 補 `cost-eca-scope`、`cost-eca-load` 兩個物件：各合 `cost/type`、自己的型別、`spec`（先用 decl-check 單跑確認，scope 不合 load、load 不合 scope）。

## 照前例自己定的

- 型別夾當物件用安裝裡的（`$H/spec/...`），跟 p-cost.sh 一樣；規範仍是 repo 的 `proto9/spec`，跟其他列一樣。
- p-cost.sh 的 `fit` 那幾項不刪：它另外驗壞樣本不合，fit 交叉表沒有這種物件。

## 怎麼驗

- 找法：新舊兩份清單 diff，舊的 30 個全在，只多 `cost/money`、`cost/time`、`cost/type`、`llm/costs/tokens`（工作樹另有 cost-step3 未交的兩個）。
- scratch（HEAD 加本線四檔，`flock ~/aos/scratch/fulltest.lock`）`test/run --only fit`：1881 過、28 不過；不過的全是 2000 ms 逾時（agent、llm/kernel、proc/kernel 等重的 require，機器 load 20 上下），沒有一格是因結果不對；本線多出的 297 格（四個新規範 × 51 物件、三個新物件 × 34 規範）全過。HEAD 那次（同時有別的整套在跑）1565 過、47 不過，也全是逾時。
- 第一次跑 `spec × cost-*` 三格不過（型別夾本身是規範夾，合 `spec`），補進表後過。
- `blueprint-cli` 28 過、`blueprint-tree` 63 過（scratch 直接跑兩支腳本）。
- 第二個 commit：scratch（HEAD 4564d2829 加 test/run 與 fit 三檔，flock 排隊）`test/run --only fit blueprint-link blueprint-cli blueprint-tree`：fit 2059 過、26 不過（全是 2000 ms 逾時，沒有一格因結果不對），成本相關 468 格全過；blueprint-link 5、blueprint-cli 28、blueprint-tree 63 全過。
- `end-check` 沒有本線的問題。

## 流程

- sol7 推說自己是寫規範的、沒動；改派 sol2 寫 fitlib.sh、tree-cost.sh、kinds-cost.tsv、fit/README.md，第二輪補 shebang 與 `spec` 三列，第三輪加 eca 兩個物件與列、登記藍圖兩支；opus 逐行審、跑測試。
