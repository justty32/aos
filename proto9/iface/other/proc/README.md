已搬到 proto9/spec-new/proc，這裡凍結。這份是 aos proc 規範現在的全文。

aos proc 0.7.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、kernel ≥ 0.11.0、agent・原始碼 ≥ 0.2.0）：
    這是一個執行期本體。

## 分件

條文本體在下面各份；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-stop-pause](01-stop-pause.md) | ctl stop、state、src；ctl pause、ctl resume 與 cwd（proto8的三對裡，pause／resume、stop歸proc） | 1～8 |
| [02-log與歸proc](02-log與歸proc.md) | log（log併進proc規範，不另出log規範）；ctl、state 歸proc | 9～19 |
