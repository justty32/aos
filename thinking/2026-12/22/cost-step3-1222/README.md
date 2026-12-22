cost-step3-1222：資源框架第 3 步：eca-kernel 的兩個成本型別 `eca.scope/v1`、`eca.load/v1` 與新字 `eca-kernel readings <format>`；順手補時間型別的洞（`sec` 是用掉的工時，不是牆上時間）；現有回覆、帳、退出碼不變。

# cost-step3-1222

← [12-22](../README.md)｜接 [cost-step2-1222](../cost-step2-1222/README.md)、計畫 [plan.md](../resource-framework-1222/plan.md)「Step 3」｜設計 [work/design.md](work/design.md)、施工單 [work/build-sheet.md](work/build-sheet.md)

## 他的話

- 12-22 約 12:20 在選項框選「資源框架第 3 步」；先前「都走正規調查與實作流程」。

## 做了什麼

- **型別 `spec/agent/eca/kernel/costs/`**：`scope/`（`eca.scope/v1`：`cpu_usec` 計數、`mem` 量表、`mem_peak` 峰值；比大小只看 `cpu_usec`；沒有 scalar、沒有換算）、`load/`（`eca.load/v1`：`running`、`mem` 兩個量表）。各帶 `type.json`、`samples.json`、`decl/check-*`。scope 的 readme 寫帳列怎麼投影（`cpu_sec` 乘一百萬、五成雙取整）。
- **新字 `eca-kernel readings <format>`**：scope 每個 cgroup 一行（series 是 cgroup 夾的路徑，epoch 是開機 id 加夾的 inode，K 重起不變）；load 整個 K 一行（epoch 是 K 起來時生的記號）。現讀 cgroup，不碰 K 的名額、判斷與帳。不帶格式、格式不對、多字都退 2 並列出兩種格式。規範：`costs/readme.md` 講字，`impl/stat.md` 講標準 K 怎麼量。
- **程式**：新模組 `lib/agent/eca/kernel/ecakstat.py`；`ecakdom.py` 一支、`ecakhelp.py` 一列與 USAGE。
- **時間型別**：`cost.time/v1` 的 `sec` 是用掉的工時（並排相加，像人時），牆上時間是兩個時刻（diff 的 `from`、`to`）；readme、`.convert` 註解、cost readme 一列、多一個 merge 樣本（10 加 10 是 20）。`type.json` 不變，第 1、2 步的型別照樣有效。

## 照前例自己定的

- **時間的洞**：照 Unix `time` 把 real 和 user 分開：`sec` 是 user 那種（會加），real 由兩個時刻相減。只有這樣「秒數 × 時薪」才對。要不要給「等待」一種「依序相加、並排取大」的新種類，只有他想把延遲也換成錢時才是要問的題；他的 Q6 已把它當期限，第 3、4 步都用不到。
- **scope 不加標籤**：同一微秒 cpu 不管哪種 CLI 都一樣；`cli`、`how`、`from` 當值裡的附加鍵（他 rf-talk 定的「可附帶」），運算時丟掉。
- **load 的 `mem` 有一個名額量不到就是 null**：部分加總會被當成總數比大小（約定：null 不是 0）。
- **比大小只看 `cpu_usec`**：diff 沒有峰值，看 `mem_peak` 會讓每個即時 diff 都答 missing（argon）。

## 怎麼驗

- `eca-stat` 12 項全過（scratch，HEAD 0a636c1cd 加本線檔）：帳列投影、三種用錯退 2、閒著時 scope 空 load 一行、三個 decl 檢查（scope、load、加了樣本的 time）、沒量到的名額、`queue` 與帳列形狀不變、真 scope 燒 cpu 的 diff 落在外部讀數夾出的範圍、同一個 cgroup 兩個名額只算一次（含 orphan）、K 殺掉重起後 scope 的 epoch 不變、load 的換新、同名 scope 重建換 epoch。
- 手動：裝好的 K 上 `readings` 退 2 並列兩種格式；load 一行；help 有新列；eca kernel 的 decl.json 第 11 條（新）過，372 ms。
- decl：scope、load 對 cost/type 與自己的 spec 都 fits；time 加了 merge 樣本照樣 fits；`proto9/spec/spec/.exec proto9/spec` ok。
- 整套 `proto9/test/run`（同一個 commit，base 與 new 同時跑，機器負載約 28）：base 3120 過 63 敗，new 3113 過 82 敗。new 多出來的敗都在跟本線無關的地方（fit 的 agent、proc、updatable 各格逾時，hook-robust、audit-tails、compact-hold 各幾格）；hook-robust、audit-tails 單跑 45 過 0 敗。eca kernel 的 fit 兩邊都敗，單跑 decl 時 base、new 各有一條舊的 require 在 2000 ms 逾時，每次不同條，是負載；新加的那條不在其中。check、llm-stat、eca-stat、audit-misc（含 p-cost）在 new 上沒有新的敗。
- end-check：本線的檔沒有問題（test/README.md 改短一列、lib README 提到 ecakstat.py 之後）。
- 沒驗：活樹（要窗口重裝、重起 eca-kernel）。

## 流程

1. opus 對碼查事實寫簡報 [brief](work/brief.md)；確認 `systemd-run --user --scope` 在這台可用、同名 scope 重建 inode 會換。
2. 設計三方：fable、astra 各寫一稿、再互回一輪；argon 短審 9 點全收。分歧由 opus 依理由裁：標籤（兩人第二輪都同意不加）、series 只用路徑、load 的 `mem` 用 null 不加 `measured`、`mem_peak` 用原值、規範頁放法（fable 的折衷）。
3. 施工：sol（型別）、sol2（decl）、sol3（impl/stat.md 等）、sol4（程式）、sol5（測試）、sol8（時間；sol7 以「超出任務」推掉）。opus 逐行審。
4. decl.json 的 `_note` 縮短了（加第 11 條後要守 8 KB），內容照舊、措辭變短。
5. 跟 spec/cost/claim/ 無關：本步沒加任何東西到那裡（他 12-22 定 claim 之後要搬去頂層 spec/claim/，由 rf-plan-1222 做）。
6. 測試時 base、new 兩套整套同時跑（當時還沒有 flock 的規矩，之後的整套都排隊）。
7. 派 sol3 時它正在幫 agent-ops-1222 做事，`goal set` 蓋掉了它的 goal；已改回「先做完 agent-ops 的 step 7a、再做本線 T3」。

## 上活樹的步驟（給窗口）

1. 照平常重裝 `$AOS_HOME`（含本 commit）。
2. 重起活樹的 eca-kernel，新字才會有（程式是起的時候載入的）；挑沒有名額被拿著的時候。拿著名額的 eca-run 在 K 重起後會自己 `take --again` 接回去（照舊）。
3. 驗：`aos req <K> eca-kernel readings` 退 2 並列兩種格式；`aos req <K> eca-kernel readings eca.load/v1` 一行；有 eca 在跑時 `readings eca.scope/v1` 每個 cgroup 一行。`queue` 與帳不變。
4. fit：`spec/agent/eca/kernel/decl.json` 第 11 條要重起後才過。
5. 退回：裝回前一版再重起 K；沒有留下任何檔。
