這份是 aos kernel 規範現在的全文。

aos kernel 0.3.1（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0；領域爲kernel）：
    切法：X kernel <子指令>、X/kernel <子指令>、X/kernel/<子指令> 都叫得到（基礎通用規範・呼叫第4條）。

## 分件

條文本體在下面各份（12-09 照使用者第 265 段拆檔，字沒動、版號沒升）；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-exec-kill-add](kernel/01-exec-kill-add.md) | exec 與 kill；共通的規矩；add、rm、ls、procs 與本體放哪 | 1～17 |
| [02-再起-log-sock](kernel/02-再起-log-sock.md) | 停了再起（proto8的三對裡，start、sleep／wake歸kernel）；log；收拾死掉的proc留下的.sock | 18～33 |
