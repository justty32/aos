aos kernel 第18～34條（停了再起（proto8的三對裡，start、sleep／wake歸kernel）；log；收拾死掉的proc留下的.sock；kernel 底下的 kernel）。
← [入口 kernel.md](../kernel.md)｜上一份 [01-exec-kill-add](01-exec-kill-add.md)

## 停了再起（proto8的三對裡，start、sleep／wake歸kernel）

    18.exec起的proc停了之後，X/kernel/procs/<proc id>與裡面的東西留著，名單上也留著；要刪用 rm --kill <proc id>（對停掉的就是只刪本體）。
    19.kernel替每隻exec起的proc記一個狀態：running（在跑）、stopped（停了）、sleeping（睡了，kernel再起時自動叫醒）。
        kill之後記stopped；proc自己結束的（ctl stop、當掉）也記stopped。
    20.ls -l：一行一個，proc id TAB running|stopped|sleeping TAB target。不帶-l的ls照第12條，一行一個proc id，停掉、睡著的也列。
    21.ls -l（第20條）：add進來的proc，第二欄寫 added，不寫running、stopped、sleeping。所以第二欄是 running|stopped|sleeping|added 其中一個。
        第19條「kernel替每隻exec起的proc記一個狀態」照舊只管exec起的。add進來的起停不歸kernel管（第25條、第31條），kernel不替它記狀態，列的時候也不碰它（不讀它的X/state、不叫它）。
        要它真的狀態，自己讀那隻的 X/state（proc 第2條）。
    22.start <proc id>：用原本體再起一次（同一個proc id、同一個本體，target與起法照當初exec的，含第5條的--cwd）；stopped、sleeping都可以。返回碼與一秒內回完照exec；成功時stdout不輸出東西。
    23.sleep <proc id>：當場收掉（收法同kill），記sleeping。
      wake <proc id>：叫醒sleeping的（做法同start）；不是sleeping的，返回碼非0（停掉的用start）。
    24.kernel停時，還在跑的proc一起收掉、記sleeping；kernel再起時，自動叫醒記sleeping的。
        kernel沒來得及收就死了（例如被kill -9），自己處理；不過名單上還記running的（上次沒來得及收），kernel再起時也跟記sleeping的一起照樣起。
        照樣起之前先確認那隻舊的不在了：同一個根基上舊的還活著，就不起第二隻、也不收掉舊的，那一步算失敗（記sleeping，kernel的log記一句英文）；
            之後對它start、wake，舊的還活著時一樣失敗（返回碼非0，stdout用英文說明）。怎麼確認舊的在不在是實作。
    25.start、sleep、wake只管exec起的：對add進來的返回碼非0（它的起停不歸kernel管）。對正在跑的start、wake，對已經停的sleep，返回碼非0。失敗時stdout用英文說明。
    26.名單與狀態存在哪是實作（照基礎通用規範・呼叫第9條，放在X/kernel/底下）。

## log

    27.log：exec時，kernel先開好那個proc的 X/log（X是它的本體；就是proc 第9條可選的那個），把target的stdout、stderr接進去，再起target。
        target一起來就結束（exec還沒回就沒了）時，exec失敗：返回碼非0，stdout用英文說明它起來就結束了（結束碼或訊號），並附上log最後幾行（最多20行）。這隻不算起來了，不給proc id、不列在ls裡。
        多久內結束算一起來就結束，由kernel自己定；不算起來的，它的本體（X，連同裡面的X/log）不留。
        log的檔名、內容、誰清照proc 第10～18條（沒有另出log規範）。
    28.exec、start、wake起proc之前，照proc 第12、13條：開那隻的 X/log（沒副檔名的那個；附加方式、權限0600），超過1MiB就只留最後64KiB（從整行開始），再寫一行分隔 <時間> kernel: starting <target>，然後把target的stdout、stderr接上去。
        第27條一起來就結束時附的「log最後幾行（最多20行）」，只取這次分隔行之後的；照舊原樣附給人看。
        kernel只管根基頂層的 X/log；X/logs/ 不碰（不修剪、不寫分隔行，proc 第17條）。proc結束時kernel不往它的log寫結束行（怎麼結束的看 ls -l 與kernel自己的log）。
    29.kernel自己的log放kernel自己的 K/log（K是kernel的根基）：kernel要記就往自己的stderr印，照proc 第11、12條接到 K/log（被別人exec起的由起它的那一方接好；最上層的kernel自己把stdout、stderr接到 K/log）。
        基礎通用規範・呼叫第9條「kernel自己的log放 X/kernel/log…等以後log的規範出來，才允許放 X/log」說的就是這條：log併進proc規範（proc 第9～18條），kernel自己的log放 X/log。
        agent同時是kernel時（擴充as-kernel第1條）只有一份 X/log；kernel那部分的行首寫 kernel:（照proc 第14條，<時間> kernel: <一句話>）。
        最上層的kernel（沒有人起它的）也是一個proc，答proc的必答呼叫（proc 第1、2、4條：ctl stop、state（status）、log）。

## 收拾死掉的proc留下的.sock

    30.exec起的proc一結束（自己停的、被kill或sleep收掉的、kernel停時收掉的、當掉的、被別人SIGKILL的），kernel就把它本體X上留下的呼叫入口拿掉（基礎通用規範・呼叫第3條）：
        X/.sock、X/.in、X/.out；X/<名字>.sock、X/<名字>.in、X/<名字>.out；X/<名字>/.sock、X/<名字>/.in、X/<名字>/.out。只看這兩層，X/kernel/procs 底下的（它起的proc的）不碰。
        連同它的X/state（proc 第2條：結束了的proc不留X/state）；這個是普通檔，照拿。
        領域自己的狀態檔（例如X/agent/status、L/llm/status）kernel不拿：誰寫的誰收，正常停時它自己拿掉；被SIGKILL之類留下的不管。X/state不在，就別信領域的狀態檔。
        只拿真的是sock、FIFO的；普通檔、資料夾、連結不碰。
        時機：proc是kernel起的子行程，結束時kernel馬上知道；先收拾，再記stopped或sleeping（第19條）。kill、sleep照第3條等它結束（最多5秒）再收拾，收拾完才回。
        正常停的proc已經自己拿掉，kernel找不到就算了，不算錯。
    31.add進來的proc：起停不歸kernel管（第25條），kernel不替它收拾。
    32.kernel自己沒來得及收就死了（第24條「自己處理」）：它起的proc留下的照舊留著；kernel再起時不另外掃（第24條照樣起還記running的那幾隻，是起、不是收拾）。
    33.帶擴充as-kernel的agent也是kernel（擴充as-kernel第1條）：它起的proc一樣照第30～32條收。

## kernel 底下的 kernel

    34.kernel自己也可以被另一個kernel（或帶擴充as-kernel的agent）用exec起，成爲它底下的一個proc：照第1條，不帶argv、以AOS_PROC_SELF爲自己的根基K。
        這時它照proc規範答必答的呼叫（ctl stop、state、log）；K/log由起它的那一方開好接好（第27～29條），它自己不另開。它起的proc拿到的AOS_KERNEL是K（第4條）。
        被上一層kill、sleep（或自己ctl stop）就是第24條的「kernel停時」：還在跑的先收掉、記sleeping，再結束；被上一層start、wake就是「kernel再起時」：照第24條叫醒，一層層往下。
