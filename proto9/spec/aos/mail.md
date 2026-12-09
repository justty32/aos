這份是 aos agent 的子領域 mail 現在的全文：把一封信放進另一隻 agent 的信箱。

aos agent 的子領域 mail 0.3.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.4.0、kernel ≥ 0.2.0；agent的子領域，由agent・執行中的本體第56～60條接上）：
    mail：把一封信放進另一隻agent的信箱。信不進對話；對方自己決定什麼時候看、要不要做（信是情報與請求，不是命令）。
        say、ask是現在說、進對話，對方要在跑；mail是放著，對方停著、睡著也收得到，有status、有回信。兩種都能用。
        say的from（agent・執行中的本體第35條）是讓對方知道要回給誰；要另外回覆，就寄信到那個from。
    切法：X agent mail <子指令>、X/agent mail <子指令>。一隻agent一個信箱，東西都放 X/agent/mail/ 底下。

## 寄件人、收件人與信

    1.寄件人、收件人：都必須是符合agent規範・執行中的本體的物件。
        寄件人一律是信箱的主人：X agent mail send 寄出的信，"from"就是X的根基，不管是誰叫的send（它的腦經工具、hook、timer、tools call；第10條）。send不收--from，也不照agent・執行中的本體第36條補。
        不是agent的（腳本、kernel…）不能自己當寄件人；要寄，經過某隻agent的send，寄件人就是那隻。
        收件人不驗寄件人：put收到的信，"from"是不是agent、是不是真的叫put的那一個，都不查。
    2.信：一個JSON物件。
        必有："id"、"from"、"to"（根基，絕對路徑）、"at"（UTC，寫成 2026-12-07T14:46:38Z）、"status"、"title"（一行，不空）。
        可有："text"（內文）、"re"（回的是哪一封的id）、"reply_to"（回信改寄到這個根基）。
        建議的鍵："outputs"（產出在哪）、"not_done"（沒做到的）、"decide"（要對方決定的）；沒內容就不寫。
        其他的鍵隨便加，信箱照留、不看。寄出去就不改；要補就再寄一封。
    3.status只收六種：REQUEST（請你做一件事）、PROGRESS（還沒完，報個進度）、DONE（做完了）、BLOCKED（卡住了）、NEEDS-USER（只有使用者能決定，我這邊到此為止）、FAILED（放棄了）。
        後四種是終局。接了REQUEST，最後要回一封終局的（帶re）；做得久不算BLOCKED。這句沒有東西檢查。

## 投遞與收

    4.投遞＝呼叫：寄一封信，就是對收件人R叫 R agent mail put，整封信（第2條的JSON，UTF-8）走stdin。
        信箱怎麼存（夾、檔名、格式）是收件人自己的實作，寄件人不碰 R/agent/mail/ 底下任何東西。
        put：收一封信。是給send叫的；直接叫put的，寄件人照樣要合第1條（put不驗）。
            檢查：讀得成JSON物件、有第2條必有的鍵、status在第3條六種裡；不合就不收：返回碼非0，stdout用英文說明哪裡不合。"to"不比對。
            "title"也要合第2條（一行，不空）；其他鍵的格式不查。
            收下：給它一個號碼（第6條）、放進信箱、發new_mail（第9條）。返回碼0，stdout不輸出東西。
        停著、睡著時也收：agent在 X/agent/mail/ 擺一支自己執行的（基礎通用規範・呼叫第2條的.exec）。
            X停著、睡著時，X/.sock、X/agent/.sock 已經拿掉（基礎通用規範・呼叫第3條；被硬收掉的由kernel收，kernel 第30條），X agent mail put 照基礎通用規範・呼叫第4條往下找到它，由叫的人自己執行：照上面檢查，合的就把信放好；等X起來才編號、發new_mail（agent・執行中的本體第58條）。
            這時返回碼0，stdout印一行英文，例如 X is not running; the letter will be read when it starts.
            所以put多一種切法 X/agent/mail put。其他子指令要X在跑：落到.exec時返回碼非0，stdout用英文說明X沒在跑。
            .exec是叫的人自己執行的，不記log（proc 第11條）；出錯照上面寫在stdout。
    5.收：put回0就是收下了（跑著的當場收進信箱；停著、睡著的等它起來）。收件人不用定時去看什麼。
        信不叫醒對方；要叫醒，自己去叫管它的kernel（kernel 第23條的wake、第22條的start）。
        壞的信由put當場拒收（第4條），寄件人馬上知道，不進信箱。
        已經放進信箱的東西後來讀不懂（例如停著時.exec放好的，X起來時讀不成第2條的樣子）：直接刪；不給號碼、不發事件、不通知寄件人。
            刪的時候往agent的stderr印一行英文警告，進 X/log（proc 第11、14條），只寫原因、不寫內容，例如
                2026-12-08T09:30:01Z mail: deleted a letter it could not read (not a JSON object)

## 號碼、寄、讀

    6.號碼：信箱裡每封信（收到的、寄出的）有一個號碼，1、2、3…同一串，接著編、不重用。
        寄出的信，"id"就是它在寄件人信箱裡的號碼；所以收到回信時，"re"就是自己當初寄的那封的號碼。
    7.send [--to <根基>] --status S [--re <號碼>] [--keep] [-j] [標題...]：寄一封。
        stdin：第一行是標題，第二行起是內文。標題也可以直接寫在argv後面，這時stdin整份是內文。
            標題寫在argv後面時，跟旗標怎麼分照agent・執行中的本體第1條（標題就是那條說的話；內文照舊走stdin）。
        -j：stdin是一個JSON物件，放 "title"、"text" 與其他想帶的鍵。"id"、"from"、"at"由信箱填，不能自己給（第1條）。
            "to"、"status"也不能放進JSON，只能用--to、--status給。"re"只能給一次：--re與JSON裡的"re"不能同時給。
        --re <號碼>：回信箱裡收到的那一封："re"填那封的id；沒給--to，就寄給那封的reply_to，沒有就寄給它的from。
            --re只認收到的：給的號碼是自己寄出的那封，返回碼非0，stdout用英文說明。
            那一封已經讀完不在了（第8條），--re找不到；要回就用--to，"re"自己放進-j的JSON。
        --to、--re至少給一個。--to只收絕對路徑（照kernel 第9條認）。
        寄＝對收件人R叫 R agent mail put，整封信當stdin交過去（第4條）。寄給自己也一樣。
        --keep：在自己的信箱留一份（寄出的）。不帶就不留；號碼照樣佔一個（"id"要用）。
        返回碼0表示put回了0：對方收下了，或對方停著、由.exec放好了（第4條）。stdout最後一行爲這封的號碼；put印了那行英文的，照轉在號碼前面。
        放不進去（叫不動、put回非0）：返回碼非0，stdout用英文說明，put的說明照轉；沒寄出、自己這邊不留，要的話再寄一次。
    8.讀：預設讀完就沒；要留，帶--keep。
        ls：一行一封，號碼 TAB in|out TAB new|seen|- TAB status TAB 對方 TAB at TAB 標題。預設最後20封；-a 全部、-n K 最後K封。
            --new：只列收到還沒看過的。--in、--out：只列收到的、寄出的。-j：一行一個JSON（信原樣，多帶號碼、方向、看過沒）。
            ls不算讀，不拿掉任何一封。
        show [--keep] <號碼>：印那一封，一行一個「鍵: 值」，內文放最後；-j 印原樣。
            印完就從信箱拿掉；帶--keep就留著，收到的那封算看過（seen）。
            有"re"而信箱裡還有那一封，多印一行它的號碼與標題。
        rm <號碼>...：刪掉。留著的信不自動刪，沒有上限。
        沒有這個號碼：返回碼非0，stdout用英文說明。沒有信不算錯，返回碼0。
        不做「列出沒結的」：讀完就沒，查不回、寄件人沒底、待辦蒸發，要的人自己用--keep留著。

## 事件、誰能用、log

    9.事件 new_mail：信箱收進新信時用emit發（同goal，擴充goal第1條；不是內建事件）。內容JSON："agent"、"letters": [{"n": 號碼, "from", "status", "title", "re"}, ...]。
        跑著時收一封發一次；停著、睡著時到的，起來時合成一次。讀不懂而被刪掉的（第5條）不算。
        出廠的原始碼預設在new_mail掛一支notify hook（名字 mail_notify）：對agent自己say一句，帶 --from <事件JSON的"agent">（hook沒有AOS_AGENT_SELF，照agent・執行中的本體第36條自己寫），例如
            [mail] 2 new: #7 REQUEST from /…/alice: <標題>; #8 DONE from /…/bob: <標題>. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.
        最多列5封。不想被吵就 X agent hook new_mail rm mail_notify；要挑信，換成自己寫的hook。沒掛的agent要自己ls。
    10.誰能對它say，誰就能用它的信箱（同agent・執行中的本體第20條的emit、擴充tools-call第5條的tools call、timer 第10條）。
        所以用X的名義寄信的不一定是X的腦（例如它的子agent、它的timer、它的hook、叫它tools call的），信箱分不出是誰按的send。
        信不是授權："from"不驗（第1條）。
    11.log：不另開（proc 第17條的建議）。信與信箱的紀錄不是log；出錯才往agent的stderr印一行，進 X/log，寫成 <時間> mail: <一句話>（proc 第11、14條），只寫號碼與對方，不寫標題與內文（proc 第15條：對話內容）。
    成敗：看返回碼；失敗時stdout用英文說明原因，幾行都可以。mail的指令一律不往stderr印東西（同agent・執行中的本體第8條；第5條、第11條的警告是常駐行程的log），也不用返回碼3、4。
