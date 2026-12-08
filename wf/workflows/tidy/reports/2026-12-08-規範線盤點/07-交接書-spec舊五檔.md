# 交接書草稿：proto9/spec/ 舊五檔原地留下、檔頭改成指路句、README 開頭收成一段

← [入口](../2026-12-08-規範線盤點.md)｜照 [TEMPLATE.handoff](../../../TEMPLATE.handoff.md)｜盤點 [02](02-spec舊五檔.md)｜題目 [05 題 2、3](05-裁題.md)

> 使用者答了題 2、題 3 之後，把兩格答案填上就可以派。題 2 選「當成還有效、寫進 aos/」時，本交接書只做第 1～3 步，寫新條文另開一條規範線。

## 背景與唯一目標

`proto9/spec/` 底下 `README.md`、`concept.md`、`iface.md`、`obey.md`、`tool.md` 是 12-01～12-06 的寫法，現行規範 12-08 起在 `proto9/spec/aos/`。五檔被 117 個檔連著，不搬。目標：**讓打開任一舊檔的人第一眼就知道現行的在哪、這份還算不算**。題 2 答案：`＿＿`；題 3 答案：`＿＿`。

## 工作

1. 先讀規矩卡、`wf/workflows/tidy/content-trim.md`、本報告 02、`proto9/spec/aos/README.md`。
2. 五檔各自**第一行**改成（`README.md`、`concept.md` 第一行是 `#` 標題，就改標題，例如「# proto9 的規範（12-01～12-06 版；現行在 aos/）」；另三檔第一行是一句話，改那句）：這份是什麼＋「12-08 起現行規範在 `aos/`（連結），本檔是 12-01～12-06 的版本」。iface.md 加「§1 是介面通用規範 v0.1 舊原文，以 `aos/iface.md` 為準；§2 以後是說明、不算規定（使用者第 214 段第 3 題）」；tool.md 加「§1 以 `aos/tooldef.md` 為準，§2～§4 細則與 §7 舊程式清單照留」。
3. `README.md` 第 5～11 行（講 iface、obey、tool、aos/ 的四段長說明；第 3 行講頂層 `spec/` 的那段不動）收成一段指路：現行在 `aos/`；介面看 `aos/iface.md`、工具描述看 `aos/tooldef.md`；舊 iface／obey／tool 三檔各一句是什麼。「規矩」那段開頭加「（只管本檔）」。**使用者原文逐字保留**：被收的段落裡如果有引號內的原話，搬進那一段，不刪。
4. 照題 2、題 3 的答案，在 README 開頭與 concept、obey 檔頭各寫一句：推薦答案時寫「第 26～43 條（kernel pack、根基、daemon 與 init）沒有搬進 `aos/`，不算現行規範也不算作廢；要用時照 `aos/` 的規矩重寫進去」、obey 寫「沒有搬進 `aos/kernel.md`，kernel 的 kill 以那份為準」。條文本身（第 1～43 條、obey 各節、iface §1～§13、tool §1～§7）**一個字不改**。
5. 一個 commit；訊息寫清楚只改了檔頭與 README 開頭、使用者題 2、3 的原話。

## 硬性限制

- **禁區**：`proto9/spec/aos/` 整夾、`proto9/spec/aos-原話.md`、`proto9/user-advice/`（UA 凍結、`20261206-aos核心規範.md` 一個字不動）、thinking、`proto9/py`、`proto9/iface`、實驗夾。
- **不搬、不改名、不刪**這五個檔。
- 可拿的鎖：不取任何鎖；`claim` 一個檔一個檔給。
- 不 push；commit 走 `wf/tools/commit-request`（`--line tidy-spec-old`）。
- 整檔改寫用單一 Update；子 agent 上限 0。

## 交付

| 產物 | 路徑 |
|---|---|
| 報告（五檔改前改後的第一行、README 開頭改前改後、bytes） | `/home/guanyu/repo/aos/proto8/thinking/2026-12/<動手那天>/tidy-spec-old.md`（用 `day_upsert` 登記） |

報告最後一段「以後任務書該點名的做法」。

## 驗收（就這 4 條）

1. `git show --stat <雜湊> | grep -c 'proto9/spec/'` → `5` 以內，且 `git show --stat <雜湊> | grep -c 'proto9/spec/aos'` → `0`。
2. `for f in README concept iface obey tool; do head -1 proto9/spec/$f.md | grep -c 'aos/'; done` → 五行都是 `1`。
3. `git show <雜湊> -- proto9/spec/iface.md proto9/spec/obey.md proto9/spec/tool.md proto9/spec/concept.md | grep -c '^[-+]#'` → `0`（標題一個沒動）；`git show <雜湊>^:proto9/spec/README.md | grep -c '^### 第'` 等於改後同一條指令的數（條文標題沒少）。
4. 原話沒丟（content-trim 的檢查）：
   ```bash
   for f in README concept iface obey tool; do git show HEAD~1:proto9/spec/$f.md | grep -oP '「[^」]+」' | sort -u | while IFS= read -r q; do grep -qF -- "$q" proto9/spec/$f.md || echo "LOST $f $q"; done; done
   ```
   → 0 行（HEAD~1 換成這次 commit 的上一個）。

**就這 4 條，不要做其他驗證。**

## 失敗怎麼收／回報

照範本。我是 `tidy-spec-old`；回報 eca-aos；終局 STATUS 之一。

## 用哪種模型

**opus**：動的是規範夾的文字（使用者規矩：改概念／規範條文的周邊不派 sonnet），要分得出哪句是使用者原話。
