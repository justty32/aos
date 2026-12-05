介面表示規範初稿（12-05）要使用者拍板的題：五道大題已回（第 17～21 段），小【擬】三條一批、還沒回。

# 要拍板的題

依據 [iface.md](../../spec/iface.md)（條文）。已經被 12-05 原話裁掉的 fable 題不再列：

- 第一行寫法、先 x 後 r、檢查時執不執行（第 3、4 段）；
- `.aif` 退休（第 5 段）；
- 名字照抄（第 10 段）；
- `format` 撞名（第 11 段）；
- `<名>.json` 退休（第 12 段）；
- `all_required` 沒寫算什麼（第 13 段）。

fable「第一行」小【擬】4（JSON 介面掛載時補空行）跟著 `<名>.json` 退休，不用回了。

## 大題（五題都回了，12-05 第 17～21 段）

- **題 1：介面裡的 `$ref`，聽 N-45 還是聽 JSON Schema？** → 回 (a)（第 17 段）：聽 N-45，值是檔路徑，整個物件換成指到的檔，旁邊的 key 丟掉；「先滿足 a01」用 `$override`；不另立 `.aos/ref`，`".aos"` 裡也沒有 `ref`。
- **題 2：`$override` 算什麼？** → 回 (a)（第 18 段）：介面檔自己認的 key，跟 tools.json 一樣，N-45 不動。
- **題 3：`.schema.json` 要怎麼引用資料夾寫的介面？** → 回 (a)（第 19 段）：不行；要被 JSON 引用的介面，就用 `.schema.json` 寫。
- **題 4：資料夾寫的介面裡，葉子要求物件那邊「也是檔案」還是只要「要在」？** → 回 (a)（第 20 段）：只要「要在」，是檔是夾都行。
- **題 5：「是檔案還是資料夾」用誰說？** → 回 (a)（第 21 段）：只用 `mode` 的第一個字（`d`、`-`、`?`）；JSON Schema 的 `type` 不收，`.schema.json` 也不收，meta-schema 擋。
  - 這一題改了下面小【擬】11（`type` 那半句）與 17（「省得作者忘了寫 `type`」）的前提；兩條原樣留著，回的時候照題 5 讀。

## 小【擬】（三條一批，前一批回了再問下一批）

### 第一批——**已回**，三條都照擬，定・12-05 第 39 段

1. 可有可無的寫法：`.aos/required` 照抄 JSON Schema，寫了就只有列的這些必須有、沒寫就全部必須有（初稿這樣寫）；或者用 `.aos/optional` 列例外（fable 原擬）。
2. `.aos/` 裡的檔不套第一行規則。`name`、`format`、`mode`、`owner`、`group` 各一行。
3. 第一行不是空行、也不是一行 JSON，就算介面寫壞，回 2。`.aos` 裡不認得的 key 不管。

### 第二批

4. 葉子執行時：不給參數，stdin 是 `/dev/null`，cwd 是葉子所在的資料夾。5 秒沒結束或結束碼不是 0，就回 2。
5. `mode` 寫十個字，`?` 表示不管，其他字要完全一樣。
6. 只寫名字時，先找 `iface/<名>/`，再找 `iface/<名>.schema.json`。

### 第三批

7. `.schema.json` 的補充全部收在 `".aos"` 裡。物件樹看成 JSON：資料夾是 object，檔案是空字串，不讀內容，用到哪層才看哪層。
8. 名字不固定的成員，先只開 `additionalProperties`。`patternProperties`、`unevaluatedProperties`、`if/then/else` 這些要用時再照原名加。
9. 物件自己的 `.aos` 不算「其他成員」，也不算進個數。在 `.schema.json` 裡要明寫 `"properties": {".aos": true}`；資料夾寫法由檢查程式自己處理。

### 第四批

10. `$override` 的合法：物件逐 key 一路往下合，陣列與其他值整個蓋過去，`null` 是一個值（照 11-10「null就是null」）。
11. meta-schema 擋這幾種，算寫壞：組好後還剩指示詞、用了 JSON Schema 的 `format`、`type` 不是 object 或 string。`".aos"` 裡不認得的 key 照樣放過（實跑：打錯字 `all_requierd` 回 0）。
12. **（待回）** `all_required` 會往下傳進 `$ref` 換進來的那一段，因為 N-45 組好以後就沒有檔的界線了。被引用的介面要自己寫 `required`（實跑過）。

### 第五批

13. 資料夾寫的介面裡，連結的目標以 `.schema.json` 結尾，就是指那個介面。
14. `.aos/override` 的內容寫介面名，一行一個。`$ref` 換進來那段裡如果有 `$override`，它的相對路徑照 N-45 從頂層那份檔算。
15. `.schema.json` 的 `$schema` 不看。meta-schema 的 `$id` 叫 `urn:aos:iface:meta`。

### 第六批

16. 葉子的第一行還可以是 `true`（什麼都行）或 `false`（什麼都不行）。（fable「對到aos」小擬 5）
17. `all_required` 也表示「有 `properties` 的那一層是資料夾」，省得作者忘了寫 `type`。（fable「介面」小擬 5）
18. 數字、陣列、`enum` 這類對內容的要求，一律寫在葉子的正文裡（`format` 寫 `json-schema-01`）；基礎檢查不開物件那邊的檔。另外，`format` 的值、`md-01`、`json-schema-01` 這些名字都是 fable 起的，可以改。
