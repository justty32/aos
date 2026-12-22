fit-cost-1222：fit 裡 cost 規範的 29 個不過，是表沒寫 cost/concept/* 與 cost/type/value 該合的物件，補表（kinds-cost.tsv）與一個 money 的 stat 檔物件（tree-cost.sh），規範的檢查沒動

# fit-cost-1222：修 fit 裡 cost 規範的不過

依據：他的原話（12-22「派」，修 fit 裡 cost 規範的 29 個不過）。

## 原因

- rf-s123-1222（e0d29dcd6）加了可執行的 `cost/concept/*` 六個規範與 `cost/type/value`，`kinds-cost.tsv` 沒跟著加列。
- fit 把每個物件跟每個規範夾交叉；表上沒寫的配對一律算「不該合」。所以 concept 那六夾：每夾報一條「no object listed to fit」，加上每個實際合的 cost 型別夾各報一條「合了但表說不該合」。
- `cost/type/value` 檢查的是 stat 檔，型別夾由呼叫者在 env `AOS_COST_TYPE` 給；fit 沒有 stat 檔物件、也沒給這個 env，所以沒有任何物件合，報「no object listed to fit」。
- 規範本身沒錯：concept 的 readme 寫明「no fit is written down」，合不合由檢查決定；test-flake-1222 的 8 份 log 裡這些格的結果一致（有 2 份被逾時藏掉幾格「不該合」）。

## 改了什麼

- `proto9/test/fit/kinds-cost.tsv`：加 22 列，記今天各型別合哪些 concept：
  - comparable、addable、subtractable：money、time、tokens、eca-scope、eca-load 五個都合。
  - scalar、be-money：money、time、tokens。
  - be-time：只有 time。
  - 另一列 `cost/type/value cost-money-stat`。
- `proto9/test/fit/tree-cost.sh`：在工作夾寫一個 money 的 stat 檔，登記成物件 `cost-money-stat`；`export AOS_COST_TYPE=<home>/spec/cost/money`（只有 cost/type/value 讀它）。
- 由 opus（線長）直接改：兩個表檔的小改，時間只剩 20 分鐘，沒派 sol。

## 驗

- scratch 安裝 HEAD 91bacbb68＋本線兩檔（`~/aos/scratch/fit-cost-1222/a`），包在 `flock ~/aos/scratch/fulltest.lock` 跑 `proto9/test/run <home> --only fit`：fit 2500 過 0 不過，`SLOW fit: 22 of 2322 cells`（-P 8 逾時、單跑判過，load 8.67）；cost 開頭的格 540 個全過，沒有一格靠單跑。HEAD 上同樣只跑 fit 是 29 個 cost 不過（test-flake-1222）。
- 同一套安裝 `p-concept.sh` 35 過 0 不過、`p-cost.sh` 105 過 0 不過（這兩支不讀 fit 的表，只確認規範沒動壞）。
- 沒跑整套。`scratch down` 報兩支 live 的 claude 與 aos-mcp「gone」，是 live 樹上別的 session 自己結束（model-entry），scratch 只跑在自己的家。

## 留著的

- concept 的表是照「今天實際合哪些」記的；以後型別加了 `to` 或欄位，fit 會報出來，要回來改表（這正是表的用途）。
- `AOS_COST_TYPE` 在 fit 裡是全程一個值（money）；若以後有別的規範也讀它，要改成只給那一格。
