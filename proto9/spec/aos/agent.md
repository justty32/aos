這份是 aos agent・執行中的本體的現在全文（主線；goal、compact、tools-call 是另外的擴充，在 ext/）；UA 哪條到這裡哪條看 [map/agent.md](map/agent.md)。

aos agent・執行中的本體 0.2.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、kernel ≥ 0.2.0、tooldef ≥ 0.2.0、agent・原始碼 ≥ 0.2.0；領域爲agent；本身是一個aos proc，有ctl stop、state、src）：

## 對話：say、ask、listen、chat 與返回碼

    1.say：交一句話給它。話走stdin；人用的時候也可以直接寫在argv後面（X agent say 幫我看一下log，剩下的argv用空白接回一句話）。
      收下就回、不等做完；返回碼0表示收下，stdout最後一行爲這句話的id。
    2.ask：同say，但等到有回答；stdout爲回答。
      等太久：-t S（--timeout S）設上限，預設600秒；逾時返回碼非0，並看這句話走到哪（返回碼3見第5條）：
        還沒收進去（在排隊、或在等下次問模型）：自動退回，等於沒說過；返回碼不是3。stdout（英文）例如：
          ask timed out after 600s. The message (id 42) had not been taken in yet, so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still want an answer.
        已經收進這一輪：退不了，照樣會答；返回碼3，stdout最後一行爲這句話的id。stdout（英文）例如：
          ask timed out after 600s. The message (id 42) was already taken into the current round, so it could not be withdrawn: the agent may still answer it. Use "X agent listen 42" to get the answer later.
          42
    3.listen <id>：拿say那句話的回答，還沒有就等。（可選）
      它正在做一句話時又有人說話：預設新的話在下次問模型前加進去，同一輪收進來的幾句共用一個回答。
        say、ask都可加 --queue 改成排隊：一輪做完才收這句，一句一答。
    4.chat：連續的say、listen循環——讀一句、say、listen到回答印出來，再讀下一句，直到stdin結束。途中有其他人插話不管。
      碰到這一輪沒問成或被擋（第14條）時不乾等，照第14條的chat那條。
      chat結束時：每句都答到，返回碼0；有句子被拒（例如被第19條的before_received擋下）或失敗，返回碼1；最後一句停在沒問成的那輪，返回碼3（第5條），stdout最後一行爲那句的id。
    5.成敗：看返回碼，自己執行、.sock、.in/.out都一樣（基礎通用規範・呼叫第6條）。失敗時stdout用英文說明原因，幾行都可以。
      返回碼3：這句話（或這個要求）已經收下，只是還沒做完，不要重送；跟話有關的，stdout最後一行爲這句話的id，之後用 listen <id> 拿回答。只用在ask（第14條的沒問成或被擋、上面的逾時退不了）、chat（最後一句停在沒問成的那輪）與第7條的 ctl pause -t 逾時。
      其他非0：沒收下或沒做，要的話可以再送一次。
    6.chat結束時（第4條）同時有被拒或失敗的句子（返回碼1）與停在沒問成那輪的句子（返回碼3），回3；stdout最後一行是還停著的那句的id（不一定是chat讀到的最後一句）。

## agent ctl 與 status

    7.X agent ctl：agent自己的控制，跟proc的X ctl各管各的（X ctl stop照樣是proc的；X agent ctl沒有stop）。跑著時才用得到的：
        pause：在兩步之間停住，它還活著；改history前先pause就安全。
          -t S（--timeout S）：最多等S秒，不給就不設上限；逾時返回碼3（第5條：pause的要求照留，之後照樣停住），stdout用英文說明。
        resume：從pause停住的地方接著做。
        cancel：丟掉正在做的這一輪，回去等下一句。這一輪寫進history的全部拿掉（包括觸發這一輪的那幾句話），等於這一輪沒發生過。
        把停掉的叫起來（start／wake）要碰kernel，由〔→kernel：kernel v0.1.4 第2、3條〕接上。
    8.X agent status（＝X agent state）：agent自己的狀態，跟proc的X/state各管各的。第一行是 idle、busy、paused、stopping 其中一個；後面怎麼寫不管。
        要細看它正在呼叫工具、正在產字等，後續再說。
        警告：agent的指令一律不往stderr印東西（stderr預設跟stdout混在一起，會混進答案），警告寫進status第二行之後；失敗的原因照第5條寫在stdout。
    9.ctl cancel：不給id照舊全丟——正在做的這一輪照第7條丟掉；這一輪已經停下（第14條的沒問成或被擋）時，丟掉停著的那幾句（從history拿掉）。
      不管丟的是正在跑的那一輪還是停著的話，都發內建事件 cancelled：事件JSON帶 "agent"（第19條）與 "ids": [被丟掉的話的id, ...]。
    10.ctl cancel <id>：只丟停著的那一句（從history拿掉；其他停著的照留），一樣發 cancelled，"ids"只有這一個。
      那句不是停著的（在正在跑的這一輪裡、還在排隊、已經答完、或沒有這個id），返回碼非0，stdout用英文說明（正在跑的那一輪要丟，用不帶id的cancel）。
    11.被丟掉的話，listen照舊返回碼1、stdout cancelled …。
      cancelled 是內建事件名，加進第19條的現有事件；第20條的emit不能發它（同那八個）。
    12.X ctl pause、X ctl resume（〔→proc：proc v0.1.2 第1條〕，可選）跟 X agent ctl pause、X agent ctl resume（第7條）是不同的東西。agent這版不做前兩個。
        X ctl pause、X ctl resume：返回碼2（叫法不對），不做任何事，stdout一行英文，例如
            ctl pause is not supported by this agent; "agent ctl pause" is a different thing
        要停住agent的那一輪，照舊用 X agent ctl pause（第7條）。
      X agent ctl pause 停住的是agent的那一輪，不是proc的pause：X/state 不因它改；paused 看 X agent status（第8條「跟proc的X/state各管各的」）。
      〔→proc：proc v0.1.2 第1條〕照舊（可選、各管各的），不改；以後agent要做，另開一版寫它在agent上是什麼意思。

## history 與 system

    13.history：它的對話。
        ls：一則一行（行號、角色、內容），行號從1算。預設印最後20則；-a 全部、-n K 最後K則，或給範圍 N、A-B、A-。
            太長的一則截到200字；-l 不截，-j 輸出JSON（格式同下面llm的「一則」）。
            工具呼叫有三種顯示：跳過、濃縮（一行，只說用了哪支工具、成功與否）、完整；預設濃縮，用 --tools skip|brief|full 設定。
        append：在最後加一則，內容走stdin，--role 指定角色（預設user）。
        rm <範圍>：刪掉一段。
        set <行號>：換掉那一則，新內容走stdin。
        summarize <範圍>：把一段換成一則，內容走stdin。
        被rm、set、summarize換掉的內容不留。它跑著時對話被改，從它下一次問模型起生效；改到一半接不上，自己處理。
      system：它的系統提示文字（跟history放在一起）。
        X agent system：印出來。
        X agent system set：整份換掉，新內容走stdin。跑著時被改，同樣從它下一次問模型起生效。

## llm

    14.llm：它用的模型，是一個可呼叫的東西（根基）。
        X agent llm：印出現在用的llm（路徑與帶的參數）。
        X agent llm set <路徑> [參數與修正...]：換一個；後面的參數一起記下，每次呼叫都帶上。換model、effort就是同一個路徑換參數。
            <路徑>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
      呼叫llm（照呼叫格式）：
        stdin：{"system": "...", "history": [一則, ...], "tools": [tooldef, ...]}
            一則 = {"role": "user|assistant|tool", "text": "..."}；assistant那則可多帶 "calls": [{"id", "name", "args"}]；tool那則要帶 "id"，說是回哪一次呼叫。
        stdout：一則回覆 {"text": "...", "calls": [...]}；沒有calls就是最後的回答。
        返回碼：0表示回了；非0表示這次沒問成，原因在stdout。
        沒問成（或被第19條的before_llm擋下）時：這一輪停下、回到idle，觸發的那幾句留在history裡，下次有人說話時一起送；listen那幾句會一直等到被答到。
        正在ask的人不乾等：ask碰到這一輪沒問成（或被擋），馬上以返回碼3結束（第5條：已收下，不要重送）；stdout用英文寫原因（llm failed 或 blocked，原因照原樣，幾行都可以），說明這句還留著、下一輪會一起答、之後可以 listen <id>，最後一行爲這句的id。listen照樣一直等。
          ask加 -k（--keep-waiting）就不馬上結束：照樣等到被答到或 -t 逾時。
        正在chat的人也不乾等：chat碰到這一輪沒問成，印一行 (llm failed: <原因>)（被擋就是 (llm blocked: <原因>)），接著讀下一句；下一句送出時，停下的那句跟著一起送、共用一個回答。
          chat加 -k（--keep-waiting）就照樣等（同ask）。
      要接哪一家模型，由那個llm自己轉換。
    15.llm的回覆（第14條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（〔→llm-kernel：llm kernel v0.1.2〕）。回覆裡agent不認得的鍵一律不理，不算錯。
    16.重試：agent不自動重試問模型。第14條的沒問成照舊：這一輪停下，等下一句話來時一起送，或有人叫 ctl retry（第31條）。
        llm_failed（第19條）的事件JSON多帶返回碼：{"agent", "exit": 這次呼叫llm的返回碼}。
            exit就是llm回的數；接的是llm kernel時，1＝晚點再試可能會好，2＝叫法不對，5＝被llm kernel的hook擋下、再試也沒用（〔→llm-kernel：llm kernel v0.1.0 第5條〕、〔→llm-kernel：llm kernel v0.1.3 第3條〕）。
            交給對方執行卻沒收尾是125（基礎通用規範・呼叫第6條）。llm回了0、回覆卻不是一則 {"text", "calls"}，exit是0。沒設llm、llm叫不動（路徑不在、不能執行、連不上），exit是null。
            llm回3不發llm_failed，照第30條發parked。
        要重試的，在llm_failed掛一支hook，自己看 "exit" 決定要不要叫 "agent" 的 ctl retry；隔多久、最多幾次都由那支hook定。
        agent本身不分1與5：被llm kernel擋下的那一輪照第14條停下，下一句話來時照樣一起再送。

## tools

    17.tools：它能用的工具。工具就是函數，註冊工具就是註冊函數。
        add <target>：target要合tooldef介面（〔→tooldef：tooldef v0.1.0〕），否則加不進去。名字取自tooldef的name，撞名就失敗（要換名用 --name N）。記的是target的路徑，不複製。
            <target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
            送給模型的說明預設照tooldef的description原樣；--desc TEXT 改用加的人自己寫的（不信任那支工具的說明時用）。
        rm <名字>；ls：一行一支（名字 TAB 說明）；get <名字>：印那份tooldef。
      叫工具前，先拿inputSchema驗參數；驗不過，把錯誤當這次的結果回給模型，不執行。
      叫工具時，env多一個 AOS_AGENT_SELF=這隻的根基（絕對路徑）；工具要回頭找它（例如goal_done叫goal done）就用這個。這是agent規範自己加的，不是呼叫格式的預設。
      呼叫llm時，stdin的tools就是各支的tooldef。
    18.tools ls -j：一行一份tooldef的json，就是送給模型的那份（name是登記的名字，description是 --desc 蓋過的）。讀不到的那支不列，警告寫進status。
      S agent tools ls -j 有。

## hook 與事件

    19.hook：某件事發生時，去呼叫一個東西。照呼叫格式呼叫，事件內容JSON走stdin。
        事件內容JSON裡一定有 "agent": 這隻的根基（絕對路徑），hook 要回頭找它（say、status…）就用這個。工具被叫時不帶。
        叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名（內建事件與emit發的都帶），一支hook掛在好幾個事件上也分得出來。
        事件：一個id，只有英文、數字、底線、-，沒有空白；必須明確指定，沒有預設。
            現有：received（一句話收下）、done（一輪做完；事件JSON多帶 "tools": 這一輪叫了幾次工具）、tool（叫完一支工具）、llm_failed（問模型沒問成）、status（狀態變了）、
                  before_received（收話之前）、before_tool（叫工具之前）、before_llm（問模型之前）。之後要加再加。
        X agent hook <事件> add [-b|--blockable] [-t|--timeout S] <target>：掛上。名字取自target的檔名，同一個事件裡撞名就失敗（要換名用 --name N）。記的是路徑，不複製。
            <target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
            不加-b（--blockable）：只通知，不看它回什麼，agent也不等它做完。
            只通知的hook有順序：同一隻agent的notify hook排成一列，照事件發生的順序一個跑完才跑下一個（同一事件上有好幾個，照ls的順序）。逾時一樣預設60秒、-t改，逾時就收掉、換下一個。
            加-b（--blockable）：等它跑完；返回碼非0就不做那件事，hook自己當掉或逾時也算擋。只能掛在before_開頭的事件上。逾時預設60秒，用 -t S（--timeout S）改。
            before_開頭的事件名保留給內建：掛在不存在的before_事件上（不管有沒有-b），返回碼非0，stdout用英文說明並列出現有的before_事件。
        X agent hook <事件> rm <名字>
        X agent hook <事件> ls：一行一個（名字 TAB blockable或notify TAB target）。
        X agent hook ls：只列出有哪些事件，以及各事件底下有幾個（事件 TAB 個數）；ls -a 或 ls --all 列出全部（事件 TAB 名字 TAB blockable或notify TAB target）。所以事件不能叫ls。
        能執行任意指令的工具（像run、把kernel exec包成工具），規範不限；要擋就在before_tool掛-b的hook，由它決定放行哪些。
        被擋下時，hook的stdout當理由：擋工具時，理由當這次呼叫的結果回給模型（跟參數驗不過一樣）；擋收話時，say／ask返回碼非0、理由在stdout；擋問模型時，這一輪停下、回到idle。
    20.emit：外面也能發事件。誰能對它say，誰就能emit（它自己的工具也行）。
        X agent emit <事件>：發一個事件；內容走stdin，原樣交給掛在上面的hook當stdin（不會替它加 "agent"，要的話發的人自己放）。
        事件id照第19條的規則。第19條列的八個事件名保留，emit不能發；before_開頭的也不能發。發不了就返回碼非0、原因在stdout。
        hook可以掛在任何事件id上，不必是現有的那八個。
        emit發的事件只通知：掛在上面的hook都當notify跑（-b只能掛在before_開頭的，所以碰不到）。
        沒人掛也不算錯；返回碼0表示事件發出去了，不等hook做完。
        除了上面不准發的，名字不保留：goal的三個事件別人也能emit，hook要分真假自己看內容；以後新版本加的內建事件名跟別人在emit的撞了，也不管。（使用者：「這叫做feature」）
    21.started：這隻起來時發的內建事件，加進第19條的現有事件；第20條的emit不能發它（同cancelled）。
        每次起來都發一次：第一次起來，與每次被再起（第26條：kernel的start、wake，kernel再起時的自動叫醒）。
        事件JSON：{"agent", "init": true或false}。
            true＝第一次起來，從原始碼起；false＝停掉或睡著之後被再起，接著本體裡存的東西起來（第26條）。
            再起時存的東西讀不回來、只好從原始碼重來的，也算true。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：能收話之後、它起的proc叫醒之後（第27條），開始做事之前。hook回頭叫它（say、emit、status…）叫得到。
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
                agent往自己的stderr印一行英文警告（照〔→proc：proc v0.1.4 第2、5條〕進 X/log），例如 <時間> agent: before_tool hook <名字> printed something other than {"args": {...}}; ignored it。不告訴模型。
                自己執行的hook，stderr預設混進stdout（基礎通用規範・呼叫第7條）：放行時印了字、或stderr有東西，這支的改寫就不算數。要印別的東西，自己導開。
        同一個事件上好幾支-b：照ls的順序一支接一支，後一支拿到的 "args" 是前一支改過的；任何一支擋下就停，後面的不跑。
            排在前面的hook只看到它之前改過的那一份，後面的hook可以把參數改成它本來會擋的樣子。要看最後那一份，就最後掛（調順序就rm再add）。
            只通知的hook照舊：事件一發生就排進去，拿到的是改之前的。
        改過的參數，這一版不再驗inputSchema：直接交給工具，工具自己要防。
        只能換參數；工具名、id換不了。
        誰看到哪一份：
            工具：收到改過的。tool事件："args" 是改過的，有改過時多帶 "orig_args"。
            模型：不知道被改過。回給它的照工具的輸出，不加說明；history裡它那次呼叫照它原本給的。
        只有before_tool的-b看stdout。別的before_事件（before_received、before_llm）照第19條：-b返回碼0時stdout不看，改不到。emit發的事件不經過before_tool。
    23.第19條「能執行任意指令的工具…要擋就在before_tool掛-b的hook，由它決定放行哪些」：要看指令、改指令也在這裡（第22條）。哪支工具會跑指令、指令在參數的哪一欄，由那支hook自己認，tooldef不動。這種hook規範不管；出廠可以附一支當範例，預設不掛。
    24.before_tool、tool的事件JSON（第22條寫過的照舊，這裡補齊）：
        before_tool：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"（第22條）。
        tool：同樣帶 "agent"、"name"、"id"、"args"（有改過時多帶 "orig_args"），再多帶 "ok": 成功與否、"exit": 工具的返回碼、"result": 結果文字。
        模型叫的，id就是calls裡的id。
    25.hook叫不起來：hook指的那支程式不見了、或叫不動，放行，不算擋。
        叫不起來＝根本沒跑起來：target不在（含斷掉的連結）；是檔，但不能執行（沒有執行權、系統說它不是程式、#!指的程式不在）又不是sock；是資料夾，但沒有能用的 .exec、.sock、.in與.out；sock連不上。
            叫不動的普通檔在這裡不照基礎通用規範・呼叫第4條當成「印出內容」，一律算叫不起來。
        跑起來了、沒好好結束（當掉、被訊號收掉、逾時、交給對方執行時連上了卻沒收尾）照第19條算擋；跑完回非0照第19條算擋。第19條「hook自己當掉或逾時也算擋」照舊，這條只補「叫不起來」。
        叫不起來時，agent往自己的stderr印一行英文警告（照〔→proc：proc v0.1.4 第2、5條〕進 X/log），例如
            <時間> agent: before_tool hook guard could not be started (/home/u/guard: no such file); let it through
        同一個事件上好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支（第22條），後面那支照樣能擋；before_tool的那支當成沒改參數。
        不帶-b的（只通知）本來就不看它回什麼（第19條），叫不起來一樣不影響；也記同一行警告。

## 停了再起、agent 也是 kernel、cwd

    26.被kernel再起（〔→kernel：kernel v0.1.4 第2、3條〕的start、wake）時，接著原本體裡的history與設定（system、llm、tools、hook，以及cwd（第28條）），不從原始碼重來。
        所以agent要把這些存進自己的本體（照基礎通用規範・呼叫第9條，放在 X/agent/ 底下）；怎麼存、什麼格式是實作。
        話的id接著編，不跟停之前的重複。
        停的時候還沒答完的話，照第14條「沒問成」那樣留在history裡，等下一輪一起送；再起之後是idle（不是paused）。
    27.執行中的本體也合kernel規範（〔→kernel：kernel v0.1.0～v0.1.5〕）：X kernel <子指令>、X/kernel <子指令>、X/kernel/<子指令> 三種切法都叫得到。
        它起的子agent（或任何proc）掛在 X/kernel/procs/<proc id>（也就是 $AOS_AGENT_SELF/kernel/procs/<proc id>）。
        它起的proc拿到的 AOS_KERNEL（〔→kernel：kernel v0.1.5 第1條〕）就是它自己的根基。
      agent停時，它起的一起停（就是〔→kernel：kernel v0.1.4 第4條〕的「kernel停時」：還在跑的收掉、記sleeping，agent再起時叫醒）。
    28.agent沒有自己的cwd。X cwd、X cwd set <絕對路徑> 就是〔→proc：proc v0.1.2 第2條〕的cwd（proc的子指令，不在agent子領域裡）；agent是一個proc，所以收。
      起來時的cwd：kernel exec給了--cwd就用它；沒給，是本體夾（〔→kernel：kernel v0.1.5 第2條〕）。不看原始碼（agent・原始碼第5條：沒有S agent cwd）。
        被kernel再起（第26條）時，cwd set換過的照接著用（第26條說的cwd就是這個proc的cwd）。
      agent自己執行的工具、hook、llm，都在它這個proc的cwd跑；交給對方執行的（.sock、.in/.out），照基礎通用規範・呼叫第7條用對方的cwd。
      agent自身（它的本體）靠 AOS_AGENT_SELF 找（第17條），不靠cwd：工具執行的所在＝proc的cwd，agent自身＝AOS_AGENT_SELF。
      proto8的工作夾（ws、AOS_WS）不搬，用proc的cwd就好。
      〔→kernel：kernel v0.1.5 第2條〕「target自己的規範可以再定沒給--cwd時用什麼」：agent不另定（那句舉的agent例子不適用）。

## 擱著與重跑

    29.呼叫llm（第14條）的stdin多一欄 "round": [{"id": "m42", "text": "…"}, …]：這一輪要答的是哪幾句話（第3條，一輪可以好幾句）。llm用不到就不理。
    30.llm的返回碼3：收下了，還沒有答案（例如背後是人，見〔→user：使用者專區 v0.1.0〕）。這一輪擱著：
        回到idle，那幾句留在history，listen照樣等；不發llm_failed，改發內建事件 parked（事件JSON：{"agent", "ids": [這一輪的話的id, ...], "reason": llm的stdout}）。
        llm的3有固定意思，別的失敗不要用3：用了，那一輪就被擱著，只有ctl retry救得回。
        擱著的輪不跟之後的話併成一輪（不照第14條「下次有人說話時一起送」），之後的話自己開新的一輪；只有ctl retry（第31條）才重跑它。可以同時擱著好幾輪。
        ask（沒加-k）：馬上以返回碼3結束，stdout用英文寫原因（照原樣，是llm的stdout），說明這句擱著、不會跟下一句併、之後可以 listen <id>，最後一行爲這句的id（同第14條的沒問成，只是不併）。加-k照樣等到被答到或-t逾時。
        chat：印一行 (parked: <原因>)，接著讀下一句；下一句自己開新的一輪，不跟擱著的併。chat結束時最後一句停在擱著的輪，算第4條、第6條說的「停在沒問成的那輪」，返回碼3。
        第5條「返回碼3只用在」的清單加上這兩處（llm回3時的ask、chat）。
        parked是內建事件名，加進第19條的現有事件；第20條的emit不能發它（同cancelled、started）。
    31.X agent ctl retry [<id>]：重跑停著的輪。停著的包括擱著的（第30條），與第14條沒問成的、被before_llm擋下的。
        給id：只重跑含那一句的那一輪。不給：全部，照停下的先後。
        它正在跑別的輪時，排在那一輪後面、還沒收進來的話前面；重跑的那一輪不收新的話（新的話等下一輪）。
        返回碼0表示排上了，不等做完；答案照舊用 listen <id> 拿。沒有停著的輪，或那個id不在停著的輪裡（沒有這個id、還在排隊、正在跑、已經答完）：返回碼非0，stdout用英文說明。
    32.擱著的輪算停著：第9、10條的 ctl cancel（不給id全丟）、ctl cancel <id> 都管得到，照樣發cancelled。
    33.一輪答完時，history裡那一輪最後的assistant那則多帶 "ids": [這一輪答的話的id, ...]（好幾輪擱著、亂序答完時對得上）；llm用不到就不理。
    34.停了再起（補第26條）：停著的輪跟話的id一起存進本體；再起之後，擱著的照樣擱著（不照第26條併進下一輪），listen <id> 照樣接得上。沒問成、被擋的照第26條。

## 發話者 --from

    35.say、ask、chat可加 --from <根基>：自己報這句話是誰說的，不驗。只收絕對路徑（照〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕認）。chat的 --from 套在它讀的每一句。
        say、ask的回答照舊順著這次呼叫（與之後的 listen <id>）回去，不靠from。from是讓看的人、要另外回覆（例如寄信）的人知道是誰說的。
    36.沒寫 --from 時由發起端補：發起端（發出這次 X agent say／ask／chat 呼叫的那支程式）自己的env有 AOS_AGENT_SELF、argv沒有 --from 時，補上 --from $AOS_AGENT_SELF。
        這是發起端的事：env過不了.sock（基礎通用規範・呼叫第7條，誰執行用誰的env），收話的agent看不到發起端的env。
        所以agent的工具（第17條：env有AOS_AGENT_SELF）對別隻說話時，自動帶上它那隻agent。hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶；hook要帶，就從事件JSON的 "agent"（第19條）拿、自己寫 --from。
        出廠用來發呼叫的程式照這條補；自己接.sock、沒照這條補的，收話的一方就當沒有from，不算錯。
    37.from記在：history那一則的 "from"（history ls -j、呼叫llm時history裡的那一則也帶）；received與before_received事件JSON的 "from"；第29條呼叫llm時 "round" 那一項的 "from"。沒有from就沒有這一欄；llm用不到就不理。
        history ls 在角色後面多印from。

## 用量

    38.llm回覆的 "usage"（第15條、〔→llm-kernel：llm kernel v0.1.2 第1條〕）：agent讀它。
        不是物件、或in、out不是0以上的整數，當沒帶，不算錯（這則回覆照樣用）。別的鍵（例如 "cached"）原樣留著、不看。
        in含不含走快取的那部分不規定，各家自己處理；agent照llm回的數用。
        沒帶就是不知道：agent不自己估，不補0。
        用量不放進history的那一則：history ls -j、送給llm的history都跟以前一樣。
    39.agent自己記兩樣：
        last：最近一次問模型的usage，原樣；那一次沒帶就是不知道。
        total：從這隻agent第一次起來到現在，問成了幾次（返回碼0、回覆讀得懂）、其中幾次帶了usage、in與out各加起來多少。別的鍵不加。
        兩樣都存進本體，加進第26條接著用的那一串：停了再起接著算。沒有歸零的指令。
    40.X agent tokens：印兩行。
            last TAB in TAB out
            total TAB 次數 TAB in TAB out
        不知道的寫 -（last不知道；total裡一次usage都沒有）。有幾次沒帶usage，多印第三行 (N calls without usage)。
        last的in大約就是現在這份對話有多大；total是總共花了多少。兩個不要混用。
        -j：印一行JSON {"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}。
        跟〔→llm-kernel：llm kernel v0.1.2 第3條〕的 L llm tokens 同一個字，不叫usage（eca的peek usage是另一件事）。
        這版只有最近一次與累計；要看更多（例如按天、按模型）以後再開新版。
    41.內建事件 llm：問完一次模型（返回碼0、回覆讀得懂）就發。事件JSON：{"agent", "sec": 花了幾秒（可以有小數）}；回覆有usage就多帶 "usage": 原樣。
        加進第19條的現有事件；第20條的emit不能發它（同cancelled、started、parked）。
        tool（第24條）、llm_failed（第16條）的事件JSON也多帶 "sec"；llm_failed的exit是null（根本沒叫出去）的不帶。
    42.每一次的紀錄（帳）規範不定，agent不自己記：要留的掛notify hook在llm、tool上自己寫。照〔→proc：proc v0.1.4 第8條〕的建議，不叫log、不放X/log。
        用llm kernel的，L那邊本來就有流水帳（〔→llm-kernel：llm kernel v0.1.2 第2條〕）。

## 被停時還在等的

    43.ctl stop（〔→proc：proc v0.1.3 第2條〕）時：還在等回答的listen馬上回，返回碼1，stdout用英文說明agent停了（例如 agent stopped），送完收尾再停。
    44.agent被停（ctl stop，或被kernel收掉時讓它自己停：〔→kernel：kernel v0.1.6〕的kill，以及照它收的〔→kernel：kernel v0.1.4 第3、4條〕的sleep、kernel停時）：還在等回答的ask馬上回，返回碼3，送完收尾再停（〔→proc：proc v0.1.3 第2條〕）。
        照第5條那個3的意思：這句已經收下，不要重送。第26條停的時候還沒答完的話留著，再起後會答。
        stdout用英文說明agent停了、這句還留著、再起後會答、之後用 listen <id> 拿，最後一行爲這句的id。stdout（英文）例如：
          agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
          42
        還在排隊、沒收進一輪的也一樣回3：第26條說停的時候還沒答完的話都留著，不像第2條-t逾時那樣退回。
        加-k（第14條）的也照這條回3：-k是等到被答到或-t逾時，可是停的時候還在等的呼叫要馬上回（〔→proc：proc v0.1.3 第2條〕）。
        被硬收掉（例如〔→kernel：kernel v0.1.6〕等滿5秒之後的SIGKILL）的agent回不了，這條管不到；呼叫的人拿到的照基礎通用規範・呼叫第6條。
    45.第5條「返回碼3只用在」的清單再加一處：agent被停時還在等回答的ask（第44條）。
    46.listen照第43條，返回碼1，不動。
    47.agent被停（同第44條：ctl stop，或被kernel收掉時讓它自己停）時，chat正在等回答的那一句照第44條的樣子回：chat不再讀下一句，馬上以返回碼3結束，送完收尾再停（〔→proc：proc v0.1.3 第2條〕）。
        照第5條那個3的意思：這句已經收下，不要重送。第26條停的時候還沒答完的話留著，再起後會答。
        stdout用英文說明agent停了、這句還留著、再起後會答、之後用 listen <id> 拿，最後一行爲這句的id。stdout（英文）例如：
          agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
          42
        這句還在排隊、沒收進一輪的，與chat加-k（第14條）的，也照這條回3（同第44條）。
        被硬收掉的agent回不了，這條管不到；呼叫的人拿到的照基礎通用規範・呼叫第6條（同第44條）。
    48.chat結束時的返回碼（第4條、第6條）：照第47條結束的chat一律回3；前面有被拒或失敗的句子（返回碼1）也回3，同第6條「1與3並存回3」。
        stdout最後一行是被停時正在等的那句的id。前面還有別的句子停在沒問成或擱著的輪（第14條、第30條）的，那些照第26條、第34條留著，最後一行照樣是正在等的那句。
    49.第5條「返回碼3只用在」的清單再加一處：agent被停時chat裡還在等回答的那一句（第47條）。
    50.listen照第43條，返回碼1，不動。

## 接上 timer

    51.有timer子領域（〔→timer：timer v0.1.0〕）：X agent timer <子指令>、X/agent timer <子指令>。
    52.第26條「接著的設定」加一項timer：名單、編號、各自的排法與格子、錯過了補不補（〔→timer：timer v0.1.0 第2條〕的--missed）、上次的返回碼；還沒叫的只叫一次的也留著。再起時錯過的照〔→timer：timer v0.1.0 第5條〕。
    53.agent停時（ctl stop、被kernel kill、被sleep）先停timer（不再到點，正在叫的收掉），再照第27條停它起的proc；整個停照〔→proc：proc v0.1.3 第2條〕、〔→kernel：kernel v0.1.6〕（最多5秒）。
      再起時（第26條）的順序：能收話、叫醒它起的proc（第27條）、發started（第21條）、開timer。第一次起來也是發started之後才開timer。
      timer還沒開好時收到的 X agent timer …（例如started的hook叫的），agent等它開好再轉。
    54.timer那隻proc自己當掉，agent再開；連續三次起不來就不再開，警告寫進status（第8條），這時 X agent timer … 返回碼非0，stdout用英文說明。
    55.agent沒了（例如被kill -9），timer那隻proc自己結束，不留下來亂叫。

## 接上 mail

    56.有mail子領域（〔→mail：mail v0.1.1〕）：X agent mail <子指令>、X/agent mail <子指令>；put另外多一種切法 X/agent/mail put（〔→mail：mail v0.1.1 第4條〕）。
    57.X/agent/mail/.exec（〔→mail：mail v0.1.1 第4條〕）：停著、睡著時要在，別的agent才寄得進來。什麼時候擺、從哪來、它怎麼把信放好，是實作。
        信箱怎麼存照第26條「怎麼存是實作」；只有.exec這個位置寫死，因爲基礎通用規範・呼叫第4條要往下找得到它。
    58.第26條「接著的設定」加一項：信箱（收進來的信、號碼、看過沒）。
        停著、睡著時由.exec放好的信，等它起來再收。起來時（第53條的順序）：能收話之後，先把.exec放好的信收進來、編號；發started之後，有收到的就合成一次發new_mail（〔→mail：mail v0.1.1 第9條〕）。
        之後每次有人叫mail的子指令也順便收一次：能收話之前已經往下落到.exec的，可能晚一點才放好。
    59.預設的通知hook就是 S/agent/hooks/new_mail/notify/mail_notify（agent・原始碼第4條的擺法）。
    60.停的時候（〔→proc：proc v0.1.3 第2條〕、〔→kernel：kernel v0.1.6〕最多5秒）：基礎通用規範・呼叫第3條要拿掉的 X/.sock、X/agent/.sock 這些，開始停時就先拿掉，不等回完手上的；之後來的put照〔→mail：mail v0.1.1 第4條〕落到.exec。手上的send、put回完才停。
