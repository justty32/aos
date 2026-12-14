aos kernel 第36條（exec --env：叫的人給target多幾個環境變數，跟著這隻proc）。
← [入口 kernel.md](README.md)｜上一份 [03-exec-name](03-exec-name.md)｜下一份 [05-rename](05-rename.md)

## exec --env

    36.exec --env <名字>=<值> <target>：target起來時的env多這一個（target的env本來就是kernel自己的env再加第1、4條那幾個，基礎通用規範・操作第10條）；kernel自己env裡有同名的，用給的這個。可以給好幾個（--env A=1 --env B=2），同一個名字給兩次用後面那個；跟第5條的--cwd、第35條的--name一起給，順序不拘。
        <名字>只收英文字母、數字與 _ ，第一個字不能是數字，不能是空的；<值>是第一個=後面的全部，可以是空的、可以再有=，不能有換行。不合的（含沒有=），返回碼非0，stdout用英文說明，什麼都不起。
        AOS_PROC_SELF、AOS_KERNEL（第1、4條kernel自己給的）、AOS_MT_BUSY（第1條說不帶的）、AOS_OBJ、AOS_OP（基礎通用規範・操作第6條，跑的那一方自己設的）不收：返回碼非0，stdout用英文說明，什麼都不起。
        只進target的env：kernel找target的exec metatable照第1條用kernel自己的AOS_MTPP，--env給的AOS_MTPP不影響這一步。target自己的規範起來時會丟掉的變數（例如kernel、agent不往下傳的那幾個）照它的規範。
        這組env跟著這隻proc：第22條的start、第23條的wake、第24條kernel再起時叫醒，都帶同一組（同第5條的--cwd）。起了之後不能改。
        值可能是密鑰：kernel不把值印出來（log、失敗時的說明都只寫名字；ls、ls -l照第12、20條，不列env；ls -j照第40條只列名字）；名單存檔只讓擁有者讀寫（存在哪照第26條是實作）。
        關掉時（名單存檔關掉，第39條）：值只在kernel的記憶體裡，不落地；kernel再起後不認得這隻proc，也就沒有這組可帶（第24條的叫醒不發生）。
        target是kernel時（第34條），它起的proc從它的env拿到同一組，一層層往下。
        不給--env時照舊。
