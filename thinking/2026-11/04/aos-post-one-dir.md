# 2026-11-04 aos-post 的信箱要不要從 tmp/new/cur/archive 四格改成一個資料夾＋改名標狀態

← [thinking README](../../README.md)｜月份表 [2026-11](../README.md)｜前情：[11-03 aos-post 重新定位](../03/aos-post/README.md)（8 條決定不動）、[10-29 medium-plan § 二](../../2026-10/29/medium-plan/02-二-投遞.md)（四格佈局的來由）｜條文：[N-16、N-15、N-14](../../../proto8/docs/NORMS/05-基礎設施-窗.md)、[P-11、P-42、P-43](../../../proto8/docs/CONVENTION/02-題目stack停錯腦.md)、[C-64](../../../proto8/docs/CONCEPTS/01-設計理念.md)、[C-56](../../../proto8/docs/CONCEPTS/01-設計理念.md)｜程式：[aos-post](../../../proto8/impls/aos-post/README.md)

本檔只記使用者原文（逐字）、決定、結論（[user/03](../../../wf/workflows/common/user/03-討論紀錄與規劃.md)）。fable 11-04 規劃；使用者 11-04 裁「不換」，不實作。

## 使用者原文（11-04，逐字）

> 再讓fable去幫我想想，aos-post這東西，是否真的有需要遵循tmp/cur/new/done這些，還是說可以全部放在一個資料夾，用rename去弄。

（現行是 `tmp/`、`new/`、`cur/`、`archive/`；`done/` 只剩 aos-llm-kernel 自己的信箱在用，11-03 方向題 3。）

使用者先前相關的話（引自他處）：10-14 N-16、10-23「改成一致的階段名」兩次都選 Maildir；10-23 命名統合選「題目資料夾 `new/`＋照 Maildir 認領 `cur/`」（舊協議，已退場）；10-28「通常會有一個資料夾，大家就將請求投遞過去」。

## 結論

- 技術上做得到：同一個資料夾裡 rename 一樣是原子的，四格給的保證（寫一半的信不被讀到、認領只有一人成功、進了處理中就撤不了、當機後找得到做一半的信、處理順序）在「一個資料夾＋檔名標狀態」下都保得住。
- fable 建議不換：扁平只換來「任何資料夾都能當信箱、不必 init」，付出「每個讀信箱的人要解析名字」「名字多一個保留字」「排隊中與處理中不能用權限隔開（C-64）」「體系裡兩種信箱形狀」。

## 決定（11-04 使用者）

> 不換

信箱維持 `tmp/` `new/` `cur/` `archive/` 四格，N-16 不動；扁平草案不實作。
