rf-s123-1222：rf-plan-1222 的前三步：base 加 form.md（可附帶、短寫長寫、嚴格的表）與 ref.md（變數、路徑、引用），cost 加六個小概念 `cost/concept/` 與「值合不合型別」的 `cost/type/value/`；只加新頁、新檢查、新模組，現有行為不動。

# rf-s123-1222

← [12-22](../README.md)｜接 [rf-plan-1222](../rf-plan-1222/README.md)｜進度條目 `resource-framework`

## 做了什麼

- **S1 `spec/base/form.md`**：開放的物件（看不懂的 key 略過、經手原樣帶、運算只留自己規則點名的）、誰擁有名字（別人加 key 寫 `<domain>.<key>`）、短寫與長寫（主值放 `"."`，哪個位置能長寫由那份 spec 說）、兩種變化（形狀長大、值隨時間變；舊 key 換意思就換位址）、嚴格的表（`limits.json`、ns 清單、`type.json` 各一句為什麼）。
- **S2 `spec/base/ref.md`**：變數是路徑上的物件（`pos/N/M` 取代位址加減）；路徑照 11-13 的 `#` 規則（左邊檔案系統、右邊 JSON，物件不當夾走）；引用是存起來的路徑，相對於寫它的檔，指位置（預設）、指那一份、指名字（呼叫方給對照表，沒有註冊表）；可以懸空，走的人記得走過哪；存真路徑。
- **S3 `spec/cost/concept/`**：comparable、addable、subtractable、scalar、be-money、be-time，各一頁（承諾、定律、誰需要）加 `decl/check-<名>`，X 是型別夾；拿型別自己的 samples 驗定律（對調運算元順序相反、自己比自己相等；merge 跟順序無關；sub 還原 add；scalar 不跟 compare 打架；換得到錢或時間且回覆合那個型別）。概念互相 sub-check：subtractable 要 addable、scalar 要 comparable，其餘要 cost/type。`type.json` 不列概念、不寫誰合誰。
- **`spec/cost/type/value/`**：一個 stat 檔合不合呼叫方用 env `AOS_COST_TYPE` 給的型別夾（不從 `format` 自己找）。
- 程式 `lib/base/aos_stat_fit.py`（各概念的檢查與 `value_fits`）；測試 `test/misc/p-concept.sh`（audit-misc 自動跑）。
- 索引列：`base/index.md` 兩列、`cost/readme.md` 一列、`cost/type/readme.md` 一列、`lib/README.md` 一句。

## 照前例自己定的

- 他准的名字 `be_money`、`be_time`，spec 夾名規則只收小寫英文字以 `-` 連（`spec/spec/structure.md`「File names」，檢查器會擋），所以夾叫 `be-money`、`be-time`，意思不變。
- plan 只寫了概念的大方向；各概念實際驗哪幾條定律，照 fable、astra 在 rf-plan-1222 第一、二輪寫的（comparable 對調相反、addable 要有 counter 或 gauge、be_money 缺價錢是呼叫時的 `missing` 不算不合），沒再開設計輪。

## 結果（四個出貨的型別）

| 型別 | comparable | addable | subtractable | scalar | be-money | be-time |
|---|---|---|---|---|---|---|
| money | 合 | 合 | 合 | 合 | 合 | 不合 |
| time | 合 | 合 | 合 | 合 | 合 | 合 |
| tokens | 合 | 合 | 合 | 合 | 合 | 不合 |
| eca scope | 合 | 合 | 合 | 不合（沒有 scalar，複合的不壓成一個數） | 不合 | 不合 |

## 怎麼驗

- scratch（HEAD 加本線檔，`--no-boot`）：`p-concept` 35 過 0 不過（上表 24 格、7 個壞樣本各只壞一處、值檢查 4 格）；`p-cost` 105/0（現有的沒動到）。
- 每個檢查連同 sub-check 在負載 14 下 0.3～0.6 秒，在 2 秒內。
- `spec/spec/.exec` 對 base、cost、整棵都 ok；`end-check` 沒有本線的問題。
- 沒跑全套與 fit：只加新檔，現有檔只多索引列。

## 流程

1. opus 讀 plan、cost/type、decl 規則，寫施工單（定死 `aos_stat_fit` 的介面讓各段並行；施工單放 `~/aos/scratch/rf-s123-1222/build-sheet.md`，超過 8 KB 不進 repo）。
2. 施工：sol 寫 form.md 與索引、sol3 寫 ref.md、sol4 寫 lib 與五支檢查、sol5 寫概念頁與第六支檢查、六個 sub-check 檔、sol8 寫測試。sol7、sol9 以「只負責潤稿」推掉；sol4、sol8、sol3 後來也以同樣理由停手，`type/value/` 的頁與檢查由 opus 補寫。
3. opus 逐檔審（引用的段名與行為都對過原檔），改夾名、設執行權限、跑測試。每次派工前確認 sol 閒著且沒有 goal，派完清 goal。

## 他的話

12-22：「派正規流程，去把我剛剛跟rf-talk談的，去調查與規劃」；在 alt 畫面裁「第 3 步交了先做前三步（推薦）」「照這份（推薦）」。
