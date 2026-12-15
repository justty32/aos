已搬到 proto9/spec-new/base/cmd.md，這裡凍結。這份是 aos指令的現在全文：出廠的 aos 指令怎麼照基礎操作轉派、怎麼代發請求、怎麼只解釋不執行，與只打 aos 進的特殊模式。

aos指令 0.2.0（需要 基礎通用規範 ≥ 0.6.0、請求規範 ≥ 0.2.0；是工具，不是基礎操作本身，別的實作可以自己寫一支）：
    基礎通用規範定的是模型，aos是照模型做的那一支出廠指令。這份只寫看得到的行為，怎麼做到是實作。

## 操作的轉派

    1.子指令：
        aos stat [選項] [X]：stat。
        aos ls [選項] [X]：read。
        aos read X、aos cat X：read（X是夾時同 aos ls X）。
        aos write X：write，內容走stdin。
        aos create [-d] P、aos touch P、aos mkdir P：create（create -d、mkdir建夾）。
        aos remove [選項] P、aos rm [選項] P：remove。
        aos wstat P name=新名、aos wstat P mode=八進位：wstat。
        aos mv A B：wstat（第8條）。
        aos exec X [argv…]：exec（第9條）。
        aos req X [argv…]：不是基礎操作，發請求（第10條）。
        aos which …：只解釋不執行（第11條）。
        aos（不帶參數）：特殊模式（第12～16條）。
        其他字（不認得的子指令）：印用法，返回碼2。aos不提供讓別人加子指令的機制。
    2.aos自己的字與返回碼：
        aos自己印的錯誤與說明一律英文、一行、開頭 aos: ，印在stderr。被跑的程式的輸出、請求的回覆照舊走stdout。
        用法：aos -h、aos help 與用法錯時印，一行一個子指令。
        2：用法錯或被拒絕。AOS_MTPP有被拒的段（基礎通用規範・操作第5條）也是2：aos: AOS_MTPP: "<段>" is refused (a prefix may not start with / or contain ..); nothing done
        125、126、127：見第9、10條。
        沒料到的錯：印 aos: <錯誤名>: <訊息>，返回碼1。Ctrl-C：返回碼130。
        其餘就是被跑的程式或請求的返回碼。
    3.參數怎麼分：
        stat、ls、read、cat、remove、rm、create、touch、mkdir：不以-開頭的都是路徑；--之後的全部是路徑；其餘是選項，原順序保留。
            選項帶的值（例如 ls -w 80 X 的 80）也會被當成路徑。
        沒給路徑時，ls、stat的目標是cwd。
        write只收一個路徑，多給是用法錯。wstat是P加一個 name=… 或 mode=…。mv見第8條，exec見第9條。
    4.找與跑：照基礎通用規範・操作第4、5條找誰的、找哪個檔（AOS_MTPP照叫的人的env）；找到了、而且操作第7條的防遞迴沒擋下，就跑它，不做預設的。
        跑之前照操作第6條設AOS_OBJ、AOS_OP，照操作第7條在AOS_MT_BUSY記一筆（exec不記）。
        aos找到要跑的檔之後，直接把自己換成那支程式（不留一層包裝），所以訊號、終端機都跟直接跑一樣。
        換不過去：印 aos: cannot run <檔>: <原因>，返回碼126。
        meta寫錯的說明照第2條印：aos: warning: <說明>，同一句一次只印一次，不影響返回碼。
    5.metatable拿到的argv（基礎通用規範・操作第6條）：
        stat、ls、read、cat、write：使用者給的其餘參數（路徑以外的），原樣、原順序。exec：X後面的全部。
        create、touch、mkdir、remove、rm、wstat：第一個是名字（P去掉所在的夾）；create建夾時第二個是-d；後面接其餘選項。wstat是名字加 name=… 或 mode=…。
    6.沒有metatable時（基礎通用規範・操作第3條），aos做的：
        stat、ls：PATH上的stat、ls，參數原樣交下去。
        read、cat：X是檔，內容照原樣印到stdout；是夾，同ls。
        write：stdin整串寫成X的內容（不存在就建）。下面三種不寫，返回碼2：
            X是sock：aos: <X> is a socket: write does not send requests (use: aos req <X> ...)
            X是夾：aos: <X> is a folder: nothing written
            X不存在、而所在的夾有create的metatable：aos: <X> is not there and its folder has a create metatable: make it first (aos create <X>); nothing written
        create、touch：touch；create -d、mkdir：mkdir。
        remove、rm：rm。
        wstat P name=新名：同一個夾裡改名（新名含/是用法錯，返回碼2）；wstat P mode=八進位：chmod。
        exec：見第9條。
    7.一次給好幾個路徑：
        每個都沒有metatable：整串原樣交給普通指令；read、cat沒有對應的普通指令，每個路徑照第6條依序做（檔印內容、夾照ls）。
        其中任何一個會經過metatable：拒絕，什麼都不做，返回碼2：aos: <操作> got more than one path and <P> has a <操作> metatable: give one path at a time; nothing done
    8.aos mv A B：
        同一個夾裡改名（A、B在同一個夾，B不是已存在的夾）：走wstat，找A所在的夾的。有metatable就跑它，argv是 <A的名字> name=<B的名字>，選項不帶；沒有就照普通mv，參數原樣。
        其他情況（跨夾，或B是已存在的夾）：來源所在的夾、目的所在的夾（B是已存在的夾時就是B）只要有remove、create、wstat任何一個metatable，就拒絕，返回碼2：aos: mv across folders and <夾> has a <操作> metatable: not done (rename inside one folder, or move it by hand)；都沒有才照普通mv，參數原樣。
    9.aos exec X [argv…]：
        X一定要給，沒給是用法錯（返回碼2）。X後面的字全部是argv，aos不解析。
        X後面的字不會被接成路徑：aos exec X a b 的 a b 一律是參數；要跑深的就把路徑寫出來。
        X是夾、有exec的metatable：跑它（第4條）；不套防遞迴（基礎通用規範・操作第7條）。
        X是可執行檔：跑它，把繼承來的AOS_OBJ、AOS_OP拿掉。
        跑起來的程式，stdin、stdout、stderr直接接叫的人的，stderr不混進stdout（基礎通用規範・操作第10條）。
        跑不了：
            X不存在：返回碼127，aos: <X>: no such file or folder
            X是夾、找不到exec的metatable：返回碼126，aos: <X> is a folder with no exec metatable: nothing to run (to look inside: aos ls <X>)
            X是沒有執行權的檔：返回碼126，aos: <X> is not executable (to see what is in it: aos read <X>)
            X有執行權卻跑不起來（例如不是程式的文字檔）：返回碼126，aos: cannot run <X>: <原因>

## req

    10.aos req X [argv…]：照請求規範對X發請求。
        找收請求的地方，照這個順序：X本身是sock；X的meta指的 .sock（請求規範第3條a）；X/.sock；X.sock；X/.in加X/.out；X.in加X.out。
        第一行照請求規範第3條a寫；stdin接著送；回覆一邊收一邊拆框（請求規範第6條）：o框印到stdout、e框印到stderr，資料一到就印；收尾的N當返回碼。
        失敗時的說明照第2條印在stderr：
            都沒有：返回碼127，aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests
            連不上（sock拒絕連線、.in/.out打不開）：返回碼126，aos: <X> is not running (cannot connect: <原因>)
            回覆不完整（沒收尾、框頭讀不懂、收尾之後還有東西）：返回碼125，照請求規範第6條說明、請人去看對方的log（aos: the reply from <X> ended without its closing frame "x N" … 或 aos: the reply from <X> is not in frames …）；這行排在回覆內容全部印完之後，印在stderr。
        不看X底下有沒有.exec：不收請求、連不上都不會改成跑（請求規範第10條）。
        stdin是終端機時不特別處理，照樣直接讀。對方先關了連線時，還沒送完的stdin安靜丟掉，不算錯。
        sock的路徑長過系統對sock位址的限制，也照樣連得上。

## which

    11.aos which：只解釋，不執行。它不跑任何metatable，也不發請求。
        aos which <操作字> [參數…]：參數跟真的要打的那一串一樣（例如 aos which rm X/a）。操作字收 stat ls read cat write create touch mkdir remove rm wstat mv exec。
            照第3～8條同一套找法，每個路徑印一行：有metatable印 <操作> <路徑>: <metatable檔的絕對路徑>，是X的meta指的（基礎通用規範・操作第5條）再加 (mapping in <meta的絕對路徑>)；沒有印 <操作> <路徑>: default (<預設的指令>)。
            有metatable回0，沒有回1；好幾個路徑時，其中一個有就回0。
        aos which -a <操作字> [參數…]：每個路徑照順序列出找過的每個位置，一行一個 <位置> <yes|no>，yes是中了的那個；meta指的排第一，行尾同上。
        aos which --any <夾>：七個操作任何一個在這個夾有metatable（meta指的也算）就回0，否則回1；不印東西（特殊模式的提示字用它，第14條）。

## 特殊模式

    12.進出：aos不帶參數、stdin與stdout都是終端機時，起一個互動的子zsh；exit或Ctrl-D出來，返回碼是那個zsh的。
        不帶參數但stdin或stdout不是終端機：用法錯誤，印用法，返回碼2。
        找不到zsh：印一行英文錯誤，返回碼127；有zsh卻起不來：一樣印一行英文錯誤，返回碼126。
        在裡面再打不帶參數的aos（stdin與stdout是終端機）不再進一層：印一行英文說明，返回碼0。帶參數的aos照常用。
    13.設定：子zsh照樣讀使用者自己的zsh設定（.zshenv、.zshrc；原本有ZDOTDIR就照它），讀完再加上本規範的東西；
        ZDOTDIR原本有沒有、有沒有export，進去之後一樣。
        不改使用者的任何設定檔，不另存歷史（歷史照使用者自己的設定）。實作用的暫時檔在讀使用者的.zshrc之前就收掉；子zsh的環境變數裡不留實作自己的東西。
    14.目標與提示字：沒給路徑的ls、stat，目標就是現在的資料夾（$PWD），cd到哪目標就跟到哪；給了路徑就照那個路徑找（第3、4條）。
        提示字前面加一段看得出在裡面：[aos <最後兩層>]；現在的資料夾有任何metatable（aos which --any .）時多一個*：[aos* <最後兩層>]。
        使用者的主題每次重畫提示字，這段照樣在。
    15.蓋掉的字：ls、rm、mv、mkdir、touch、stat、exec 七個；多一個字req（＝aos req）。
        打這七個字時，先照aos which看這一次會不會經過metatable：會，就是 aos <字> …；不會，跑使用者原本的那個字（他自己的alias、同名函式，或外部指令；exec是zsh內建的exec）。
        同名誰贏沒有開關：會經過metatable時固定是aos的贏。
        只蓋在指令列打的字：使用者zshrc、外掛裡已經定義好的函式照舊用原本的字（函式裡的exec照常）。
        在指令列打只帶重導向的exec（exec >檔）不會改到整個殼，要改整個殼打 builtin exec >檔。
        要用原本的：command ls、builtin exec。
        不蓋的：cat（檔案沒有metatable，蓋了沒有用）、read、write（read是zsh內建，腳本與提示字都在用）、cd（基礎操作沒有cd）、which。
    16.不轉送、不補sock的字：打不認得的字，不轉給資料夾，照zsh原本的command not found。要對這一夾發請求打 req . agent say hi，要跑它打 exec . …。
        Tab：zsh原本的補全。不對sock送東西，不跑任何人的程式。
