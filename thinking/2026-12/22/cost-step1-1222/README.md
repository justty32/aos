cost-step1-1222：資源框架第 1 步做完：新規範 proto9/spec/cost/（成本型別約定、評估與宣稱、錢、時間、每小時費率）、小 lib proto9/lib/base/aos_stat.py、測試 test/misc/p-cost.sh；現有行為一行沒動。

# cost-step1-1222

← [12-22](../README.md)｜設計與計畫 [resource-framework-1222](../resource-framework-1222/README.md)（plan.md「Step 1」）｜進度條目 `resource-framework`

## 他的話

- 12-22 選「資源框架第 1 步」；裁定 U1 放 `spec/cost/`、U2 型別名 `llm.tokens/v1`、U3 宣稱檔 `cost.json`（單一檔 `.F.cost.json`）。
- 12-22「都走正規調查與實作流程」：先對現況查證，sol 寫，opus 審，再找人獨立審，測完才交。

## 做了什麼

- **規範 `proto9/spec/cost/`**（排在 proc 後、llm 前）：`type/`（`type.json` 的鍵、六種欄位種類、宣告的比大小與壓成數字、六支程式的 stdin/stdout 呼叫法、退出碼與 `missing`/`unsupported`/`no_conversion`/`invalid`、程式壞掉另算 broken、失敗的先後、輸入與純函式、一跳換算、`samples.json`；分支 `stat.md`：stat、snapshot、diff 與連續性、`readings <format>`、按標籤合併）、`claim/`（評估物件、五個時機鍵、`X/cost.json` 與 `.F.cost.json`、`measure`、介面對上）、`money/`（`cost.money/v1`，小數 6 位、四捨六入五成雙，換匯要 `inputs.currency` 與 `inputs.rate`）、`time/`（`cost.time/v1`，換錢要 `inputs.rate`）、`hourly.md`（輸入格式 `cost.hourly/v1`）。錢與時間各帶 `samples.json` 與 `decl/` 檢查；`type/decl/check-type` 檢查任一型別夾。
- **lib `aos_stat.py`**：純函式（不讀時鐘、不發請求），`load`、`check`、`add`、`sub`、`merge`、`merge_by`、`compare`、`scalar`、`diff`、`ops`（綁一個型別夾，有程式跑程式、沒有照宣告、都沒有就 unsupported；程式在自己的 session 跑，逾時整組殺掉）、`run_sample`、`scalar_law`。**`aos_stat_claim.py`**：`part`、`match`、`limit_reading`、`claim_path`（評估與宣稱檔，另一件事；也讓 aos_stat 留在 24 KB 內）。兩個都沒 import 任何舊模組，目前沒人呼叫。
- **小改**：`impl/std/limit/main.md` 那句改成「只能透過宣告過的換算合併、輸入要寫明、原始讀數留著」；`ways.md`「A cost interface」加一行指到 `aos-spec/cost/type stat.md`；`spec/readme.md` 加 cost 列；`lib/README.md` 的 base 列加 `aos_stat`。

## 照前例補的小空缺

- 型別夾裡的檢查程式要用 lib 的規則：`check-type`、`check-money`、`check-time` 從自己的真實路徑往上找 `lib/base/aos_stat.py`（repo 與安裝後都找得到），同程式入口找 `base/` 的做法。
- `test/fit` 只認 `.json` 的 decl 檔，找不到純程式的 `decl/`；本步不改 fit，改在 p-cost.sh 直接叫 decl-check（sol7 查到、提的兩條路之一）。
- `at` 照時間比、沒有小數當 `.000`（sol 寫規範時抓到：照字比，`05.500Z` 會排在 `05Z` 前面）。
- 錢換匯時來源幣別是空的也算 `missing`（審查時補）。

## 怎麼驗

- `proto9/spec/spec/.exec proto9/spec`：ok。
- decl：money、time 各對 `cost/type` 與自己的 spec 都 fits（`test/decl/checker/decl-check`）；check-money 負載 5.7 下約 300 ms。
- 測試 `test/misc/p-cost.sh`（audit-misc 的一部分）105 項全過：每種欄位 × add/sub/merge、null 與缺、標籤、keep、小數與五成雙、連續性（含 `at` 有無小數）、宣告比大小與 scalar 定律、選用輸入、程式勝過規則、壞程式三種加孫行程卡住管線、失敗先後、錢換匯、時間換錢、超大數字、評估取用、對上、limit_reading、claim_path、decl 正反例。
- scratch 兩套整套 `proto9/test/run`（同時跑、機器忙）：base（HEAD 7ad28d4c9）2869 過 68 敗，new（加本線檔）2971 過 63 敗；兩邊的敗全在 fit（2000 ms 逾時老雜訊），new 只多一格 agent/goal eca-codex 逾時、與本線無關；其餘各組全過，audit-misc 多 97 項（第二輪修完後 new 再跑 check、audit-misc：425 過 0 敗）。
- 現有行為：沒有任何現有程式 import 新模組；改到的現有檔只有 limit/main.md 一句、ways.md 一行、spec/readme.md 一列與兩處順序、lib/README.md 一列。

## 第 2 步要的

- `spec/llm/costs/tokens/`（`llm.tokens/v1`，照 type 的約定寫 `type.json`、`.convert`、`samples.json`、`decl/`）與 `spec/llm/costs/price.md`；llm kernel 的 `readings <format>`、bare `readings` 退 2、epoch 記號檔；`llmkstat.py` 投影帳列（見 plan.md「Step 2」）。
- 直接用 `aos_stat.ops(<型別夾>)`；`aos_stat.py` 只剩約 470 bytes 空間，新東西放新模組，不往裡加。
- 型別名 → 夾的對照（U2 點號名的代價）第 2 步第一次用到：llm kernel 在自己的 spec 列它管的介面時一起寫。
- 留著沒做：`test/fit` 認不得純程式的 `decl/`（本步用 p-cost.sh 直接叫 decl-check 補）；要 fit 也涵蓋 cost 就改 fitlib.sh 的找法（argon 提案 B2）。

## 流程紀錄

1. 查證：sol7（spec 檢查器、decl、測試、安裝）、sol8（lib、limit 規範、程式規矩）各寫一份，[facts-a](work/facts-a.md)、[facts-b](work/facts-b.md)。結論：spec 檢查器不用改；安裝 `cp -a` 會帶隱藏檔與執行位元；lib 改名已在 4cc4f5ec8 完成。
2. opus 寫施工單 [build-sheet](work/build-sheet.md)、[build-sheet-api](work/build-sheet-api.md)（呼叫法、`samples.json`、lib 介面定死，讓六個人並行），派工單 [tasks](work/tasks.md)：sol 寫 type 規範、sol2 寫 cost 入口與 claim 與小改、sol3 寫 lib、sol4 寫錢與時間、sol5 寫 check-type、sol6 寫測試。
3. opus 逐行審，退回：sol2 順手改了 limit 表格一格（還原）、lib README 用英文（改中文）；lib 的 `at` 照字比（改）；check-type 重複 lib 的驗證、逾時太長（改）；錢換匯沒管來源幣別、readme 目錄改表格、decl 逾時放寬（改）；測試逾時放寬、加 `at` 兩例。
4. 獨立審查：argon 讀施工單與全部新檔，挑 14 點加 3 個提案（[review-argon](work/review-argon.md)）；採納表 [adoption](work/adoption.md)：收 9 點（diff 兩邊都缺的計數器照舊缺、先驗運算元、非字串 `to` 算 invalid、跨型別換算結果要平的、空 merge 先擋、`.sub` 只給 stat、逾時殺整個行程組、錢與時間程式擋超大數字、空的 `AOS_DECL_CHECKER` 當沒設），一點只補文件（小數經 double 讀、約 15 位有效數字），三點不收；第二輪 sol、sol2、sol3、sol4、sol6 修，opus 再審；lib 拆出 `aos_stat_claim.py` 守 24 KB。
6. 裝好的複本上 check-money 在負載下撞 2000 ms（樣本跑兩次：自己一次、巢狀的 cost/type 又一次）：拿掉巢狀子檢查，「也合 cost/type」改由另一次檢查（測試裡已有）。
5. 派工時 sol5、sol6 正在幫 agent-ops-1222 做事，`goal set` 蓋掉了它們原本的 goal（它們那輪已寫完收料）；已記下。
