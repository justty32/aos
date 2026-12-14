aos kernel 第1～17條（exec 與 kill；共通的規矩；add、rm、ls、procs 與本體放哪）。
← [入口 kernel.md](README.md)｜下一份 [02-再起-log-sock](02-再起-log-sock.md)

## exec 與 kill

    1.exec <target>：啓動一個aos proc。<target>不限於unix路徑。
        返回碼0表示啓動成功，stdout的最後一行必須爲後續用來找到該proc的proc id。stdout也可多放內容，只規範最後一行。
        從發起端開始寫入算起，一秒內必須回完：最後一行是這個proc id，接著是收尾（請求規範第6條）。
        怎麼啓動：kernel對<target>做一次exec（基礎通用規範・操作第2條；<target>是資料夾時照操作第5條找exec的metatable，用kernel自己env裡的AOS_MTPP），不帶argv，env多一個 AOS_PROC_SELF=這個proc的根基（絕對路徑，由kernel決定）；target在那裡開.sock、寫state等，成爲執行期本體。
        所以 kernel exec 是對kernel發的一個請求，加上kernel那邊的一次exec。
        AOS_PROC_SELF是kernel規範自己加的，不是基礎操作exec的預設。
        kernel起proc（exec，與第22～24條的start、wake、再起時叫醒）時，env不帶 AOS_MT_BUSY（基礎通用規範・操作第7條防遞迴的記錄）：常駐的proc活得比那一次操作久，帶著舊記錄會誤判。
    2.kill <proc id>：砍掉底下的proc。返回碼0表示成功。成功時stdout不輸出東西；失敗照下面的成敗條。
    3.kill <proc id>：先讓它自己停（怎麼通知是實作，例如送SIGTERM），給它最多5秒回完手上的呼叫（proc 第5條）；5秒到了還沒結束，才強制收掉（例如SIGKILL）。
        第23條的sleep（收法同kill）與第24條「kernel停時」收掉還在跑的，也照這條。
        收的那隻本身也是kernel（第34條的kernel底下的kernel，或帶as-kernel的agent，第33條）時，5秒不夠：它停時要先照這條把自己底下的收完，才結束。給它多久是實作，至少要夠它收完底下的再結束；到了還沒結束，才強制收掉。
        返回碼與輸出照第2條（成功時stdout不輸出東西）；所以kill最多要等5秒多才回（收的那隻本身也是kernel時，照上一行多等）。
    4.exec時env再多一個 AOS_KERNEL=這個kernel的根基（絕對路徑）；proc要找管它的kernel（例如起一隻子agent）就用這個。第22條的start、第23條的wake再起時也帶。
        跟AOS_PROC_SELF一樣是kernel規範自己加的，不是基礎操作exec的預設。名字跟proto8的一樣，不避開（proto9就是要取代proto8）。
    5.exec --cwd <絕對路徑> <target>：target起來時的cwd就是它。只收絕對路徑（照第9條認）；不存在或不是資料夾，返回碼非0，stdout用英文說明。
        不給--cwd時，target的cwd是它的本體夾。
        target自己的規範可以再定沒給--cwd時用什麼。

## 共通的規矩

    6.以上皆可自行加上參數與修正，例如 kill --xxx <proc id> yyy。
    7.kernel的指令一律不往stderr印東西。
    8.成敗：看返回碼，跑（exec）、.sock、.in/.out都一樣（請求規範第6條）。失敗時stdout用英文說明原因，幾行都可以。
    9.exec與第11條的add：<target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
      是不是unix路徑，先看/：以/開頭的一律是unix路徑、而且是絕對路徑（就算含://，例如 /data/a://b）；不以/開頭又含://的不是unix路徑（例如 xxx://…，收不收看各kernel）；其他（./x、../x、x）都是相對路徑。以下各規範說「只收絕對路徑」的都照這條認。
    10.X kernel 後面的子指令不認得（含沒給子指令）：返回碼非0，stdout用英文說明，不做任何事（同proc 第6條）。

## add、rm、ls、procs 與本體放哪

    11.add <target>：將符合aos proc介面的物件納入管理，stdout的最後一行爲其proc id。
        <target>要收請求（有.sock，或.in與.out，請求規範第3條）。只有.exec（只能跑、不收請求）的不收：返回碼非0，stdout用英文說明它不收請求；這種要用exec起成proc。
      rm <proc id>：將該proc移出管理，除此之外不做任何動作。要一併砍掉時用 rm --kill <proc id>。
    12.ls：列出底下的proc，一行一個proc id。一次只要一部分、或要每隻的細節時，照第40條（-c、-p、-j）。
    13.procs <proc id> <argv...>：等同於以該proc的執行期本體爲根基，發請求<argv...>：kernel把請求轉給那隻proc的sock。返回碼就是那個proc回的（kernel把proc的收尾換成自己的，請求規範第6條）；kernel找不到這個proc時，返回碼127，stdout用英文說明。
    14.若以X爲根基，X/kernel/procs/<proc id>就是該proc的執行期本體：直接對它發請求、讀它的檔。
    15.add進來的proc：本體實際放在kernel自己決定的地方，X/kernel/procs/<proc id>連過去；所以rm只拿掉這個連結，本體不受影響。
    16.exec起的proc：X/kernel/procs/<proc id>就是它的執行期本體，不另放別處再連過去；AOS_PROC_SELF照第1條由kernel決定，就指這個本體。
        底下實際放在哪是實作，規範不綁死（原型直接住在這個資料夾；以後有FUSE，可以直接接到 /proc/<PID>）。
    17.rm <proc id>：對exec起的proc，不帶--kill的rm一律拒絕：返回碼非0，stdout用英文說明它是exec起的、本體就在這裡，要刪請用 rm --kill <proc id>。
        add進來的照第11條、第15條：只拿掉連結，本體不受影響。
