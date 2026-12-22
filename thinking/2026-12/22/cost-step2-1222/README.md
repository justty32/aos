cost-step2-1222：資源框架第 2 步：LLM token 的成本型別 `llm.tokens/v1`、價格輸入格式 `llm.price/v1`、llm kernel 的新字 `llm readings <format>` 與帳列投影 llmkstat；現有回覆、帳、退出碼不變。

# cost-step2-1222

← [12-22](../README.md)｜接 [cost-step1-1222](../cost-step1-1222/README.md)、計畫 [plan.md](../resource-framework-1222/plan.md)「Step 2」｜他的八題裁定 [resource-futures-1222](../resource-futures-1222/README.md)

## 做了什麼

- **型別 `spec/llm/costs/tokens/`（`llm.tokens/v1`）**：欄位 `model`（標籤）、`calls`、`unknown`（沒報 token 數的呼叫數）、`in`、`out`；比大小看 `in`、`out`，scalar 是 `in+out` token；換錢要 `inputs.price`。`.convert` 精確小數、六位五成雙；`unknown` 大於 0 就答 missing（算出來只是下限，不猜）。帶 `samples.json` 與 `decl/check-tokens`。
- **價格格式 `spec/llm/costs/price.md`（`llm.price/v1`）**：每模型每一百萬 token 的進、出價，帶 `currency` 與 `basis`（`cash` 真付、`api` 牌價）。
- **錢加標籤 `basis`（只有 `"api"`，沒有就是現金，`keep`）**：他的 Q5 由型別擋，`api` 錢跟現金相加、相減、合併都 invalid，分組一定要帶 `basis`；換匯保留；scalar 的單位是「USD api」。比大小的規則補一句：兩邊都沒有的標籤略過（第 1 步的約定與 lib 各改一行）。
- **llm kernel 新字 `llm readings <format>`**：一對呼叫者與模型一行快照；`series` 是 `["呼叫者","模型"]` 的 JSON 文字；epoch 記在 `L/llm/ledger.epoch`（記號加最舊的日檔名）。不帶格式或格式不對退 2；讀帳出錯退 1。新模組 `lib/llm/kernel/llmkstat.py`，`llmkdom.py` 加一支、`llmkledger.py` 帳夾新生時換 epoch（寫不成也不擋記帳）、`llmkbase.py` help 一列。
- **decl**：`spec/llm/kernel/decl/tokens.json` 加第 6 條，驗 `llm readings` 的形狀（不重算帳，免得跟活的呼叫搶）。
- **測試** `test/llm/stat.sh`（harness llm-stat）。

## 照前例自己定的

- **`series` 是 `["呼叫者","模型"]` 的 JSON 文字**：stat.md 規定一行一個 series，計畫又要一個呼叫者、一個模型各一行；本來用 TAB 接，argon 指出名字裡有 TAB 會撞，改 JSON。
- **價格以每一百萬 token 計**：業界價目都這樣寫，小數位數少，四捨五入的麻煩也少。
- **他的 Q5（訂閱用量另列「走 API 會花多少」、不加進現金）**：價格讀數帶 `basis`，`cash` 是真的付的、`api` 是 API 牌價；`api` 價換出來的錢帶 `"basis":"api"`，錢型別的 `keep` 標籤讓它加不進現金（原想只寫成規矩，argon 指出靠呼叫者自律擋不住，改由型別擋；第 1 步的錢型別多一個選填標籤，舊的值照樣合法）。Q6（每件工作標最晚何時要）碰不到型別，這步不做。
- **沒報 token 數的呼叫記進 `unknown`**（argon 指出原本一行 null 會讓那一對整個 epoch 都 null）：`in`／`out` 只加有報的；換錢時 `unknown` 大於 0 答 missing，不猜。前例是 `llm tokens` 把這種呼叫當 0 並照算筆數。
- **epoch 記號檔 `L/llm/ledger.epoch`**：記號加最舊的日檔名；帳夾重生、最舊的日檔被刪（保留期清理）或全刪時換新；重啟不變；刪中間或最新的日檔、手改不偵測，規範明寫。

## 留給第 3、4 步

- **時間型別的洞（rf-talk-1222 找到）**：`cost.time/v1` 的 `sec` 寫「經過的時間」卻是 counter，而約定裡 counter 並排合併是相加，兩個並行的 10 秒工作合起來 20 秒。那是總工時，不是牆上時間（10 秒）。Unix 前例 real 與 user 分開記，等待時間合併取最大。第 3 步（eca）、第 4 步（注意力當時間）會碰到，時間 readme 要說清 `sec` 是哪一種（或分兩個欄位）。第 2 步的帳列沒有 `sec`，這步不改。見 [rf-talk-1222](../rf-talk-1222/README.md)；他定的五個方向（宣稱與量測的關係、型別分層、合成的不是一個數、數量只是其中一種、kernel 與 agent 可以比）第 2 步都不用改。

## 流程

1. 對碼查事實（opus 自己，範圍小）：帳一行一呼叫，在 `L/llm/ledger/<UTC 日>`，鍵 t、from、preset、model、in、out、sec、rc；kernel 沒有任何程式刪帳；字在 `llmkdom.py` 分派；`readings` 先例是 attention 自己領域裡的字，所以這裡是 `llm readings`；安裝把規範放 `$AOS_HOME/spec/`。
2. 施工單 [build-sheet](work/build-sheet.md)；sol9 規範頁、sol4 程式與樣本、sol5 kernel 規範、sol3 llmkstat 與三處接線、sol6 測試。
3. opus 逐行審：退掉三處沒要的改動（`NEG_RE` 的正則、kernel readme 刪掉的一句、test/README 別列的改寫）；記帳前生 epoch 寫不成不能擋記帳；harness 的 import 與規範路徑（家裡只有 `iface/` 時退回它）。
4. argon 短審 10 點，[round2](work/round2.md) 收 9 點：`unknown` 取代整段 null、series 用 JSON、epoch 記最舊日檔與刪帳時先清、只在讀 epoch 時拿鎖、讀帳錯退 1、冷啟動算 0、`.convert` 先看目標再看大小、負數 invalid、`basis` 由錢型別擋、decl 加一條。第 8 點（第 5 步量測者要讀 series）只寫進規範。
5. `basis` 一加，sol4 發現宣告式比大小遇到「兩邊都沒有的標籤」會答 missing；照 kind 規則的前例改成略過（cost/type main.md 一句、`aos_stat._compare` 一行）。

## 怎麼驗

（測完填）

## 上活樹的步驟（給窗口）

1. 照平常重裝 `$AOS_HOME`（含本 commit）。
2. 重起 llm-proxy、llm-local 兩個 llm kernel，新字才會在（程式是起的時候載入的）；挑 `llm queue` 空的時候。帳不動，epoch 檔在第一次 `llm readings` 時生。
3. 驗：`aos req <L> llm readings` 退 2 並列出 `llm.tokens/v1`；`aos req <L> llm readings llm.tokens/v1 | head -3` 每行一個快照；`llm tokens` 跟重起前同一天的輸出一樣；`L/llm/ledger.epoch` 出現。
4. fit：`spec/llm/kernel/decl/tokens.json` 第 6 條要重起後才過；重起前活的 llm kernel 會在這格不過。
5. 退回：裝回前一版再重起；留下的 `ledger.epoch` 沒人讀，不用刪。
6. 已知限制：`llm readings` 每次讀全部日檔（假帳 20 萬行約 1.1 秒，只在讀 epoch 時拿帳鎖）；要更快就照 `llmkused.py` 記讀到哪。
