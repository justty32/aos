這份是 aos proc 規範現在的全文。

aos proc 0.4.1（需要 基礎通用規範 ≥ 0.1.0、kernel ≥ 0.2.0、agent・原始碼 ≥ 0.2.0）：
    這是一個執行期本體。

## ctl stop、state、src

    1.ctl stop：讓自身停止。返回碼0表示成功。
    2.state：X/state是一個可讀檔案，直接讀取，內容即爲目前的狀態。照基礎通用規範・呼叫第4條，X state 呼叫也就是印出它。
      第一行是 running、stopping 其中一個（開始停之後是stopping）；後面怎麼寫不管。
      status視同state，兩個名字是同一個東西，用哪個都可以。
      X本身爲檔案時沒有X/state可讀，改用 X state 呼叫，stdout即爲狀態。
    3.src：stdout的最後一行爲啓動此proc所用的原始碼或原始定義位置。不限於unix路徑，也可爲空值。此項爲可選，未實現即代表沒有原始碼。
    4.X本身叫得動的proc（有.sock、.exec，或.in/.out），自己也要收 state（status）與 log 兩個呼叫：X state 的stdout就是 X/state 的內容，X log 的照第16條。
        沒有X/log（第9條：不提供）時，X log 返回碼非0，stdout用英文說明。
        基礎通用規範・呼叫第4條叫不動的可讀檔最後才算：X本身叫得動，X state 就交給X，走不到「印出X/state」；第2條的「照基礎通用規範・呼叫第4條，X state 呼叫也就是印出它」，對這種proc要靠這條才成立。
    5.ctl stop（或被kernel kill讓它自己停時，kernel 第3條）：停之前先回完手上的呼叫，每個都送完收尾（基礎通用規範・呼叫第6條），不讓發起端拿到沒收尾的125。
        還在等、一時答不了的呼叫（例如agent的listen），照各領域的說法馬上回一個結果再停（例如agent回 agent stopped、返回碼1，見agent・執行中的本體第43條）。
        開始停之後不收新的呼叫；各領域的規範另有說的照它（例如llm kernel 第4條）。回完要多久是實作；kernel kill最多給5秒。
    6.不認得的呼叫（含不帶argv，與自己沒做的可選項）：返回碼非0，stdout用英文說明，不做任何事。
        所以別人可以對已知是proc的X，叫別的領域的唯讀呼叫（例如 X agent status、X kernel ls）問它是不是那個領域的：不是的，照這條不做事。

## ctl pause、ctl resume 與 cwd（proto8的三對裡，pause／resume、stop歸proc）

    7.ctl pause、ctl resume（可選）：pause＝做完手上這一步就停住，行程還在；resume＝從停住的地方接著做。返回碼0表示成功。
        跟第1條的ctl stop（讓自身停止）不同。把停掉的再起來歸kernel（kernel 第22條的start；sleep／wake也歸kernel）。
        agent規範的 X agent ctl pause／resume 照舊，跟這兩個各管各的。
    8.cwd（可選）：stdout爲它目前的cwd（絕對路徑）。
      cwd set <絕對路徑>：換掉；之後它自己執行的東西在新的cwd底下跑。只收絕對路徑（照kernel 第9條認）；不存在或不是資料夾，返回碼非0，stdout用英文說明。
        起來時的cwd照kernel 第5條（exec --cwd，沒給是本體夾）；各領域規範可以再定。

## log（log併進proc規範，不另出log規範）

    log是給人看的經過：一隻proc什麼時候起來、停了、中間出了什麼事。模型把它當文字讀也算人看。
    log是proc的東西：X/log照舊放在根基頂層（基礎通用規範・呼叫第9條）。
    9.log（可選）：X/log是一個可讀檔案，內容照第10～16條。沒有就代表不提供。
      交給這個proc執行卻沒收到收尾時（基礎通用規範・呼叫第6條），發起端請人去看的就是它。失敗的原因照樣寫在stdout，不另開.err。
    10.找檔：X/log是文字檔，名字照agent・原始碼第4條的找檔規則：可以帶任意副檔名，同時有好幾個時只取一個，順序 log > log.json > log.md > log.txt > 其他（照字母與數字的預設排序）。以下說的 X/log 都是照這條取到的那一份。
        只借名字與順序；.json 的自動識別（照則讀）不用在log。
        log.jsonl、log.1 這類也算在log這個名字裡，同時有好幾個時只取一個。
        替它開檔的那一方（第12條）一律開沒副檔名的 X/log。
    11.內容：X/log的字只來自這隻proc常駐行程的stdout、stderr，由起它的那一方接好（第12條）。proc要記log就往自己的stderr印，不自己另外開檔寫 X/log。
        指令的回覆不是log；自己執行叫起來的行程（基礎通用規範・呼叫第2條，例如.exec、工具、hook）不記log，它的stderr照基礎通用規範・呼叫第7條混進回覆。
        kernel 第7條「kernel的指令一律不往stderr印東西」、agent・執行中的本體第8條「agent的指令一律不往stderr印東西」管的是指令的回覆；常駐行程的stderr接在 X/log，不在回覆裡，所以往stderr記log不違反那兩條。
    12.誰開檔：起這隻proc的那一方開、把它的stdout、stderr接上去。kernel exec起的由kernel開（kernel 第27條、第28條）；別的起法（例如agent自己開、不登記在kernel的proc）由起它的那一方開。
        env有AOS_PROC_SELF的（kernel起的）已經接好，不再開；沒有人替它開的（最上層的kernel、add進來的）自己把stdout、stderr接到自己的 X/log，或不提供。
        一律用附加方式開（O_APPEND），權限只給自己（0600）。
    13.上限：每次起它之前（kernel的exec、start、wake；別的起法同理），開檔的那一方做兩件事：X/log 超過1MiB就只留最後64KiB（從整行開始）；再寫一行分隔 <時間> <領域>: starting <target>。
        跑著的時候沒有上限，印太多自己負責。人可以隨時把 X/log 截成0（附加方式開的，截了照樣能接著寫）。除了這兩種，沒有人改已經寫進去的內容。
    14.格式：一行一件事，英文；不規定欄位，沒有等級。
        aos自己的程式（kernel、agent等）記的行寫成 <時間> <領域>: <一句話>。時間是UTC，寫成 2026-12-07T14:46:38Z。
        target自己印的原樣進去，不加工。
    15.不放進log：密碼與金鑰、整份env、對話內容（話、回答、系統提示、工具的輸入與結果）。
        target自己印的kernel不過濾，由target負責。
    16.讀法：X log 只印最後20行；這20行超過1KB（1024位元組）時，只印最後1KB，從整行開始（最後一行本身就超過1KB時，印那一行的最後1KB）。
        X state 照舊印整份。沒有X/log時照第4條，返回碼非0、stdout用英文說明。
        X本身叫得動的proc（第4條）由X自己截。X本身叫不動、只靠可讀檔的proc，X log 照基礎通用規範・呼叫第4條落到「印出 X/log」，沒有行程替它截，印的是整份；基礎通用規範・呼叫第4條只認 X/log 這個名字，所以這種proc的log要放成沒副檔名的 X/log，X log 才叫得到。
        要看整份或跟著看，直接讀檔：cat X/log、tail -f X/log。
    17.子領域的log：規範不管，下面只是建議。
        子領域大多基於proc規範，建議全都往 X/log 寫（印到同一份stderr，行首寫領域名，照第14條）。
        有特殊需求才放 X/logs/ 底下，例如 X/logs/agent.log、X/logs/kernel.log、X/logs/agent/tools.log；或自己另外放。
        X/logs/ 由各子領域自己開、寫、清，kernel不碰（不修剪、不寫分隔行）；X log 只印 X/log，不管 X/logs/。
        X/logs/ 算proc規範的，跟 X/log 一樣可以放在根基頂層（基礎通用規範・呼叫第9條「proc規範的」也包括 logs 與帶副檔名的 log）。
        建議：給程式讀的紀錄（對話、用量、帳、事件）不叫log，不放 X/log 與 X/logs/，放自己領域底下、取別的名字。
    18.建議：log只是給人看的經過，不當正本。現在的狀況看state、status；還沒處理的警告在各領域自己的 status 第二行之後（例如 X agent status）；這次呼叫的成敗與原因在返回碼與stdout；對話在history；要通知程式的走事件（hook）。
        log記上面都沒有的：起來、停了、沒人接得到的內部錯誤、target的原始輸出。回覆裡已經有的原因，不必再抄進log。
    提醒：stdout接到檔案時多半整塊緩衝，字會晚到，行程被砍時最後幾行會丟；stderr不會，所以第11條說往stderr印。
          target的cwd是本體夾時（kernel 第5條），別在那裡自己開一個叫log（或log.*）的檔。

## ctl、state 歸proc

    19.ctl與state（含別名status）是proc規範的：X ctl …、X state，連同擺成檔或夾時的 X/ctl、X/state、X/status。其他領域不往裡面加自己的東西：不加ctl的子指令、不改ctl現有子指令的意思，不定state的內容（state寫什麼照第2條）。這是現在的規定；以後要不要開放，到時候再定。
        自己領域的狀態與操控放在自己領域底下，例如 X agent status、X agent ctl、L llm status。
        讀state、叫 X ctl stop 停別人，照舊可以。停的時候自己領域怎麼回完手上的呼叫，照第5條由各領域說。
