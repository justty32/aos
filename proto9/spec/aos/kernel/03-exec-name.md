aos kernel 第35條（exec --name：叫的人自己給proc id）。
← [入口 kernel.md](../kernel.md)｜上一份 [02-再起-log-sock](02-再起-log-sock.md)｜下一份 [04-exec-env](04-exec-env.md)

## exec --name

    35.exec --name <名字> <target>：這個proc的proc id就是<名字>（第1條stdout的最後一行就印它），kernel不另取。可以跟第5條的--cwd一起給，順序不拘。
        <名字>只收英文字母、數字與 _ - . 這幾個字，第一個字不能是 - 或 .，最長64個字，不能是空的（所以不會有 /、空白，也不會是 . 或 ..）；不合的，返回碼非0，stdout用英文說明，什麼都不起（X/kernel/procs/<名字>不建，ls裡沒有）。
        已經有同名的proc（跑著、停著、睡著、add進來的都算），或X/kernel/procs/<名字>已經在：返回碼非0，stdout用英文說明，什麼都不起；不替它改名、不加編號（名字是叫的人給的，悄悄換掉他會找不到）。
        不給--name時照舊：proc id由kernel自己取。
