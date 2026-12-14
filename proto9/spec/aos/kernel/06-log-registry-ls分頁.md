aos kernel 第38～40條（exec --log：要log才寫；名單存檔的開關；ls 分頁與 -j）。
← [入口 kernel.md](README.md)｜上一份 [05-rename](05-rename.md)

## exec --log

    38.exec --log <名字> <target>：這隻proc的stdout、stderr接到它本體頂層的 X/<名字>（第27、28條）。不給--log時不寫log（第27、29條）。
        <名字>只收根基頂層的一個檔名：相對路徑、不能有/，不能是空的、.、..。帶/的（含 ../x、a/b）與絕對路徑都不收：返回碼非0，stdout用英文一行說明，什麼都不起。
        開的時候不經連結：X/<名字>是連結（或不是一般檔）時不開，那一次起不來（返回碼非0，stdout用英文說明）。
        名單記的是叫的人給的這個名字，不是路徑：每次起來（exec、start、wake、第24條叫醒）都對當下的根基解析，所以rename（第37條）之後照樣寫進新本體裡的那個檔。
        跟著這隻proc：start、wake、kernel再起時叫醒都沿用（同第5條的--cwd）；起了之後不能改。跟--cwd、--name、--env順序不拘。
        X log 只找 log 與 log.*（proc 第10條）：取 log.txt 這類名字，X log 找得到；用了別的名字（例如 out.txt），X log 找不到，要自己讀檔。根基裡已經有舊的 X/log 時，照proc 第10條的順序先找到舊檔（例如 --log log.txt 而舊的 X/log 還在，X log 印的是舊的那份）。
        最上層的kernel：kernel --log <名字> K，--log 放在K前面；<名字>的規矩同上，從K算（就是 K/<名字>）。

## 名單存檔的開關

    39.名單存檔：預設開，照第18、24、26、36、37條寫名單，kernel再起時讀名單。
        K/kernel/conf.json 寫 {"registry": "off"} 才關。沒有這個檔、沒有這個鍵、檔讀不了或不是JSON、值寫成"off"以外的（含寫錯的），都算開；值不是 "on"、"off" 時，kernel的log記一句英文（有log時）。
        kernel只在起來時讀一次，不在每次寫名單前重讀：跑著時改了，下次起來才算。
        關掉時：名單與狀態只放在記憶體裡（第26條），不寫檔也不讀檔；碟上舊的名單檔不讀也不刪；X/kernel/procs/底下這次不認得的本體夾，kernel不碰（不列、不刪；同名的--name照第35條擋下，不給--name時kernel取的proc id避開它們）。
        關掉時的後果寫在各條：第18、24、26、34、36、37條與擴充as-kernel第1、3條。
        帶擴充as-kernel的agent，這個檔是 X/kernel/conf.json，在它的kernel那部分做出來時讀（帶著kernel起來時，或跑著時第一次 X ext add kernel）。

## ls 分頁與 -j

    40.ls [-l|-j] [-c <個數> [-p <頁>]]：照proc id排序，一頁<個數>個，印第<頁>頁（從1算，不給-p就是1）。不給-c就是全部（第12、20條）。
        超過最後一頁：什麼都不印，返回碼0（底下沒有proc時，第1頁也是空的）。
        <個數>、<頁>不是1以上的整數，或只給-p沒給-c，或-l與-j一起給：返回碼非0，stdout用英文說明。
        不印總數（要知道就 ls | wc -l）；兩次呼叫之間名單變了，頁會錯開。
        -j：一行一隻proc，一個JSON物件：有 "id"、"kind"（exec或add）、"status"（running、stopped、sleeping；add進來的寫 added，同第21條）、"target"；有才出現的 "cwd"、"log"（--log的名字）、"env"。"env" 只列名字，不列值（第36條）。實作可以再加自己的欄。
        -l的欄位照第20、21條，不動。
        要存下來，由叫的人自己導進檔（例如 > procs.jsonl）；kernel不存。
