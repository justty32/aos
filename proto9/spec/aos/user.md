這份是 aos 使用者專區規範現在的全文：人穿一隻普通的 agent，把它的 llm 換成人腦。

aos 使用者專區 0.2.1（需要 基礎通用規範 ≥ 0.1.0、agent・執行中的本體 ≥ 0.2.0、llm介面 ≥ 0.1.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、安裝佈局 ≥ 0.2.0；領域爲user；第一版：使用者喬裝成普通agent）：
    人不另做一種東西：人穿一隻普通的agent（身體U），把U的llm換成人腦B。B符合llm的介面（llm介面第3～5條），由人在背後回應。
        別的agent照agent規範叫U，不必知道裡面是人；agent規範不爲人改，也沒有「這隻是人」的標記（想知道的看 U agent llm）。
    B是一個aos proc（proc規範：ctl stop、state、log），不是agent。人專用的都在B的user領域，資料放 B/user/ 底下。〔基礎通用規範・呼叫第9條〕
    切法：B user <子指令>、B/user <子指令> 都叫得到。〔基礎通用規範・呼叫第4條〕
    B的位置由env的 AOS_USER 指出（絕對路徑），跟AOS_HOME一樣設在使用者的殼設定裡。

## 身體與腦

    1.身體：
        body add <U>：穿上。可以穿任何一隻閒著的agent：專門爲人起的，或現成的（臨時接管）。
            B記下U現在的llm（U agent llm 印的那一行），再對U叫 U agent llm set <B> user brain --body <U>。〔agent・執行中的本體第14條〕
            <U>只收絕對路徑（照kernel 第9條認）。U叫不動（不是agent、停著），U agent status 第一行不是idle，或這副已經穿著：返回碼非0，stdout用英文說明。
        body rm <U>：脫下。把U的llm換回穿上時記下的那個。還沒答的題標成gone；U裡擱著的輪照樣擱著（要讓換回的模型答，叫 U agent ctl retry；不要了就 ctl cancel）。
            換不回去時照樣脫下，返回碼0，stdout用英文說明；U的llm已經不是B的，不改它。
        body ls：一行一副（U TAB ok|lost TAB 還有幾題在等）。lost＝U叫不動，或 U agent llm 印的已經不是B（被別人換掉了）。
        一個B可以穿好幾副。
    2.brain --body <U>：給U當llm叫的，人不直接叫。stdin、stdout照llm介面第3、4條。
        B不扣著，一秒內回完：
            這一輪已經有人的答案：stdout {"text": 答案}，返回碼0。
            還沒有：替這一輪開一題（開過了就還是那一題），返回碼3（llm介面第5條：還沒有答案；agent・執行中的本體第30條：這一輪擱著），stdout用英文說明，例如
                no answer yet: queued as q7 (3 waiting).
        這一輪是哪幾句，看stdin的 "round"（agent・執行中的本體第29條）：round裡包含已開的題的那幾句，就把那題擴大成這一輪；不然開新題。一輪好幾句是一題，共用一個回答。〔agent・執行中的本體第3條〕
        stdin沒有 "round"：把最後一則assistant之後的那幾則user當一題。
        --body 沒給，或那副身體沒穿上：返回碼非0（不是3），stdout用英文說明。
        這版人不經身體叫工具：brain回的一律沒有 "calls"。

## 題

    3.題：
        題號是 q<N>，B自己編，不重複；B停了再起，接著編。
        狀態：new（沒看過）、seen（看過）、answered（答了，還沒送到U）、done（送到了）、dropped（不答）、gone（那一輪不在了：被cancel、身體脫了）。
        ls：列還沒了結的（new、seen、answered），一行一題（題號 TAB 狀態 TAB 身體 TAB 誰問的 TAB 第一句的開頭）。-a 全部；-j 輸出JSON。沒有題也是返回碼0。
            誰問的＝那句話的from（agent・執行中的本體第35條）；沒有from印 -。
        show <題號>：印整題（身體、每一句的id、from、全文、開題時間），new改成seen。-c K 多印U的history最後K則。〔agent・執行中的本體第13條〕
        answer <題號> [答案]：回答。答案走stdin，也可以直接寫在argv後面。〔同agent・執行中的本體第1條的say〕
            B先記下答案，再對U叫 U agent ctl retry <這題的一句話的id>。U重跑那一輪、再問brain時，B回這個答案（題變成done）；這就是U這一輪的回答，順著問的人的 listen <id>（或還在等的ask）回去。〔agent・執行中的本體第31條〕
            返回碼0：U排上重跑了。
            返回碼3：答案記下了，還沒送到（U停了或叫不動），不要重答；B之後再試（什麼時候試是實作，至少下一次有人叫 ls 時試一次）。〔同agent・執行中的本體第5條的3〕
            U叫得到、retry回非0時，B再叫一次 U agent status；看到U正在停，就當叫不動（返回碼3，之後再送）。
            那一輪已經不在了（retry說那個id不是停著的，例如被cancel了）：題標gone，答案丟掉，返回碼1，stdout用英文說明。
            已經答過、不答了、沒有這一題：返回碼非0（不是3）。答了就不能改。
        drop <題號>：不答。B對U叫 U agent ctl cancel <id>（那一輪的每一句）；問的人listen會拿到cancelled。題標dropped。〔agent・執行中的本體第10、11、32條〕
            要讓對方知道爲什麼不答，就用answer回一句話。
        答案送到時問的人沒在等（ask早就拿3走了、沒人listen）：B可以另外通知它（例如照from寄信）。可選，這份規範不要求，也不管怎麼通知。

## 人主動說話與前端

    4.人主動說話：
        say [--body <U>] <對象> [話]、ask [--body <U>] [-t S] [-k] <對象> [話]：B替人對 <對象> 叫 agent say／ask，帶 --from <U>。〔agent・執行中的本體第1、2、35條〕
            <對象>只收絕對路徑。stdout與返回碼就是對方回的（B把對方的收尾換成自己的）。〔基礎通用規範・呼叫第6條〕
            只穿一副時 --body 可以不給；沒穿，或穿好幾副又沒給：返回碼非0，stdout用英文說明。
        人直接叫 <對象> agent say 也可以，只是沒有from（人的殼沒有AOS_AGENT_SELF，agent・執行中的本體第36條）。
    5.前端：
        終端、網頁、有畫面的agent（eca）都只叫B的user領域。
        watch（可選）：有新題就印一行（同ls的一行），一直到連線斷掉。
        $AOS_HOME/bin/aos-user：人打的指令，aos-user <子指令> 就是對 $AOS_USER 叫 user <子指令>。〔安裝佈局 第2條〕

## B 自己與提醒

    6.B自己：
        state：running、stopping。log：記每一題的開、答、送、丟與每次body的變動（照proc 第11、15條：往stderr印；不記話與答案的內容）。
        題與答案存在 B/user/ 底下，怎麼存是實作。
        B停著時U問brain：連不上、或沒收尾（基礎通用規範・呼叫第6條的125），那一輪照agent・執行中的本體第14條沒問成、停下，話留著。B再起時讀回題，並對穿著的每副身體叫一次 U agent ctl retry。
    7.提醒（不是禁令）：
        穿上之後，U的每一輪都變成一題給人；人沒答之前，那一輪擱著，U不會替那幾句往下做。接管現成的agent時，別人交給它的事、它自己的goal因此都等人答，直到人答或脫下。
        hook與goal照跑：每答一題就是U的一輪做完（done照發）；goal每催一次就多一題給人，所以別對人的身體設goal。
        人的答案就是U那一輪的assistant，history裡是完整的問答（那則帶ids，agent・執行中的本體第33條）。脫下、換回模型之後，模型會把那幾輪當成自己先前答的；不想要就用 history rm 刪掉那幾則。
    成敗：看返回碼；失敗時stdout用英文說明原因，幾行都可以。user領域的指令一律不往stderr印東西。〔同kernel 第7條、agent・執行中的本體第8條〕
    返回碼3只用在brain（還沒有答案）與answer（記下了、還沒送到）。
