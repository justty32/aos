aos proc 第9～19條（log（log併進proc規範，不另出log規範）；ctl、state 歸proc）。
← [入口 proc.md](README.md)｜上一份 [01-stop-pause](01-stop-pause.md)

## log（log併進proc規範，不另出log規範）

    log是給人看的經過：一隻proc什麼時候起來、停了、中間出了什麼事。模型把它當文字讀也算人看。
    log是proc的東西：X/log照舊放在根基頂層（請求規範第9條）。
    9.log（可選）：X/log是一個可讀檔案，內容照第10～16條。沒有就代表不提供。
      對這個proc發請求卻沒收到收尾時（請求規範第6條），發起端請人去看的就是它。失敗的原因照樣寫在stdout，不另開.err。
    10.找檔：X/log是文字檔，名字照agent・原始碼第4條的找檔規則：可以帶任意副檔名，同時有好幾個時只取一個，順序 log > log.json > log.md > log.txt > 其他（照字母與數字的預設排序）。以下說的 X/log 都是照這條取到的那一份。
        只借名字與順序；.json 的自動識別（照則讀）不用在log。
        log.jsonl、log.1 這類也算在log這個名字裡，同時有好幾個時只取一個。
        替它開檔的那一方（第12條）開的是叫它起proc的人指定的那個檔（kernel是 exec --log <名字>，kernel 第38條），不一定沒副檔名。
        X log 只找 log 與 log.*（照上面的順序）：用了別的檔名（例如 --log out.txt）就找不到；根基裡已經有舊的 X/log 時，會先找到舊檔（例如 --log log.txt 而舊的 X/log 還在，印的是舊的那份）。
    11.內容：X/log的字只來自這隻proc常駐行程的stdout、stderr，由起它的那一方接好（第12條）。proc要記log就往自己的stderr印，不自己另外開檔寫 X/log。
        指令的回覆不是log；跑（exec）起來的行程（基礎通用規範・操作第6條，例如.exec、工具、hook）不記log，它的stderr接到哪由跑它的那一方定（基礎通用規範・操作第10條）。
        kernel 第7條「kernel的指令一律不往stderr印東西」、agent・執行中的本體第8條「agent的指令一律不往stderr印東西」管的是指令的回覆；常駐行程的stderr接在log（沒有log時接到 /dev/null），不在回覆裡，所以往stderr記log不違反那兩條。
        各規範說「進 X/log」「在 X/log 寫一行」的，指有log時；沒有log時那一行沒有地方去，不另開檔。
    12.誰開檔：預設沒有人開，proc的stdout、stderr接到 /dev/null。叫它起proc的人要求寫log時（kernel是 exec --log，kernel 第38條），起它的那一方才開檔、把它的stdout、stderr接上去。kernel exec起的由kernel開（kernel 第27條、第28條）；別的起法（例如agent自己開、不登記在kernel的proc）由起它的那一方開。
        env有AOS_PROC_SELF的（kernel起的）已經接好（接到log或 /dev/null），不再開；沒有人替它開的：最上層的kernel被要求時才自己接（kernel 第29、38條），add進來的自己定（接到自己的 X/log，或不提供）。
        一律用附加方式開（O_APPEND），權限只給自己（0600）。
    13.上限：每次起它之前（kernel的exec、start、wake；別的起法同理），有開檔的話，開檔的那一方做兩件事：X/log 超過1MiB就只留最後64KiB（從整行開始）；再寫一行分隔 <時間> <領域>: starting <target>。
        跑著的時候沒有上限，印太多自己負責。人可以隨時把 X/log 截成0（附加方式開的，截了照樣能接著寫）。除了這兩種，沒有人改已經寫進去的內容。
    14.格式：一行一件事，英文；不規定欄位，沒有等級。
        aos自己的程式（kernel、agent等）記的行寫成 <時間> <領域>: <一句話>。時間是UTC，寫成 2026-12-07T14:46:38Z。
        target自己印的原樣進去，不加工。
    15.不放進log：密碼與金鑰、整份env、對話內容（話、回答、系統提示、工具的輸入與結果）。
        target自己印的kernel不過濾，由target負責。
    16.讀法：X log 只印最後20行；這20行超過1KB（1024位元組）時，只印最後1KB，從整行開始（最後一行本身就超過1KB時，印那一行的最後1KB）。
        X state 照舊印整份。沒有X/log時照第4條，返回碼非0、stdout用英文說明。
        有sock的proc（第4條）由X自己截。沒有sock的proc，直接讀 X/log（沒有行程替它截，讀到的是整份）。
        要看整份或跟著看，直接讀檔：cat X/log、tail -f X/log。
    17.子領域的log：規範不管，下面只是建議。
        子領域大多基於proc規範，建議全都往 X/log 寫（印到同一份stderr，行首寫領域名，照第14條）。
        有特殊需求才放 X/logs/ 底下，例如 X/logs/agent.log、X/logs/kernel.log、X/logs/agent/tools.log；或自己另外放。
        X/logs/ 由各子領域自己開、寫、清，kernel不碰（不修剪、不寫分隔行）；X log 只印 X/log，不管 X/logs/。
        X/logs/ 算proc規範的，跟 X/log 一樣可以放在根基頂層（請求規範第9條「proc規範的」也包括 logs 與帶副檔名的 log）。
        建議：給程式讀的紀錄（對話、用量、帳、事件）不叫log，不放 X/log 與 X/logs/，放自己領域底下、取別的名字。
    18.建議：log只是給人看的經過，不當正本。現在的狀況看state、status；還沒處理的警告在各領域自己的 status 第二行之後（例如 X agent status）；這次呼叫的成敗與原因在返回碼與stdout；對話在history；要通知程式的走事件（hook）。
        log記上面都沒有的：起來、停了、沒人接得到的內部錯誤、target的原始輸出。回覆裡已經有的原因，不必再抄進log。
    提醒：stdout接到檔案時多半整塊緩衝，字會晚到，行程被砍時最後幾行會丟；stderr不會，所以第11條說往stderr印。
          target的cwd是本體夾時（kernel 第5條），別在那裡自己開一個叫log（或log.*）的檔。

## ctl、state 歸proc

    19.ctl與state（含別名status）是proc規範的：X ctl …、X state，連同擺成檔或夾時的 X/ctl、X/state、X/status。其他領域不往裡面加自己的東西：不加ctl的子指令、不改ctl現有子指令的意思，不定state的內容（state寫什麼照第2條）。這是現在的規定；以後要不要開放，到時候再定。
        自己領域的狀態與操控放在自己領域底下，例如 X agent status、X agent ctl、L llm status。
        讀state、叫 X ctl stop 停別人，照舊可以。停的時候自己領域怎麼回完手上的呼叫，照第5條由各領域說。
