aos agent・執行中的本體 第38～61條（用量；被停時還在等的；接上 timer；接上 mail；接上 ext）。
← [入口 agent.md](../agent.md)｜上一份 [04-再起-擱著-發話者](04-再起-擱著-發話者.md)｜下一份 [06-給圖](06-給圖.md)

## 用量

    38.llm回覆的 "usage"（第15條、llm介面第7條、llm kernel 第11條）：agent讀它。
        不是物件、或in、out不是0以上的整數，當沒帶，不算錯（這則回覆照樣用）。別的鍵（例如 "cached"）原樣留著、不看。
        in含不含走快取的那部分不規定，各家自己處理；agent照llm回的數用。
        llm知道的話可以多帶下面五個鍵，都是0以上的整數；agent照第39、40條用，不是0以上整數的那個鍵當沒帶（這則usage照樣用）：
            cache_read：讀快取的輸入；cache_write：寫進快取的輸入；fresh：沒走快取的輸入。
            turns：這一次裡跟模型來回了幾趟（例如CLI轉接的一次，裡面CLI自己叫工具，來回好幾趟；Claude Code是它回的JSON頂層的 num_turns）。以前的版本叫calls；llm還帶calls的，當成別的鍵（原樣留著、不看）。
            ctx：最後那一趟送進去的整份有多大，就是對話現在多大。in可能是每一趟加起來的（例如eca的CLI轉接），比ctx大好幾倍。
        沒帶就是不知道：agent不自己估，不補0。
        用量不放進history的那一則：history ls -j、送給llm的history都跟以前一樣。
    39.agent自己記兩樣：
        last：最近一次問模型的usage，原樣；那一次沒帶就是不知道。
        total：從這隻agent第一次起來到現在，問成了幾次（返回碼0、回覆讀得懂）、其中幾次帶了usage、in與out各加起來多少。
            cache_read、cache_write、fresh（第38條）帶了的也各加起來，沒帶的那次不加；一次都沒帶過的不列。別的鍵不加。
        兩樣都存進本體，加進第26條接著用的那一串：停了再起接著算。沒有歸零的指令。
    40.X agent tokens：印兩行。
            last TAB in TAB out
            total TAB 次數 TAB in TAB out
        不知道的寫 -（last不知道；total裡一次usage都沒有）。有幾次沒帶usage，多印第三行 (N calls without usage)。
        兩行的out後面，第38條那五個鍵知道的再多印，一樣用TAB隔開，不知道的不印：
            cache read R write W（兩個都不知道就整欄不印）、fresh F；last再多 turns N、ctx N（last裡只有舊的calls的不印它）。例如
            last TAB 242877 TAB 1237 TAB cache read 240326 write 2541 TAB fresh 10 TAB turns 5 TAB ctx 48000
        last的ctx（沒有ctx才看in）大約就是現在這份對話有多大；total是總共花了多少。兩個不要混用。
        -j：印一行JSON {"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}；total加過cache_read、cache_write、fresh的，多帶那幾個鍵。
        跟llm kernel 第13條的 L llm tokens 同一個字，不叫usage（eca的peek usage是另一件事）。
        這版只有最近一次與累計；要看更多（例如按天、按模型）以後再開新版。
    41.內建事件 llm：問完一次模型（返回碼0、回覆讀得懂）就發。事件JSON：{"agent", "sec": 花了幾秒（可以有小數）}；回覆有讀得懂的usage（第38條）就多帶 "usage": 原樣；讀不懂的當沒帶，事件也不帶。
        列在第19條的現有事件裡（所以第20條的emit不能發它）。
        tool（第24條）、llm_failed（第16條）的事件JSON也多帶 "sec"；llm_failed的exit是null（根本沒叫出去）的不帶。
    42.每一次的紀錄（帳）規範不定，agent不自己記：要留的掛notify hook在llm、tool上自己寫。照proc 第17條的建議，不叫log、不放X/log。
        用llm kernel的，L那邊本來就有流水帳（llm kernel 第12條）。

## 被停時還在等的

    43.ctl stop（proc 第5條）時：還在等回答的listen馬上回，返回碼1，stdout用英文說明agent停了（例如 agent stopped），送完收尾再停。
    44.agent被停（ctl stop，或被kernel收掉時讓它自己停：kernel 第3條的kill，以及照它收的kernel 第23、24條的sleep、kernel停時）：還在等回答的ask馬上回，返回碼3，送完收尾再停（proc 第5條）。
        照第5條那個3的意思：這句已經收下，不要重送。第26條停的時候還沒答完的話留著，再起後會答。
        stdout用英文說明agent停了、這句還留著、再起後會答、之後用 listen <id> 拿，最後一行爲這句的id。stdout（英文）例如：
          agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
          42
        還在排隊、沒收進一輪的也一樣回3：第26條說停的時候還沒答完的話都留著，不像第2條-t逾時那樣退回。
        加-k（第14條）的也照這條回3：-k是等到被答到或-t逾時，可是停的時候還在等的呼叫要馬上回（proc 第5條）。
        被硬收掉（例如kernel 第3條等滿5秒之後的SIGKILL）的agent回不了，這條管不到；呼叫的人拿到的照請求規範第6條。
    45.agent被停時還在等回答的ask（第44條）在第5條「返回碼3只用在」的清單裡。
    46.listen照第43條，返回碼1，不動。
    47.agent被停（同第44條：ctl stop，或被kernel收掉時讓它自己停）時，chat正在等回答的那一句照第44條的樣子回：chat不再讀下一句，馬上以返回碼3結束，送完收尾再停（proc 第5條）。
        照第5條那個3的意思：這句已經收下，不要重送。第26條停的時候還沒答完的話留著，再起後會答。
        stdout用英文說明agent停了、這句還留著、再起後會答、之後用 listen <id> 拿，最後一行爲這句的id。stdout（英文）例如：
          agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
          42
        這句還在排隊、沒收進一輪的，與chat加-k（第14條）的，也照這條回3（同第44條）。
        被硬收掉的agent回不了，這條管不到；呼叫的人拿到的照請求規範第6條（同第44條）。
    48.chat結束時的返回碼（第4條、第6條）：照第47條結束的chat一律回3；前面有被拒或失敗的句子（返回碼1）也回3，同第6條「1與3並存回3」。
        stdout最後一行是被停時正在等的那句的id。前面還有別的句子停在沒問成或擱著的輪（第14條、第30條）的，那些照第26條、第34條留著，最後一行照樣是正在等的那句。
    49.agent被停時chat裡還在等回答的那一句（第47條）在第5條「返回碼3只用在」的清單裡。
    50.listen照第43條，返回碼1，不動。

## 接上 timer

    51.有timer子領域（timer規範）：X agent timer <子指令>、X/agent timer <子指令>。
    52.第26條「接著的設定」加一項timer：名單、編號、各自的排法與格子、錯過了補不補（timer 第2條的--missed）、上次的返回碼；還沒叫的只叫一次的也留著。再起時錯過的照timer 第5條。
    53.agent停時（ctl stop、被kernel kill、被sleep）先停timer（不再到點，正在叫的收掉）；整個停照proc 第5條、kernel 第3條（最多5秒）。
      再起時（第26條）的順序：能收話、發started（第21條）、開timer。第一次起來也是發started之後才開timer。
      timer還沒開好時收到的 X agent timer …（例如started的hook叫的），agent等它開好再轉。
    54.timer那隻proc自己當掉，agent再開；連續三次起不來就不再開，警告寫進status（第8條），這時 X agent timer … 返回碼非0，stdout用英文說明。
        什麼算起不來由實作定；agent停了再起（第26條）時，連續起不來的次數從頭算。
    55.agent沒了（例如被kill -9），timer那隻proc自己結束，不留下來亂叫。

## 接上 mail

    56.有mail（mail規範）：信箱主人用的子指令是對agent的請求，收在 X agent mail <子指令>、X/agent mail <子指令>；子指令做什麼照mail規範。
    57.投遞程式 X/agent/mail/.exec（mail 第4條）：agent跑著、停著、睡著時都要在，別的agent才寄得進來。什麼時候擺、從哪來、它怎麼把信交給跑著的X或放好，是實作。
        信箱怎麼存照第26條「怎麼存是實作」；只有投遞程式的位置寫死，由mail 第4條定。
    58.第26條「接著的設定」加一項：信箱（收進來的信、號碼、看過沒）。
        停著、睡著時由投遞程式放好的信，等它起來再收。起來時（第53條的順序）：能收話之後，先把投遞程式放好的信收進來、編號；發started之後，照mail 第9條發new_mail（收到的合成一次，另帶停之前沒看的；什麼時候發、什麼時候不發看那條）。
        起來到合成的那次new_mail發完之前，mail的子指令等著，發完才做。
        之後每次有人叫mail的子指令也順便收一次：能收話之前寄來、由投遞程式放好的，可能晚一點才放好。
    59.預設的通知hook就是 S/agent/hooks/new_mail/notify/mail_notify（agent・原始碼第4條的擺法）。
    60.停的時候（proc 第5條、kernel 第3條最多5秒）：請求規範第3條要拿掉的 X/.sock、X/agent/.sock 這些，開始停時就先拿掉，不等回完手上的；之後寄來的信由投遞程式先放好（mail 第4條）。手上的send、put回完才停。

## 接上 ext

    61.agent照擴充通用規範接上ext，兩級：
        X ext ls、X ext add <名字>、X ext rm <名字>：X這個根基帶了哪些平級的領域（agent本身、eca、wca、帶了kernel領域時的kernel）；當場帶得上、拿得掉的是kernel（擴充as-kernel第1、3條）。
            agent本身、eca、wca拿不掉，返回碼非0：agent就是這個本體；是不是eca、wca以實際為準（擴充通用規範第7條），要它不是，換掉llm。
        X agent ext ls、X agent ext add <名字>、X agent ext rm <名字>：agent自己的擴充（goal、compact、tools-call、llm-self、aos-mcp），帶上之後下一個呼叫起就算；拿掉之後下一個呼叫起就不算，正在做的那一次（正在壓的compact、正在跑的tools call、正在問的llm）照樣做完。
            拿掉goal：有目標就先照擴充goal第1條的goal clear（刪掉目標、拿掉它掛的hook與工具），再拿掉；再add回來沒有目標。
            拿掉compact：只是不能再叫 X agent compact；別人掛來叫它的hook、timer（擴充compact第8條）不替他拿掉。
            tools-call、llm-self、aos-mcp沒有要收的東西。
