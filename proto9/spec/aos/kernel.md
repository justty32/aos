這份是 aos kernel 規範現在的全文。

aos kernel 0.3.1（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0；領域爲kernel）：
    切法：X kernel <子指令>、X/kernel <子指令>、X/kernel/<子指令> 都叫得到（基礎通用規範・呼叫第4條）。

## exec 與 kill

    1.exec <target>：啓動一個aos proc。<target>不限於unix路徑。
        返回碼0表示啓動成功，stdout的最後一行必須爲後續用來找到該proc的proc id。stdout也可多放內容，只規範最後一行。
        交給對方執行時，從發起端開始寫入算起，一秒內必須回完：最後一行是這個proc id，接著是收尾（基礎通用規範・呼叫第6條）。
        怎麼啓動：kernel直接執行<target>（照呼叫格式自己執行，不帶argv），env多一個 AOS_PROC_SELF=這個proc的根基（絕對路徑，由kernel決定）；target在那裡開.sock、寫state等，成爲執行期本體。
        AOS_PROC_SELF是kernel規範自己加的，不是呼叫格式的預設。
    2.kill <proc id>：砍掉底下的proc。返回碼0表示成功。成功時stdout不輸出東西；失敗照下面的成敗條。
    3.kill <proc id>：先讓它自己停（怎麼通知是實作，例如送SIGTERM），給它最多5秒回完手上的呼叫（proc 第5條）；5秒到了還沒結束，才強制收掉（例如SIGKILL）。
        第23條的sleep（收法同kill）與第24條「kernel停時」收掉還在跑的，也照這條。
        返回碼與輸出照第2條（成功時stdout不輸出東西）；所以kill最多要等5秒多才回。
    4.exec時env再多一個 AOS_KERNEL=這個kernel的根基（絕對路徑）；proc要找管它的kernel（例如起一隻子agent）就用這個。第22條的start、第23條的wake再起時也帶。
        跟AOS_PROC_SELF一樣是kernel規範自己加的，不是呼叫格式的預設。名字跟proto8的一樣，不避開（proto9就是要取代proto8）。
    5.exec --cwd <絕對路徑> <target>：target起來時的cwd就是它。只收絕對路徑（照第9條認）；不存在或不是資料夾，返回碼非0，stdout用英文說明。
        不給--cwd時，target的cwd是它的本體夾。
        target自己的規範可以再定沒給--cwd時用什麼。

## 共通的規矩

    6.以上皆可自行加上參數與修正，例如 kill --xxx <proc id> yyy。
    7.kernel的指令一律不往stderr印東西。
    8.成敗：看返回碼，自己執行、.sock、.in/.out都一樣（基礎通用規範・呼叫第6條）。失敗時stdout用英文說明原因，幾行都可以。
    9.exec與第11條的add：<target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
      是不是unix路徑，先看/：以/開頭的一律是unix路徑、而且是絕對路徑（就算含://，例如 /data/a://b）；不以/開頭又含://的不是unix路徑（例如 xxx://…，收不收看各kernel）；其他（./x、../x、x）都是相對路徑。以下各規範說「只收絕對路徑」的都照這條認。
    10.X kernel 後面的子指令不認得（含沒給子指令）：返回碼非0，stdout用英文說明，不做任何事（同proc 第6條）。

## add、rm、ls、procs 與本體放哪

    11.add <target>：將符合aos proc介面的物件納入管理，stdout的最後一行爲其proc id。
      rm <proc id>：將該proc移出管理，除此之外不做任何動作。要一併砍掉時用 rm --kill <proc id>。
    12.ls：列出底下的proc，一行一個proc id。
    13.procs <proc id> <argv...>：等同於以該proc的執行期本體爲根基，呼叫<argv...>。返回碼就是那個proc回的（kernel把proc的收尾換成自己的，基礎通用規範・呼叫第6條）；kernel找不到這個proc時，返回碼127，stdout用英文說明。
    14.依基礎通用規範・呼叫第4條，若以X爲根基，X/kernel/procs/<proc id>即爲該proc的執行期本體，可直接當根基使用。
    15.add進來的proc：本體實際放在kernel自己決定的地方，X/kernel/procs/<proc id>連過去；所以rm只拿掉這個連結，本體不受影響。
    16.exec起的proc：X/kernel/procs/<proc id>就是它的執行期本體，不另放別處再連過去；AOS_PROC_SELF照第1條由kernel決定，就指這個本體。
        底下實際放在哪是實作，規範不綁死（原型直接住在這個資料夾；以後有FUSE，可以直接接到 /proc/<PID>）。
    17.rm <proc id>：對exec起的proc，不帶--kill的rm一律拒絕：返回碼非0，stdout用英文說明它是exec起的、本體就在這裡，要刪請用 rm --kill <proc id>。
        add進來的照第11條、第15條：只拿掉連結，本體不受影響。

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
        kernel沒來得及收就死了（例如被kill -9），自己處理。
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
        只拿真的是sock、FIFO的；普通檔、資料夾、連結不碰。
        時機：proc是kernel起的子行程，結束時kernel馬上知道；先收拾，再記stopped或sleeping（第19條）。kill、sleep照第3條等它結束（最多5秒）再收拾，收拾完才回。
        正常停的proc已經自己拿掉，kernel找不到就算了，不算錯。
    31.add進來的proc：起停不歸kernel管（第25條），kernel不替它收拾。
    32.kernel自己沒來得及收就死了（第24條「自己處理」）：它起的proc留下的照舊留著；kernel再起時不另外掃。
    33.帶擴充as-kernel的agent也是kernel（擴充as-kernel第1條）：它起的proc一樣照第30～32條收。
