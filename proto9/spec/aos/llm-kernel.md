這份是 aos llm kernel 的現在全文：llm 領域的 kernel，擋在模型端點前面排程，管模型名單、preset、call、排隊、返回碼、金鑰、用量與 hook。

aos llm kernel 0.2.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0；領域爲llm）：

## 定位

    llm kernel是llm領域的kernel：kernel就是管資源和排程的東西，llm kernel管的是「問模型」。
        大家都直接叫某個llm端點，背後那個實際的端點就要承壓；llm kernel擋在中間當降壓器，請求進到最後的端點之前，先在它這裡排程。
        它管的不是proc，所以沒有kernel規範的exec、kill、ls、procs。
    llm kernel是一隻proc，背後接真正的端點；它的 llm call 就是一個llm（〔→agent：本體 v0.1.3（llm）〕說的那種可呼叫的東西）。以下根基寫成L。
        L本身叫得動（.sock）；state（status）、log、ctl stop照proc規範。state第一行是 idle、busy、stopping 其中一個：有在送或排著的是busy，都沒有是idle，開始停之後是stopping。
        切法：L llm <子指令>。llm kernel自己的檔都放 L/llm/ 底下（基礎通用規範・呼叫第9條）。
        log照〔→proc：proc v0.1.4（log）〕：L自己記的行寫成 <時間> llm: …；不記對話內容。

## 模型名單、preset、call、排隊、返回碼

    1.模型名單：L只認登記過的模型。一個模型名字背後綁著送去哪裡、金鑰（第6～10條）、它收哪些旗標；先登記才叫得到。怎麼登記、名單怎麼改是實作。
        名字是L自己取的，上游的真名不印。名字背後接什麼是實作：可以是另一個llm（根基與帶的參數），也可以L自己去問上游。
        llm models：列出登記過的模型，一行一個：名字 TAB 一句話。可讀檔 L/llm/models 的內容跟它一樣。沒有預設模型。
    2.preset：在一個登記過的模型上再套參數，是一組預先配好的東西（模型名字＋旗標）。怎麼設是實作。
        llm presets：一行一個：preset名字 TAB 模型名字 TAB 帶的旗標（照argv寫，例如 --temperature 0.2 --effort high）。可讀檔 L/llm/presets 的內容跟它一樣。
        preset名字不以 - 開頭，不含空白與TAB。
    3.llm call [<preset>] [--model <名字>] [旗標...] [--from <名>]：問一次模型。stdin、stdout照〔→agent：本體 v0.1.3（呼叫llm）〕的「呼叫llm」：
        stdin {"system", "history", "tools"}，stdout一則回覆 {"text", "calls"}。stdin與一則裡多的鍵（例如〔→agent：本體 v0.1.15 第1條〕的 "round"），原樣交給後面，L不看。
        用哪個模型：給了preset，以它爲底，後面的旗標蓋過preset裡的值；--model也一樣，換掉preset的模型，preset的其他旗標照帶。
            沒給preset就一定要給--model。兩個都沒給，叫法不對。沒有預設模型。
        旗標：規範定下面這幾個，其他由實作自己加。
            --model <名字>：登記過的模型名字（第1條）。
            --temperature <數>、--top-p <數>、--top-k <整數>：取樣。
            --max-tokens <整數>：這次最多吐出多少token。
            --effort <程度>：思考程度（例如 low、medium、high；那個模型收哪些照登記）。
          L不認得的旗標，或那個模型不收的旗標（preset與後面的旗標合起來之後，照那個模型看），算叫法不對，不偷偷丟掉。
        --from <名>：呼叫的人自己報的名字，不驗，誰都可以報別人的；可以不寫，沒寫就記成 -。只給排隊、記帳與看的人用。
            名字不含空白與TAB，最多256字；可以是一個詞，也可以是agent的根基。
            agent叫llm時沒有人替它補（〔→agent：本體 v0.1.16 第2條〕的「發起端補」只管say、ask、chat）：要帶就寫在 llm set 那行。
        agent這樣接：X agent llm set /abs/L llm call <preset> [--from <自己的名字>]；不用preset就是 X agent llm set /abs/L llm call --model <名字> [旗標...]。
        不做串流：一次呼叫一則回覆。
    4.排隊：同時往後面送的有上限，上限只管同時幾個在送（幾個是實作，可設定；要不要再加別種上限也是實作）。超過的排隊，先來先送，不分先後。
        排著的不設逾時。呼叫的人整個斷線（不是只關了寫的那一半），就從隊伍拿掉；已經送出去的，L把後面那邊也斷掉。
        llm queue：第一行 running <在送的個數>/<上限> waiting <排著的個數>；之後一行一個，先列在送的、再照順序列排著的：
                running|waiting TAB 已經幾秒 TAB 模型名字 TAB 報的名字
            不印對話內容。
        停（〔→proc：proc v0.1.3 第2條〕）：排著的、停的途中新來的，馬上回 stopping、返回碼1；在送的等它回完再停。
            被kernel kill（〔→kernel：kernel v0.1.6（kill）〕，最多5秒）而在送的等不到時，斷掉後面那邊，一樣回 stopping、返回碼1，送完收尾。
    5.返回碼：0表示回了。1表示沒問成（後面失敗、上游說太快了、L正在停；晚點再試可能會好）。
        2表示叫法不對（argv不認得、preset或模型不在名單裡、preset與--model都沒給、旗標不認得或那個模型不收、stdin不是JSON物件；改了才會好）。
        L自己不用3；後面回3時原樣轉回（3的意思由〔→agent：本體 v0.1.15 第2條〕定），回其他非0時一律轉成1。
        非0時stdout用英文說明。L自己的原因第一行寫成 llm kernel <L的根基>: …；後面失敗的，寫出是哪個模型名字、它回的返回碼，再接它印的（最多20行）。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: unknown preset "x"; presets: fast, strong
        L不自己重試：上游說太快了也直接回1，不放回隊伍再送。要不要再問，由呼叫的人決定。

## 金鑰

    6.金鑰只在L這邊：L從自己的env讀，或從登記模型時指的一個檔讀。
        那個檔不放在任何根基底下（基礎通用規範・呼叫第4條：根基底下的普通檔叫得到，就是印出內容），權限只給自己（0600）。
    7.金鑰不出現在：argv、stdin、stdout、state、log、L/llm/ 底下的任何檔。L沒有收金鑰或印金鑰的子指令。
    8.後面回的錯誤與它印的東西，轉給呼叫的人之前，裡面跟金鑰一樣的字串換成 ***。
    9.後面是自己執行的（基礎通用規範・呼叫第2條）：金鑰靠env傳給它，不寫在登記帶的參數裡。是交給對方執行的（.sock、.in/.out）：金鑰在對方那邊，L不給。
    10.這只擋失手：agent、工具、hook照規矩叫L就碰不到金鑰。同一個Linux帳號的程式照樣讀得到那個檔與L的env，要擋住用執行環境。
        kernel exec會把kernel的env傳給它起的每一隻：起L的那個kernel的env不要放金鑰，用第6條的檔。

## 用量（只記不擋）

    11.llm call的回覆可以多帶 "usage": {"in": N, "out": N}：這次送進去與吐出來的token數。上游沒給就不帶這個鍵。可以再多帶別的鍵（例如 "cached"）。
    12.流水帳：每次llm call結束（回了、沒問成、呼叫的人斷線），往 L/llm/ledger/<日期> 加一行JSON；叫法不對（返回碼2）的不記。日期是UTC的 YYYY-MM-DD，一天一檔。
            {"t": 時間, "from": 報的名字, "preset": preset名字或null, "model": 模型名字, "in": N, "out": N, "sec": 花了幾秒, "rc": 返回碼}
        時間寫成 2026-12-07T14:46:38Z（同〔→proc：proc v0.1.4 第5條〕）。沒有用量時in、out是null。呼叫的人斷線、沒回出去的，rc是null。
        只加不改。不記對話內容、不記金鑰。這不是log（〔→proc：proc v0.1.4 第8條〕的建議）。舊的檔誰清、留幾天不管，刪掉只是加總變少。
    13.llm tokens [--day <YYYY-MM-DD>]：印那一天（不給是今天，UTC）的加總，一行一組：模型名字 TAB 報的名字 TAB 次數 TAB in TAB out；最後一行 total TAB - TAB 次數 TAB in TAB out。
        加總每次從流水帳算，不另外存。帳裡讀不懂的行跳過，在total之前多印一行 (N bad lines skipped)；沒有用量的次數照算，in、out當0。
        查用量的子指令叫tokens，不叫usage（eca的peek usage是另一件事）。
    14.只記不擋：用了多少都照送，L不因爲用量拒絕誰。

## hook

    hook照〔→agent：本體 v0.1.5（hook）〕：某件事發生時，去呼叫一個東西，事件內容JSON走stdin；叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名。只是掛在L的llm領域：
        L llm hook <事件> add [-b|--blockable] [-t|--timeout S] <target>、L llm hook <事件> rm <名字>、L llm hook <事件> ls、L llm hook ls [-a]。
        寫法、輸出、名字取自target的檔名、同一個事件裡撞名就失敗、記路徑不複製、<target>只收絕對路徑、逾時預設60秒，都照〔→agent：本體 v0.1.5（hook）〕。
        掛的hook存在 L/llm/ 底下，怎麼存是實作；L停了再起照舊掛著。
    15.事件先只有一個：before_call，一次llm call進隊伍之前問一次。叫法不對（第5條的2）的直接回2，不發。
        沒有emit。掛在before_call以外的事件上，返回碼非0，stdout用英文說明並列出現有的事件。
        事件JSON：{"llm": L的根基, "from": 報的名字（沒寫是 -）, "preset": preset名字或null, "model": 模型名字, "args": 合起來之後的旗標}。
            "args" 的鍵是旗標名去掉前面的 --、中間的 - 換成 _，例如 {"temperature": 0.2, "top_p": 0.9, "effort": "high"}；--model、--from 不在裡面（各有自己的鍵）。
            不帶對話內容（stdin的system、history、tools都不帶）。
    16.加-b（--blockable）：等它跑完；返回碼非0就擋下這次呼叫，hook自己當掉或逾時也算擋（照〔→agent：本體 v0.1.5（hook）〕）。stdout當理由。
        返回碼0時stdout不看：L的hook只擋、不改參數。
        同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。
        不加-b：只通知，不看它回什麼，L也不等它做完（照〔→agent：本體 v0.1.5（hook）〕）。
    17.被擋下：返回碼5，意思是「被擋下，再試也沒用」（不是1那種晚點再試可能會好）。第5條的返回碼另有這一個數。
        stdout用英文說明是哪個hook擋的，後面接它的理由。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
        被擋下的不進隊伍、不送；流水帳（第12條）照記一行，rc是5，in、out是null。
    18.要擋額度的，hook裡自己叫 L llm tokens（第13條）看數字，自己決定擋不擋。
        能叫L的都能掛、能拿掉hook；名字是自己報的（第3條的--from），換一個名字就躲得過看名字的hook。這只擋失手。
    19.hook（第15～18條）指的那支程式不見了、或叫不動，放行，不算擋。什麼算叫不起來、什麼算跑了沒好好結束，照〔→agent：本體 v0.1.20 第2條〕。
        第16條「hook自己當掉或逾時也算擋」照舊。
        L往自己的stderr印一行英文警告（照〔→proc：proc v0.1.4（log）〕進 L/log），例如
            <時間> llm: before_call hook quota could not be started (/home/u/quota: no such file); let the call through
        好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支，後面那支照樣能擋。不帶-b的，叫不起來一樣不影響，也記同一行。
        放行的那次照常進隊伍、照常記流水帳（第12條）。
        後果：掛來擋額度的hook，檔被刪了或搬走，大家照送，只有L的log多一行。
