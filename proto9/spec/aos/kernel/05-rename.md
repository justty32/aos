aos kernel 第37條（rename：替底下一隻proc改proc id）。
← [入口 kernel.md](README.md)｜上一份 [04-exec-env](04-exec-env.md)｜下一份 [06-log-registry-ls分頁](06-log-registry-ls分頁.md)

## rename

    37.rename <proc id> <新名字>：把底下一隻proc的proc id改成<新名字>。成功時返回碼0、stdout不輸出東西；之後X/kernel/procs/<新名字>就是它的本體（第14條），舊的路徑不在了。
        本體還是同一個、裡面的東西原樣（它的log、信、對話，它自己底下的proc連同各自的proc id）；名單上記的target、--cwd、--env、--log、狀態照舊（stopped還是stopped；sleeping還是sleeping，kernel再起時照第24條叫醒）。--cwd、--env的值kernel不改：指到舊本體裡面的，叫的人自己負責。
        --log記的是叫的人給的名字（第38條），每次起來時對當下的根基解析，所以改名之後照樣寫進新本體裡的那個檔。
        exec起的proc只有stopped、sleeping的可以改；running的，返回碼非0，stdout用英文說明要先停（kill或sleep），什麼都不改。（在跑的proc手上的AOS_PROC_SELF、開著的.sock、它底下proc的AOS_KERNEL都是舊路徑，kernel不替它換。）
        同一隻proc一次只做一件事：對它的exec、start、wake、kill、sleep還沒回完時，rename照running算。
        舊本體底下還有活著的也不改：它自己沒收乾淨（第24條「舊的還活著」），或它當kernel時起的proc還活著（第32條，例如它被kill -9）；返回碼非0，stdout用英文說明。怎麼確認是實作。
        add進來的proc：只改X/kernel/procs/底下那個連結的名字，本體不動，也不管它在不在跑（它的起停不歸kernel管，第21、25條）。
        <新名字>的規矩同第35條；不合的、已經有同名的proc或X/kernel/procs/<新名字>已經在（新舊同名也算），返回碼非0，stdout用英文說明，什麼都不改。沒有<proc id>這隻也一樣。
        要嘛改成、要嘛完全沒改：中途失敗，名單與本體都照原樣。做到一半kernel死了，再起時把沒做完的補完或退回（怎麼做是實作）；不會兩個名字都在，也不會都不在。
        關掉時（名單存檔關掉，第39條）：沒有補完或退回這回事：kernel再起後本來就不認得它，碟上是哪個名字就是哪個。
        只有這個呼叫算改名：直接搬X/kernel/procs/底下的夾（例如 aos mv）名單不會跟著，不要這樣做。
        kernel只管自己這一層：別處記著舊路徑的（別人信裡的回信地址、掛載、筆記、別的proc設定裡寫的這隻的路徑）與本體裡記著自己路徑的檔，都不歸kernel改，歸各領域自己。
        最上層的kernel（沒有人起它的）沒有上一層可以叫rename，不在這條裡。
