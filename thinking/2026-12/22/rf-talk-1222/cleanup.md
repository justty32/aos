rf-talk-1222 的收拾篇：proc 停了或死了，佔著的、留下的、已經弄到外面的各由誰收、何時收；大方向他說可以，細節是提案。

# 收拾

← [README](README.md)｜[同時](concurrency.md)｜[函數](function.md)

## 現在的 proto9

- proc 一結束，kernel 就拆掉它收請求的入口（`.sock`、`.in`、`.out`）和 `state`；夾留著，要 `rm --kill` 才刪（`spec/proc/kernel/main-restart.md`「Cleanup when a proc ends」「Kept after stopping」）。
- 缺口：kernel 自己被 `kill -9`，它起的 proc 還活著也沒人認、沒人收，重起後也不掃（同檔「The kernel dies before cleaning up」、`main-detail-restart.md:30`）。

## 提案

| 留下什麼 | 例子 | 誰收、何時 |
|---|---|---|
| 佔著的 | 鎖、名額、入口 | 起它的那個（kernel），一死馬上自動放 |
| 留著的 | 夾、log、結果 | 預設留；開的時候講明是暫存的才自動刪 |
| 已經弄到外面的 | 寄出的信、改到一半的檔 | 收不掉，只能補救，歸「出錯」 |

- 前例：Unix 的行程死了，記憶體與檔案鎖由系統收，檔留在硬碟；Rust 的 Drop 是離開範圍就放；`/tmp` 是講明暫存的。
- 不做「沒人引用就刪」（GC）：引用是路徑，會寫在信、筆記、agent 的 context、他的腦子裡，掃不完，會刪錯。刪檔又是救不回來的那級風險。
- 名額以外，夾留久了也佔地方：由 kernel 列出停了多久、多大、誰起的，要不要刪由起它的那個決定；它也不在了就往上一層。
- 收養：起它的那個死了，照 Unix 交給上一層（那裡是 init），aos 是上一層 kernel。補上面那個缺口。
- agent 的 context 也要收：做完把結論寫成檔，其餘丟掉；沒寫下來的就沒了。

## 他的話（逐字）

31. （我提「佔著的自動放，留著的不自動刪，沒人管的往上一層交」，問對不對）「可以，接著談出錯」
