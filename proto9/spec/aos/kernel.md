這份是 aos kernel 規範現在的全文。

aos kernel 0.6.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0；領域爲kernel）：
    在哪幾個路徑收請求（請求規範第4條）：X（字以kernel開頭：X kernel <子指令>）、X/kernel（去掉kernel：X/kernel <子指令>）、X/kernel/<子指令>（再去掉子指令，例如 X/kernel/kill <proc id>）；最後這種只有exec、kill、add、rm、ls、start、sleep、wake八個，procs要用 X kernel procs 或 X/kernel procs。

## 分件

條文本體在下面各份；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-exec-kill-add](kernel/01-exec-kill-add.md) | exec 與 kill；共通的規矩；add、rm、ls、procs 與本體放哪 | 1～17 |
| [02-再起-log-sock](kernel/02-再起-log-sock.md) | 停了再起（proto8的三對裡，start、sleep／wake歸kernel）；log；收拾死掉的proc留下的.sock；kernel 底下的 kernel | 18～34 |
