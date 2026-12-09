aos agent・執行中的本體 第19～25條（hook 與事件）：agent.md 拆出來的分件，字照原樣搬。
← [入口 agent.md](../agent.md)｜上一份 [02-llm-tools](02-llm-tools.md)｜下一份 [04-再起-擱著-發話者](04-再起-擱著-發話者.md)

## hook 與事件

    19.hook：照hook介面，掛在agent這個領域名底下：X agent hook <事件> add …、X agent hook <事件> rm <名字>、X agent hook <事件> ls、X agent hook ls [-a]（hook介面第4～7條）。
        事件內容JSON裡一定有 "agent": 這隻的根基（絕對路徑），hook 要回頭找它（say、status…）就用這個。工具被叫時不帶。
        叫hook時env多的 AOS_HOOK_EVENT（hook介面第1條），內建事件與emit發的都帶。
        事件（id照hook介面第3條）：
            現有：received（一句話收下）、done（一輪做完；事件JSON多帶 "tools": 這一輪叫了幾次工具）、tool（叫完一支工具）、llm_failed（問模型沒問成）、status（狀態變了）、
                  cancelled（被丟掉的話，第9～11條）、started（這隻起來時，第21條）、parked（llm回3、這一輪擱著，第30條）、llm（問完一次模型，第41條）、
                  before_received（收話之前）、before_tool（叫工具之前）、before_llm（問模型之前）。之後要加再加。
        before_開頭的事件名保留給內建：掛在不存在的before_事件上（不管有沒有-b），返回碼非0，stdout用英文說明並列出現有的before_事件。
        能執行任意指令的工具（像run、把kernel exec包成工具），規範不限；要擋就在before_tool掛-b的hook，由它決定放行哪些。
        被擋下時，hook的stdout當理由（hook介面第11條）：擋工具時，理由當這次呼叫的結果回給模型（跟參數驗不過一樣）；擋收話時，say／ask返回碼非0、理由在stdout；擋問模型時，這一輪停下、回到idle。
    20.emit：外面也能發事件。誰能對它say，誰就能emit（它自己的工具也行）。
        X agent emit <事件>：發一個事件；內容走stdin，原樣交給掛在上面的hook當stdin（不會替它加 "agent"，要的話發的人自己放）。
        事件id照hook介面第3條的規則。第19條列的現有事件名保留，emit不能發；before_開頭的也不能發。發不了就返回碼非0、原因在stdout。
        hook可以掛在任何事件id上，不必是第19條列的現有事件。
        emit發的事件只通知：掛在上面的hook都當notify跑（-b只能掛在before_開頭的，所以碰不到）。
        沒人掛也不算錯；返回碼0表示事件發出去了，不等hook做完。
        除了上面不准發的，名字不保留：goal的三個事件別人也能emit，hook要分真假自己看內容；以後新版本加的內建事件名跟別人在emit的撞了，也不管。（使用者：「這叫做feature」）
    21.started：這隻起來時發的內建事件，列在第19條的現有事件裡（所以第20條的emit不能發它）。
        每次起來都發一次：第一次起來，與每次被再起（第26條：kernel的start、wake，kernel再起時的自動叫醒）。
        事件JSON：{"agent", "init": true或false}。
            true＝第一次起來，從原始碼起；false＝停掉或睡著之後被再起，接著本體裡存的東西起來（第26條）。
            再起時存的東西讀不回來、只好從原始碼重來的，也算true。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：能收話之後，開始做事之前。hook回頭叫它（say、emit、status…）叫得到。
            不保證是這次起來的第一個事件；不等hook跑完。
        只通知：不是before_開頭，-b掛不上。hook失敗（返回碼非0、當掉、逾時）不影響它起來；要它停，hook自己叫 "agent" 的 ctl stop。
        第一次起來時，收得到的只有原始碼預設掛的（S/agent/hooks/started/notify/，agent・原始碼第4條）；跑著時才掛上的，下一次再起才收得到（第26條）。
        原始碼的一次性 agent ask（agent・原始碼第6條）不發。
        停的那一頭不另加事件：變成stopping時已經發status（第19條）。
    22.before_tool的-b能改參數（不另加旗標）：
        before_tool的事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"：模型原本給的那一份。
        順序：驗inputSchema（第17條，驗的是模型給的那一份）→ before_tool的-b → 執行。
        掛在before_tool的-b，看返回碼與stdout：
            非0、當掉、逾時：擋，照第19條（stdout當理由，當這次呼叫的結果回給模型）。
            0，stdout是空的（只有空白也算）：放行，不改。
            0，stdout是 {"args": {...}}：放行，這次呼叫的參數整份換成它。
            0但stdout是別的（不是JSON物件、有 "args" 以外的鍵、"args" 不是物件）：放行，照進這支hook之前的參數，當成它沒改；風險由掛hook的人自己承擔。
                agent往自己的stderr印一行英文警告（照proc 第11、14條進 X/log），例如 <時間> agent: before_tool hook <名字> printed something other than {"args": {...}}; ignored it。不告訴模型。
                自己執行的hook，stderr預設混進stdout（基礎通用規範・呼叫第7條）：放行時印了字、或stderr有東西，這支的改寫就不算數。要印別的東西，自己導開。
        同一個事件上好幾支-b（照hook介面第10條一支接一支，任何一支擋下就停）：後一支拿到的 "args" 是前一支改過的。
            排在前面的hook只看到它之前改過的那一份，後面的hook可以把參數改成它本來會擋的樣子。要看最後那一份，就最後掛（調順序就rm再add）。
            只通知的hook照舊：事件一發生就排進去，拿到的是改之前的。
        改過的參數，這一版不再驗inputSchema：直接交給工具，工具自己要防。
        只能換參數；工具名、id換不了。
        誰看到哪一份：
            工具：收到改過的。tool事件："args" 是改過的，有改過時多帶 "orig_args"。
            模型：不知道被改過。回給它的照工具的輸出，不加說明；history裡它那次呼叫照它原本給的。
        只有before_tool的-b看stdout。別的before_事件（before_received、before_llm）照hook介面第9條：-b返回碼0時stdout不看，改不到。emit發的事件不經過before_tool。
    23.第19條「能執行任意指令的工具…要擋就在before_tool掛-b的hook，由它決定放行哪些」：要看指令、改指令也在這裡（第22條）。哪支工具會跑指令、指令在參數的哪一欄，由那支hook自己認，tooldef不動。這種hook規範不管；出廠可以附一支當範例，預設不掛。
    24.before_tool、tool的事件JSON（第22條寫過的照舊，這裡補齊）：
        before_tool：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"（第22條）。
        tool：同樣帶 "agent"、"name"、"id"、"args"（有改過時多帶 "orig_args"），再多帶 "ok": 成功與否、"exit": 工具的返回碼、"result": 結果文字。
        模型叫的，id就是calls裡的id。
    25.hook叫不起來：照hook介面第12條，放行，不算擋。
        before_tool的-b叫不起來時，那支當成沒改參數（第22條）。
