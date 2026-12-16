# spec-polish-1216 — 英文規範潤稿

12-16 下午 sol（spec/、base/、impl/）與 sol2（agent/、proc/、llm/、webchat/）潤 proto9/spec 的英文，61 檔，規則意思不變。opus 逐段對照舊英文與 spec-zh，改回 26 處意思跑掉的地方（例如 must／should 互換、範圍變寬或變窄、主詞錯），另修 4 處英文與中文不合：AOS_AGENT_SELF 叫 endpoint、限制最多超過「一段的量」、ns 的三個不能「寫進清單」、claude 的 compact 指 claude 這一級的項目。兩棵樹 spec/.exec ok。

## 待使用者裁的規則問題（中英一致，潤稿沒動）

| # | 位置 | 問題 | 建議 |
|---|------|------|------|
| 2 | base/iface/check | 主檔只收絕對路徑，main-kind 准種類名 | 主檔改「絕對路徑，或 kind ls 上的名字」 |
| 3 | check main-rules「唯讀」 | 再叫一次結果一樣，但 state 會自己變 | 改「中間沒別的變化時」 |
| 4 | impl/py/os | Windows 只認 #!，base 也認 .exe | py 補 PATHEXT 能直接起的檔 |
| 5 | impl/std/limit | 只列 wait／refuse，細節有 warn | 註明講的是擋的動作，warn 都能用 |
| 6 | impl/std/limit | 等於 max 與這次叫下去才超過 | 佔著的、一次的算上這次比 |
| 8 | base/cost | .cost 程式「不花」沒定義 | 定義為不讓管的一方讀數增加 |
| 10 | proc/ns/kernel | P 外全藏，又准列別隻本體裡的檔 | 開頭補例外 |
| 11 | agent/wca | 沒 AOS_AGENT_SELF 不算 wca vs 看宣告 | 宣告了仍算，只是用不了 |
| 12 | agent/source | 領域看實際 vs eca／wca 看宣告 | 宣告決定收不收，具備與否照實際 |

## 裁定（12-16 使用者「全照建議改」）

九條都照上表建議改進兩棵樹；另把 #13 中文補成「claude 這一級 `compact` 項」。aos cost 的實作細節（等 2 秒、回 1 丟 stdout、起不來 126、NaN／無限大不擋、AOS_OBJ 絕對路徑）寫進 base/impl.md「aos cost in the standard implementation」。
