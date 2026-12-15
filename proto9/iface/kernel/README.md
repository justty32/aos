已搬到 proto9/spec-new/proc/kernel，這裡凍結。這份是 aos kernel 規範現在的全文。

aos kernel 0.12.0（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、proc ≥ 0.2.0；領域爲kernel）：
    在哪幾個路徑收請求（請求規範第4條）：X（字以kernel開頭：X kernel <子指令>）與 X/kernel（去掉kernel：X/kernel <子指令>）兩個。X/kernel/ 底下只開 X/kernel/.sock 一個，各子指令不另開sock：X/kernel/kill <proc id> 這種不收，要寫 X/kernel kill <proc id>。

## 分件

條文本體在下面各份；照條號找。

| 分件 | 小節 | 條號 |
|---|---|---|
| [01-exec-kill-add](01-exec-kill-add.md) | exec 與 kill；共通的規矩；add、rm、ls、procs 與本體放哪 | 1～17 |
| [02-再起-log-sock](02-再起-log-sock.md) | 停了再起（proto8的三對裡，start、sleep／wake歸kernel）；log；收拾死掉的proc留下的.sock；kernel 底下的 kernel | 18～34 |
| [03-exec-name](03-exec-name.md) | exec --name：叫的人自己給proc id | 35 |
| [04-exec-env](04-exec-env.md) | exec --env：叫的人給target多幾個環境變數，跟著這隻proc | 36 |
| [05-rename](05-rename.md) | rename：替底下一隻proc改proc id | 37 |
| [06-log-registry-ls分頁](06-log-registry-ls分頁.md) | exec --log；名單存檔的開關；ls 分頁與 -j | 38～40 |
