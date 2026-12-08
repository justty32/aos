# agent 介面（12-07 早上，公司；compact 之後）

← [2026-12-07](README.md)｜前一份：[呼叫格式-1207](呼叫格式-1207.md)（呼叫格式 v0.0.8 與 kernel／proc 規範；第 7 段是開場前補的設計原則）｜12-04 的材料：[agent介面pseudo-1204](../04/agent介面pseudo-1204.md)、[agent介面簽章-1204](../04/agent介面簽章-1204.md)、[agent介面規劃-1204](../04/agent介面規劃-1204.md)

使用者 12-07 compact 後「我們直接來討論agent介面」。**這份記原話與當場定的**；AI 擬的稿標明是 AI 擬的。

> **原話停在第 215 段**（2026-12-08，UA 凍結的同一段）：之後的原話記在 [proto9/spec/aos-原話.md](../../../../proto9/spec/aos-原話.md)，段號從第 216 段起；這份的原話不再往下記。

## 定了的（整理到第 154 段；正文同一份在 [proto9/user-advice/20261207-aos呼叫格式.md](../../../../proto9/user-advice/20261207-aos呼叫格式.md)）

下面只抄 agent、eca、tooldef 這幾份；第 99～116 段新開的呼叫格式 v0.0.10～v0.0.11、kernel v0.1.3～v0.1.6、proc v0.1.2～v0.1.3、「aos安裝佈局（$AOS_HOME）v0.1.0」只在 user-advice 正文；第 141～145 段新開的 kernel v0.1.7、proc v0.1.4（log 併進 proc 規範）也只在 user-advice 正文；第 148～154 段新開的「使用者專區規範 v0.1.0」（第一版：使用者喬裝成普通 agent）也只在 user-advice 正文，下面只抄同時開的執行中的本體 v0.1.15、v0.1.16。

```
aos agent規範v0.1.0・原始碼（依呼叫格式v0.0.9，領域爲agent）：
    這是agent的定義，還沒跑起來。
    1.必須能用 kernel exec <S> 起成一隻；起來的那隻符合agent規範・執行中的本體，它的src指回S。
aos agent規範v0.1.1・原始碼：
    agent ask：臨時起一隻、交這句話、等到回答印在stdout，然後收掉。（可選）一份定義因此本身就是一支工具。
aos agent規範v0.1.2・原始碼：
    用跟執行中的本體同一組名字，唯讀查這份定義的預設（起來之後一開始的樣子）：
        S agent llm：預設的llm（路徑與參數）。
        S agent system：預設的系統提示文字。
        S agent tools ls、S agent tools get <名字>：預設的工具。
        S agent hook ls [-a]、S agent hook <事件> ls：預設掛的hook。
    只能看，沒有set、add、rm。沒有的項目就印空。原始碼裡面怎麼擺不管。
aos agent規範v0.1.3・原始碼（資料夾擺法）：
    S爲資料夾時，預設也可以直接擺在 S/agent/ 底下，打開就看得到（對上呼叫格式第4條：S agent system 就是 S/agent/system，是直接讀的檔）：
        S/agent/llm：一行，路徑與參數（同 S agent llm 印的）。
        S/agent/system：系統提示文字。
        S/agent/tools/：一支工具一個（合tooldef介面的檔案、資料夾或連結）。
        S/agent/hooks/<事件>/notify/、S/agent/hooks/<事件>/blockable/：一個hook一個，放在哪個就是哪一種；逾時一律用預設60秒，要能改以後再說。
    找檔規則（system是第一個用的；一個名字一份內容的，像llm，也照這條）：
        名字N可以帶任意副檔名。同時有好幾個時只取一個，順序：N > N.json > N.md > N.txt > 其他（照字母與數字的預設排序）。
        .json會自動識別：內容合 {"role": ..., "text": ...} 這種一則（或一串這種則）就照則讀；不合就當一般文字。
        `.sock`、`.in`、`.out` 結尾的看檔案種類：`N.sock` 真的是 unix socket、或 `N.in` 與 `N.out` 兩個都是 FIFO，才算呼叫格式第 4 條的呼叫；普通檔不管叫什麼，都照這條當內容讀。
aos agent規範v0.1.4・原始碼（依呼叫格式v0.0.10）：
    cwd：起來時預設的cwd（執行中的本體v0.1.11）。
        S agent cwd：唯讀印出來（同v0.1.2；沒有就印空）。
        資料夾擺法：S/agent/cwd，一行，一個路徑；照v0.1.3的找檔規則；相對路徑從 S/agent/ 算（同S/agent/llm）。
aos agent規範v0.1.5・原始碼（cwd退場；改v0.1.4）：
    v0.1.4的cwd拿掉：沒有 S agent cwd，S/agent/cwd 也不讀（擺著也不算預設）。
    agent沒有自己的cwd，cwd只有kernel與proc有（kernel v0.1.5的exec --cwd、proc v0.1.2的cwd／cwd set）；起來時的cwd見執行中的本體v0.1.13。

aos agent規範v0.1.0・執行中的本體（依呼叫格式v0.0.9，領域爲agent；本身是一個aos proc，有ctl stop、state、src）：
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
      碰到這一輪沒問成或被擋（v0.1.3）時不乾等，照v0.1.3的chat那條。
      chat結束時：每句都答到，返回碼0；有句子被拒（例如被v0.1.5的before_received擋下）或失敗，返回碼1；最後一句停在沒問成的那輪，返回碼3（第5條），stdout最後一行爲那句的id。
    5.成敗：看返回碼，自己執行、.sock、.in/.out都一樣（呼叫格式第6條）。失敗時stdout用英文說明原因，幾行都可以。
      返回碼3：這句話（或這個要求）已經收下，只是還沒做完，不要重送；跟話有關的，stdout最後一行爲這句話的id，之後用 listen <id> 拿回答。只用在ask（v0.1.3的沒問成或被擋、上面的逾時退不了）、chat（最後一句停在沒問成的那輪）與v0.1.1的 ctl pause -t 逾時。
      其他非0：沒收下或沒做，要的話可以再送一次。
aos agent規範v0.1.1・執行中的本體：
    1.X agent ctl：agent自己的控制，跟proc的X ctl各管各的（X ctl stop照樣是proc的；X agent ctl沒有stop）。跑著時才用得到的：
        pause：在兩步之間停住，它還活著；改history前先pause就安全。
          -t S（--timeout S）：最多等S秒，不給就不設上限；逾時返回碼3（v0.1.0第5條：pause的要求照留，之後照樣停住），stdout用英文說明。
        resume：從pause停住的地方接著做。
        cancel：丟掉正在做的這一輪，回去等下一句。這一輪寫進history的全部拿掉（包括觸發這一輪的那幾句話），等於這一輪沒發生過。
        把停掉的叫起來（start／wake）要碰kernel，後續再說。
    2.X agent status（＝X agent state）：agent自己的狀態，跟proc的X/state各管各的。第一行是 idle、busy、paused、stopping 其中一個；後面怎麼寫不管。
        要細看它正在呼叫工具、正在產字等，後續再說。
        警告：agent的指令一律不往stderr印東西（stderr預設跟stdout混在一起，會混進答案），警告寫進status第二行之後；失敗的原因照v0.1.0第5條寫在stdout。
aos agent規範v0.1.2・執行中的本體：
    history：它的對話。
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
aos agent規範v0.1.3・執行中的本體：
    llm：它用的模型，是一個可呼叫的東西（根基）。
        X agent llm：印出現在用的llm（路徑與帶的參數）。
        X agent llm set <路徑> [參數與修正...]：換一個；後面的參數一起記下，每次呼叫都帶上。換model、effort就是同一個路徑換參數。
            <路徑>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
    呼叫llm（照呼叫格式）：
        stdin：{"system": "...", "history": [一則, ...], "tools": [tooldef, ...]}
            一則 = {"role": "user|assistant|tool", "text": "..."}；assistant那則可多帶 "calls": [{"id", "name", "args"}]；tool那則要帶 "id"，說是回哪一次呼叫。
            tools 在v0.1.4之前一律是空的 []。
        stdout：一則回覆 {"text": "...", "calls": [...]}；沒有calls就是最後的回答。
        返回碼：0表示回了；非0表示這次沒問成，原因在stdout。
        沒問成（或在v0.1.5被before_llm擋下）時：這一輪停下、回到idle，觸發的那幾句留在history裡，下次有人說話時一起送；listen那幾句會一直等到被答到。
        正在ask的人不乾等：ask碰到這一輪沒問成（或被擋），馬上以返回碼3結束（v0.1.0第5條：已收下，不要重送）；stdout用英文寫原因（llm failed 或 blocked，原因照原樣，幾行都可以），說明這句還留著、下一輪會一起答、之後可以 listen <id>，最後一行爲這句的id。listen照樣一直等。
          ask加 -k（--keep-waiting）就不馬上結束：照樣等到被答到或 -t 逾時。
        正在chat的人也不乾等：chat碰到這一輪沒問成，印一行 (llm failed: <原因>)（被擋就是 (llm blocked: <原因>)），接著讀下一句；下一句送出時，停下的那句跟著一起送、共用一個回答。
          chat加 -k（--keep-waiting）就照樣等（同ask）。
    要接哪一家模型，由那個llm自己轉換。
aos agent規範v0.1.4・執行中的本體：
    tools：它能用的工具。工具就是函數，註冊工具就是註冊函數。
        add <target>：target要合tooldef介面v0.1.0，否則加不進去。名字取自tooldef的name，撞名就失敗（要換名用 --name N）。記的是target的路徑，不複製。
            <target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
            送給模型的說明預設照tooldef的description原樣；--desc TEXT 改用加的人自己寫的（不信任那支工具的說明時用）。
        rm <名字>；ls：一行一支（名字 TAB 說明）；get <名字>：印那份tooldef。
    叫工具前，先拿inputSchema驗參數；驗不過，把錯誤當這次的結果回給模型，不執行。
    叫工具時，env多一個 AOS_AGENT_SELF=這隻的根基（絕對路徑）；工具要回頭找它（例如goal_done叫goal done）就用這個。這是agent規範自己加的，不是呼叫格式的預設。
    呼叫llm時，stdin的tools就是各支的tooldef。
aos agent規範v0.1.5・執行中的本體：
    hook：某件事發生時，去呼叫一個東西。照呼叫格式呼叫，事件內容JSON走stdin。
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
aos agent規範v0.1.6・執行中的本體：
    emit：外面也能發事件。誰能對它say，誰就能emit（它自己的工具也行）。
        X agent emit <事件>：發一個事件；內容走stdin，原樣交給掛在上面的hook當stdin（不會替它加 "agent"，要的話發的人自己放）。
        事件id照v0.1.5的規則。v0.1.5列的八個事件名保留，emit不能發；before_開頭的也不能發。發不了就返回碼非0、原因在stdout。
        hook可以掛在任何事件id上，不必是現有的那八個。
        emit發的事件只通知：掛在上面的hook都當notify跑（-b只能掛在before_開頭的，所以碰不到）。
        沒人掛也不算錯；返回碼0表示事件發出去了，不等hook做完。
        除了上面不准發的，名字不保留：goal的三個事件別人也能emit，hook要分真假自己看內容；以後新版本加的內建事件名跟別人在emit的撞了，也不管。（使用者：「這叫做feature」）
aos agent規範v0.1.7・執行中的本體：
    goal：給它一個目標，它自己停下來時就提醒它，直到目標完成。是hook＋tool＋emit的語法糖，沒有另外的機制。
        X agent goal：印出目前的goal（狀態、內容、連續提醒了幾次）；沒有就不印。
        goal set [-n|--nudges N] [-m|--max M]：設一個新的，內容走stdin，也可以直接寫在argv後面；提醒次數從0算；N是連續沒進展幾次就暫停，預設3；M是從set起總共最多提醒幾次，到了就暫停，沒設就沒有上限。
            同時掛上一個notify hook與一支工具，hook ls、tools ls看得到：
              done事件 → 呼叫 X agent goal remind，並把事件的 "tools" 交給它（催）；goal_done工具 → 呼叫 X agent goal done（讓它自己說做完了）。
        goal done：標成完成，不再提醒。goal clear：刪掉，並拿掉那個hook與工具。
        goal remind [--tools K]：K>0（這一輪用過工具）就算有進展，連續次數歸0，但照樣催；若沒有排隊的話、goal還在進行，就對它say一句「goal：內容（第N次提醒）」；連續提醒N次都沒有進展、或總共提醒滿M次，就暫停goal（再提醒一句說暫停了）；goal set重新開始。
        這是給hook叫的，人也能叫（不帶--tools就當0）。計數記在agent裡（X agent goal印得出來）。
        goal用emit發三個事件：goal_set（設了新的）、goal_done（標成完成）、goal_paused（沒進展暫停）；內容是目前goal的JSON（"agent"、狀態、內容、連續提醒了幾次）。
        hook或工具在goal clear前已被別人拿掉，自己處理。
        goal_done工具靠env的AOS_AGENT_SELF找回那隻agent（v0.1.4）。
aos agent規範v0.1.8・執行中的本體（依呼叫格式v0.0.10；改v0.1.1的cancel）：
    1.ctl cancel：不給id照舊全丟——正在做的這一輪照v0.1.1丟掉；這一輪已經停下（v0.1.3的沒問成或被擋）時，丟掉停著的那幾句（從history拿掉）。
      不管丟的是正在跑的那一輪還是停著的話，都發內建事件 cancelled：事件JSON帶 "agent"（v0.1.5）與 "ids": [被丟掉的話的id, ...]。
    2.ctl cancel <id>：只丟停著的那一句（從history拿掉；其他停著的照留），一樣發 cancelled，"ids"只有這一個。
      那句不是停著的（在正在跑的這一輪裡、還在排隊、已經答完、或沒有這個id），返回碼非0，stdout用英文說明（正在跑的那一輪要丟，用不帶id的cancel）。
    被丟掉的話，listen照舊返回碼1、stdout cancelled …。
    cancelled 是內建事件名，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同那八個）。
aos agent規範v0.1.9・執行中的本體（停了再起）：
    被kernel再起（kernel v0.1.4的start、wake）時，接著原本體裡的history與設定（system、llm、tools、hook、goal，以及v0.1.11的cwd），不從原始碼重來。
        所以agent要把這些存進自己的本體（照呼叫格式v0.0.10第9條，放在 X/agent/ 底下）；怎麼存、什麼格式是實作。
        話的id接著編，不跟停之前的重複。
        停的時候還沒答完的話，照v0.1.3「沒問成」那樣留在history裡，等下一輪一起送；再起之後是idle（不是paused）。
    v0.1.1那句「把停掉的叫起來（start／wake）要碰kernel，後續再說」由kernel v0.1.4接上。
aos agent規範v0.1.10・執行中的本體（agent也是kernel）：
    執行中的本體也合kernel規範（v0.1.0～v0.1.5）：X kernel <子指令>、X/kernel <子指令>、X/kernel/<子指令> 三種切法都叫得到。
        它起的子agent（或任何proc）掛在 X/kernel/procs/<proc id>（也就是 $AOS_AGENT_SELF/kernel/procs/<proc id>）。
        它起的proc拿到的 AOS_KERNEL（kernel v0.1.5）就是它自己的根基。
    agent停時，它起的一起停（就是kernel v0.1.4的「kernel停時」：還在跑的收掉、記sleeping，agent再起時叫醒）。
aos agent規範v0.1.11・執行中的本體（cwd；ws退場）：
    沿用proc規範v0.1.2的cwd：X cwd 印目前的cwd，X cwd set <絕對路徑> 換掉（proc的子指令，不在agent子領域裡）。
    起來時的cwd：kernel exec給了--cwd就用它；沒給，用原始碼的預設（原始碼v0.1.4的 S agent cwd）；再沒有，才是本體夾（kernel v0.1.5）。
    它自己執行的工具繼承這個cwd（hook、llm自己執行時也是）；交給對方執行的（.sock、.in/.out），照呼叫格式第7條用對方的cwd。
    工具要找agent自己的本體，照v0.1.4靠 AOS_AGENT_SELF，不靠cwd。proto8的工作夾（ws、AOS_WS）不搬，用cwd就好。
aos agent規範v0.1.12・執行中的本體（依呼叫格式v0.0.11）：
    1.goal（v0.1.7）催的那句「goal：內容（第N次提醒）」：N是從goal set起總共的第幾次提醒，不是連續的第幾次；用過工具、連續次數歸0照催的，N照樣往上加。
        跟goal set -m M的「總共提醒滿M次」數的是同一個數；說暫停了的那一句不是提醒，不算進去。
        X agent goal 與goal的三個事件的JSON，除了連續提醒了幾次，也帶總共提醒了幾次。
    2.chat結束時（v0.1.0第4條）同時有被拒或失敗的句子（返回碼1）與停在沒問成那輪的句子（返回碼3），回3；stdout最後一行是還停著的那句的id（不一定是chat讀到的最後一句）。
    3.ctl stop（proc v0.1.3第2條）時：還在等回答的listen（chat裡等的也是）馬上回，返回碼1，stdout用英文說明agent停了（例如 agent stopped），送完收尾再停。
aos agent規範v0.1.13・執行中的本體（cwd只歸kernel與proc；取代v0.1.11）：
    agent沒有自己的cwd。X cwd、X cwd set <絕對路徑> 就是proc規範v0.1.2的cwd（proc的子指令，不在agent子領域裡）；agent是一個proc，所以收。
    起來時的cwd：kernel exec給了--cwd就用它；沒給，是本體夾（kernel v0.1.5）。不看原始碼（原始碼v0.1.5拿掉了S agent cwd）。
        被kernel再起（v0.1.9）時，cwd set換過的照接著用（v0.1.9說的「v0.1.11的cwd」就是這個proc的cwd）。
    agent自己執行的工具、hook、llm，都在它這個proc的cwd跑；交給對方執行的（.sock、.in/.out），照呼叫格式第7條用對方的cwd。
    agent自身（它的本體）靠 AOS_AGENT_SELF 找（v0.1.4），不靠cwd：工具執行的所在＝proc的cwd，agent自身＝AOS_AGENT_SELF。
    proto8的工作夾（ws、AOS_WS）不搬，用proc的cwd就好。
    kernel v0.1.5「target自己的規範可以再定沒給--cwd時用什麼」：agent不另定（那句舉的agent例子從這版起不適用）。
aos agent規範v0.1.14・執行中的本體（依呼叫格式v0.0.11、proc規範v0.1.4；started事件、before_tool的-b能改參數）：
    1.started：這隻起來時發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled）。
        每次起來都發一次：第一次起來，與每次被再起（v0.1.9：kernel的start、wake，kernel再起時的自動叫醒）。
        事件JSON：{"agent", "init": true或false}。
            true＝第一次起來，從原始碼起；false＝停掉或睡著之後被再起，接著本體裡存的東西起來（v0.1.9）。
            再起時存的東西讀不回來、只好從原始碼重來的，也算true。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：能收話之後、它起的proc叫醒之後（v0.1.10），開始做事之前。hook回頭叫它（say、emit、status…）叫得到。
            不保證是這次起來的第一個事件；不等hook跑完。
        只通知：不是before_開頭，-b掛不上。hook失敗（返回碼非0、當掉、逾時）不影響它起來；要它停，hook自己叫 "agent" 的 ctl stop。
        第一次起來時，收得到的只有原始碼預設掛的（S/agent/hooks/started/notify/，原始碼v0.1.3）；跑著時才掛上的，下一次再起才收得到（v0.1.9）。
        原始碼的一次性 agent ask（原始碼v0.1.1）不發。
        停的那一頭不另加事件：變成stopping時已經發status（v0.1.5）。
    2.before_tool的-b能改參數（不另加旗標）：
        before_tool的事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "args": 這次的參數}；前面有hook改過時多帶 "orig_args"：模型原本給的那一份。
        順序：驗inputSchema（v0.1.4，驗的是模型給的那一份）→ before_tool的-b → 執行。
        掛在before_tool的-b，看返回碼與stdout：
            非0、當掉、逾時：擋，照v0.1.5（stdout當理由，當這次呼叫的結果回給模型）。
            0，stdout是空的（只有空白也算）：放行，不改。
            0，stdout是 {"args": {...}}：放行，這次呼叫的參數整份換成它。
            0但stdout是別的（不是JSON物件、有 "args" 以外的鍵、"args" 不是物件）：放行，照進這支hook之前的參數，當成它沒改；風險由掛hook的人自己承擔。
                agent往自己的stderr印一行英文警告（照proc v0.1.4第2、5條進 X/log），例如 <時間> agent: before_tool hook <名字> printed something other than {"args": {...}}; ignored it。不告訴模型。
                自己執行的hook，stderr預設混進stdout（呼叫格式第7條）：放行時印了字、或stderr有東西，這支的改寫就不算數。要印別的東西，自己導開。
        同一個事件上好幾支-b：照ls的順序一支接一支，後一支拿到的 "args" 是前一支改過的；任何一支擋下就停，後面的不跑。
            排在前面的hook只看到它之前改過的那一份，後面的hook可以把參數改成它本來會擋的樣子。要看最後那一份，就最後掛（調順序就rm再add）。
            只通知的hook照舊：事件一發生就排進去，拿到的是改之前的。
        改過的參數，這一版不再驗inputSchema：直接交給工具，工具自己要防。
        只能換參數；工具名、id換不了。
        誰看到哪一份：
            工具：收到改過的。tool事件："args" 是改過的，有改過時多帶 "orig_args"。
            模型：不知道被改過。回給它的照工具的輸出，不加說明；history裡它那次呼叫照它原本給的。
        只有before_tool的-b看stdout。別的before_事件（before_received、before_llm）照v0.1.5：-b返回碼0時stdout不看，改不到。emit發的事件不經過before_tool。
    3.v0.1.5「能執行任意指令的工具…要擋就在before_tool掛-b的hook，由它決定放行哪些」：要看指令、改指令也在這裡（第2條）。哪支工具會跑指令、指令在參數的哪一欄，由那支hook自己認，tooldef不動。這種hook規範不管；出廠可以附一支當範例，預設不掛。
aos agent規範v0.1.15・執行中的本體（依呼叫格式v0.0.11；擱著與重跑）：
    1.呼叫llm（v0.1.3）的stdin多一欄 "round": [{"id": "m42", "text": "…"}, …]：這一輪要答的是哪幾句話（v0.1.0第3條，一輪可以好幾句）。llm用不到就不理。
    2.llm的返回碼3：收下了，還沒有答案（例如背後是人，見使用者專區規範v0.1.0）。這一輪擱著：
        回到idle，那幾句留在history，listen照樣等；不發llm_failed，改發內建事件 parked（事件JSON：{"agent", "ids": [這一輪的話的id, ...], "reason": llm的stdout}）。
        llm的3有固定意思，別的失敗不要用3：用了，那一輪就被擱著，只有ctl retry救得回。
        擱著的輪不跟之後的話併成一輪（不照v0.1.3「下次有人說話時一起送」），之後的話自己開新的一輪；只有ctl retry（第3條）才重跑它。可以同時擱著好幾輪。
        ask（沒加-k）：馬上以返回碼3結束，stdout用英文寫原因（照原樣，是llm的stdout），說明這句擱著、不會跟下一句併、之後可以 listen <id>，最後一行爲這句的id（同v0.1.3的沒問成，只是不併）。加-k照樣等到被答到或-t逾時。
        chat：印一行 (parked: <原因>)，接著讀下一句；下一句自己開新的一輪，不跟擱著的併。chat結束時最後一句停在擱著的輪，算v0.1.0第4條、v0.1.12第2條說的「停在沒問成的那輪」，返回碼3。
        v0.1.0第5條「返回碼3只用在」的清單，從這版起加上這兩處（llm回3時的ask、chat）。
        parked是內建事件名，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled、started）。
    3.X agent ctl retry [<id>]：重跑停著的輪。停著的包括擱著的（第2條），與v0.1.3沒問成的、被before_llm擋下的。
        給id：只重跑含那一句的那一輪。不給：全部，照停下的先後。
        它正在跑別的輪時，排在那一輪後面、還沒收進來的話前面；重跑的那一輪不收新的話（新的話等下一輪）。
        返回碼0表示排上了，不等做完；答案照舊用 listen <id> 拿。沒有停著的輪，或那個id不在停著的輪裡（沒有這個id、還在排隊、正在跑、已經答完）：返回碼非0，stdout用英文說明。
    4.擱著的輪算停著：v0.1.8的 ctl cancel（不給id全丟）、ctl cancel <id> 都管得到，照樣發cancelled。
    5.一輪答完時，history裡那一輪最後的assistant那則多帶 "ids": [這一輪答的話的id, ...]（好幾輪擱著、亂序答完時對得上）；llm用不到就不理。
    6.停了再起（補v0.1.9）：停著的輪跟話的id一起存進本體；再起之後，擱著的照樣擱著（不照v0.1.9併進下一輪），listen <id> 照樣接得上。沒問成、被擋的照v0.1.9。
aos agent規範v0.1.16・執行中的本體（依呼叫格式v0.0.11；發話者 --from）：
    1.say、ask、chat可加 --from <根基>：自己報這句話是誰說的，不驗。只收絕對路徑（照kernel v0.1.0那條認）。chat的 --from 套在它讀的每一句。
        say、ask的回答照舊順著這次呼叫（與之後的 listen <id>）回去，不靠from。from是讓看的人、要另外回覆（例如寄信）的人知道是誰說的。
    2.沒寫 --from 時由發起端補：發起端（發出這次 X agent say／ask／chat 呼叫的那支程式）自己的env有 AOS_AGENT_SELF、argv沒有 --from 時，補上 --from $AOS_AGENT_SELF。
        這是發起端的事：env過不了.sock（呼叫格式第7條，誰執行用誰的env），收話的agent看不到發起端的env。
        所以agent的工具（v0.1.4：env有AOS_AGENT_SELF）對別隻說話時，自動帶上它那隻agent。hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶；hook要帶，就從事件JSON的 "agent"（v0.1.5）拿、自己寫 --from。
        出廠用來發呼叫的程式照這條補；自己接.sock、沒照這條補的，收話的一方就當沒有from，不算錯。
    3.from記在：history那一則的 "from"（history ls -j、呼叫llm時history裡的那一則也帶）；received與before_received事件JSON的 "from"；v0.1.15呼叫llm時 "round" 那一項的 "from"。沒有from就沒有這一欄；llm用不到就不理。
        history ls 在角色後面多印from。

aos eca agent規範v0.1.0（另一份，專門給eca；依agent規範・執行中的本體，領域爲eca）：
    這是一隻有畫面的agent：畫面是跑在tmux裡的CLI（例如Claude Code）。
    1.open：把畫面開起來（已經開著就不重開）。stdout最後一行爲畫面的名字xxx，用 tmux attach -t xxx 接上。
        -a／--attach：開完直接接上（只有自己執行時能用）。
    2.close：關掉畫面，對話保留。正在回答時拒絕關，返回碼非0。
    3.watch：跟著看它在做什麼，這一輪答完就結束。隨時可以退出，退出不影響它。
    4.peek <指令>：馬上回那個指令的結果，不排隊、不進對話。前面的/可以省略，會自動補上：peek status 就是 peek /status。
        現有：status、usage。
        其他指令（context要問活著的畫面；compact、clear會改對話）不能peek：返回碼非0，stdout說請改用 X agent say /xxx，並列出能peek的。不會自動轉成排隊。
        要peek context之類的，以後另開新版本。

aos tooldef介面v0.1.0（承繼呼叫格式v0.0.9，加上tool的JSON Schema描述）：
    一個可以拿來當工具的函數。
    1.描述：X爲資料夾時讀 X/tooldef.json（只認這個名字，不套找檔規則）；X爲檔案時，X tooldef 的stdout就是那份json。
      內容：{"name": "...", "description": "...", "inputSchema": {JSON Schema}}
    2.呼叫：照呼叫格式，參數json走stdin；stdout爲結果（給模型看的）；返回碼0表示成功，非0表示失敗，結果照樣交給模型。
```

### 每一條是哪段定的

| 題 | 定了什麼 | 段 |
|---|---|---|
| 範圍 | v0.1.0 只管對話；其餘一版疊一版 | 第 1 段選甲 |
| 子領域 | say／ask／listen 放在 agent 子領域（`X agent say`） | 第 2 段 |
| 兩份 | agent 規範分原始碼、執行中的本體兩份 | 第 3 段 |
| 插話 | 預設照 pseudo code 順序、同一輪共用回答；`--xxx` 設定排隊（AI 取名 `--queue`） | 第 3 段 |
| 原始碼 v0.1.0 | 只管起得來 | 第 4 段選乙 |
| 原始碼 v0.1.1 | 一份定義本身就是一支工具（`S agent ask`） | 第 5 段 |
| history | 參考 proto8 `aos-agent history`；工具呼叫跳過／濃縮／完整，預設濃縮；加 append；小細節照 AI 預設 | 第 5、6、8 段 |
| 版本切法 | 執行中的本體 v0.1.1 history、v0.1.2 llm、v0.1.3 tools，「一個一個慢慢來」（第 14 段再往後挪一號） | 第 8 段 |
| llm | 一個可呼叫的東西（`llm set <路徑>`） | 第 9 段選乙 |
| llm 格式 | 自己的最小格式（role／text／calls／id） | 第 10 段選甲 |
| tools | 工具＝函數；`tools add <target>`，target 合 tooldef 介面 v0.1.0（資料夾 `X/tooldef.json`、檔案 `X tooldef`）；不要旁邊一份 `NAME.json` | 第 11 段 |
| tools 全文（現 v0.1.4） | AI 擬的整版（參數 JSON 走 stdin、撞名失敗、記路徑、驗不過不執行）「好，就是這樣」 | 第 12 段 |
| 先談執行期 | 現在談的都是執行期規範，原始碼規範之後再回來 | 第 14 段 |
| chat | 補進 v0.1.0，跟 say／listen／ask 同處：連續的 say／listen 循環，不管插話 | 第 14 段 |
| 版本重排 | v0.1.1 status／ctl（history 前一版）、v0.1.2 history＋system、v0.1.3 llm、v0.1.4 tools、v0.1.5 hook、v0.1.6 goal | 第 14 段 |
| eca agent 規範 | open／close／watch 另開一份，專門給 eca；peek 他問「應該也是eca？」，AI 推薦是，先放進去 | 第 14 段 |
| v0.1.1 | ctl 加 pause／resume／cancel，碰 kernel 的（start／wake）後續；status 第一行 idle／busy／paused／stopping，細看後續 | 第 15 段選甲 |
| hook／goal | v0.1.5 goal（挪到 hook 前）、v0.1.6 hook 只通知、v0.1.7 hook 能擋；hook 寫法與五個事件名 AI 取 | 第 16 段選甲 |
| goal | 挪回 hook 兩版之後：v0.1.5 hook 只通知、v0.1.6 hook 能擋、v0.1.7 goal；goal 基於 hook 機制做甲（自己停下來時提醒）；指令與預設 AI 擬 | 第 17 段 |
| hook 能擋 | v0.1.6 選甲：非 0 一律擋，當掉、逾時也算擋；三個事件、60 秒、擋下怎麼回 AI 取 | 第 18 段選甲 |
| goal 先放 | 「goal先放一邊，他可能要hook+tool配合」 | 第 18 段 |
| hook 合一 | 兩個 hook 版本合成 v0.1.5：add 時指定擋不擋（AI 取名 `--block`），ls 列出擋不擋；事件沒有預設 → `hook <event> add <target>`；事件是英數、底線、- 的無空白 id。goal 跟著變 v0.1.6 | 第 19 段 |
| hook 細節 | 旗標叫 `--blockable`；`hook ls` 預設只列事件與底下個數，`ls -a`／`--all` 列全部；其餘 AI 取的「都OK」；eca「晚點再來說」 | 第 20 段 |
| 短旗標 | `-b`＝`--blockable`、`-t`＝`--timeout` | 第 21 段 |
| 原始碼 v0.1.2／0.1.3 | 定義的預設用同一組名字唯讀查（`S agent llm` 等）；資料夾擺法另用一個版本（v0.1.3，骨架 AI 擬、內容未談） | 第 22 段選甲 |
| 原始碼 v0.1.3 | 擺在 `S/agent/` 底下；system 可帶任意副檔名，順序 system > system.json > system.md > system.txt > 其他（字母與數字預設排序）；.json 自動識別是否合 `{"role": …}`；這模式可套用到類似的東西。「只取一個」「不合當文字」「llm 也照」是 AI 讀法 | 第 23 段選甲 |
| 資料夾裡的 hook | `hooks/<事件>/notify/` 與 `hooks/<事件>/blockable/`，放哪個就是哪種；逾時一律預設 60 秒 | 第 24 段選甲 |
| 呼叫與靜態的分別 | 呼叫時用 `-b` 指定能不能擋；原始碼大部分是靜態的，用資料夾擺法分——「好，我覺得可以」 | 第 25 段 |
| eca v0.1.0 | open 選甲（只開畫面），stdout 最後一行是 tmux 名字 xxx；watch 隨時可退出、不影響；`peek xxxx` 自動補 `/`。骨架、領域 `eca`、close、已開不重開 AI 取；`-a`／`--attach` 第 27 段「-a也加」 | 第 26、27 段 |
| peek 其他指令 | 不能 peek 的返回碼非 0、叫人改用 say（AI 擬）「可以」；context 以後要用再開新版本 | 第 29 段 |
| goal | 選甲：子指令，是 hook＋tool 的語法糖；hook 被別處先清掉「我們不管」；細節照第 17 段 AI 擬的 | 第 29 段選甲 |
| emit | 選乙，新開一版在 goal 前：v0.1.6 emit（`X agent emit <事件>`，hook 可掛任何事件 id），goal 變 v0.1.7、成 hook＋tool＋emit 的語法糖。細節（誰能發、內建名與 before_ 不准發、只通知、沒人掛不算錯、goal 的三個事件）AI 取 | 第 31 段選乙 |
| emit 細節 | AI 取的那些「可以」 | 第 32 段 |
| ask 逾時（題單頁 B3） | 選乙：ask 加 `-t`/`--timeout S`，逾時返回碼非 0；預設先說 5 秒、隨即改 600 秒。放 v0.1.0、話照樣收著、附 id 可 listen 是 AI 取的 | 第 33、34 段 |
| ask 逾時後退回 | 選甲：逾時時還沒收進去的自動退回，已收進這一輪的退不了、附 id 可 listen；stdout 說明用英文、詳細一些（兩句寫法 AI 取） | 第 35、36 段 |
| hook 知道是誰叫的（題單頁 A2） | 選甲：hook 的事件 JSON 一定帶 `"agent": 根基`，工具不帶。絕對路徑、emit 不替它加、goal 事件帶上是 AI 取的 | 第 37 段選甲 |
| 任意指令的工具（題單頁 B4） | 選乙：規範不限，要擋就在 `before_tool` 掛 `-b` hook；之後可開新版本做 `before_shell` 這種 | 第 38 段選乙 |
| 工具說明夾帶（題單頁 B5） | 選乙：預設照 tooldef 的 description 原樣送，`tools add --desc TEXT` 讓加的人蓋掉 | 第 39 段選乙 |
| 金鑰放哪（題單頁 B1） | 選乙：規範不管；llm 用 `.sock`、金鑰只在 llm 那邊記成設計原則第 3 條；以後可能有 llm kernel 的實作規範，到時候才有甲 | 第 40 段選乙 |
| 舊範例退場（題單頁 C1） | 選甲：`proto9/experiments/iface-way2-1206/agent-running/` 整個刪掉（git 歷史還在），等原型 agent-1207 驗過再刪 | 第 41 段選甲 |
| 檢查時准做哪些呼叫（題單頁 A4） | 選乙：不規定，寫檢查的人自己小心；後續再做另一個版本的規範 | 第 42 段 |
| 舊範例退場範圍 | 選甲：整個 `proto9/experiments/iface-way2-1206/` 退場；quad-1206 的 run.sh 因此暫時跑不完，README 註明，等 quad 改時處理（第 43 段甲） | 第 42、43 段 |
| goal 維持純語法糖 | 選乙：計數記在 agent 裡，但由兩個 notify hook（done → `goal remind`、tool → `goal progress`）與 goal_done 工具（→ `goal done`）驅動；`remind`／`progress` 兩個子指令與這套接法 AI 取的；工具怎麼知道是哪隻叫的還在問 | 第 44 段選乙 |
| 工具找回 agent | 都不選，透過環境變數 `AOS_AGENT_SELF` 傳遞；寫在 v0.1.4（叫工具時 env 多這個），值是根基的絕對路徑；只給工具、不給 hook 是 AI 讀法 | 第 45 段 |
| kernel exec 怎麼起（原型的洞） | 選乙：kernel 直接執行 target、不帶 argv，env 多 `AOS_PROC_SELF=<根基>`（kernel 規範自己加的）；寫在 user-advice 的 kernel v0.1.0。絕對路徑、本體放別處＋procs/<id> 連過去、rm 只拿連結是 AI 取的 | 第 46 段選乙 |
| cancel 後的 history（原型的洞） | 選甲：這一輪寫進 history 的全部拿掉，包括觸發的那幾句 | 第 48 段選甲 |
| llm 失敗或被擋後（原型的洞） | 選甲：觸發的那幾句留在 history，這一輪停下回 idle，下次一起送；listen 一直等 | 第 49 段選甲 |
| 記路徑的指令（原型的洞） | 選乙：`llm set`、`tools add`、`hook add`、kernel `exec`／`add` 只收絕對路徑；是 unix 路徑卻相對時返回碼非 0、英文說明 | 第 50 段選乙 |
| 警告不進 stderr（原型的洞） | 選甲：agent、kernel 的指令成功時不往 stderr 印，警告寫進 status 第二行之後，失敗才印原因 | 第 51 段選甲 |
| hook 順序＋done 帶 tools（原型的洞） | 甲乙都要：done 事件 JSON 帶 `"tools"`，goal 只掛一個 done hook（`goal remind --tools K`），拿掉 `goal progress`；同一隻 agent 的 notify hook 排成一列照事件順序一個跑完才下一個，agent 本身不等。notify 也吃 `-t`／預設 60 秒、同事件照 ls 順序、`--tools` 旗標是 AI 取的 | 第 52 段 |
| hook 知道是哪個事件（原型的洞） | 選甲：叫 hook 時 env 多 `AOS_HOOK_EVENT=<事件名>`，內建與 emit 都帶 | 第 53 段選甲 |
| before_ 保留（原型的洞） | 選甲：`before_` 開頭保留給內建，掛在不存在的 `before_` 事件上返回碼非 0、英文說明並列出現有的 | 第 54 段選甲 |
| 事件名撞名、假冒（原型的洞） | 選乙：不管，goal 的事件別人也能 emit，以後撞名也不管——「這叫做feature」 | 第 55 段選乙 |
| 走 .sock 的成敗（題單篩第 2 點、原型的洞） | 選乙：返回碼不傳；agent、kernel 的指令失敗時 stdout 第一行一律 `error: <英文說明>`（自己執行時返回碼也非 0），條文裡「返回碼非 0」都同時這樣做。`error: ` 這個寫法、ask 的回答不在此限、stderr 一律不印是 AI 取的。原型的 `\0exit N` 結尾要拿掉（第 84 段重問後改掉，見下面第 84～88 段） | 第 56 段選乙 |
| 從哪一層開始找（呼叫格式第 4 條、原型的洞） | 預設甲：只往下、從淺的開始，一律不往上；可在 `.aosm` 設（「這種東西可以通用於很多領域，所以值得放在aosm」）；鍵名 `"lookup": "deep"` AI 取的。寫進 user-advice 呼叫格式第 4 條 | 第 57 段 |
| 可讀檔＝印出內容（題單篩第 5 點、原型的洞） | 選乙：呼叫格式第 4 條加「找到底碰到叫不動的普通檔，呼叫它＝印出內容，剩下的 argv 與 stdin 不理」；proc 第 2 條「不是呼叫」改成「X state 呼叫也就是印出它」；第 5 條把可讀檔算進呼叫方式 | 第 58 段選乙 |
| ctl／status 的位置（原型的洞） | 選乙，「必須各管各的」：`X agent ctl pause|resume|cancel`、`X agent status`；proc 的 `X ctl stop`、`X/state` 照舊。`X agent ctl` 沒有 stop 是 AI 讀法 | 第 59 段選乙 |
| 原型的小洞（AI 直接定） | say 等能擋的 hook、pause 等真的停住、`--` 隔開、`--desc -`、tools/ 撞名、llm 檔相對路徑從 S/agent/、起來時清掉繼承的 AOS_* 、ask 逾時碰到 hook 中、人叫 remind 在一輪中——全文在 user-advice「AI 自己加的或改的」 | 第 59 段後 |
| 隔離（題單頁 B2） | 選乙：規範不管，隔離交給執行環境 | 第 61 段選乙 |
| iface.md 過時 | 「幫我修掉。允許直接動我的原文」：`proto9/spec/iface.md` 照 12-07 呼叫格式改（派子 agent） | 第 63 段 |
| llm 壞時 ask 不乾等（原型的洞） | 預設甲（第 65 段：乙做成選項 `--keep-waiting`，旗標名 AI 取的；第 66 段配上 `-k`）：ask 碰到這一輪沒問成或被擋，馬上 `error: llm failed|blocked: <原因>`、附 id、話照留可 listen；listen 照樣一直等（第 87 段後改成返回碼 3、最後一行 id） | 第 64 段選甲 |
| 原型第四輪的小洞（AI 直接定） | 「unix 路徑」怎麼認、AOS_PROC_SELF 夾由 kernel 建＋cwd、log 不算 stderr、一次性 ask 不留、停著的話用 cancel 丟、各家 API 的窄處由各支 llm 補——全文在 user-advice「AI 自己加的或改的」 | 第 64 段後 |
| `llm.sock` 這類名字（題單篩第 6 點） | 選甲：看檔案種類，`N.sock` 真的是 socket、`N.in`／`N.out` 兩個都是 FIFO 才算呼叫；普通檔照找檔規則讀 | 第 69 段選甲 |
| tooldef.json 的名字（題單篩第 6 點後半） | 選甲：資料夾工具只認 `X/tooldef.json`，不套找檔規則 | 第 70 段選甲 |
| 介面判斷的答案（iface.md §3 第 2 條） | 選甲：stdout 第一行 `ok` 合、`error: …` 判不了、其他不合；空時自己執行看返回碼、走 `.sock` 算不合（後半第 84 段後照 v0.0.9 改成三條路都看返回碼；三態不動） | 第 71 段選甲 |
| 資料夾當介面的入口（題單篩第 1 點） | 選甲：`.aos/` 整層拿掉，先找 `A/.iface`、沒有再找 `A/.exec` | 第 72 段選甲 |
| `.aosm` 的 `description`（題單篩第 7 點） | 選甲：留著，一夾的入口說明不算零散的東西 | 第 73 段選甲 |
| 比佈局的常用詞（題單頁 A5） | 選丙：這版先陽春，常用詞以後另出一版規範 | 第 74 段選丙 |
| 檢查器驗對方的夾（題單頁 A3） | 選甲：介面那格是檢查器時跳過「檔夾要一樣」，交給檢查器判 | 第 75 段選甲 |
| 文字檔怎麼驗（題單頁 A6） | 選乙，照現況：只驗「有」，要驗內容由量的人用 `--with` 指定一支 | 第 76 段選乙 |
| 原型洞 56、58、59（題目頁第 1～3 題） | 選甲：第 4 條切法改「可以、不保證、各領域寫明」；印內容的指令豁免 `error:`；走 `.sock` 的工具／hook／llm 看第一行 `error:`（後兩題第 84 段後用不到，不是推翻：成敗看返回碼） | 第 81 段 |
| 原型洞 61、62（題目頁第 4 題） | 選甲（現況）：notify hook 照舊一隻 agent 一列 | 第 81 段 |
| 原型洞 63（題目頁第 5 題） | 改選乙：用過工具也催、連續次數歸 0；`goal set -m M` 總上限，沒設就無上限 | 第 82 段 |
| chat 碰到 llm 壞（總題目頁第 6 題、holes 頁第 7 題、洞 68） | 選乙：chat 碰到這一輪沒問成或被擋，印一行 `(llm failed: <原因>)`（被擋 `(llm blocked: …)`），接著讀下一句；下一句送出時停下那句跟著一起送、共用一個回答；`chat -k` 照樣等（同 ask）。寫進上面 v0.1.0 第 4、5 條與 v0.1.3。chat 結束的返回碼（全部答到 0、有句子被拒或失敗 1、最後一句停在沒問成的那輪 3、最後一行 id）是頁上「AI 擬定」的 | 第 91 段選乙 |
| schema-check 物件不在（總題目頁第 7 題） | 選甲：物件不在時 schema-check 回 1、stdout 一行 `<物件路徑>: missing`；介面檔不在或寫壞照舊回 2。條文在 `proto9/spec/iface.md` §11 第 2、3 條，程式 `proto9/py/schema-check` 照改；`experiments/iface-dir-1206` 的 nothing-here 回到 1 | 第 92 段選甲 |
| schema-check 的提醒（總題目頁第 8 題） | 選甲：schema-check 合時 stdout 印 `ok`；`$ref` 旁邊有 key 的提醒改寫 stdout、排在答案（第一行）之後；規範補「第一行之後的內容不影響答案」。條文在 iface.md §3 第 2 條、§10 第 2 條、§11 | 第 93 段選甲 |
| 檢查器那格的名字（總題目頁第 9 題） | 選甲（現況）：介面那格是檢查器時 target 那邊的名字仍要在，第 75 段的例外只放寬「是檔是夾」。條文在 iface.md §4.5 第 2 條 | 第 94 段選甲 |
| 檢查程式 stdout 空時（總題目頁第 10 題） | 選甲：stdout 空時返回碼 0 合、2 判不了、其他非 0 不合。條文在 iface.md §3 第 2 條；`proto9/py/iface-check`（`iface_lib.answer()`）照改 | 第 95 段選甲 |
| 一般資料夾程式當介面（總題目頁第 11 題） | 選甲（現況）：照現在，iface.md §4.4 第 5 條補一句「一般資料夾程式當介面幾乎都答不合；要當介面就放 `.iface`」 | 第 96 段選甲 |
| unix 路徑怎麼認（總題目頁第 12 題、洞 72） | 選甲：先看 `/`，以 `/` 開頭一律是 unix 路徑、而且是絕對路徑（就算含 `://`，例如 `/data/a://b`）；不以 `/` 開頭又含 `://` 的才不是 unix 路徑（收不收看各 kernel）；其他都是相對路徑。寫進 user-advice 的 kernel v0.1.0「只收絕對路徑」那條底下，agent 的 `llm set`、`tools add`、`hook add` 照同一條認（原本是 AI 定的「含 `://` 的不是 unix 路徑」，原型先看 `://`） | 第 97 段選甲 |
| 交給對方執行時返回碼傳不傳回來（error 調查第 1 題，重問第 56 段） | 選甲，加上乙的「開新版」：另開呼叫格式 v0.0.9（版號 AI 取的），只換第 6 條——交給對方執行（`.sock`、`.in/.out`）時回覆最後附收尾帶返回碼；v0.0.8 原文照留；kernel、proc、agent（原始碼、執行中的本體）、tooldef 改依 v0.0.9。第一行 `error:` 與豁免清單拿掉，成敗看返回碼、原因照樣寫 stdout；第 56 段的乙、第 81 段第 2、3 題因此用不到。kernel exec 改成一秒內回完（最後一行 id，接著收尾）、procs 換成自己的收尾、找不到 proc 回 127 是 AI 取的 | 第 84 段選甲 |
| 沒收到收尾算什麼（error 調查第 2 題） | 選甲：算失敗，發起端給非 0（取 125，AI 取的）並另起一行英文叫人去看對方的 log；沒有過渡期；格式不對當沒收尾是 AI 取的 | 第 85 段選甲 |
| 收尾的樣子（error 調查第 5 題） | 選甲：`\0exit N\n`（前面一個 NUL）；只認最後一個、N 十進位 0～255 是 AI 取的；接管線用 `aoscall` | 第 86 段選甲 |
| 收下了但沒做完（error 調查第 3 題，holes 頁第 6 題） | 選甲：agent v0.1.0 第 5 條定返回碼 3＝已收下、不要重送，最後一行是那句的 id；只用在 ask（llm 失敗或被擋、逾時退不了）與 `ctl pause -t` 逾時；pause 的 `-t` 照洞 65 寫進 v0.1.1 條文是 AI 做的；listen 退回的 id、一次性 `S agent ask` 不回 3 | 第 87 段選甲 |
| `.err`／`.log`（error 調查第 4 題） | 選甲：原因照樣寫 stdout；proc 規範加可選的 `X/log`（可讀檔；AI 放成 proc v0.1.1），沒收尾時發起端提示去看它；不加 `.err` | 第 88 段選甲 |
| goal 次數 | 連續沒進展的上限預設 10 改 3，可用 argv 調（旗標 `-n`／`--nudges N` AI 取的）；他說「或許」，先照寫 | 第 30 段 |
| kernel 收 target 的輸出（總題目頁第 13 題、洞 73） | 選甲，開 kernel 新版 v0.1.3（版號 AI 取的）：exec 時 kernel 先開好那個 proc 的 `X/log`，把 target 的 stdout、stderr 接進去；一起來就結束時，exec 的失敗說明附 log 最後幾行（最多 20 行 AI 取的）；log 的檔名、內容、誰清等 log 規範（第 89 段） | 第 99、100 段 |
| BODY 改名 | 原型的 `BODY` 改叫 PROC（規範用語照舊「執行期本體」）；本體擺哪是實作，以後有 FUSE 可以直接連到 `/proc/<PID>`，規範不綁死 | 第 100 段 |
| 本體住哪 | 「直接開K/proc/<id>，不應該是先有子領域嗎？」：exec 起的本體直接住 `X/kernel/procs/<id>`，不另開夾、不連結；add 進來的照舊是連結 | 第 101 段 |
| cancel（總題目頁第 14 題、洞 74） | 甲乙都要：`ctl cancel`（正在跑的那一輪或停著的話）發內建事件 `cancelled`，帶被丟掉的 id；`ctl cancel <id>` 只丟停著的那一句，不給 id 照舊全丟 → 執行中的本體 v0.1.8（鍵名 `"ids"`、`cancelled` 加進內建事件、emit 不能發是 AI 取的） | 第 101 段 |
| rm 碰到 exec 起的 | 選甲：拒絕、要 `rm --kill`；add 進來的照舊只拿連結；kernel v0.1.2「rm 只拿掉這個連結」從 v0.1.3 起只管 add 進來的 | 第 102 段選甲 |
| 搬移第 1 題 | 選甲：先搬 API 模型那條（建議順序第 1～4 步），eca 排第 5 步 | 第 103 段選甲 |
| 子領域包好 | 「之後實作出來後，也要去檢查一下，是否都有被子領域包好...這得納入規範」→ 第 104 段選甲：呼叫格式 v0.0.10＝v0.0.9 加第 9 條：根基頂層只放呼叫格式的（`.sock`、`.in`、`.out`、`.exec`、`.iface`、`.aosm`）與 proc 的（`state`、`log`、`src`），其他領域放 `X/<領域>/`；檢查程式 `layout-check`（AI 取，程式之後做）；kernel 自己的 log 放 `K/kernel/log`，log 規範出來後才允許 `K/log` | 第 103、104 段 |
| 停了再起（搬移第 2 題） | 選乙：停掉的 proc，`X/kernel/procs/<id>` 與裡面的留著；`ls -l` 一行 `id TAB running\|stopped\|sleeping TAB target`；`kernel start <id>` 用原本體再起；agent 接著原 history 與設定（要開始存檔）；停掉的用 `rm --kill` 刪本體 → kernel v0.1.4、執行中的本體 v0.1.9 | 第 105 段選乙 |
| 子 agent 叫哪個 kernel（搬移第 3 題） | 甲乙都要：kernel exec 給 target 多一個 env `AOS_KERNEL`＝那個 kernel 的根基（第 107 段「直接用AOS_KERNEL就好」、第 108 段「不用避開proto8。我們就是要來取代proto8的」）→ kernel v0.1.5；乙開新版：agent 本體也合 kernel 規範（三種切法），子 agent 掛在自己的 `kernel/procs/<id>`，它起的子 agent 拿到的 `AOS_KERNEL` 就是它自己 → 執行中的本體 v0.1.10；agent 停時它起的一起停（AI 推） | 第 106～108 段 |
| 三對各歸各層 | 選甲：proc 新版 v0.1.2 加可選 `ctl pause`／`ctl resume`（做完手上這一步就停、行程還在；agent 已有的照舊）；`ctl stop` 歸 proc；`start` 歸 kernel；sleep／wake 歸 kernel（kernel 停時跑著的記 sleeping、再起自動叫醒；手動 `kernel sleep <id>`、`kernel wake <id>`）；`kernel kill <id>` 之後記 stopped（AI 定）→ kernel v0.1.4 | 第 109 段選甲 |
| ws 退場（搬移第 4 題） | 「感覺ws可以退場了，就直接設置cwd就好。反正有AOS_AGENT_SELF來取得agent自己的本體」；cwd 由誰設選丙（兩個都要）：kernel `exec --cwd <絕對路徑>`（kernel v0.1.5），agent `cwd`／`cwd set`、原始碼預設 `S/agent/cwd`；第 112 段「cwd也可以納入proc介面」→ proc v0.1.2 可選 `cwd`、`cwd set`，agent 沿用（原始碼 v0.1.4、執行中的本體 v0.1.11）。起來時 `--cwd` 優先、再來原始碼預設、再沒有才是本體夾（AI 定）；工具繼承這個 cwd（第 126 段甲改掉 agent 那一半，見最後一列） | 第 110～112 段 |
| `$AOS_HOME`（搬移第 5 題） | 選甲：照 apt 裝完的樣子——`bin/`（人會打的指令，含 schema-check、iface-check 這類檢查器）、`lib/`、`src/`（出廠原始碼，例如 `src/kernel`、`src/agent`）、`tool/`（出廠工具包 `tool/<包>/<工具>/`）、`iface/`、`doc/`；執行中的不放 `$AOS_HOME`（例如 `~/.aos/`）；packs 名字退場 → user-advice「aos安裝佈局（$AOS_HOME）v0.1.0」（名字 AI 取的）；`$AOS_HOME/tool/schema-check` 改成 `$AOS_HOME/bin/schema-check`（spec、`proto9/py` 跟著改） | 第 112、113 段選甲 |
| 信（搬移第 6 題） | 另開 `mail` 領域；使用者專區「我要回家想想」，以後另出一版規範（使用者如何喬裝打扮混入 agent 群中），過渡期 proto8 `aos-user` 照用 | 第 114 段 |
| 計時（搬移第 7 題） | 選甲：`timer` 領域；`mail` 與 `timer` 都是 agent 的子領域；agent 自己開一隻 timer proc，不登記在 kernel，算 agent 自身的一部分。mail、timer 只記定位，條文照搬移順序第 6、7 步再設計 | 第 115 段選甲 |
| 包裝要拆收尾（洞 77） | 選甲：自己執行、裡面又接 `.sock` 的包裝（工具、hook、llm 的小殼）要把收尾拿掉、用 N 當自己的返回碼（原型 `aoscall` 就是這樣）→ 呼叫格式 v0.0.11 第 6 條（版號 AI 取的；`.in/.out` 也算、包裝沒收尾也給 125 是 AI 補的） | 第 116 段第 1 題甲 |
| goal 第 N 次（洞 79） | 選甲：「第N次提醒」是從 goal set 起總共的第幾次，不是連續的；跟 `-m M` 數同一個數 → 上面執行中的本體 v0.1.12 第 1 條（說暫停那句不算、`X agent goal` 也帶總共次數是 AI 取的） | 第 116 段第 2 題甲 |
| `X state`、`X log` 跟讀檔相同（洞 81） | 選甲：有 `.sock`／`.exec` 的 proc 自己也收 `state`、`log` 兩個呼叫，內容跟讀 `X/state`、`X/log` 一樣 → proc v0.1.3 第 1 條（`.in/.out`、`status` 也算，沒有 `X/log` 時返回碼非 0 是 AI 補的） | 第 116 段第 3 題甲 |
| 停下時手上的呼叫（洞 82） | 選乙：`ctl stop` 時 proc 先回完手上的呼叫再停（還在等的 listen 回 `agent stopped`、返回碼 1、帶收尾）；kernel kill 先讓它自己停、給足時間才 SIGKILL，5 秒是 AI 定的 → proc v0.1.3 第 2 條、kernel v0.1.6、上面 v0.1.12 第 3 條 | 第 116 段第 4 題乙 |
| 題目上 AI 擬定的 4 條（洞 75、76、78、80） | 沒有異議，照定：75 邊收邊印只扣最後一個 NUL 起（實作，不進條文；user-advice 那句改寫）；76 返回碼照舊、英文寫出是誰（v0.0.11 第 6 條）；78 chat 1 與 3 同時有時回 3（上面 v0.1.12 第 2 條）；80 根基本身是 sock 檔時不硬寫 log 路徑（v0.0.11 第 6 條） | 第 116 段 |
| agent 不另設 cwd（原型洞 84） | 第 125 段「我覺得只需要kernel,proc有cwd就好了，agent不需要...還是需要？畢竟agent這塊最主要的目標就是分為tool執行的所在、agent自身，還有兩者的關聯聯繫。」選甲：cwd 只有 kernel（`exec --cwd`）與 proc（`cwd`／`cwd set`）有；拿掉原始碼預設 `S/agent/cwd` 與 `S agent cwd`（上面原始碼 v0.1.5）；agent 是 proc 所以照收 `cwd`／`cwd set`；條文補「agent 自己執行的工具、hook、llm 在 proc 的 cwd 跑，agent 自身靠 `AOS_AGENT_SELF`」（上面執行中的本體 v0.1.13，取代 v0.1.11）；起來時 `--cwd`、沒給是本體夾；洞 84 跟著沒了。版號與切法是 AI 取的 | 第 125、126 段選甲 |
| 不加 before_shell 事件 | 「這可能是一個before_tool事件，然後我們寫個程式，用於攔截指定的shell工具」：不加新事件，在 `before_tool` 掛一支 `-b` 的攔截程式。第 146 段答完後條文在上面執行中的本體 v0.1.14（[before_shell調查-1207](before_shell調查-1207/README.md)） | 第 136 段 |
| 改寫併進 `-b` 的 stdout | 第 137 段提「stdout結果…需要包含"呼叫失敗"，"修改過的工具呼叫"等」；第 138 段「1.併。2.好。」：不另開 `-r`，返回碼非 0＋文字＝擋、0＋空＝放行、0＋`{"args": {...}}`＝放行並改參數；重擬 before_shell 與 hook補事件兩份。好幾支照 ls 順序串接是 AI 擬的（第 146 段「都按推薦」照收）；「跑完有改過再驗一次」也是 AI 擬的，第 146 段改成這一版不驗。條文在上面執行中的本體 v0.1.14 第 2 條（[hook補事件調查-1207](hook補事件調查-1207/README.md)） | 第 137、138 段 |
| 參數被改要不要讓模型知道 | 「不用讓模型知道。」：結果前面不加說明 → v0.1.14 第 2 條；history 裡照模型原本給的是 AI 讀法 | 第 139 段 |
| 攔截程式的對照表放哪 | 選乙：只放攔截程式，tooldef 完全不動（不加 `"shell"` 鍵） | 第 140 段選乙 |
| 攔截程式算規範還是範例（before_shell 第 1 題） | 選甲：只當範例，出廠附一支（例如 `shell-guard`）、預設不掛，不寫進規範；規範只在 v0.1.14 第 3 條留一句指路 | 第 146 段「都按推薦」 |
| stdout 寫壞（hook補事件第 3 題） | **不是推薦**：「stdout寫壞的話就放行，風險自己承擔」→ 放行，照進這支 hook 之前的參數跑（v0.1.14 第 2 條）。往 `X/log` 記一行英文警告、不告訴模型是 AI 取的 | 第 146 段 |
| 改過的參數再驗 inputSchema（hook補事件第 4 題） | **不是原選項**：「我會希望可選...但這塊以後再做吧」→ 這一版不驗（AI 讀法），「再驗、做成可選」以後另出一版 | 第 146 段 |
| 改寫能用在哪些事件（hook補事件第 5 題） | 選甲：只有 before_tool；「以後有需要再做別的」 | 第 146 段 |
| 守門的 hook 看到改之前的（hook補事件第 6 題） | 選甲：不管，要看最後版本就最後掛；v0.1.14 第 2 條寫一句提醒 | 第 146 段「都按推薦」 |
| started 什麼時候發（hook補事件第 1 題） | 選甲：每次起來都發；鍵名從 `restored` 改成 `init`（「restored改init」）→ v0.1.14 第 1 條。`true`＝第一次起來、`false`＝停掉或睡著之後再起是 AI 讀法 | 第 147 段選甲 |
| started 的 hook 失敗（hook補事件第 2 題） | 選甲：只通知，失敗不影響起來；要它停的 hook 自己叫 `ctl stop` → v0.1.14 第 1 條。這改掉 proto8 11-20、11-21 定的「after_start 失敗就起不來」 | 第 147 段選甲 |
| log 不另出規範 | 「把X/log納入新一版的proc規範中，歸類爲proc子領域的東西」：併進 user-advice 的 proc v0.1.4（版號 AI 取的）；`X/log` 照舊在根基頂層 | 第 141 段 |
| log 套找檔規則 | 「這是文字檔，所以可以適用於先前那個system.txt那套」：名字可帶任意副檔名、只取一個，順序 `log > log.json > log.md > log.txt > 其他` → proc v0.1.4 第 1 條。只借名字與順序、`log.jsonl` 也算、開檔的一律開沒副檔名的是 AI 讀法 | 第 141、142 段 |
| log 的字從哪來（log 第 1 題） | 選甲：只來自常駐行程的 stdout、stderr，由起它的那一方接好；proc 要記就往 stderr 印，不另外開檔 → proc v0.1.4 第 2、3 條。看 `AOS_PROC_SELF` 分辨有沒有人接好、0600、附加方式是 AI 取的；「指令一律不往 stderr 印」管的是回覆、不衝突是 AI 讀法 | 第 142 段選甲 |
| 子領域的 log（log 第 2 題） | 答「不管」（不是原選項）：規範不管，只給建議——建議全往 `X/log` 寫，有特殊需求才放 `X/logs/`（`agent.log`、`kernel.log`、`agent/tools.log`），或自己另外放 → proc v0.1.4 第 8 條；草擬「不准放叫 log、logs、*.log」整條拿掉。`X/logs/` 由子領域自己清、kernel 不碰、`X log` 只印 `X/log` 是 main 在第 144 段前講的讀法 | 第 143、144 段 |
| kernel 自己的 log（log 第 3 題） | 選甲：放 `K/log`，kernel 往 stderr 印；`K/kernel/log` 退場；agent 同時是 kernel 時只有一份、kernel 的行首寫 `kernel:` → kernel v0.1.7 第 2 條（版號 AI 取的） | 第 144 段選甲 |
| 格式、上限（log 第 4、5 題） | 「都按照推薦」：自由文字、英文、不分等級，aos 的行寫 `時間 領域: 一句話`（UTC）；每次起之前修剪（超過 1 MiB 留最後 64 KiB，數字 AI 取的）、寫分隔行 → proc v0.1.4 第 4、5 條、kernel v0.1.7 第 1 條 | 第 145 段 |
| `X log` 怎麼讀（log 第 6 題） | 改（不是原選項）：「X log只印最後20行或最多1kb」→ proc v0.1.4 第 7 條，蓋過 v0.1.1、v0.1.3 的「印出整份」。讀法「取最後 20 行，超過 1 KB 只留最後 1 KB、從整行開始」與純檔的 proc 照呼叫格式第 4 條印整份，是 AI 讀法 | 第 145 段 |
| 程式不准靠 log（log 第 7 題） | 「程式不准靠log這塊我們不管」：整條不寫、測試也不管；一起來就死附最後幾行、沒收尾時請人看 log 是既有功能，照舊。草擬第 6 條（不放進 log 的）留成規定、第 7 條（log 不是正本）改成建議 | 第 145 段 |
| 使用者專區第一版的範圍（第 1、4、5、6 題） | 「使用者專區這塊我們就先擬定"使用者喬裝成普通agent"爲第一版」：寫成 user-advice 的「使用者專區規範 v0.1.0」（版號、擺在安裝佈局後面是 AI 取的）。「關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的」：公告與不在、授權與驗證、決策單（草擬第 4、5、6 題）留到以後的版本，草擬擬稿裡這幾段整段拿掉 | 第 150 段 |
| 喬裝的形狀（第 1 題） | 選甲換腦：人穿一隻普通 agent（U），U 的 llm 指到 B；「我們只要實作一個符合llm界面的，由人類在背後回應的界面就好囉」；agent 不用知道、不用為人改 | 第 125、151 段 |
| 能不能穿現成的 agent（第 7 題） | 選甲：「我是希望可以穿到任何一隻閒着的agent身上」，靠 `X agent llm set`，B 記下原本的 llm、脫下還回去 → 專區 v0.1.0 第 1 條。「閒著」＝status 第一行 idle 是 AI 讀法。「不管是執行中替換，還是停下來替換都可以」：跑著時換是 v0.1.3 既有；停著時換現行條文做不到，還沒問（見下面「還沒談的」） | 第 151 段 |
| 你還沒答時那一輪（第 2 題） | 第 148 段先提「使用者專區的say，其底層實現是寄信」（馬上回「對方已收到，請注意信件」）；第 153 段「兩種合起來，主體用擱著」，**後者蓋過前者**：選甲擱著 → 上面執行中的本體 v0.1.15（llm 返回碼 3、`parked`、`ctl retry`、`round`、`ids`；版號與名字 AI 取的，草擬佔位 v0.1.12 不用）、專區 v0.1.0 第 2、3 條。`retry` 是第 15 段延後的那項 | 第 148、153 段 |
| 答案出來沒人聽要不要寄信 | 「這塊我認爲是可選項，人家自己沒耐心不想聽那是他的事，我們要不要寄信就隨意」：規範不要求，專區 v0.1.0 第 3 條末只寫「B 可以另外通知（可選）」；mail 草擬的 `--answer-to` 不採用 | 第 153 段 |
| `--from`（第 3 題） | 選乙＋「--from沒寫的話，就預設填入AOS_AGENT_SELF」；第 151、152 段重想過（「--from感覺是給mail用的...」「我想要第一條路，但是又覺得第二條路也可以選」），第 154 段「可以，就這樣定。」：可寫可不寫、自報不驗；沒寫由發起端用自己 env 的 `AOS_AGENT_SELF` 補 → 上面執行中的本體 v0.1.16（「發起端補」的寫法 main 取的；hook 沒有 `AOS_AGENT_SELF` 要自己帶、chat 每句都套是 AI 取的） | 第 149～152、154 段 |
| 沒寫來源就提醒改寄信 | 第 152 段提；第 153 段「我想不到不使用hook實作please send a mail instead的方法」：不進規範，要的人自己在 before_received 掛 `-b` 的 hook；範例只放在 [使用者專區調查-1207](使用者專區調查-1207/README.md)，不進原型 | 第 152～154 段 |
| `tools call` 的返回碼（tools call 第 1 題） | 選甲：「好，就用甲。」0＝工具跑了且成功、4＝工具跑了但失敗、其他非 0＝工具沒跑 → 執行中的本體 v0.1.17 第 2 條；v0.1.0 第 5 條從這版起多一句、「其他非0」指 3、4 以外。被 hook 擋算非 0（main 說了要照 proto8「擋下不算錯」請說一聲，他沒另外說）；數字 4 是 AI 取的 | 第 156 段選甲 |
| `tools call` 給誰用 | 「他除了測試，還有給eca使用之外，感覺就沒啥用了。你說給人類用？人類會自己用shell下argv...」：主要給測試與 eca 用，人類自己用 shell 下 argv。背景認知，不改條文 | 第 156 段 |
| paused 時外面叫工具（tools call 第 2 題） | 選甲：照叫 → v0.1.17 第 3 條 | 第 157 段「都按推薦」 |
| 外面叫的記不記進 history（tools call 第 3 題） | 選甲：不記，只發 tool 事件 → v0.1.17 第 3 條 | 第 157 段「都按推薦」 |
| hook 分不分得出誰叫的（tools call 第 4 題） | 第 157 段「都按推薦」（甲：多 `"via"`），**第 158 段改掉**：「其實via這東西不需要」→ 事件 JSON 不加 `"via"`，模型叫的與外面叫的事件一樣。before_tool、tool 的其他欄位（`name`、`args`、`id`，tool 再多 `ok`、`exit`、`result`）照樣寫進 v0.1.17 第 6 條、外面叫的 id 照樣由 agent 自己編，是調度者的讀法（當面確認） | 第 157、158 段 |
| `tools call` 不等 agent 閒 | 擬稿「不問，但要讓你知道的」：main 當面講過，他沒反對 → v0.1.17 第 3 條 | main 講 tools call 時（第 156～157 段） |
| llm kernel 的定位 | 第 158 段後半：現有的 kernel 規範全名應該叫 aos proc kernel（proc 領域下的 kernel）；llm kernel 是 llm 領域下的 kernel；通用的 kernel 管資源和排程；llm kernel 是端點前的降壓器。這次只記原話，llm kernel 草擬還在談 | 第 158 段 |
| llm kernel 是什麼（llm kernel 第 1 題） | 選甲，定位照第 158 段重寫：llm 領域的 kernel、管資源和排程、端點前的降壓器；一隻 proc 擋在前面、背後接真正的端點 → user-advice 新開的 llm kernel 規範 v0.1.0 開頭（版號 AI 取的）。「管的不是 proc，所以沒有 exec、kill、ls」裡「kernel 規範管的是 proc」是調度者的讀法。「全名寫進 kernel 規範」他沒答，kernel 規範不動 | 第 158 段後半、第 159 段「都按推薦」 |
| 上限、重試（llm kernel 邊緣一、二） | 上限只管同時幾個在送；「邊緣二這塊，重試確實該agent這邊處理。」：L 不自己重試，上游說太快了也直接回 1 → v0.1.0 第 4、5 條。agent 現行條文沒有自動重試，還沒問 | 第 159 段 |
| 問模型怎麼叫（llm kernel 第 2 題） | **不是原選項**：「L llm call aaa，這個aaa就是某個preset…接在preset後面，沒設preset的話要設--model」→ `L llm call <preset> [旗標…]`／`L llm call --model <模型> [旗標…]`，沒有預設模型 → v0.1.0 第 2、3 條。`--model` 是 L 登記過的模型名（邊緣 a）；規範定幾個常用旗標、其他由實作加、不認得的算叫法不對（邊緣 b）；「一些常用的也補上吧，啥top k的。--reason改成--effort。」：`--temperature`、`--top-p`、`--top-k`、`--max-tokens`、`--effort`（`--top-p`、`--max-tokens` 與值的寫法 AI 取的） | 第 160、161 段 |
| 做到哪、順序（llm kernel 第 3 題、邊緣 e） | 選甲全做；順序重排成 定位＋名單＋preset＋call＋排隊＋返回碼 → 金鑰 → 記帳 → hook → v0.1.0～v0.1.3 | 第 160、161 段 |
| 排隊（llm kernel 第 4 題） | 選甲：先來先送、不分先後 → v0.1.0 第 4 條 | 第 160 段「都按推薦」 |
| 誰在叫（llm kernel 第 5 題） | 選甲：`--from` 自報、不驗、可不寫，沒寫記 `-`；agent 叫 llm 沒人補，寫在 `llm set` 那行 → v0.1.0 第 3 條。「--from這塊感覺可以拉抬到通用函數規範那邊...初步想法啦，先幫我記起來」：只記成想法，「通用函數規範」＝呼叫格式那一層是調度者的讀法 | 第 160 段 |
| 額度（llm kernel 第 6 題） | **不照推薦**：「額度這塊先只記不擋，啊對，可以加上hook機制，要擋的話自己設」→ 只記帳（v0.1.2，`budget` 整套拿掉）；hook 照 agent 那套（邊緣 c）：`before_call` 一個事件、進隊伍前問、JSON 不帶對話內容、非 0 就擋 → v0.1.3。L 的 hook 只擋不改參數是 AI 讀法 | 第 160、161 段 |
| 返回碼（llm kernel 第 7 題、邊緣 d） | 選甲，調整：0／1／2，被 hook 擋下專用 **5**（數字 AI 取的，不用 3、4）；3 L 自己不用、後面回 3 原樣轉 → v0.1.0 第 5 條、v0.1.3 第 3 條 | 第 160、161 段 |
| llm 回覆多帶的鍵 | 「都按推薦」蓋到：執行中的本體 v0.1.18（版號 AI 取的）只寫「可以多帶 `usage`、不認得的不理」；要不要記用量、發事件留給「用量與 compact」那份 | 第 160 段 |
| 停著的 agent 換腦（使用者專區寫條文時碰到的） | 選甲：規範不加。專區 v0.1.0「U叫不動（不是agent、停著）…返回碼非0」就是定案，不改字；要穿停著的，先 `kernel start` 起來再 `llm set`（`body add`）。第 151 段「停下來替換」那半這樣答掉 | 第 162 段「都按推薦」 |
| tools call 外面叫的 id 撞號 | 選乙，「條文這塊改成：建議避開」：agent 替外面叫的編 id 時，建議避開正在跑的工具呼叫的 id，不是一定 → 執行中的本體 v0.1.19 第 6 條（版號 AI 取的）；v0.1.17 第 6 條照舊。這裡的乙就是 tools call 定案 05 第六節的丙 | 第 162 段 |
| tools call 收不收 `--from` | 照推薦：這版不收；等「--from 拉到通用那一層」想清楚再一起定 | 第 162 段「都按推薦」 |
| 到點能叫什麼（timer 第 1 題） | 選甲：任何呼叫（`-- <根基> [argv…]`，add 時的 stdin 存下每次交過去）；到點那一下不經過 before_tool → user-advice 新開的「agent規範v0.1.0・timer」第 2、4 條（版號 AI 取的）。要攔的 `before_timer_exec`：「有需要的話再去提供before_timer_exec就好，以後再說」，這版不做 | 第 163 段「甲」、第 164 段 |
| 錯過的（timer 第 2 題） | 選甲＋「錯過了要不要補，我希望能有選項」：預設補一次、錯過幾次都一次、之後回到原本的格子；`timer add --missed skip` 不補 → timer 第 2、3、5 條。選項掛在每個 timer、add 時給、兩個值是調度者的讀法；旗標名 AI 取的；只叫一次的不看 `--missed`（照草擬「不補」選項的字面）是 AI 取的、還沒問 | 第 164 段 |
| timer proc 對外算什麼（timer 第 3 題） | 選甲：agent 的一部分、不是根基，外面一律經 agent → timer 第 1 條、執行中的本體 v0.1.19 | 第 164 段「這四題都按推薦」 |
| cron（timer 第 4 題） | 選甲：這版不收，只有 `--every`、`--after`、`--at` → timer 第 2 條 | 第 164 段 |
| 叫失敗了誰知道（timer 第 5 題） | 選乙：不重試；記下上次返回碼、log 一行，再用 emit 發 `timer_failed` → timer 第 3、6、7 條 | 第 164 段 |
| kernel 的 timer | 「kernel可以有timer，但等有需要的時候再去弄，添入下一版規範中」：這版不寫條文，記成下一版 kernel 規範要加的 | 第 164 段 |
| 檢查程式合不合呼叫格式、先定規範 | 「這個檢查程式有符合通用函數呼叫規範嗎？我希望有」；iface-check 只是實作，先定規範：另開「介面檢查程式規範」，第一版維護一張表、表怎麼存不管，從外面看得到哪些指令算唯讀、對哪些物件或領域做什麼。「通用函數呼叫規範」＝呼叫格式那一層是調度者的讀法。只記決定，條文另有人重擬（`檢查時呼叫調查-1207/06-照新方向重擬.md`），還沒進 UA | 第 165 段 |
| 介面檢查程式規範的四個邊緣 | 照推薦：表是承諾；「唯讀」的三句定義留在規範；外來的介面檔不在保證內；「等太久算判不了」「動手的叫測試」留在規範、「先看檔才叫」是表的內容、iface-who／layout-check 搬家／六份介面檔這版不進。補充：不直接露出表，用類似增刪查改的方式看規則（例如 `readonly ls`） | 第 166 段「都按推薦」 |
| 介面檢查程式規範的三個邊緣 | 照推薦：每種規則 `ls` 一定要有、`add`／`rm` 可以不支援；加錯了規範不擋、誰加誰負責；第一版兩種規則 readonly 與認物件 | 第 167 段「都按推薦」 |
| agent 的重試（llm kernel 留下的第 1 題） | 選乙：不加自動重試；`llm_failed` 事件 JSON 多帶 `"exit"`（鍵名 AI 取的），分得出 1／2／5；要重試的掛 hook 叫 `ctl retry` → 執行中的本體 v0.1.20 第 1 條（版號 AI 取的） | 第 168 段「1.按推薦」 |
| hook 不見了、叫不動（llm kernel 留下的第 3 題） | 選乙（**不照推薦**）：放行，往 log 記一行英文警告；agent 與 llm kernel 一樣 → 執行中的本體 v0.1.20 第 2 條、llm kernel v0.1.4。「當掉、逾時算擋」不變；叫不起來與跑了沒好好結束的界線是 AI 讀法。L 的 hook 字序這次沒問 | 第 168 段「2.放行。」 |
| 比佈局的詞寫在哪（比佈局第 1 題） | 選乙，寫法第 170 段改成：`.aosm` 寫一個指向 iface 領域 meta 的路徑、規則寫在 meta 裡 → UA 新寫的「介面通用規範 v0.2」第 5 條（版號 AI 取的）。`"meta": {"iface": "<路徑>"}` 的寫法、路徑怎麼算、meta 是 JSON 檔收在 `"layout"` 是 AI 取的；meta 在同一層時不算成員是調度者的讀法（當面確認） | 第 169 段「1.乙」、第 170 段② |
| 可有可無（比佈局第 2 題） | **不是原選項**：「甲乙都可，額外添加一個all_required」，第 170 段改名「那還是叫all_optional吧，默認就是false」：`"optional"`、`"required"` 兩張名單＋`"all_optional"`（不寫＝false，沒點名的都必須有）→ v0.2 第 5 條 a | 第 169、170 段 |
| 每個成員都合、要叫得動（比佈局第 3、4 題） | 甲、甲：`"others"` 只管沒被點到的；`"callable"` 只看不叫 → v0.2 第 5 條 b、c | 第 169 段「剩下都用推薦」 |
| `.sock` 要收拾乾淨 | 「4.所以通用呼叫那邊要說一下，.sock記得要收拾乾淨」；被硬殺的選甲由管它的 kernel 收 → 呼叫格式 v0.0.12 第 3 條、kernel v0.1.8（版號與細節 AI 取的） | 第 169 段、第 170 段③ |
| layout-check（比佈局第 5 題） | main 改推薦「先放著，這版只定詞」，「好，先放着」：layout-check 不動、`iface/root/` 不寫；iface-ls、schema-check 的句子不進條文（程式的事） | 第 169 段 |
| timer 留下的兩題 | 都照現行寫法，timer v0.1.0 不改字：`--missed skip` 對只叫一次的不生效；到點叫的回 3 算失敗、發 `timer_failed` | 第 171 段「都按推薦」 |
| 介面檢查程式規範（重擬稿 3 題＋`rules`） | 照推薦：①`check` 給種類名、絕對路徑＝拿別人的介面來判；②proc、kernel、原始碼各開一小版「不認得的呼叫不做事」，分開進 → proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6；③介面入口這版不收 `.sock`；`rules` 留著 → UA 新開的「介面檢查程式規範 v0.1.0～v0.1.2」（照 [06](檢查時呼叫調查-1207/06-照新方向重擬.md)；版號 AI 取的） | 第 173 段「都按推薦，rules留著」 |
| 介面檢查程式的 timeout | 「我希望可以設置，預設3秒」→ v0.1.0 第 3、4 條：一次 `check` 合計最多 T 秒、預設 3 秒；`check -t S` 只管這一次；`C iface timeout [S]` 看與改預設值。「合計」與 `timeout` 子指令是 AI 的讀法（第 174 段 main 問了、他沒回，調度者當面說先照推薦寫，他沒反對）；`rules` 不列 `timeout` 是 AI 取的 | 第 173、174 段 |
| 兩個 pause | 「agent ctl pause和proc ctl pause是不同的東西，不要混爲一談」；agent 上的 `X ctl pause` 照推薦：這版不做、叫了回 2 → 執行中的本體 v0.1.21（版號 AI 取的）。proc v0.1.2 第 1 條不改；`X/state` 不因 `agent ctl pause` 改是 AI 讀法 | 第 174 段、第 175 段「1按推薦」 |
| 複合領域盟約寫多大 | 「先寫一份idea草稿就好，不急着定」：想法草稿、不進條文；擬稿盟約一 b、c、e 與 proc v0.1.5【擬】不成立。「timeout的時間差確實是問題」＝洞 92 停的時間差（調度者的讀法），另開 fable 想（同夾 06） | 第 174 段 |
| agent 叫工具時的 `AOS_KERNEL` | 「我們沒有規定要不要給AOS_KERNEL吧，這個我們就不管了」：規範不管 | 第 175 段 |
| 依格式自動配檢查程式 | 選乙：想法草稿、不進條文；以後改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta，是調度者的想法、他沒選 | 第 176 段「乙」 |
| 比佈局留下的 4 題 | 四題都是現在的寫法，條文不用改：`.aosm` 寫 `"meta": {"iface": …}`（不平放）；meta 在同一層時不算成員（原是調度者的讀法，這次定了）；對方同名的檔照一般成員判；kernel 自己被硬殺、再起時先不掃，等 [複合領域盟約調查-1207/06](複合領域盟約調查-1207/06-停的時間差.md)（停的時間差、硬殺之後誰收孤兒）講給他聽時一起定。告知的 AI 讀法（hook 叫不起來只算不在、不能執行、連不上）他沒反對 | 第 177 段「都按推薦」 |
| compact | 做成 agent 的指令 `X agent compact [-k K] [指示]`，跟 goal 同一類的語法糖（ctl pause＋問自己的 llm＋history summarize＋ctl resume＋emit）；開新版 → 執行中的本體 v0.1.22（版號 AI 取的）。純語法糖組不出來的幾處照實寫、標 AI 的讀法（定案見 [用量與compact調查-1207/06](用量與compact調查-1207/06-第178到179段定案.md)） | 第 178 段「1.甲，但這要放在跟goal同個版本」、第 179 段「1.那還是開新版吧」 |
| 自動壓 | 選乙：規範不做 `compact auto`，要的人自己掛 hook 或用 timer 叫 `X agent compact`；出廠附一支掛在 `llm` 事件上的 hook 腳本當語法糖（不是條文，門檻與防重複是實作）→ v0.1.22 第 8 條一句 | 第 178 段「2.乙，但提供腳本做語法糖」 |
| 用量 | 選甲：agent 自己數，`X agent tokens` 印最近一次與累計、停了再起接著算；這版只做這些 → 執行中的本體 v0.1.23（版號 AI 取的） | 第 178 段「3.甲，後續有需要再擴充更多功能」 |
| 用量與 compact 的五個細節 | 4 原文**不留**（`compacted/` 不做）；5 摘要用 agent 自己的 llm；6 agent 不逐筆記帳，`llm` 事件帶 `sec`、`usage`，`tool`、`llm_failed` 多帶 `sec`；7 送給 llm 的**不帶** `"compact": true`、使用者專區不補句（人當腦時會開一題，寫成提醒；agent 自己的事件帶 `"compact": true` 是 AI 取的）；8 in 含不含快取**不規定**、llm kernel 不補句 | 第 179 段「4.不留。7.不帶。8.不規定，各家自己處理。剩下按推薦」 |
| mail 兩個大題 | 大題一**甲**（不照推薦）：寄件人直接寫檔進 `R/agent/mail/new/`，信箱夾名、檔名、格式寫進規範，跑著的定時去看；大題二**丙**（不照推薦）：預設讀完就沒、`--keep` 才留、不做 `--open`，三個毛病自己用 `--keep` 處理。條文待細節題問完 | 第 180 段「1.甲。2.丙，那三個毛病要自己用--keep處理。」 |
| mail 7 個細節 | 寫成「agent規範v0.1.0・mail」、由執行中的本體 v0.1.24 接上（版號 AI 取的），照第 180 段甲重擬（寄件人直接寫檔進 `R/agent/mail/new/`，`put`、`.exec` 拿掉）：1 `show --keep`、`send --keep`，不做 `ls --open`；2 `new_mail` 事件＋出廠預設 hook `mail_notify` 對自己 say 一行；3「先不管它」：條文不提人的那副身體；4 status 只收六種；5 壞檔直接刪（記 log 警告是 AI 的讀法）；6 寄件人一律信箱主人，寄件人、收件人都必須符合 agent 規範・執行中的本體（收件人不驗是 AI 的讀法）；7 不寫「答案晚到建議寄信」。照甲非定不可、原話沒講到的（`tmp/` 再改名、檔名、每秒看一次、何時建夾）寫成【擬】，定案見 [mail調查-1207/06](mail調查-1207/06-第180到181段定案.md) | 第 181 段「都按你的推薦。不過3.…先不管它吧…5.直接刪。6.對，先這樣，但規定必須是一個符合agent執行期規範的物件。」 |
| 停的時間差兩題 | 都不進條文（[複合領域盟約調查-1207/06](複合領域盟約調查-1207/06-停的時間差.md) 開頭）：第 1 題**乙**（不照推薦）——proc 被硬殺時它起的 kernel 不一併收，要的自己用 cgroup；第 2 題時間先不管。調度者的讀法（他沒反對）：`after_stop` hook 記成想法（只能掛在 kernel 上、kernel 還沒有 hook 機制），跟 kernel 的 timer 一起列下一版 kernel 規範候選；收尾同時做、agent 收尾 2 秒兩個小修一起不做；kernel 被硬殺再起時不掃 `.sock` | 第 182 段「1.乙。要的話自己建議用cgroup處理，倒是可以用一個after_stop的hook做一些處理。2.這塊關於時間的我還需要沉澱思考，先不管」 |
| eca 怎麼定位 | eca 規範**承繼** agent 規範：agent 規範每一條在 eca 上照字面、不換讀法（照字面是調度者的讀法），agent 系列不開新版；eca 規範只加自己的（邊緣狀況、open／close 這類用法）。05 的原大題 1、大題 2、細節 5（eca 上的 compact，照 v0.1.22 字面）因此答掉 | 第 188 段「eca也是一個規範，他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法。重新想想」 |
| eca 第一版 | 純粹把 CLI 當 llm 接口 → **eca agent規範v0.1.1**（版號 AI 取的）：eca 的 llm 是一支 CLI 轉接、照 v0.1.3 被叫、交給 CLI 做完才回、回覆不帶 calls、aos 工具經 tools call；畫面裡跑的就是這支 CLI、同一個對話、畫面關著也照樣答；三樣邊緣**都不管**（不照推薦）：人在畫面上打的不算一輪、CLI 自己的工具不經 agent（要擋用 CLI 自己的 hook）、CLI 動了它的對話 history 不跟著改，以後有需要另開規範。條文裡哪幾句是讀法、05 擬稿哪些沒進條文，定案見 [eca調查-1207/06](eca調查-1207/06-第188到189段定案.md) | 第 189 段「1.我自己在畫面上打的，目前是管不著的…2.不管，要擋用自己的hook…3.不管，同樣，有需要的話另開規範…簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」 |
| mail 投遞改丙 | 第 180 段大題一從**甲改成丙**：寄一封信＝對收件人叫 `R agent mail put`（信走 stdin，返回碼表示收沒收下），對方停著、睡著時照呼叫格式第 4 條落到對方自己擺的 `R/agent/mail/.exec`，由叫的人自己執行、把信放好，等起來才編號、發事件；信怎麼存是收件人的實作。開 **agent規範v0.1.1・mail**、執行中的本體 **v0.1.25**，v0.1.0、v0.1.24 不動（第 2 題他沒答，main 照推薦走、他沒反對）；第 180 段大題二與第 181 段的決定都照留；06 的【擬】N1～N4 不用問了；第 5 小題維持現狀（`send --re` 要那封還在）。壞信 put 當場拒收、「直接刪」只剩放進信箱後讀不懂的，是 AI 的讀法。定案見 [mail調查-1207/07](mail調查-1207/07-第190到191段改丙.md) | 第 190 段「等等，寄信這塊原來是靜態的檔案寫入與讀取嗎？我以為是在通用函數呼叫規範上，去實作類似http, restapi, jsonrpc那種」；第 191 段「丙」 |
| 安裝 6 題 | 都照推薦（推薦全是 AI 推的）：大題 1 甲——佈局補 5 條 → **aos安裝佈局（$AOS_HOME）v0.1.1**（版號 AI 取的），安裝程式不寫成條文、只做程式加 README；大題 2 甲——介面檢查程式放哪不定、不加 env，出廠那支 `bin/iface-check`，改過的值存 `$AOS_HOME` 外面；細節 3 出廠 `src/agent` 不帶 llm；4 `~/.local/share/aos`、預設抄、`--link`；5 `proto9/home` 退場（只記決定、沒動）；6 `aos-directive` 先從 proto8 抄。自動壓 hook「附不掛」是 AI 的讀法（他沒另外說）。定案見 [安裝調查-1207/06](安裝調查-1207/06-第192段定案.md) | 第 192 段「都用推薦。」 |
| 洞 83～99 剩的兩題 | 洞 87 甲：`kernel ls -l` 對 add 進來的 proc 第二欄寫 `added`，kernel 不替它記狀態、列的時候不碰它 → kernel v0.1.10；第 2 題甲：agent 被停時還在等回答的 `ask` 回 3、最後一行是那句的 id → 執行中的本體 v0.1.26（版號 AI 取的）。洞 83、93、95 照現在不加，算被「都按推薦」蓋到（調度者的讀法）；洞 92 第 182 段已先不管。結果見 [洞83到99](洞83到99-對過今晚的決定.md) 檔尾 | 第 193 段「都按推薦，洞那兩題也是。」 |
| eca 三處拿不準 | 第 2、3 項照推薦（llm 換成不是轉接的第一版不寫；畫面和 llm 那條路照現在寫同一個），eca v0.1.1 不動。第 1 項**不照推薦**（推的是當實作）：「agent叫llm或tool時給AOS_AGENT_SELF這件事，可以弄成新版規範，有需求的就說必須支援這個規範」；第 197 段版號定了之後，讀成一個具名擴充、eca v0.1.2 寫明要它，等主線重整的提案給他看過再寫（[eca調查-1207/06](eca調查-1207/06-第188到189段定案.md) 檔尾） | 第 193 段 |
| 版號 | 主線用 `X.Y.Z`（普通版號的意思：X 不相容、Y 加功能、Z 修正）；主線之外用具名擴充（短名字、自己的版號、寫明要主線幾版以上）；一整組版本用 tag；不用 `-` 後綴。這是調度者的建議；第 194～196 段談的 `v0.1.3-k`、`-` 接一串、要不要學 tag 由這段收掉 | 第 197 段「很好，都按照推薦」 |
| 規範用 git 管 | 他提的：「規範這塊乾脆也直接用git管理算了」。怎麼放照調度者的建議：同一個 repo 的一個夾，只用 main 加 tag、不開分支、不用 submodule；每個系列一個檔只放現在的全文、擴充各自一個檔，現在這份大檔到時凍結當歷史。還沒搬；怎麼搬的提案在 `proto8/thinking/2026-12/08/主線重整-1208/` | 第 198～201 段「好，就照你的建議」 |
| 被停時 chat 裡等的那句 | 照推薦改成 3（跟 ask 一樣，英文說明、最後一行是 id、chat 以 3 結束）→ 執行中的本體 v0.1.27（版號 AI 取的；v0.1.12、v0.1.26 不動）；listen 照舊回 1 | 第 202 段「按推薦，改成3。」 |
| 版本號規則放哪 | 「放入aos基礎通用規範中...先放著，我之後有空會修，但應該只是小修甚至不修。」「aos基礎通用規範」指哪一份還在確認，條文還沒寫。→ 第 203、204 段：不是現有的哪一份，是所有領域都要遵守的一整份（概念＋通則，只分版本、不拆擴充），他 12-06 親手寫的也放進去。寫成 `proto9/user-advice/20261208-aos基礎通用規範.md`（版號 0.1.0 AI 取的；概念＝他 12-06 親手寫的、一字不改加註；通則＝呼叫格式 v0.0.8～v0.0.12 併成的全文＋版本號七條與「一整份」那條），等他修；呼叫格式之後改那份，UA 條文區不動 | 第 202 段；第 203 段「他就是一整份，不拆出dlc啥的，頂多分版本」；第 204 段「我親手寫的也補進去」 |
| 派版本號規則進基礎通用規範 | 照派，寫成 `proto9/user-advice/20261208-aos基礎通用規範.md` 第三節 | 第 205 段「可以派」 |
| 主線重整兩大題 | 大題一甲：只把 agent 執行中的本體拉出四個具名擴充 goal、compact、tools-call、llm-self，其他系列（含 timer、mail）留主線、各版併成一份全文；大題二：新全文不逐條標誰說的，放 `proto9/spec/aos/`、夾自己的 README 訂規矩，另附「UA 哪版哪條 → 新檔哪條」對照表（`map/`），版號第一位維持 0（推薦是 AI 推的；起始號碼、夾名、檔名 AI 取的） | 第 206 段「都按照推薦」 |
| 樣本與搬檔、eca 檔頭 | 基礎通用規範那份併成全文的樣子照做，派四個 opus 把其他 13 個系列搬到 `proto9/spec/aos/`；eca 新檔頭四個擴充 goal、compact、tools-call、llm-self 都列（不照 main 不列的傾向）；llm-self 第一次寫成條文（`ext/llm-self.md`）。UA 還沒凍結，等另一個人逐條對過、他點頭才標 | 第 207 段「我看了樣本覺得OK，可以派。eca那個要列。」 |
| 凍結後原話記到哪 | 大檔凍結之後，原話在 `proto9/spec/aos/` 旁邊另開一份原話檔、段號接著編，凍結的大檔不再動（推薦是 AI 推的；那份檔還沒開，大檔還沒凍結，第 208～210 段照舊記在 UA 與這份） | 第 208 段「按照推薦」 |
| hook 獨立成一套介面 | hook 從 agent 執行中的本體與 llm kernel 切出來，另成系列「hook 介面」（`proto9/spec/aos/hook.md` 0.1.0，版號與檔名 AI 取的）：兩邊共通的（hook 是什麼、事件 id 規則、四個指令的寫法與輸出、掛的規矩、只通知的、加 -b 的、被擋時 stdout 當理由、叫不起來時放行）進 hook 介面；各領域的（有哪些事件與事件 JSON、被擋之後怎樣、before_tool 的 -b 能改參數、emit、hook 存在哪）留在 `agent.md`、`llm-kernel.md`，兩份檔頭加「需要 hook ≥ 0.1.0」。切完兩份每條都還有內容，條號沒變。對照在 `map/hook.md` | 第 209 段「把hook這塊獨立成一套新介面規範。」；第 210 段「好，就照這個切法」 |
| 四組搬檔回來後的四題 | 1「呼叫 llm 的格式」也像 hook 一樣獨立成一套介面規範「llm 介面」（不走「留在 agent 本體、llm kernel 檔頭補需要 agent」）；2 基礎通用規範那份檔打第一個 tag 前搬成 `proto9/spec/aos/base.md`、內容一個字不動；3 第一個 tag 叫 `spec-1208`、跟下午五點那次 push 一起推；4 他點頭前只看三樣（檢查的人出的報告、`hook.md`、`agent.md`），其他份由 main 摘「字動了哪些」唸給他聽（推薦都是 AI 推的；`base.md`、`spec-1208` 是 AI 取的名字；2～4 還沒做） | 第 211 段「都按照推薦」 |
| llm 介面怎麼切 | 叫的人與被叫的 llm 之間的約定（llm 是可呼叫的東西、stdin 與一則的形狀、stdout 一則回覆、返回碼 0／非0／3 與「別的失敗不要用 3」、多帶的鍵、接哪一家由 llm 自己轉換）進 llm 介面 `proto9/spec/aos/llm.md`（系列名「llm介面」0.1.0，版號與檔名 AI 取的）；agent 拿到結果之後怎麼辦（`llm`、`llm set`、沒問成或擱著之後、`parked`、`ctl retry`、`llm_failed` 與 `exit`、不自動重試、`"round"`、`"ids"`、用量）留 `agent.md`；`llm call` 的旗標、preset、名單、金鑰、返回碼 1／2／5、流水帳、`usage` 留 `llm-kernel.md`；agent、llm kernel、eca、使用者專區檔頭加「需要 llm介面 ≥ 0.1.0」，指到 agent「呼叫llm」「3的意思」的佔位改成 llm介面第N條。agent.md 每條都還有內容，條號沒變。之後的順序：換跨組記號 → 沒參與的逐條對 → 給他看三樣 → 他點頭後大檔標凍結、新開原話檔、基礎通用規範搬成 `base.md`、打 tag `spec-1208` → 下午五點連 tag 一起 push。對照在 `map/llm.md`。順帶：hook 那個系列名字是「hook介面」，上一列寫的「hook ≥ 0.1.0」指的就是它 | 第 212 段「好，就照這個切法」 |
| agent 合整份 kernel 規範 | `proto9/spec/aos/agent.md` 第27條（UA 執行中的本體 v0.1.10「也合kernel規範（v0.1.0～v0.1.5）」）改成合整份 kernel 規範、不列條號，不照字面留「kernel 第1、2、4～9、11～20、22～27條」那一串；agent 當 kernel 時也照 kernel 後來加的第3、10、21、28～33條（第3、10、21條 UA 沒對 agent 說過）。推薦是 AI 推的；紀錄在 `map/agent.md`，起因在檢查報告 [05b](../08/主線重整-1208/05b-檢查報告-agent與hook與llm.md) 發現 1 | 第 213 段「按推薦。」 |
| 三份檢查報告回來後的 8 題 | 1 檔頭「需要」：條文裡直接引到、不是舉例的就列，互相需要的照實列（各檔補齊，列了誰、沒列誰在各 `map/` 的「檔頭的需要」）；2 hook介面裡 `--name` 與 notify 排成一列留在共通，另加 `hook.md` 第13條「一個物件同時是agent和llm kernel…用的是同一個hook介面，撞名的風險必須自己承擔」，多頻道 hook介面規範以後再談；3 舊 `proto9/spec/iface.md` 第 2 節以後的細則不算、不搬，規範以 `proto9/spec/aos/iface.md` 為準；4 打完 tag 之後做原型第十一輪；5 `kernel.md` 第15條拿掉「（就是AOS_PROC_SELF）」；6 mail 第9、11條這次照原字留，打完 tag 之後開下一版改；7 第一個 tag 之前不升號；8 agent 三份清單併回第5、19、20條，第11、21、30、41、45、49條改成指回去。推薦都是 AI 推的；條號、版號都沒變。起因在檢查報告 [05a](../08/主線重整-1208/05a-檢查報告-kernel等七份.md)、[05b](../08/主線重整-1208/05b-檢查報告-agent與hook與llm.md)、[05c](../08/主線重整-1208/05c-檢查報告-timer等四份與引用.md) | 第 214 段「都按推薦。不過2.這塊，我這邊補一個，如果一個物件同時是agent和llm kernel，那他們用的是同個hook介面，撞名的風險必須自己承擔。倒是以後可以出一個多頻道hook介面規範，但我們先不討論。」 |
| 收尾：UA 凍結、原話換地方 | main 說第二批修正修完、另一個人對過就接著收尾，他想先看一眼修完的樣子就說一聲；他說不用，有問題之後自己去看介面檔。main 把第 214 段的「都按推薦」讀成對內容點頭，照第 208、211 段收尾：UA 從第 215 段之後凍結（檔頭加凍結說明），這份的原話也停在第 215 段；之後的原話記在 `proto9/spec/aos-原話.md`、段號從第 216 段起，UA「先放著的」還沒結掉的項目抄到那份檔尾；基礎通用規範搬成 `proto9/spec/aos/base.md`（只改連結路徑）；第一個 tag 叫 `spec-1208`，各檔版號列在 `proto9/spec/aos/README.md` 的「tag」一節 | 第 215 段「沒關係的，反正之後如果有問題我會再去自己看介面檔」 |

AI 這次自己取的：chat「讀一句…直到 stdin 結束」；system 的 `system`／`system set`（整份、走 stdin、下一次問模型起生效）；llm stdin 多 `"system"`。總題目頁（decide-1207pm）「AI 擬定」各條（chat 結束的返回碼、`--with`、`iface-check` 的提醒、洞 72～74、工具與 llm 的逾時等）收在 user-advice「上面的草稿裡，AI 自己加的或改的」的「總題目頁…AI 擬定各條」那項；第 116 段的版號、題目上 AI 擬定的 4 條與寫條文時補的，收在同一節倒數第二項；第 126 段的版號與細節（`S/agent/cwd` 擺著也不讀、再起接著 `cwd set` 的、一次性 ask 用叫它的人的 cwd）收在倒數第二項；第 141～145 段的版號、數字與 AI 讀法收在倒數第三項；第 136～140、146、147 段的版號（執行中的本體 v0.1.14）、`orig_args`、寫壞時的警告、這一版不再驗、`init` 的讀法等收在倒數第二項；第 148～154 段的版號（使用者專區 v0.1.0、執行中的本體 v0.1.15、v0.1.16）、名字、answer 的先後與返回碼、提醒的寫法、拿掉的部分等收在倒數第二項；第 156～158 段的版號（執行中的本體 v0.1.17）、`call-N`、數字 4、「從這版起」蓋過舊條文的寫法、不要 via 之後其他欄位照寫的讀法等收在倒數第二項；第 158～161 段的版號（llm kernel 規範 v0.1.0～v0.1.3、執行中的本體 v0.1.18）、補的旗標、返回碼 5、hook 的細節、拿掉的額度那套等收在倒數第二項；第 162～164 段的版號（timer v0.1.0、執行中的本體 v0.1.19）、`--missed` 的名字與讀法、起來的順序、timer 補 `--from` 的讀法、返回碼 3 算失敗等收在倒數第二項；第 168～170 段的版號（呼叫格式 v0.0.12、kernel v0.1.8、執行中的本體 v0.1.20、llm kernel v0.1.4、介面通用規範 v0.2）、`"exit"`、叫不起來的界線、`"meta"` 的寫法、名單的組合、kernel 收拾的範圍等收在倒數第二項；第 171～176 段的 19 點（介面檢查程式規範擬稿第六節）、timeout 的讀法、`rules` 不列 `timeout`、配套三小版與 v0.1.21 的版號與字句等收在倒數第二項；第 177～180 段的版號（執行中的本體 v0.1.22、v0.1.23）、純語法糖組不出來的幾處（AI 的讀法）、名字與細節、事件帶 `"compact": true` 等收在倒數第二項；第 180、181 段的版號（agent規範v0.1.0・mail、執行中的本體 v0.1.24）、【擬】的幾處（`tmp/` 再改名、檔名、每秒看一次、何時建夾）、壞檔記 log 與收件人不驗兩個讀法、`--keep` 的細節等收在倒數第二項；第 188、189 段的版號（eca agent規範v0.1.1）、「承繼＝照字面」與「當 llm 接口」推出的幾句、三樣「不管」各寫成一句、沒進條文的 05 擬稿等收在倒數第二項；第 190、191 段的版號與寫法（agent規範v0.1.1・mail、執行中的本體 v0.1.25）、「直接刪」在丙底下的讀法、照 05 留的與沒抄回來的等收在倒數第二項；第 192 段的版號（安裝佈局 v0.1.1）、「附不掛」與「照env往下傳」兩個讀法、寫進 README 的做法等收在最後一項。

### 還沒談的（第 30 段起）
- `proto9/spec/tool.md` 的 `NAME.json` 要改成 tooldef（沒動）。
- 之後開新版本做 `before_shell` 這種事件（第 38 段）。→ 第 136～140 段改向：不加事件，`before_tool` 掛 `-b` 的攔截程式；第 146、147 段答完，條文在執行中的本體 v0.1.14。
- 以後可能有 llm kernel 的實作規範（第 40 段）。→ 第 158～161 段：llm kernel 規範 v0.1.0～v0.1.3（金鑰在 v0.1.1）。
- 檢查時准做哪些呼叫，另一個版本的規範（第 42 段）。→ 第 165～167 段：另開「介面檢查程式規範」先定規範；擬稿在 [檢查時呼叫調查-1207/06](檢查時呼叫調查-1207/06-照新方向重擬.md)，還沒進 UA。→ 第 173 段：寫成 UA 的介面檢查程式規範 v0.1.0～v0.1.2（定案見 [07](檢查時呼叫調查-1207/07-第173到174段定案.md)）。
- 比佈局的常用詞，另一個版本的規範（第 74 段，題單頁 A5）。→ 第 169、170 段：介面通用規範 v0.2（UA 條文區）。
- 文字檔依格式自動配程式（`.json` 用 JSON Schema、`.py` 用 py lint 之類），以後出一版更聰明的（第 77 段，題單頁 A6 的甲）。→ 第 176 段「乙」：想法草稿、不進條文（[依格式自動配調查-1207/05](依格式自動配調查-1207/05-第176段定位.md)）。
- log 專門規範（第 89 段：「不然一堆子領域都用他，我會怕有濫用、混淆的情況出現」）；proc v0.1.1 的 `X/log` 先只是可選。→ 第 141～145 段：不另出，併進 proc v0.1.4、kernel v0.1.7。
- 複合領域的盟約（agent 的 ctl／status 跟 proc 的怎麼搭），後續有需要再出一版（第 60 段）。→ 第 174 段：想法草稿、不急著定（[複合領域盟約調查-1207/05](複合領域盟約調查-1207/05-第174到175段定位.md)）；兩個 pause 是不同的東西（執行中的本體 v0.1.21）；停的時間差 fable 的想法草稿在 [複合領域盟約調查-1207/06](複合領域盟約調查-1207/06-停的時間差.md)（還沒講給他聽）。
- 題單頁 12 題都問完了（第 76 段；結論在 [題單篩-1207](題單篩-1207.md) 開頭）。
- `mail` 領域（第 114 段）：agent 的子領域，條文照搬移順序第 7 步再設計。→ 第 180 段：兩個大題答了（甲：寄件人直接寫檔進信箱；丙：讀完就沒、`--keep` 才留），條文等細節題問完再寫。→ 第 181 段：細節 7 題答了，寫成「agent規範v0.1.0・mail」、執行中的本體 v0.1.24（[mail調查-1207/06](mail調查-1207/06-第180到181段定案.md)）。→ 第 190、191 段：投遞改丙（呼叫 put、停著落到 `.exec`），開「agent規範v0.1.1・mail」、執行中的本體 v0.1.25（[mail調查-1207/07](mail調查-1207/07-第190到191段改丙.md)）。
- `timer` 領域（第 115 段）：agent 的子領域，agent 自己開的 timer proc、不登記在 kernel；條文照搬移順序第 6 步再設計。→ 第 163、164 段：寫成「agent規範v0.1.0・timer」，執行中的本體 v0.1.19 接上。
- 使用者專區（第 114 段）：「我要回家想想」，以後另出一版規範，題目是「使用者如何喬裝打扮混入 agent 群中」；過渡期 proto8 `aos-user` 照用。→ 第 148～154 段：第一版寫成使用者專區規範 v0.1.0（還沒有原型）；授權這版沒有，proto8 `aos-user` 與 verify 照用。
- `layout-check` 程式（呼叫格式 v0.0.10 第 9 條）之後做；kernel 的 log 放 `K/log` 等 log 規範（→ 第 144 段甲：kernel v0.1.7 起放 `K/log`）。 layout-check 與 `$AOS_HOME/iface/root/`：第 169 段第 5 題「好，先放着」，這版不動。
- 第 141～145 段寫條文時碰到、還沒問的：純檔的 proc（X 本身叫不動）`X log` 沒人替它截，照呼叫格式第 4 條印整份；它的 log 帶副檔名時 `X log` 也找不到（全文在 user-advice「先放著的」）。
- 第 156～158 段寫條文時碰到、還沒問的：不加 `"via"` 之後外面叫的 id 可能跟模型給的撞號；tools call 不收 `--from`，事件看不出是誰從外面叫的（全文在 user-advice「先放著的」）。→ 第 162 段：id 撞號寫成「建議避開」（執行中的本體 v0.1.19 第 6 條）；`--from` 這版不收，等下一項想清楚再一起定。
- `--from` 拉到「通用函數規範」（第 160 段「初步想法啦，先幫我記起來」）：只是想法，什麼算「請求」他還要想。tools call 收不收 `--from` 也等這項（第 162 段）。
- 第 158～161 段寫條文時碰到、還沒問的：agent 那邊的重試（現行條文沒有自動重試，agent 也不分 llm 的 1 與 5）；L 的 hook 掛法字序（照 agent 的 `hook before_call add -b`，或轉述的 `hook add -b before_call`）；hook 找不到算不算擋（agent v0.1.5 沒寫）（全文在 user-advice「先放著的」）。→ 第 168 段：重試選乙（v0.1.20 第 1 條）；hook 找不到放行（v0.1.20 第 2 條、llm kernel v0.1.4）；字序還沒問。
- 第 116 段寫條文時碰到、還沒問的：`ctl stop` 時還在等回答的 `ask` 回 1 還是 3（v0.1.9 再起後那句照樣會答，像 3）；條文只寫了 listen 回 1（全文在 user-advice「先放著的」）。→ 第 193 段照推薦回 3（執行中的本體 v0.1.26）；chat 裡等的那句第 202 段也改成 3（執行中的本體 v0.1.27）。
- 寫條文時碰到、還沒問的：~~agent 叫工具、hook 時 env 的 `AOS_KERNEL` 是上層 kernel 還是它自己~~（→ 第 175 段：規範不管）；`kernel ls -l` 對 add 進來的那一欄（全文在 user-advice「先放著的」）。`exec --cwd` 剛好指本體夾時 agent 分不出有沒有給那個角落，第 126 段甲後沒了。→ `kernel ls -l` 那一欄：第 193 段照推薦寫 `added`（kernel v0.1.10）。
- kernel 定期清掉停太久的 proc；起同 id 的新 proc 時，停太久的舊的直接刪（第 127 段）：多久、在哪設、`exec` 能不能指定 id 都還沒定。
- agent 樹掛載（第 128 段，proto8 遷移完成後做）：FUSE，`cd agents/department-a/group-1/workman-1 && say "hello, how are you"`。
- 改過的參數再驗 inputSchema、做成可選（第 146 段「我會希望可選...但這塊以後再做吧」）：以後另出一版；v0.1.14 先不驗。
- 改寫用在 before_tool 以外的事件（第 146 段「先甲就好，以後有需要再做別的」）：以後有需要再出一版。
- 使用者專區以後的版本（第 150 段）：公告與不在（`away`／`back`／`door`）、授權與驗證（留底、`verify`、`relay`）、決策單。
- 答案出來時沒人在聽就寄信（第 153 段「我們要不要寄信就隨意」）：專區 v0.1.0 只寫成可選；mail 條文出來時再看。→ 第 181 段第 7 題照推薦：mail 條文不寫，專區那句可選照舊。
- 「請改寄信」的 hook（第 152、153 段）：只在使用者專區草擬 README 放範例，不進規範、不進原型。
- 第 148～154 段寫條文時碰到、還沒問的：停著的 agent 換 llm（停著叫不動、llm 怎麼存是實作，專區 v0.1.0 先寫「停著的穿不上」；甲 先 `kernel start` 再換、乙 規範定停著時能改的位置，後果差很多）；發起端怎麼認出是 agent 的 say 而補 `--from`（全文在 user-advice「先放著的」）。→ 第 162 段甲：停著的換腦規範不加，先 `kernel start` 再 `llm set`。
- `before_timer_exec`（第 164 段「有需要的話再去提供before_timer_exec就好，以後再說」）：這版不做；到點那一下不經過 before_tool。
- kernel 的 timer（第 164 段「kernel可以有timer，但等有需要的時候再去弄，添入下一版規範中」）：下一版 kernel 規範要加的。
- 第 162～164 段寫條文時碰到、還沒問的：`--missed skip` 管不管只叫一次的；到點叫的返回碼 3 算不算失敗（全文在 user-advice「先放著的」）。→ 第 171 段「都按推薦」：兩題都照現行寫法。
- 第 168～170 段寫條文時碰到、還沒問的：`.aosm` 指 meta 的寫法（`"meta": {"iface": …}` 或平放 `"iface": …`）；target 那邊跟介面的 meta 同名的東西算不算成員；kernel 自己被硬殺、再起時要不要先掃留下的 `.sock`。另外「meta 在同一層時不算成員」是調度者的讀法，要當面確認（全文在 user-advice「先放著的」）。→ 第 177 段「都按推薦」：四題都照現在寫；kernel 再起掃不掃等停的時間差那份一起定。→ 第 182 段：不掃（調度者的讀法，他沒反對）。
- 用量以後再擴充（第 178 段「後續有需要再擴充更多功能」）：v0.1.23 只有最近一次與累計。出廠那支自動壓的 hook 腳本：不是條文，跟安裝一起定。
- `after_stop` hook（第 182 段「倒是可以用一個after_stop的hook做一些處理」）：想法；只能掛在 kernel 上，kernel 還沒有 hook 機制，跟 kernel 的 timer 一起列下一版 kernel 規範候選（調度者的讀法）。
- 停的時間（第 182 段「這塊關於時間的我還需要沉澱思考，先不管」）：內層 3 秒、期限往下傳、收尾同時做、agent 收尾 2 秒都先不做（[複合領域盟約調查-1207/06](複合領域盟約調查-1207/06-停的時間差.md)）。
- eca 以後的版本（第 189 段，三樣都說「有需要的話另開規範」）：人在畫面上自己打的（看能不能攔截到並處理）、CLI 自己的工具（規定要提供相關實作）、CLI 自己動了它的對話（要攔截到並提供 aos agent hook）。第一版 eca agent規範v0.1.1 只把 CLI 當 llm 接口。
- 第 188、189 段寫條文時碰到、還沒問的：CLI 轉接怎麼知道自己替哪隻 X 叫 tools call（AI 當實作，沒寫）；llm 換成不是 CLI 轉接的（例如人穿上一隻 eca）時畫面那邊怎樣（全文在 [eca調查-1207/06](eca調查-1207/06-第188到189段定案.md) 第八節）。→ 第 193 段：llm 換成不是轉接的、同一個對話照推薦；轉接怎麼知道 X 要另開新版規範，第 197 段後讀成一個具名擴充，等主線重整的提案給他看過再寫（[eca調查-1207/06](eca調查-1207/06-第188到189段定案.md) 檔尾）。
- 第 190、191 段寫條文時碰到、還沒問的：「直接刪」在丙底下只剩放進信箱後讀不懂的（AI 的讀法）；`.exec` 什麼時候擺（條文只寫停著時要在）；`.exec` 是寄件人的行程在跑收件人的程式；X 起來那一下落到 `.exec` 的信 `new_mail` 可能晚到（全文在 [mail調查-1207/07](mail調查-1207/07-第190到191段改丙.md) 第八節）。
- 安裝（第 192 段）：佈局 v0.1.1 進了條文；安裝程式與 README 還沒寫，`proto9/home` 退場等使用者當場確認刪檔；寫條文時碰到、沒問的（推薦全是 AI 推的、「附不掛」、佈局替 kernel 寫「照env往下傳」、`bin/aos-user` 跟「這版不裝」對不上）全文在 [安裝調查-1207/06](安裝調查-1207/06-第192段定案.md) 第八節。
- 版本號規則（第 197～202 段）：第 197～201 段定了主線 `X.Y.Z`、主線之外用具名擴充、一整組用 tag、規範用 git 管（同一個 repo 的一個夾、只用 main 加 tag、每個系列一個檔、大檔到時凍結）；第 202 段要放進「aos基礎通用規範」、指哪一份還在確認、條文還沒寫，他說先放著、之後會修。大檔怎麼搬、哪些變擴充的提案在 `proto8/thinking/2026-12/08/主線重整-1208/`，還沒給他看。→ 第 203、204 段：放進的「aos基礎通用規範」是所有領域都要遵守的一整份，寫成 `proto9/user-advice/20261208-aos基礎通用規範.md`（版本號規則在第三節），等他修。大檔怎麼搬、哪些變擴充照舊等提案。 → 第 206、207 段：提案兩大題都照推薦、樣本點頭，新檔搬到 `proto9/spec/aos/`；UA 等逐條對過、他點頭才標凍結。

## 原話（逐字，按講的順序）

### 第 1 段

（eca-aos 把第 7 段補進 user-advice 後，擺了上面那版 agent v0.1.0，問第一題「v0.1.0 管到多大」：甲〔推薦〕只管對話，`llm`／`prompts`／`tools` 留到 v0.1.1；乙一開始就把三個參數做成子領域。另提 12-04 還開著兩題：插話時 ask 拿回誰的回答、執行 agent 的資料夾是什麼意思〔大半被呼叫格式答掉〕。他回：）

> 甲。你寫的這塊我覺得OK，剩下一些細微之處實作的時候自然就能補足。記下來吧。然後咱們繼續

### 第 2 段

（eca-aos 正在把第 1 段記下來時，他補：）

> 啊對，這是agent子領域的東西

### 第 3 段

（eca-aos 問下一題：它正在做一句話時又有人說話，ask 拿回誰的回答——甲〔推薦〕照 pseudo code 的順序、同一輪共用回答；乙排隊、一句一答；丙兩種都留，say 插話、ask 排隊。他回：）

> 然後agent規範這塊，也要分為原始碼和執行中的本體的兩種規範。然後你說的這個，我覺得就是預設用甲，然後可以用--xxx來設定排隊與否。

### 第 4 段

（eca-aos 擬了原始碼那份：1 能用 `kernel exec <S>` 起成一隻、src 指回 S；2〔可選〕`S agent ask`＝臨時起一隻、問一句、答完收掉〔12-06 quad 第 3 刀「定義當 tool 叫一次」的呼叫格式寫法〕。問要不要第 2 條：甲〔推薦〕留著可選，定義本身就是一支工具；乙不要，原始碼只管起得來。他回：）

> 乙。

### 第 5 段

（eca-aos 記下第 4 段，接著問 v0.1.1 的 prompts 怎麼露：甲〔推薦〕做成呼叫 `X agent prompts`／`add`／`rm`／`set`，對話平常在記憶體；乙真的資料夾 `X/agent/prompts/` 一則一檔。他回：）

> 剛剛那個一份定義本身就是一支工具，應該放在v0.1.1。然後我們繼續這邊，要看對話...去看看proto8的aos-agent xxx吧，我記得有history。不過那裏面混雜了工具呼叫之類...但或許可以用--only-chat來限制沒有工具呼叫...不對，應該說history默認就是跳過工具呼叫？claude code這類的作法是工具呼叫會被濃縮成一行，只說用了啥工具、成功與否...所以有三種：跳過、濃縮、有，預設用濃縮吧，然後可以有相關的--xxx yyy做設定

### 第 6 段

（eca-aos 列了 proto8 `aos-agent history` 的樣子〔ls／rm／summarize／set；ls 預設最後 20 則、-a／-n／-l／-j；刪掉的預設留一份；改前建議 ctl pause〕，另有 tools〔ls／get／add／rm／reset〕、llm〔ls／set／rm／reset〕。問 v0.1.1 要不要整組照搬：甲〔推薦〕三組照搬改寫法；乙只放 history ls、其餘往後挪。他回：）

> 甲。然後history這邊除了ls,rm,set之外，也幫我添加append

### 第 7 段

（eca-aos 正在記第 6 段、草稿裡寫「旗標名、--role 預設user、proto8 的 -n／--keep／reset 等小細節…實作時再刪補」時，他補：）

> 小細節這塊馬上就來做處理

### 第 8 段

（eca-aos 列了 13 條小細節的預設：history 1～6〔ls 則數與範圍、截斷與 -l／-j、--tools、append --role、換掉的不留、跑著時被改從下次問模型起生效〕、tools 7～10、llm 11～13，說比較沒把握的是 5〔不留〕與 12〔set 改成 argparse 寫法〕。他回：）

> history這塊可以。tools和llm先別動。...v0.1.1還是只加history就好了吧。然後v0.1.2就是llm，1.3才是tools。我們一個一個慢慢來

### 第 9 段

（eca-aos 問 v0.1.2 的大題：llm 對 agent 是什麼——甲一組設定〔proto8：model、effort，怎麼連是 agent 內部的事〕；乙〔推薦〕一個可呼叫的東西〔pseudo code 的 `llm(prompts, tools)`、12-04 alice 的 `S/llm`〕，照呼叫格式呼叫，`llm set <路徑>` 換，model 等是它自己的參數。他回：）

> 乙！

### 第 10 段

（eca-aos 擬了 llm 的呼叫〔stdin history＋tools、stdout 一則回覆、返回碼、`llm set L --model X` 連參數一起記〕，問「一則」與「回覆」的形狀：甲〔推薦〕自己的最小格式，跟 history `ls -j` 同一份；乙照某一家 API〔如 OpenAI chat messages〕。他回：）

> 甲

### 第 11 段

（eca-aos 說 v0.1.3 tools 可沿用 12-06 `proto9/spec/tool.md`〔`NAME`＋旁邊 `NAME.json`、MCP 形狀、JSON Schema 驗參數〕，只有參數塞成 argv 一個 JSON 字串跟呼叫格式打架；問參數怎麼交：甲〔推薦〕JSON 走 stdin；乙 JSON 頂層攤成 argv。他回：）

> 這外我有意見，"旁邊一份NAME.json"太麻煩了。工具這東西就是一種函數呼叫，所以要註冊工具，就是註冊函數。我們先前的函數呼叫格式就可以，只是說要添加tool json schema格式。所以我會覺得，X agent tools add <target>，這個target必須符合tooldef介面v0.1.0，這個tooldef介面v0.1.0，就是承繼於函數呼叫，如果是資料夾，那要有X/tooldef.json，如果是檔案，那要能用X tooldef取得相應json。

### 第 12 段

（eca-aos 把 tooldef 介面 v0.1.0 與 v0.1.3 擬完整〔描述 `X/tooldef.json` 或 `X tooldef`，內容 name／description／inputSchema；參數 JSON 走 stdin；tools add 撞名失敗、`--name`、記路徑不複製；ls、get、rm；叫之前用 inputSchema 驗〕，說明參數走 stdin 是照第 7 段當成甲、`proto9/spec/tool.md` 之後要跟。他回：）

> 好，就是這樣。接下來還有啥？proto8的aos-agent還有東西沒抄過來嗎？喔對，還有agent status/ctl，不過這個等一下，先把我們目前的成果整理收拾一下

### 第 13 段

（eca-aos 正在整理成果時，他補：）

> 然後我想compact，compact後繼續

### 第 14 段

（compact 之後；compact 前 eca-aos 回報整理完，列了 proto8 `aos-agent` 還沒搬的：status／ctl、chat、open／close／watch、peek、hook、system、goal。他回：）

> 剛compact完。我先說，我們現在都是在說agent的執行期規範，原始碼規範等執行期討論完之後再回來弄。然後先說chat，這個直接幫我補到跟say/listen/ask同個地方，很簡單，就是連續的say listen循環，然後我們不管途中有其他人要插話的情況。open/close/watch得是另外開一個版本，這是專門用於eca的...對，eca agent規範。peek應該也是eca？。status,ctl幫我放在history前面一個版本。system跟history放在一起。hook放在新版本。goal放在hook後面的版本。

### 第 15 段

（eca-aos 重排完版本，問 v0.1.1 的 ctl 要比 proc 的 `ctl stop` 多哪些：甲〔推薦〕只加跑著時有意義的 pause／resume、cancel，叫醒停掉的（start／wake）歸 kernel；乙照 proto8 三對全搬加 retry。另說 status 先擬 state 第一行 `idle|busy|paused|stopping`。他回：）

> 甲，確實，我們初期就先簡單一些。要碰kernel的就後續再說。status這個我也覺得可以，就先簡單一些，後續要詳細看到他正在工具呼叫中、產字中，就後續再說

### 第 16 段

（eca-aos 問 v0.1.5 hook 只能看還是能擋：甲〔推薦〕只通知，不看結果、不等；乙能擋，「之前」類事件的 hook 返回碼非 0 就不做。事件清單 AI 預設五個。他回：）

> 先甲，然後再來新增一個版本做乙。goal版本...放在hook這個版本的前面好了。

### 第 17 段

（eca-aos 問 v0.1.5 goal 怎麼做：甲〔推薦〕照 proto8，它自己停下來時把 goal 當一句話塞回去催，連續催 N 次沒進展就暫停；乙只是一段每次問模型都帶上的文字，不會催。附甲的預設：goal／set／done／clear、用了工具算進展、10 次、goal done 誰都能叫。他回：）

> 啊，那看來goal版本還是得在hook的兩個版本後面，並基於hook機制去做甲。

### 第 18 段

（eca-aos 問 v0.1.6 能擋的 hook 返回碼怎麼讀：甲〔推薦〕非 0 一律擋，當掉、逾時也算擋；乙約定一個碼〔如 10〕才擋，其他非 0 照做、記一筆。附預設：三個能擋的事件、逾時 60 秒、擋下時 stdout 當理由。他回：）

> 算了，goal先放一邊，他可能要hook+tool配合。甲。

### 第 19 段

（eca-aos 寫好 v0.1.6 hook 能擋、goal 先放，問下一題 eca agent 規範的 open 怎麼開畫面〔甲印出怎麼接、乙直接接上終端〕。他回：）

> 等等，我又想到，hook能擋這塊，其實可以兩個hook版本合併成一個版本。就在hook add的時候指定說是否要擋，然後在ls的時候列出是否會擋。然後--event E的E默認是啥？說一下就好，如果沒有默認的話那感覺不該用--event，而是直接hook <event> add <target>，也就是必須明確指定，然後事件必須是一個英文+數字的無空白id，可以有底線或-。eca先等等，我們先處理這個

### 第 20 段

（eca-aos 把兩個 hook 版本合成 v0.1.5〔`hook <事件> add [--block] [--timeout S] <target>`、`hook <事件> rm`／`ls`、`hook ls` 列全部〕，說事件本來就沒有預設，列了 AI 取的四處。他回：）

> 應該是--blockable。然後X agent hook ls默認只列出有哪些event，以及該event底下有多少，要看全部要用ls -a或ls --all。剩下的都OK。eca這塊晚點再來說。

### 第 21 段

（eca-aos 改好 `--blockable` 與 `hook ls`，提議回原始碼規範，問第一題：定義裡的預設〔llm、tools、system、hook〕怎麼露——甲用同一組名字唯讀呼叫；乙規定資料夾擺法。他先回：）

> --blockable和-b，--timeout和-t，也加上。

### 第 22 段

（同第 21 段那題：原始碼定義裡的預設怎麼露——甲〔推薦〕用跟執行中的本體同一組名字唯讀呼叫〔`S agent llm`、`tools ls`、`system`、`hook ls`〕；乙規定資料夾擺法〔`S/llm`、`S/tools/`、`S/system`、`S/hooks/`〕。他回：）

> 甲。資料夾擺法的話另用一個版本

### 第 23 段

（eca-aos 寫好原始碼 v0.1.2／v0.1.3 骨架，問 v0.1.3 的檔擺哪一層：甲〔推薦〕`S/agent/` 底下，對上呼叫格式第 4 條；乙頂層 `S/llm`…。他回：）

> 甲。然後system這塊，我覺得可以接受任意的副檔名，順序以system > system.json > system.md > system.txt > 其他，剩下的就用字母和數字順序的默認排序。其中的.json這塊比較智能，會自動識別是否符合{"role":"....}這種格式。然後這樣的模式的可以套用到其他類似的東西。

### 第 24 段

（eca-aos 問資料夾裡的 hook 怎麼標能擋：甲〔推薦〕`hooks/<事件>/` 底下分 `notify/` 與 `blockable/` 兩個資料夾，逾時一律預設 60 秒；乙每個 hook 一個資料夾，裡面有 `blockable` 檔就是能擋、內容寫逾時。他回：）

> 甲。

### 第 25 段

（eca-aos 寫好 `hooks/<事件>/notify/`、`blockable/`，列了還開著的〔eca、goal；題單頁、quad-1206、spec/tool.md〕，推薦先談 eca。他回：）

> 然後看起來從這裡就開始有所分別了。先前的呼叫格式那邊，就是要用-b的方式去指定，現在這邊因為是大部份都靜態了，所以...好，我覺得可以。然後來看eca agent

### 第 26 段

（eca-aos 擬了 eca agent 規範骨架〔另一份，疊在 agent 執行中的本體上；畫面＝tmux 裡的 CLI；領域 `eca`〕，問 open 怎麼開畫面：甲〔推薦〕只開、stdout 印怎麼接；乙照 proto8 直接接上終端。另擬 close／watch／peek 預設。他回：）

> 甲。watch這塊要加上隨時可以退出，不影響。peek這塊可以用peek xxxx，它會自動加上/。然後open之後，stdout最後一行應該是xxx，讓我們可以用tmux attach -t xxx接上的那個。

### 第 27 段

（eca-aos 正在把第 26 段寫進去時，他補：）

> -a也加

### 第 28 段

（eca-aos 寫好 eca v0.1.0，列了接下來可挑的〔goal、題單頁 12 題、spec/tool.md、quad-1206〕，推薦先篩題單頁。他看了 /context 後回：）

> peek這塊，多說一些，關於如果是非status,context這類的話，會是啥情況。然後我們來談goal

### 第 29 段

（eca-aos 說明 peek 碰到別的指令：status 讀 aos 自己的狀態、usage 另開一次性 `claude -p`，都能 peek；context 要問活著的畫面、compact／clear 改對話，都不能 peek；不能的返回碼非 0、叫人改用 say，不自動轉排隊。goal 拆成催〔done hook〕與收〔goal_done 工具〕，問要不要做成子指令：甲〔推薦〕`goal set／done／clear`，set 時自動掛 hook、加工具；乙規範不加，自己裝 hook＋tool。他回：）

> peek這塊可以，後續有需要用context的話再另外開新版本規範。goal這塊用甲，他有點類似語法糖，然後要考慮一下關於goal clear前，就已經有人用其他渠道清掉了hook這件事...好啦這個我們不管，實作那塊應該輕鬆解決。然後可以開工了，想做啥就做啥。

### 第 30 段

（compact 之後，eca-aos 回報整理完、兩條子 agent 在背景跑。他回：）

> 剛compact完，我這邊多說一些關於goal的想法：10次...或許可以改成3次，然後可以用argv調整。然後或許可以加上hook。就是說，hook的event感覺也可以做添加...喔天啊這個有點料。

### 第 31 段

（eca-aos 問 hook 的事件能不能添加：甲〔推薦〕清單仍由規範列，goal 自帶 goal_set／goal_done／goal_paused；乙開放，加 `X agent emit <事件>`，任何 id 誰都能發，內建名保留。他回：）

> 乙，新開一版，在goal前面。

### 第 32 段

（eca-aos 寫好 v0.1.6 emit〔細節 AI 取〕、goal 挪 v0.1.7，推薦接著問題單頁 B3〔兩隻 agent 互相 ask 卡死〕。他回：）

> emit這個可以。可以先問

### 第 33 段

（eca-aos 問題單頁 B3〔A 等工具、工具 ask B、B 回頭 ask A 會卡死〕：甲 ask 帶「誰在等」認出圈；乙〔推薦〕ask 加 `-t`/`--timeout S` 逾時返回碼非 0，AI 擬放 v0.1.0、預設不設上限；丙等工具時另開一輪回答。他回：）

> 我也覺得乙更好，預設用五秒吧。

### 第 34 段

（他打斷 eca-aos，接著說：）

> 喔等等，600秒好了

### 第 35 段

（eca-aos 正在把 ask 逾時寫進 v0.1.0〔AI 取：逾時時話照樣收著、stdout 附 id、之後可 listen〕。他插話：）

> 然後逾時後的那塊，有辦法退回嗎？

### 第 36 段

（eca-aos 問：甲〔推薦〕逾時自動退回，沒收進去的拿掉、已收進的退不了附 id 可 listen；乙不自動退、另加 `unsay <id>`；丙不加，用 cancel 或改 history。他回：）

> 甲。stdout說明的時候請用英文，然後稍微詳細一些。

### 第 37 段

（eca-aos 問題單頁 A2：工具、hook 被叫時要不要知道是哪隻 agent 叫的——甲〔推薦〕只有 hook，事件 JSON 多 `"agent": 根基`；乙 hook 與工具都帶，工具 stdin 改 `{"args", "agent"}`；丙都不帶。他回：）

> 甲

### 第 38 段

（eca-aos 問題單頁 B4：能執行任意指令的工具——甲不限、信得過才加；乙〔推薦〕不限、要擋掛 `before_tool` 的 `-b` hook；丙規範禁止。他回：）

> 乙。之後可以開新版本，做before_shell這種

### 第 39 段

（eca-aos 問題單頁 B5：別人寫的工具 description 可能夾帶命令——甲原樣送；乙〔推薦〕預設原樣、`tools add --desc TEXT` 讓加的人蓋掉；丙送模型時加來源標記。他回：）

> 乙

### 第 40 段

（eca-aos 問題單頁 B1：金鑰放哪——甲規範寫明建議 llm 用 `.sock`、金鑰只在 llm 那邊；乙〔推薦〕規範不管，甲記成設計原則。他回：）

> 乙。以後可能有llm kernel的實作規範，到時候就會有甲了。

### 第 41 段

（eca-aos 問題單頁 C1：`iface-way2-1206/agent-running/` 範例怎麼辦——甲〔推薦〕退場，整個刪掉〔git 歷史還在〕，等原型 agent-1207 驗過再刪；乙照新規範重寫；丙不動。他回：）

> 甲

### 第 42 段

（eca-aos 回報原型驗過；說刪 `agent-running/` 會讓整個 `iface-way2-1206` 跑不起來，問範圍：甲〔推薦〕整夾退場；乙只刪 agent-running；丙不刪只註明。另 A4 還在等：甲〔推薦〕檢查時只准問描述的唯讀呼叫；乙不規定。他回：）

> 甲。a4用乙，後續再來做另一個版本的規範

### 第 43 段

（eca-aos 要刪 `iface-way2-1206` 前發現 `quad-1206` 的 `run.sh`〔6 處〕與 `iface/quad-running/.aos/.iface` 也用到 `agent-running`，問：甲〔推薦〕照樣刪、quad README 開頭註明 run.sh 暫時跑不完；乙等 quad 改完再一起刪。他回：）

> 甲

### 第 44 段

（eca-aos 說原型撞到兩個洞〔goal 的計數得看 agent 內部狀態；goal_done 是工具、不知道是哪隻叫的〕，問 goal 是：甲〔推薦〕agent 內建，goal_done 是內建工具；乙維持純語法糖，補一條讓工具知道是誰叫的〔例如 cwd 設成根基、或工具也帶 "agent"〕，agent 露出 `goal remind` 這類子指令給 hook 叫。他回：）

> 乙

### 第 45 段

（eca-aos 問 goal_done 工具怎麼知道要叫回哪一隻 agent：甲〔推薦〕叫工具時 cwd 設成根基；乙工具 stdin 改 `{"args", "agent"}`。他回：）

> 透過環境變數AOS_AGENT_SELF傳遞。

### 第 46 段

（eca-aos 問原型撞到最大的洞：kernel exec 怎麼把 target 變成 proc、target 怎麼知道自己住哪——甲 kernel 執行 `T run <根基>`；乙〔推薦〕kernel 直接執行 `T`、不帶 argv，env 多 `AOS_PROC_SELF=<根基>`。他回：）

> 乙

### 第 47 段

（eca-aos 正在把第 46 段寫進 kernel v0.1.0。他插話：）

> litellm proxy我開了，gpt系列的可以用

### 第 48 段

（eca-aos 問原型的洞：cancel 之後 history 留什麼——甲〔推薦〕這一輪寫進的全部拿掉、包括觸發的那句；乙留那句、加一則「這一輪被取消了」。他回：）

> 甲

### 第 49 段

（eca-aos 問原型的洞：問模型沒問成或被 `before_llm` 擋下時，那句話留不留——甲〔推薦〕留著、這一輪停下回 idle，下次一起送，listen 一直等；乙跟 cancel 一樣全部拿掉，listen 返回碼非 0。他回：）

> 甲

### 第 50 段

（eca-aos 問原型的洞：`tools add ./x` 這類相對路徑照誰的 cwd 解——甲呼叫端先轉絕對路徑；乙〔推薦〕這幾個記路徑的指令只收絕對路徑，相對的返回碼非 0、英文說明；丙照 agent／kernel 的 cwd。他回：）

> 乙。

### 第 51 段

（eca-aos 問原型的洞：stderr 預設跟 stdout 混在一起、警告會混進答案——甲〔推薦〕agent 與 kernel 的指令成功時一律不往 stderr 印，警告改寫進 status 第二行之後，失敗才印原因；乙改呼叫格式，stderr 預設分開。他回：）

> 甲

### 第 52 段

（eca-aos 問原型的洞：goal 的 progress、remind 兩個 notify hook 誰先跑完不保證——甲〔推薦〕done 事件帶 "tools"、goal 只掛一個 done hook，拿掉 tool 上的 hook 與 goal progress；乙規範改成同一隻 agent 的 notify hook 照事件順序一個跑完才下一個。他回：）

> 甲乙都要。也就是hook那邊要有順序

### 第 53 段

（eca-aos 問原型的洞：emit 的內容原樣交出、沒有事件名，掛在好幾個事件上的 hook 分不出是哪一個——甲〔推薦〕叫 hook 時 env 多 `AOS_HOOK_EVENT=<事件名>`，內建與 emit 都帶；乙不帶，一事件一支。他回：）

> 甲

### 第 54 段

（eca-aos 問原型的洞：`hook before_xxx add -b` 掛得上但永遠不觸發——甲〔推薦〕`before_` 開頭保留給內建，掛在不存在的 `before_` 事件上返回碼非 0、英文說明並列出現有的；乙照現在。他回：）

> 甲。

### 第 55 段

（eca-aos 問原型的洞：emit 什麼名字都能發，能假冒 goal_done、以後新內建名會撞——甲〔推薦〕內建名不含 `-`、emit 的名字必須含 `-`；乙不管，hook 自己看內容判斷。他回：）

> 乙。...這叫做feature

### 第 56 段

（eca-aos 問：走 `.sock` 時返回碼傳不傳得回來——甲〔推薦〕改呼叫格式第 6 條，`.sock` 回覆最後附返回碼〔原型的 `\0exit N\n` 結尾〕；乙不傳，走 `.sock` 時結果都看 stdout，前面「返回碼非 0」的條文改成「stdout 第一行寫 error」。他回：）

> 乙。

### 第 57 段

（eca-aos 問原型的洞：（N，a b c）＝（N/a，b c）時從哪一層開始找，原型往上找沒有邊界——甲〔推薦〕只往下、從淺的開始，N 叫得動就整串交給 N，一律不往上；乙從最深的開始試。他回：）

> 預設甲。但可以在.aosm中設置。這種東西可以通用於很多領域，所以值得放在aosm。

### 第 58 段

（eca-aos 問：讀檔算不算呼叫〔proc 說讀 state「不是呼叫」，原始碼 v0.1.3 卻說 `S agent system` 就是讀 `S/agent/system`〕——甲讀檔不算呼叫，`S agent system` 一定由 `S/.exec` 處理；乙〔推薦〕呼叫格式加一條，一路找到叫不動的普通檔時，呼叫＝印出它的內容。他回：）

> 乙。

### 第 59 段

（eca-aos 問原型的洞：pause 這些放 `X ctl` 還是 `X agent ctl`——甲〔推薦〕ctl、status 只有一份在 proc 那層；乙放 agent 領域〔`X agent ctl pause`、`X agent status`〕，`X ctl stop` 照樣在 proc。他回：）

> 乙。必須各管各的

### 第 60 段

（eca-aos 寫好 ctl／status 各管各的〔`X agent ctl`、`X agent status` 與 proc 的 `X ctl`、`X/state` 分開〕。他補一句：）

> 後續有需要再去出一版新規範，用於這種複合領域的盟約

### 第 61 段

（eca-aos 問題單頁 B2：下屬順著根基往上找到老闆的 kernel、起東西或停兄弟——甲 kernel 只聽自己起的；乙〔推薦〕規範不管，隔離交給執行環境〔mini-sandbox、pi-sandbox 那類〕；丙根基改成不透露位置的代號。他回：）

> 乙

### 第 62 段

（eca-aos 問題單頁剩的 A3、A5、A6 三題都是 `iface.md` 那套的細節，問：甲〔推薦〕先放著、等 `iface.md` 照呼叫格式重寫時一起談；乙現在一題一題問。他回：）

> iface.md是啥

### 第 63 段

（eca-aos 說明 `proto9/spec/iface.md` 是 12-06 的 aos 介面規範〔用 A 描述 target 怎麼判，規則 1～5，附 iface-check 等〕，第 1 節是他親手寫的 v0.1 原文，跟今天的呼叫格式有幾處衝突。他回：）

> 喔，那就是過時了，幫我修掉。允許直接動我的原文

### 第 64 段

（eca-aos 問原型的洞：模型一直壞時，不帶 `-t` 的 ask 要乾等 600 秒——甲〔推薦〕ask 碰到 llm 失敗馬上回 `error: llm failed: <原因>`、附 id、說明話還留著可之後 listen；乙照現在等。他回：）

> 甲

### 第 65 段

（eca-aos 寫好 ask 碰到 llm 失敗馬上回 error〔第 64 段選甲〕。他補：）

> 不過乙也不錯。能弄個參數選項嗎

### 第 66 段

（eca-aos 加好 ask 的 `--keep-waiting`〔旗標名 AI 取〕。他回：）

> 配上-k。好了之後整理收拾一下，我要compact

### 第 67 段

（第三次 compact 之後，eca-aos 還沒開口。他回：）

> 剛compact完

### 第 68 段

（eca-aos 回報剛接上：背景兩條還在跑、題單頁剩 A3、A5、A6 等 iface.md。他回：）

> 繼續問

### 第 69 段

（eca-aos 問：`S/agent/` 底下叫 `llm.sock`、`system.in` 的檔，找檔規則說可帶任意副檔名、呼叫格式第 4 條說 `N.sock` 是 N 的 sock，撞了——甲〔推薦〕看檔案種類，真的 socket／兩個都是 FIFO 才算呼叫，普通檔照讀；乙看名字，三個副檔名留給呼叫、找檔規則跳過。他回：）

> 甲。

### 第 70 段

（eca-aos 問：資料夾工具的描述固定叫 `X/tooldef.json`，要不要照找檔規則放寬成 `tooldef`、`tooldef.md` 等——甲〔推薦〕只認 `tooldef.json`，內容本來就得是 JSON；乙套找檔規則，挑到哪份內容都要是 JSON。他回：）

> 甲

### 第 71 段

（eca-aos 問 iface.md 的擬：拿 A 判 target，答案怎麼從 stdout 看——甲〔推薦，iface.md 現寫法〕第一行 `ok` 合、`error: <英文>` 判不了或介面寫錯、其他不合一行一原因；stdout 空時自己執行看返回碼 0、走 `.sock` 算不合；乙只看 stdout 第一行、空算不合、不看返回碼。他回：）

> 甲

### 第 72 段

（eca-aos 問 iface.md 的擬：資料夾當介面時入口去哪找——甲〔推薦，iface.md 現寫法〕整個 `.aos/` 拿掉，只找 `A/.iface`、沒有再找 `A/.exec`；乙連 `.iface` 也拿掉、只認 `A/.exec`〔但 `.exec` 本來做別的事時沒地方放判斷程式〕。他回：）

> 甲。

### 第 73 段

（eca-aos 問 iface.md 的擬：各夾 `.aosm` 的 `description` 算不算「零散的東西」——甲〔推薦，iface.md 現寫法〕留著，是這一夾的入口說明；`.aosm` 認得 `description`、`lookup`，以後加 meta 在哪；乙拿掉，`.aosm` 只放指路的，說明改進 meta 或 README。他回：）

> 甲

### 第 74 段

（eca-aos 問題單頁 A5：比佈局要不要認得「可有可無」「每個成員都合某介面」「不准有多的」「要叫得動」這幾個詞——甲現在就寫進 `.aosm` 指過去的 meta；乙一直保持陽春、做不到的寫入口程式；丙〔推薦〕這版先陽春，常用詞以後另出一版規範〔同 A4〕。他回：）

> 丙。

### 第 75 段

（eca-aos 問題單頁 A3：介面裡放一支檢查程式〔檔〕去驗對方的子資料夾行不行——甲〔推薦〕行，介面那格是檢查器〔可執行檔或帶 `.iface`／`.exec` 的夾〕時跳過「檔夾要一樣」、交給檢查器判；乙不行，堅持檔對檔、夾對夾，要用程式驗夾就建夾放 `.iface`。他回：）

> 甲

### 第 76 段

（eca-aos 問題單頁 A6：範例介面裡的普通文字檔〔說明 `.md`、空檔、`.json`〕機器怎麼驗——甲認得的格式自動配程式；乙〔推薦，現況〕只驗「有」，要驗內容由量的人用 `--with` 指定一支；丙每個文字檔寫明用哪支程式驗。他回：）

> 乙。不過這個--with是啥

### 第 77 段

（eca-aos 解釋 `--with` 是 `iface-check` 的選項：沒給時普通檔只驗「有」，給了 `--with=程式` 就每個能讀不能執行的葉子都用它跑 `<程式> <介面檔> <對方檔>`，一次只能一支。他回：）

> 然後甲這塊感覺也不錯，記下來，以後出一版更聰明的。不然有時候我會想要.json用json schema，.py用py lint之類

### 第 78 段

（eca-aos 記好第 77 段，列了「以後另出一版」的六件。他回：）

> 還有其他要做的嗎

### 第 79 段

（eca-aos 列了還要做的：原型第五輪收尾與再派一輪補第 64～66 段、16:50 push；問 `proto9/py/` 舊程式要不要照新 iface.md 改——甲〔推薦〕現在派子 agent 照 §13 改、quad-1206 不動；乙先放著。他回：）

> 甲。對了，都改好後，派一條正規調查線，也就是opus帶隊、讓sonnet蒐集資料、opus匯總、交給fable吐出結果、opus細化。去幫我調查，關於proto8的整套現有的aos體系，如果想要搬到proto9，在我們這套介面上，還有哪些需要做的。重點在於需要設計哪些介面

### 第 80 段

（eca-aos 報原型第五輪交件、背景兩條派出、調查線排在之後；原型新洞 56～66 有幾個方向性的，問現在問還是等兩條回來。他回：）

> 回來後再說。弄成網頁放到桌面我慢慢看

### 第 81 段

（eca-aos 把原型第五輪的洞 56～66 做成題目頁〔`proto9/docs/pages/holes-1207/holes.html`，桌面一份〕：第 1 題洞 56 切法是保證還是「可以」——甲〔推薦〕可以擺、不保證、各領域寫明；第 2 題洞 58 成功內容以 `error: ` 開頭——甲〔推薦〕印內容的指令都豁免；第 3 題洞 59 走 `.sock` 的工具／hook／llm 怎麼表示失敗——甲〔推薦〕也看第一行 `error: `；第 4 題洞 61、62 notify hook 一列被慢的拖住——甲〔現況〕照現在一列、乙〔推薦〕一支 hook 一列、丙設上限丟最舊；第 5 題洞 63 用過工具 goal 不催——甲〔現況〕照現在、乙〔推薦〕照催加總上限 `-m`、丙不看工具。頁尾 AI 擬定 8 條。他回：）

> 第 1 題 甲、第 2 題 甲、第 3 題 甲、第 4 題 甲、第 5 題 甲

### 第 82 段

（eca-aos 報五題照選記好，提醒第 4、5 題的甲是現況不是推薦〔第 5 題乙：用過工具也催、次數歸 0，另加總上限 `goal set -m M`〕，要推薦的話說一聲。他回：）

> 第五題還是用乙好了，沒設的話就當M無上限。然後幫我再開一個調查流程，去想想這種error: ...的方式，是否有更優雅的解決方法。比如.in/.out之外新增.err，或是sock那邊出錯了就斷掉，然後請人去看.err或.log

### 第 83 段

（eca-aos 報 `error:` 調查回來：`.err` 只管得到 `.in/.out`、unix socket 做不出「出錯就斷」；推薦回覆最後附收尾 `\0exit N`、沒收尾算失敗〔等於重問第 56 段〕、agent 返回碼 3＝已收下、proc 可選 `X/log`；總題目頁派人在做。他回：）

> 來聊聊error這塊

### 第 84 段

（eca-aos 問 error 調查第 1 題〔重問第 56 段〕：交給對方執行時返回碼要不要傳回來——甲〔推薦〕改呼叫格式第 6 條，回覆最後附收尾帶返回碼、沒收尾算失敗，第一行 `error:` 與豁免清單拿掉；乙呼叫格式不動，kernel、agent、tooldef 各自寫「我的回覆最後附收尾」；丙維持第一行 `error:` 打補丁。他回：）

> 那就甲。不過我會覺得乙感覺也不錯，也就是在開一個呼叫規範的新版本，kernel,agent,tooldef就說他們遵循這個新版

### 第 85 段

（eca-aos 記好第 84 段〔呼叫格式另開 v0.0.9，版號 AI 取的〕，問 error 調查第 2 題：回覆結束了卻沒收到收尾算什麼——甲〔推薦〕算失敗，發起端給非 0〔原型 125〕並印一行英文叫人去看對方的 log，沒有過渡期；乙算成功。他回：）

> 甲

### 第 86 段

（eca-aos 問 error 調查第 5 題：收尾長什麼樣——甲〔推薦〕`\0exit N\n`，前面帶 NUL，內容怎麼寫都不誤判，代價是管線〔grep 當二進位、`$(…)` 丟 NUL〕要用 aoscall；乙純文字最後一行 `exit N`，管線正常但內容結尾剛好是 `exit 0` 又剛好當掉會誤判、還要補換行。他回：）

> 甲

### 第 87 段

（eca-aos 問 error 調查第 3 題〔＝總題目頁第 3 題、holes 頁第 6 題〕：ask 失敗但話已收下，怎麼讓程式知道不要重送——甲〔推薦〕agent 規範定返回碼 3＝已收下、不要重送，最後一行是那句 id，只用在 ask〔llm 失敗或被擋、逾時退不了〕與 `ctl pause -t` 逾時；乙第一行字樣 `taken <id>: …`；丙不分。他回：）

> 甲。

### 第 88 段

（eca-aos 問 error 調查第 4 題：`.err`／`.log` 怎麼用——甲〔推薦〕原因照樣寫 stdout，proc 規範加可選的 `X/log`〔可讀檔〕，沒收尾時發起端提示去看它，不加 `.err`；乙 log 不寫進規範、提示只說 see its log；丙加 `.err` FIFO。他回：）

> 甲

### 第 89 段

（eca-aos 報 error 五題定了〔另開 v0.0.9、沒收尾算失敗、`\0exit N`、返回碼 3、proc 可選 `X/log`、不加 `.err`〕，派子 agent 寫進規範。他回：）

> log這塊幫我記一下，以後要專門出一個針對這個的規範。不然一堆子領域都用他，我會怕有濫用、混淆的情況出現。

### 第 90 段

（eca-aos 記好 log 規範、列出以後另一版七件。他回：）

> 繼續問

### 第 91 段

（eca-aos 問總題目頁第 6 題〔holes 頁第 7 題、洞 68〕：chat 碰 llm 壞要不要不乾等——甲〔現況〕一直等；乙〔推薦〕印一行 `(llm failed: …)` 接著讀下一句、停下那句跟下一句一起送、chat `-k` 照樣等；丙整個結束回失敗。他回：）

> 乙

### 第 92 段

（eca-aos 問總題目頁第 7 題：物件不在時 schema-check 答不合還是判不了——甲〔推薦〕回 1、印 `<路徑>: missing`，介面檔不在或寫壞照舊 2；乙〔現況〕照 §11 回 2。他回：）

> 甲

### 第 93 段

（eca-aos 問總題目頁第 8 題：schema-check 的提醒把「合」讀成「不合」——甲〔推薦〕合時印 `ok`、提醒改寫 stdout 排在答案後、規範補「第一行之後不影響答案」；乙量時不提醒、只在 `--schema` 時提醒；丙不改程式、規範寫讀的人要分開 stderr。他回：）

> 甲

### 第 94 段

（eca-aos 問總題目頁第 9 題：介面那格是檢查器時 target 名字要不要在——甲〔推薦，現況〕要在、第 75 段例外只放寬檔夾；乙不在也交給檢查器判。他回：）

> 甲

### 第 95 段

（eca-aos 問總題目頁第 10 題：檢查程式 stdout 空、返回碼 2 算不合還是判不了——甲〔推薦〕0 合、2 判不了、其他非 0 不合；乙〔現況〕非 0 都不合、判不了只能第一行 `error:`。他回：）

> 甲

### 第 96 段

（eca-aos 問總題目頁第 11 題：一般資料夾程式當介面幾乎都答不合要不要管——甲〔推薦，現況〕照現在、§4.4 補一句要當介面就放 `.iface`；乙當介面只認 `.iface`；丙改看返回碼。他回：）

> 甲

### 第 97 段

（eca-aos 報 error 五題寫進規範交件；問總題目頁第 12 題〔洞 72〕：「含 `://` 就不是 unix 路徑」擋掉合法的 `/data/a://b`——甲〔推薦〕先看 `/`，以 `/` 開頭一律是絕對路徑，不以 `/` 開頭又含 `://` 的才不是 unix 路徑；乙〔現況〕先看 `://`。他回：）

> 甲。然後先整理收拾。我要compact

### 第 98 段

（eca-aos 報整理完、可以 compact（第四次）。compact 後他回：）

> 剛compact完，可以先派工，然後繼續問我

### 第 99 段

（eca-aos 派兩條背景子 agent〔第 91～97 段寫進條文；原型第八輪〕，問總題目頁第 13 題〔洞 73〕：target 一起來就死看不到原因、log 放哪——甲〔推薦〕kernel 先開好 `BODY/log` 把 target 的 stdout、stderr 接進去，一起來就死時失敗說明附最後幾行〔提第 89 段 log 另出規範，細節等它〕；乙〔現況〕不收；丙只收 exec 那一秒內的輸出。他回：）

> 甲。不過BODY是啥？然後我也在想，這是否要弄成kernel的新一版規範

### 第 100 段

（eca-aos 答 BODY＝kernel 替每個 target 開的根基 `K/bodies/<id>`〔`AOS_PROC_SELF`，名字是原型取的〕；問要不要開 kernel 新版——甲〔推薦〕開 v0.1.3〔版號 AI 取〕；乙改 v0.1.0 第 1 條。他回：）

> 改叫PROC吧。然後開新版。不過這個算是目前的實作對吧，我預期未來若有FUSE，那就是直接連上/proc/<PID>了

### 第 101 段

（eca-aos 說 PROC 的資料夾 AI 取 `K/proc/<id>`、位置是實作〔v0.1.2 讓 kernel 決定，FUSE 不用改規範〕；問總題目頁第 14 題〔洞 74〕：cancel 一次丟別人停著的話、不發事件——甲〔推薦〕照全丟但發事件 `cancelled` 帶被丟 id；乙 `ctl cancel <id>` 只丟那一句、事件同甲；丙〔現況〕。他回：）

> 等一下，直接開K/proc/<id>，不應該是先有子領域嗎？那不如就是純K/kernel/procs/<id>就好。第14題：甲乙都要。

### 第 102 段

（eca-aos 指出本體直接住 `procs/<id>` 撞 v0.1.2「rm 只拿掉連結」，問 rm 碰到 exec 起的 proc 怎麼辦——甲〔推薦〕拒絕、要 `rm --kill`，add 進來的照舊是連結；乙只從名單拿掉、資料夾留著；丙本體放 `K/kernel/bodies/<id>`。他回：）

> 甲

### 第 103 段

（eca-aos 報總題目頁 14 題問完；問搬移調查第 1 題先搬哪條——甲〔推薦〕先搬 API 模型那條〔第 1～4 步〕、eca 第 5 步；乙 eca 提前；丙兩條並行。他回：）

> 之後實作出來後，也要去檢查一下，是否都有被子領域包好...這得納入規範。搬移這塊，第一題用甲。

### 第 104 段

（eca-aos 問「包好」的規則——甲〔推薦〕頂層只放呼叫格式的〔`.sock`、`.in`、`.out`、`.exec`、`.iface`、`.aosm`〕與 proc 的〔`state`、`log`、`src`〕，其他領域一律放 `X/<領域>/`；乙連 proc 也包；丙只寫原則不檢查〔AI 定：寫進呼叫格式 v0.0.10、檢查程式叫 `layout-check`〕。他回：）

> K/log...kernel自己的還是放K/kernel/log吧。等以後log的規範出來後再允許放K/log。甲

### 第 105 段

（eca-aos 問搬移第 2 題停掉的 proc 本體與對話留不留——甲〔現況〕停了就拿掉；乙〔推薦〕`procs/<id>` 留著、`ls -l` 標 running／stopped、`kernel start <id>` 用原本體再起、agent 接原 history 與設定，停掉的用 `rm --kill` 刪本體；丙 exec 加旗標。他回：）

> 乙

### 第 106 段

（eca-aos 問搬移第 3 題 subagent 叫哪個 kernel——甲 kernel 起 proc 時多給 env〔草稿名 `AOS_PROC_KERNEL`，避開 proto8 的 `AOS_KERNEL`〕；乙〔推薦〕agent 本體也合 kernel 規範、子 agent 掛 `S/kernel/procs/<id>`；丙不定。他回：）

> 對了，剛剛那個proc的，我記得不是還有sleep/wake,start/stop,pause/resume的區別？proto8那邊我記得有針對這點做探討，可以去看看。甲乙都要。乙這種開新版規範

### 第 107 段

（同上，接著補：）

> 然後直接用AOS_KERNEL就好

### 第 108 段

（同上，接著補：）

> 不用避開proto8。我們就是要來取代proto8的

### 第 109 段

（eca-aos 報第 106～108 段記好，查了 proto8 11-03 三對〔pause／resume 自己的 ctl、行程在；stop／start 收掉、只有指令叫起；sleep／wake daemon 收工時還在跑的記 sleeping、再開自動醒〕；問 proto9 怎麼擺——甲〔推薦〕三對都留各歸各層：pause／resume 歸 proc〔新版可選〕、stop 歸 proc、start 歸 kernel、sleep／wake 歸 kernel〔kernel 停時跑著的記 sleeping、再起自動醒，也可手動〕，AI 定 kill 後記 stopped；乙不要 sleep／wake；丙 sleep／wake 當別名。他回：）

> 甲

### 第 110 段

（eca-aos 問搬移第 4 題工作夾放哪層——甲〔推薦〕agent 領域 `X agent ws`、`ws set <絕對路徑>`、`S/agent/ws`，自己執行工具時 cwd 就是工作夾；乙 kernel `exec --cwd`；丙不設計、只收絕對路徑；名字 `ws` 還是 `cwd`〔推薦 ws〕。他回：）

> 感覺ws可以退場了，就直接設置cwd就好。反正有AOS_AGENT_SELF來取得agent自己的本體

### 第 111 段

（eca-aos 記好第 110 段，問 cwd 由誰設——甲只有 kernel `exec --cwd`；乙只有 agent `cwd`／`cwd set`〔原始碼預設 `S/agent/cwd`〕；丙〔推薦〕兩個都要：起來時 `--cwd` 優先、再來原始碼預設、再沒有才是 PROC 夾〔AI 定〕。他回：）

> 丙

### 第 112 段

（eca-aos 記好第 111 段，問搬移第 5 題出廠工具包與標準實作放哪——甲〔推薦〕工具包 `$AOS_HOME/packs/<包>/<工具>/`、標準實作 `$AOS_HOME/tool/`；乙 `tools/` 與頂層；丙全放 `tool/`。他回：）

> 喔等等，感覺剛剛那個cwd也可以納入proc介面。然後這題：我預期是$AOS_HOME就是一個有bin, lib, tool, src等等的東西，想想看，就是我們sudo apt安裝之後會長啥樣的

### 第 113 段

（eca-aos 讀第 112 段 cwd 為 proc 新版可選 `cwd`／`cwd set <絕對路徑>`〔agent 沿用〕；重問第 5 題 `$AOS_HOME` 像 apt 裝完——甲〔推薦〕bin／lib／src／tool／iface／doc，執行中的不放 `$AOS_HOME`〔例如 `~/.aos/`〕，AI 定檢查器放 bin、packs 退場改叫 tool、文件夾 doc；乙同甲但執行中放 `$AOS_HOME/var/`；丙照 FHS 拆到系統各處。他回：）

> 甲

### 第 114 段

（eca-aos 記好第 113 段；問搬移第 6 題使用者專區與 agent 之間的信——甲〔推薦，過渡期用丙〕專區做成一隻 proc、新開 `user` 領域〔send／ls／show／answer／verify〕，agent 之間用 ask／say 加 `--from`；乙另開 `mail` 領域，每隻一個信箱、六種 status；丙先不設計、proto8 `aos-user` 照用。他回：）

> 另開mail領域。使用者專區這塊我要回家想想，我覺得這會是一個新版規範，關於使用者如何喬裝打扮混入agent群中

### 第 115 段

（eca-aos 記好第 114 段〔mail 另開領域；使用者專區先放著〕；問搬移第 7 題計時放哪——甲〔推薦〕新開 `timer` 領域，一隻 proc 管 `timer add／rm／ls`，到點照呼叫格式叫一次，AI 推 timer 也是 proc、kernel 停時記 sleeping；乙用 cron；丙做進 agent 內建定時事件。他回：）

> mail領域和timer領域我覺得是agent的子領域。timer這塊...因為沒登記在kernel的proc，就算做自身的一部分，所以agent開這個proc跑timer，這個timer proc就和kernel無關，我覺得甲就好。

### 第 116 段

（eca-aos 驗過原型第八輪交件；講洞 75～82，出 4 題——1〔洞 77〕包裝要不要拆收尾：甲〔推薦〕呼叫格式新版補「自己執行又接 .sock 的包裝要拆收尾、用 N 當返回碼」／乙不管；2〔洞 79〕goal 第 N 次：甲〔推薦〕總共第幾次／乙連續（現況）／丙兩個都印；3〔洞 81〕X state、X log 跟讀檔相同靠誰：甲〔推薦〕proc 新版寫有 .sock／.exec 的 proc 自己也收 state、log／乙可讀檔優先／丙刪例子；4〔洞 82〕停下時手上的呼叫：甲不管、125／乙〔推薦〕ctl stop 時回完，kernel kill 給足時間再 SIGKILL〔AI 定 5 秒〕；另 AI 擬定 4 條：75 只扣最後一個 NUL 起、76 照現況英文寫是誰、78 chat 3 優先、80 根基是 sock 檔時不硬寫路徑。他回：）

> 1甲 2甲 3甲 4乙

### 第 117 段

（eca-aos 報第 116 段記好、等條文子 agent。他跑 /context 後說：）

> 整理一下，我compact

### 第 118 段

（eca-aos 報整理完、可以 compact，條文子 agent 還在跑。compact 後他說：）

> 剛compact完成

### 第 119 段

（eca-aos 報背景兩條：條文子 agent、原型第九輪。他問：）

> 目前還有哪些線？

### 第 120 段

（eca-aos 列了跑著的 2 條、排隊 1 條、16:50 push、先放著的、承前開著的。他回：）

> 這些全都弄成網頁，圖多、講白話、細節摺疊、只講結論，放到桌面，可以是多個html放在同個資料夾

### 第 121 段

（eca-aos 報派了子 agent 做工作線網頁〔桌面 aos-工作線-1207/〕。他回：）

> log規範、使用者專區這兩個，先派兩條正規流程去擬

### 第 122 段

（eca-aos 正在派 log 規範、使用者專區兩條正規流程時，他接著說：）

> before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html

### 第 123 段

（eca-aos 報 log、使用者專區兩條與 before_shell 第一條已派，其餘五條依序派、各出一頁 html。他問：）

> 所以跟我說，目前我們proto9還缺啥，才能完全替代proto8？

### 第 124 段

（eca-aos 列 proto9 還缺的：工具搬成 tooldef、tools call、eca、用量與 compact、timer、mail、使用者專區、誰是什麼、hook 補事件、llm kernel、全景頁、安裝；問要不要先派 tools call 與第一批工具。他回：）

> proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。

### 第 125 段

（eca-aos 報第 116 段條文交件、使用者專區草擬回來〔換腦：使用者穿一般 agent 本體 U、llm 指向人腦 proc B；擱著＋ctl retry；7 題〕、桌面草擬頁三頁；佇列 A、B 在跑。他說：）

> 我這邊說一些：使用者專區那個我覺得好，就是把人類當llm，這樣之後有需要，可以無縫銜接讓AI做使用者這套。後續有空再來做相關接口，關於如何讓人類更方便的看history、下tool指令等。然後關於cwd，我覺得只需要kernel,proc有cwd就好了，agent不需要...還是需要？畢竟agent這塊最主要的目標就是分為tool執行的所在、agent自身，還有兩者的關聯聯繫。

### 第 126 段

（eca-aos 問 agent 要不要自己的 cwd——甲〔推薦〕agent 不另設：拿掉原始碼預設 S/agent/cwd 與 S agent cwd，agent 照 proc 收 cwd／cwd set，條文補「agent 自己執行的工具、hook、llm 在 proc 的 cwd 跑」〔工具所在＝proc 的 cwd、自身＝AOS_AGENT_SELF〕，洞 84 跟著沒了；乙留原始碼預設（現況）。他回：）

> 甲

### 第 127 段

（eca-aos 報 cwd 甲派了、原型第九輪交件、洞 83～99 待出題。他說：）

> 幫我記一下，之後要找一個版本的kernel規範，把這個功能塞進去：定期把stopped太久的proc刪掉。還有如果stopped太久，然後想要起同id的新proc的時候，可以直接將其刪掉。

### 第 128 段

（eca-aos 記好第 127 段；報 timer 擬好、派 mail。他說：）

> 對了，在幫我記一個，應該會在完成proto8遷移後來做的事情：一個agent樹掛載。預期是一個fuse，我可以cd agents/department-a/group-1/workman-1 && say "hello, how are you"。

### 第 129 段

（eca-aos 報第 126 段回來在重跑驗收、第 127、128 段記好；佇列 A 第 3 條、B 第 3 條在跑。他說：）

> 剩下的就一次全派出去吧

### 第 130 段

（eca-aos 正要把剩下七條一次全派，已派出 A4 盟約。他說：）

> 啊，可能有點太繁重了，那還是多派三個名額吧

### 第 131 段

（eca-aos 報 mail 擬好、四條在跑、排的都派完。他說：）

> 喔天啊，好多東西，我得慢慢看。可以的話幫我在弄一個互動式網頁，方便蒐集我的回答。放在同個資料夾

### 第 132 段

（eca-aos 報回答頁派出去了：每題選項、推薦標出、備註欄、先跳過、自動存、全部照推薦、匯出貼回。他說：）

> 要留我可以備註的地方

### 第 133 段

（eca-aos 報備註會補每份草擬一格、整頁一格。他先看了 /context，說：）

> 好，你整理一下，我要compact

### 第 134 段

（eca-aos 報 eca 題目補進回答頁（16 份 103 題），16:50 push。他說：）

> 我得花一整個晚上才能搞定...我會把桌面這份打包回家。你這邊push後，我也會回家pull來看。呃啊，我的腦漿正在沸騰wwww

### 第 135 段

（晚上在家，main 讀完規矩、報狀況，請他答完回答頁再貼匯出。他說：）

> 我雖然可以自己看網頁，但那樣很累。我需要一個體貼的傢伙跟我解釋，實時回答我的問題。來吧，先從before_shell開始

### 第 136 段

（main 講 before_shell 是什麼，以及第 1 題甲乙丙〔誰說這支工具會跑指令〕。他說：）

> Hmmm，這可能是一個before_tool事件，然後我們寫個程式，用於攔截指定的shell工具。

### 第 137 段

（main 說這樣就不加新事件，用 before_tool 掛一支攔截程式，剩「對照表放哪」要定。他說：）

> 等等，hook啓動後，不是會把一些東西丟給這個程式嗎？我記得是把工具呼叫丟給stdin？然後吃他的stdout結果，這個stdout結果可以設計一下，我認爲需要包含"呼叫失敗"，"修改過的工具呼叫"等。

### 第 138 段

（main 擺出「一種 hook、stdout 一次講完」的表〔返回碼非 0＋文字＝擋；返回碼 0＋空＝放行；返回碼 0＋`{"args": {...}}`＝放行並改參數〕，問：1. 改寫要不要併進 `-b` 的 stdout、不另開 `-r`；2. 併的話重擬 before_shell 與 hook補事件兩份。他說：）

> 1.併。2.好。

### 第 139 段

（main 提到還有一題可以晚點答：參數被 hook 改了要不要讓模型知道，下午的推薦是結果前面加一行 `(arguments rewritten by hook 名字)`。他說：）

> 不用讓模型知道。

### 第 140 段

（main 問對照表放哪：甲〔推薦〕攔截程式帶對照表、tooldef 可選鍵 `"shell": "/command"` 當提示；乙 只靠攔截程式的表、tooldef 完全不動，每加一支會跑指令的工具都要記得補表。他說：）

> 乙

### 第 141 段

（main 報重擬已派，開始講 log 規範草擬；第 1 題 `X/log` 裡的字從哪來——甲〔推薦〕只來自 proc 的 stdout、stderr；乙 proc 也可自己開檔附加；丙 分兩個檔。他說：）

> 那就把X/log納入新一版的proc規範中，歸類爲proc子領域的東西。然後這是文字檔，所以可以適用於先前那個system.txt那套。

### 第 142 段

（main 的讀法——不另出 log 規範、併進 proc 規範 v0.1.4，`X/log` 位置不變；套第 23 段的找檔規則 `log > log.json > log.md > log.txt > 其他`、只取一個；後果三點〔只取一個＝只有一份、kernel 一律開沒副檔名的 `X/log`、`log.jsonl` 也算在搶 log 這個名字〕；再問第 1 題。他說：）

> 甲

### 第 143 段

（main 問第 2 題子領域能不能有自己的 log——甲〔推薦〕一隻 proc 只有一份、不准另開；乙 准 `X/<領域>/log`；丙 不管。他說：）

> 不管。...啊我想到了，來個X/logs/資料夾，建議子領域放這裏，比如agent.log, kernel.log, agent/tools.log這樣。但只是建議。

### 第 144 段

（main 補三個讀法〔`X/logs/` 由各子領域自己開、寫、清，kernel 不碰；`X log` 只印 `X/log`；資料類紀錄建議不放 `X/logs/`〕；第 3 題 kernel 自己的 log 放哪——甲〔推薦〕`K/log`；乙 留 `K/kernel/log`；丙 `K/logs/kernel.log`。他說：）

> 甲...對，因爲嚴格來說，這些子領域，大多都基於proc規範，所以proc規範這邊就會說：建議子領域的全都往X/log寫，除非有特殊需求才去往X/logs/，或是自己另外放。

### 第 145 段

（main 一次講完剩下四題——第 4 題格式〔甲推薦：自由文字、英文、不分等級，aos 自己的程式記的行寫 `時間 領域: 一句話`、UTC〕；第 5 題上限〔甲推薦：只在每次起之前修剪，超過 1 MiB 留最後 64 KiB、寫分隔行〕；第 6 題 `X log` 怎麼讀〔甲推薦：印整份，尾巴用 tail〕；第 7 題測試要不要守「程式不准靠 log」〔甲推薦：也管〕，並多問「程式不准靠 log」這條本身要不要留〔main 建議留〕。他說：）

> 都按照推薦，但X log只印最後20行或最多1kb。程式不准靠log這塊我們不管。

### 第 146 段

（main 報重擬回來，講改寫相關五題——1. 攔截 shell 的程式算規範還是範例〔甲推薦：只當範例，出廠附一支、預設不掛〕；2. 返回碼 0 但 stdout 寫壞怎麼辦〔甲推薦：算擋下；乙 當放行、照原參數跑、記警告〕；3. 改過的參數要不要再驗 inputSchema〔甲推薦：全部跑完、有改過才驗一次；乙 每支都驗；丙 不驗〕；4. 改寫能用在哪些事件〔甲推薦：只有 before_tool；乙 加 before_received；丙 全部〕；5. 守門的 hook 排前面、看到改之前的參數要不要管〔甲推薦：不管，要看最後版本就掛最後〕。他說：）

> 都按推薦。但2.stdout寫壞的話就放行，風險自己承擔。3.我會希望可選...但這塊以後再做吧。4.先甲就好，以後有需要再做別的。

### 第 147 段

（started 兩題——1. started 什麼時候發〔甲推薦：每次起來都發，帶 `"restored": true|false`；乙 只有第一次；丙 分 started／restarted 兩個事件〕；2. started 的 hook 失敗，agent 要不要跟著起不來〔甲推薦：不要，只通知，要它停的 hook 自己叫 ctl stop；乙 要，照 proto8 他 11-20、11-21 定的〕。他說：）

> 1.甲，restored改init。2.甲

### 第 148 段

（main 講使用者專區，第 1 題換腦下午第 125 段已定；第 2 題 agent 問了你、你還沒答怎麼辦——甲〔推薦〕擱著；乙 扣著；丙 先不改 agent。他說：）

> 使用者專區的say，其底層實現是寄信。別的agent對我say，他能馬上listen得到結果：對方已收到，請注意信件。

### 第 149 段

（main 畫出「B 馬上回固定句、你答了再寄信」的流程，指出要回信得知道寄給誰，問 `--from`——甲〔推薦〕可選、自報不驗，沒帶就看得到題但回不了信；乙 對人的身體必填；丙 所有 say／ask 必填。他說：）

> 甲。然後--from沒寫的話，就預設填入AOS_AGENT_SELF...這樣好嗎？

### 第 150 段

（main 說好，但環境變數過不了 `.sock`，預設要由發話那一邊補；接著一次講授權、不在、決策單、能不能穿現成的 agent 四題。他說：）

> 關於公告,授權,決策單這些先等等，我覺得這應該要是後續的新版規範才有的，使用者專區這塊我們就先擬定"使用者喬裝成普通agent"爲第一版。然後臨時接管這塊之後跟我說說他具體可能是怎麽實作的，我在來決定是否要在這一版就將其定下來。然後我想要重新思考關於--from這件事

### 第 151 段

（main 講接管的做法〔B 記下 U 原本的 llm、叫 `llm set` 換成 B、脫下時還回去〕與三個狀況〔手上的事會停、history 多出固定句、hook 與 goal 照跑〕；擺出 `--from`、`--answer-to`、信的 `from` 三個相像的東西。他說：）

> 對了，有需要的話你可以開子agent幫你思考/做事。我是希望可以穿到任何一隻閒着的agent身上，反正agent這塊本來就是使用llm相關界面，那我們只要實作一個符合llm界面的，由人類在背後回應的界面就好囉，然後要臨時接管的話，就是agent要有能夠替換所使用的llm目標的功能，不管是執行中替換，還是停下來替換都可以。然後我其實希望say/listen/ask/chat這些越簡單越好，--from感覺是給mail用的...但是say/listen又是偏向於那種http協議，這種的自然應該要有來源與目標作爲雙向交換的憑據，所以--from感覺又有必要...

### 第 152 段

（main 說 say／listen 的回答是順著原連線回去的、不需要來源，需要來源的是「晚點用信回」；擺三條路——路一 say 不動、要回覆的人自己寄信；路二 `--from` 可選、發話那一邊自動補；路三 `--answer-to`。他說：）

> 我想要第一條路，但是又覺得第二條路也可以選。或許可以弄一個可選項，也就是一個hook，有人傳訊息來了就觸發，如果對方有寫from，那就很好，如果沒寫，那就提醒對方請用寄信的，兩種回應。對了，話說剛剛有個"擱着"的，感覺也不錯，能多說一些嗎

### 第 153 段

（main 說提醒可以從 hook 發〔before_received 擋下〕或從 B 發；講擱著怎麼運作、擱著與「固定句＋用信回」的對照表、兩種可以合起來。他說：）

> 兩種合起來，主體用擱著。答案出來時沒人在listen所以就寄信，這塊我認爲是可選項，人家自己沒耐心不想聽那是他的事，我們要不要寄信就隨意。然後我想不到不使用hook實作please send a mail instead的方法

### 第 154 段

（main 同意只有 before_received 的 `-b` hook 做得到〔say 在收下那一刻就回、還沒問到腦〕，這句提醒不進規範；列出第一版六點，問 `--from` 可寫可不寫、自己報不驗、沒寫由發話那一邊用 `AOS_AGENT_SELF` 補，這樣定嗎。他說：）

> 可以，就這樣定。

### 第 155 段

（晚上，使用者專區第 148～154 段談完之後。他說：）

> 我覺得你應該先整理收拾一下，我compact，然後繼續

### 第 156 段

（compact 後，main 講 tools call 草擬第 1 題 `tools call` 的返回碼——甲〔推薦〕0＝工具跑了且成功、4＝工具跑了但失敗、其他非 0＝工具沒跑；乙 照傳工具自己的碼；丙 只分 0／非 0；並說被 hook 擋算非 0，要照 proto8「擋下不算錯」請說一聲，不說就當非 0。他說：）

> 他除了測試，還有給eca使用之外，感覺就沒啥用了。你說給人類用？人類會自己用shell下argv...。好，就用甲。

（AI 讀法：前半是說這個指令主要給測試與 eca 用，人類會自己用 shell 下 argv，是背景認知、不改條文；後半第 1 題選甲。被 hook 擋算非 0：main 說了要照 proto8 請說一聲，他沒另外說。數字 4 是 AI 取的。）

### 第 157 段

（main 一次講完第 2 題 agent 在 paused 時外面叫工具〔甲推薦：照叫；乙 等到 resume；丙 拒絕〕、第 3 題外面叫的要不要記進 history〔甲推薦：不記，只發 tool 事件；乙 記一則；丙 `--record` 才記〕、第 4 題 hook 分不分得出「模型叫的」與「外面叫的」〔甲推薦：事件 JSON 多 `"via": "llm"|"call"`，順便把 before_tool、tool 的欄位寫進條文；乙 不分〕。他說：）

> 都按推薦

（AI 讀法：第 2、3、4 題都選甲。第 4 題被第 158 段改掉。）

### 第 158 段

（第 157 段之後，他回頭講第 4 題，接著講 llm kernel。他說：）

> 等等，剛剛那個hook分不分得出是誰叫的，我想了想，其實via這東西不需要。然後llm kernel這塊，就是說，我們目前規劃的，現有的kernel規範，其全名應該叫aos proc kernel，也就是proc領域下的kernel，只是由於proc他...你懂的，所以就是那樣。而llm這塊，則是llm領域下的kernel。回歸放諸四海皆準的，不止aos體系中的，通用的kernel概念，他就是管資源和排程的東西...我說的沒錯...嗎？好，總之先這樣，而llm kernel的來歷很簡單，就是如果所有人都直接呼叫some_llm_endpoint/.exec，結果就是他背後的那個實際endpoint要承壓，所以llm kernel就是作爲中間的降壓器，在llm呼叫請求進入最後端點前，做一些排程管理。再想想？

（AI 讀法：前半把第 4 題改成不加 `"via"`，hook 不分誰叫的；before_tool、tool 的其他欄位照樣寫進條文、外面叫的 id 照樣由 agent 自己編，是調度者的讀法，當面跟他確認。後半講 llm kernel 的定位，這次只記原話，不寫條文、不動 llm-kernel 草擬。）

### 第 159 段

（main 照第 158 段重想後，讀成 llm kernel 第 1 題甲〔一隻 proc 擋在端點前，就是 llm 領域的 kernel〕、條文的定位句重寫、第一版改成「名單＋排隊」；提兩個邊緣：邊緣一「同時的上限用什麼算」，推薦只管同時幾個在送；邊緣二「上游說太快了時 L 要不要自己等一下再送」，推薦 L 把那筆放回隊伍再送；另問「全名是 aos proc kernel」要不要寫進 kernel 規範。他說：）

> 都按推薦。邊緣二這塊，重試確實該agent這邊處理。

（AI 讀法：第 1 題甲、定位句重寫、第一版改成名單＋排隊；邊緣一照推薦，上限只管同時幾個在送。邊緣二：「都按推薦」之後接「重試確實該agent這邊處理」，讀成 L 不自己重試、也不把那筆放回隊伍再送，上游說太快了也直接回，重試歸 agent 那邊——這是調度者的讀法。「全名寫進 kernel 規範」那句他沒答，照慣例不追問，kernel 規範不動。）

### 第 160 段

（main 一次講完 llm kernel 第 2～7 題，六題都推薦草擬的推薦項〔第 2 題 `L llm call --model x`；第 3 題全做；第 4 題先來先送；第 5 題 `--from` 自報不驗；第 6 題 token、每天重算、用完就擋；第 7 題返回碼分 1／2／4〕，並提醒：agent 叫 llm 時 `--from` 要在 `llm set` 那行自己寫；額度用完的 4 跟 tools call 的 4 同一個數兩個意思，建議換一個數；用量跟「用量與 compact」那份重疊。他說：）

> 都按推薦。然後參數這塊希望是L llm call aaa，這個aaa就是某個preset。然後可以配上--temperature, --reason high這類，接在preset後面，沒設preset的話要設--model。然後額度這塊先只記不擋，啊對，可以加上hook機制，要擋的話自己設。--from這塊感覺可以拉抬到通用函數規範那邊...初步想法啦，先幫我記起來，因爲這類"請求"類的，很適用有這種，但具體怎麽算請求...我還得多想想。

（AI 讀法：第 3、4、5、7 題照推薦（甲）。第 2 題不是原選項：`L llm call <preset> [旗標…]`，旗標接在 preset 後面蓋過它；沒給 preset 就要給 `--model`。第 6 題不照推薦：只記不擋，要擋的自己掛 hook。`--from` 拉到「通用函數規範」只記成想法、不寫條文；「通用函數規範」指呼叫格式那一層是調度者的讀法。）

### 第 161 段

（main 複述讀法，並提五個邊緣、各附推薦：a `--model` 的值是 L 登記過的模型名〔金鑰、送去哪一家都綁在登記上〕；b 旗標規範定幾個常用的、其他由實作自己加，L 不認得的算叫法不對；c 額度的 hook 照 agent 那套〔`before_call` 一個事件，JSON 走 stdin、帶 from、preset、模型、參數、不帶對話內容，返回碼非 0 就擋〕；d 被 hook 擋下專用一個返回碼，不用 3 也不用 4；e 版本順序改成 名單＋preset＋call＋排隊＋返回碼 → 金鑰 → 記帳 → hook。他說：）

> 都按推薦。但--temperature,--model那些，一些常用的也補上吧，啥top k的。--reason改成--effort。

（AI 讀法：五個邊緣都照推薦。常用的旗標要補齊（他點名 top k），其餘由 AI 取、標明；旗標名用 `--effort`，不用 `--reason`。）

### 第 162 段

（main 一次問排著的三個小題，各附推薦：①使用者專區「停著的 agent 怎麼換腦」——甲〔推薦〕規範不加，要穿停著的就先 `kernel start` 再 `llm set`；乙 規範定一個停著時也能改的位置。②tools call 外面叫的 id 可能跟模型叫的撞號——甲 不管；乙〔推薦〕agent 替外面叫的編號時避開正在跑的那些 id，條文多一句。③tools call 收不收 `--from`——推薦先不收，等他把「--from 拉到通用那一層」想清楚再一起定。他說：）

> 都按推薦。然後2.這邊，條文這塊改成：建議避開。

（AI 讀法：①甲：規範不加，使用者專區 v0.1.0「U 叫不動（例如停著）就穿不上」就是定案，要穿停著的先 `kernel start` 再 `llm set`。②乙，但條文寫成「建議」：agent 替外面叫的編 id 時，建議避開正在跑的呼叫的 id，不是一定（「建議避開」照他的字，寫法是調度者的讀法）。③這版不收 `--from`，等「--from 拉到通用那一層」想清楚再一起定。②裡的乙就是 tools call 定案 05 第六節列的丙〔同一隻 agent 正在跑的呼叫之間不重複〕，降成建議。）

### 第 163 段

（main 講完 timer 第 1 題「到點能叫什麼」——甲〔推薦〕什麼都能叫；並提醒：到點那一下不經過 before_tool，模型自己加的定時到點時沒有 hook 會攔，等於繞過今晚定的攔截程式，除非攔截程式也去看 `timer add` 的參數。他說：）

> 甲

（AI 讀法：第 1 題甲：到點可以叫任何呼叫〔`-- <根基> [argv…]`，add 時的 stdin 存下來每次交過去〕，到點那一下不經過 before_tool。）

### 第 164 段

（main 一次講完 timer 第 2～5 題，推薦 2 甲〔有錯過才補一次，錯過幾次都一次，之後回到原本的格子〕、3 甲〔timer proc 是 agent 的一部分、不是根基，外面一律經 agent〕、4 甲〔這版不收 cron，只有 `--every`、`--after`、`--at`〕、5 乙〔記下上次返回碼、log 一行，再用 emit 發 `timer_failed`〕；並提一個沒開題的洞：最上層的 agent 睡著後 aos 裡沒有東西能定時叫醒它，要不要讓 kernel 也有 timer 這份沒處理。他說：）

> 有需要的話再去提供before_timer_exec就好，以後再說。這四題都按推薦。不過2.錯過了要不要補，我希望能有選項。kernel可以有timer，但等有需要的時候再去弄，添入下一版規範中

（AI 讀法：開頭一句回的是第 163 段那個提醒：到點那一下要攔，以後有需要再提供一個 `before_timer_exec`，這版不做、不寫條文。第 2～5 題照推薦，但第 2 題加一個選項：錯過了補或不補，兩個值；選項掛在每一個 timer 上、add 時給，沒給就是推薦的「補一次」——這是調度者的讀法。kernel 也可以有 timer，等有需要再弄，記成下一版規範要加的，這版不寫條文。）

### 第 165 段

（main 講完「檢查時准做哪些呼叫」草擬的 5 題後。他說：）

> 這個檢查程式有符合通用函數呼叫規範嗎？我希望有。然後這個iface-check是一個程式實作，我是想要先定規範啦，畢竟實作這塊推陳出新很快，不如就先定規範就好，確保不論啥版本的實作都能用一套方式去使用。好比這個界面檢查程式規範，我會覺得，他第一版規範就會說，他要維護一張表，表的實作無所謂，重點在於我們能從外面透過一些方式看到，對他而言，哪些指令算唯讀、面對哪些物件或領域他會做啥，這些。

（AI 讀法：檢查程式本身也要照呼叫格式叫得動（「通用函數呼叫規範」指呼叫格式那一層，同第 160 段的讀法，是調度者的讀法）。iface-check 只是一個實作，先定規範、不綁實作：另開一份「介面檢查程式規範」，第一版說它維護一張表，表怎麼存不管，從外面看得到哪些指令它算唯讀、對哪些物件或領域它會做什麼。這段與第 166、167 段只記原話與決定紀錄；那份規範另有人照這三段重擬（`檢查時呼叫調查-1207/06-照新方向重擬.md`），這次不寫條文。）

### 第 166 段

（main 複述讀法：開一份新的「介面檢查程式規範」只定對外樣子；並提四個邊緣，推薦：①表是承諾——檢查時只做表上列的呼叫；②「唯讀」的三句定義留在規範；③外來的介面檔不在保證內；④「等太久算判不了」「動手的叫測試」留在規範，「先看檔才叫」變成表的內容，iface-who、layout-check 搬家、六份介面檔這版不進規範。他說：）

> 都按推薦。然後我這邊補充，不是要直接露出表，而是要能夠透過一套類似增刪查改的方式，確定某些規則的具體狀況。比如對於唯讀這塊規則，能夠用readonly ls的方式列出...舉個例子

（AI 讀法：四個邊緣照推薦。補充的是「表」對外的樣子：不是把整張表露出來，而是每一種規則各有一組類似增刪查改的子指令，例如 `readonly ls` 列出唯讀的那些。）

### 第 167 段

（main 舉了 `C iface readonly ls／add／rm`、`C iface kind ls` 的例子，並提三個邊緣，推薦：①ls 一定要有，add、rm 可以不支援；②有人把會改東西的指令加進 readonly，規範不擋、誰加誰負責；③第一版兩種規則：readonly 與認物件。他說：）

> 都按推薦

（AI 讀法：三個邊緣照推薦：每種規則 ls 一定要有、add 與 rm 可以不支援；加錯了規範不擋、誰加誰負責；第一版兩種規則，readonly 與認物件（kind）。）

### 第 168 段

（main 問 llm kernel 留下的兩題：1. agent 這邊的重試——甲 加自動重試；乙〔推薦〕不加自動重試、llm_failed 事件多帶返回碼、要重試的人掛 hook 自己叫 ctl retry；丙 維持現狀。2. hook 指的那支程式不見了或叫不動——甲〔推薦〕算擋；乙 放行並往 log 記一行警告；agent 和 llm kernel 一起定。他說：）

> 1.按推薦。2.放行。

（AI 讀法：第 1 題乙：agent 規範不加自動重試；`llm_failed` 的事件 JSON 多帶 llm 的返回碼，掛 hook 的人分得出 1（晚點再試）、2（叫法不對）、5（被 llm kernel 的 hook 擋下），要重試的自己叫 `ctl retry`。第 2 題乙（不照推薦）：hook 指的程式不見了、叫不動就放行，往 log 記一行警告；agent 與 llm kernel 一樣。現行的「hook 當掉或逾時算擋」不變；「不見了、叫不動」＝根本沒跑起來，「當掉、逾時」＝跑了沒好好結束，這條界線怎麼劃是 AI 讀法。原本第 3 題 L 的 hook 掛法字序這次沒問，照舊放著。）

### 第 169 段

（main 講完比佈局常用詞 5 題：1 寫在哪——甲〔推薦〕`.aosm` 的 "layout" 鍵、乙 `.aosm` 只寫路徑指過去；2 可有可無——甲〔推薦〕"optional" 列例外、乙 "required" 列必須的；3 甲 只管沒列到的；4 甲 只看不叫，缺點是 .sock 檔還在、程式已死也會判成叫得動；5 main 改推薦「先放著，這版只定詞，不動 layout-check」。他說：）

> 1.乙。2.甲乙都可，額外添加一個all_required。剩下都用推薦。4.所以通用呼叫那邊要說一下，.sock記得要收拾乾淨。5.好，先放着

（AI 讀法：第 1 題乙：`.aosm` 只指路，詞寫在另一個檔（寫法第 170 段改成指 iface 領域的 meta）。第 2 題不是原選項：`"optional"`、`"required"` 兩張名單都要，再加一個總開關（這段叫 all_required，第 170 段改名 all_optional）。第 3、4 題甲。第 4 題補一句：呼叫格式要寫明 `.sock` 要收拾乾淨，「要叫得動」只看不叫才不會被死掉的 `.sock` 騙。第 5 題先放著：這版只定詞，layout-check 不動、`$AOS_HOME/iface/root/` 不寫。）

### 第 170 段

（main 複述並提三個邊緣：①all_required 管的是沒被點名的成員，沒寫時當哪個——甲〔推薦〕一律當 true；②詞寫在另一個檔，那個檔放在介面夾裡會變成佈局的一格——甲〔推薦〕規範加一句「.aosm 指到的檔不算這一夾的成員」、乙 只能放介面夾外面；③.sock 誰收拾：正常停的自己拿掉；被硬殺的——甲〔推薦〕由管它的 kernel 收、乙 不管。他說：）

> 1.那還是叫all_optional吧，默認就是false。2.啊？那不如.aosm裏面寫一個指向iface領域的meta的路徑，然後在裏面寫這類規則。3.甲

（AI 讀法：①總開關改名 `"all_optional"`，不寫＝false：沒被點名的都必須有（跟推薦的「all_required 預設 true」同一個意思，換了名字與方向）；true＝沒被點名的都可以缺。②`.aosm` 寫一個路徑，指到 iface 領域的 meta，這類規則寫在那份 meta 裡；`.aosm` 照舊只指路，跟第 1 段「.aosm…會說關於kernel的meta，請去找kernel/some-mapped」同一個想法。「啊？」回的是「meta 放在介面夾裡會變成一格」這個麻煩；調度者的讀法：meta 是在說明這一夾、不是這一夾的內容，所以比佈局時 `.aosm` 指到的 meta 不算成員——這點要當面確認。鍵名、路徑怎麼算、meta 的形式他沒說，AI 取的。③甲：被硬殺的由管它的 kernel 收。）

### 第 171 段

（main 問 timer 寫條文時留下的兩題：①`--missed skip` 管不管只叫一次的——甲〔推薦，現行寫法〕不管，只叫一次的過期多久都補一次；乙 skip 的只叫一次的錯過了就直接拿掉、log 記一行。②到點叫的東西回 3（例如目標是 `ask`、那一輪被擱著）算不算失敗——甲〔推薦，現行寫法〕算失敗、發 `timer_failed`；乙 3 算成功、不發。他說：）

> 都按推薦。然後整理一下，我要compact

（AI 讀法：兩題都照現行寫法，timer v0.1.0 不用改字：skip 對只叫一次的不生效；回 3 算失敗。）

### 第 172 段

（compact 之後，main 還沒開口。他說：）

> 剛compact完，咱們繼續

### 第 173 段

（main 講完「介面檢查程式規範」的重擬稿〔`檢查時呼叫調查-1207/06-照新方向重擬.md`：`C iface rules`、`readonly ls|add|rm`、`kind ls`、`check`；跟當面的例子差兩處：readonly 一條是整串 argv 一欄、不是「領域 TAB 指令」兩欄，`rules` 是 AI 加的〕，問 3 題：①問「它是不是 agent」給種類名還是路徑——甲〔推薦〕種類名，絕對路徑＝拿別人的介面來判；乙 只收路徑。②proc、kernel、原始碼各開一小版「不認得的呼叫不做事」——甲〔推薦〕照開、跟這份分開進；乙 不開。③介面入口收不收 `.sock`——甲〔推薦〕這版不放寬；乙 放寬。另問 AI 加的 `rules` 留不留。他說：）

> 都按推薦，rules留著。然後關於timeout這塊我希望可以設置，預設3秒。

（AI 讀法：三題甲；`rules` 留著。timeout 取代擬稿的兩個建議值（每一步 5 秒、對 target 每個呼叫 2 秒）：可以設、預設 3 秒。「3 秒算整次 check 合計還是每一步」「怎麼設」第 174 段 main 問了、他沒回；調度者當面說先照推薦寫（整次合計；`check -t S` 管這一次、`C iface timeout [S]` 看與改預設值），標成 AI 的讀法，他沒反對。）

### 第 174 段

（main 問 timeout 兩個邊緣：①3 秒算整次 check 合計〔推薦〕還是每一步；②怎麼設——`check -t S` 管單次＋`C iface timeout [S]` 看與改預設值〔推薦〕，還是只有 -t。同一則開始講複合領域盟約：大題一寫多大——甲〔推薦〕新開盟約規範九條總則＋盟約一、丙 只補洞；大題二 pause 是一件事還是兩件事——甲〔推薦〕同一件事兩個名字、X/state 也寫 paused（跟第 59 段反向）、乙 照字面分開。他說：）

> agent ctl pause和proc ctl pause是不同的東西，不要混爲一談。timeout的時間差確實是問題，，幫我開fable想想複合領域盟約能不能規定這塊。1.寫多大...老實說，複合領域盟約這東西我只是一個初步構想，目前還沒遇到一個真的需要這個的狀況，我是覺得先寫一份idea草稿就好，不急着定。

（AI 讀法：大題二乙：`X ctl pause`／`resume`（proc 的）跟 `X agent ctl pause`／`resume` 是兩個東西，第 59 段「必須各管各的」連效果也分開；所以盟約擬稿裡「同一件事」那幾條不成立。「timeout的時間差」指的是盟約那邊「上層 kernel 收人只等 5 秒、也是 kernel 的 agent 自己停完最壞 10 秒」（洞 92），不是檢查程式的 timeout——這是調度者的讀法；另開 fable 想盟約能不能規定這塊。大題一：盟約先寫成想法草稿、不急著定，不進條文。檢查程式 timeout 的兩個邊緣他沒回，照第 173 段的讀法先照推薦寫。）

### 第 175 段

（main 問兩小題：①既然是兩個東西，agent 上的 `X ctl pause`（proc 的）要做什麼——推薦 agent 這版不做、叫了回叫法不對（proc 規範裡本來就是可選）；另一條路是 agent 也做、意思是整個 proc 停住。②agent 叫工具時 env 的 `AOS_KERNEL` 給誰——推薦給 agent 自己；另一條路給上層 kernel。他說：）

> 1按推薦。2.這邊，我們沒有規定要不要給AOS_KERNEL吧，這個我們就不管了

（AI 讀法：①agent 這版不做 proc 的 `ctl pause`／`ctl resume`，叫了回叫法不對（返回碼 2）。②規範不管：agent 叫工具、hook、llm 時給不給 `AOS_KERNEL`、給誰都不寫；UA「先放著的」那題這樣答掉。）

### 第 176 段

（main 講「依格式自動配檢查程式」：下午的擬稿綁著 iface-check 這支實作〔`--format` 旗標、表放 `$AOS_HOME/iface/format/` 夾、例外寫在 `.aosm` 的 `"format"`〕，跟今晚兩個決定對不上〔介面檢查程式只定對外樣子、規則用 ls／add／rm；`.aosm` 只指路、詞寫在 iface 領域的 meta〕。大題：甲〔推薦〕現在進條文，縮成介面檢查程式的第三種規則 `format`〔`C iface format ls`／`add <格式名> <程式>`／`rm <格式名>`；規範只定格式看副檔名、格式程式怎麼叫怎麼答、只准讀檔；出廠放哪幾支、json 驗多深、py 用不用 ruff 算實作的事〕；乙 先當想法草稿，跟盟約一樣（第 77 段說的是「以後」）；丙 照下午的擬稿（不推）。另附選甲才要答的兩個細節。他說：）

> 乙

（AI 讀法：依格式自動配檢查程式也是想法草稿、不急著定，不進條文；選甲才要答的兩個細節不問了。以後要做時往哪走（改成介面檢查程式的第三種規則 `format`、例外寫進 iface 領域的 meta）是調度者的想法，他沒選，只記著。）

### 第 177 段

（main 報比佈局那一棒留的 4 題：①`.aosm` 怎麼指到 meta——推薦 `"meta": {"iface": "<路徑>"}`〔現在的寫法〕，另一條路平放 `"iface"`；②meta 檔跟介面夾同一層時算不算成員——推薦不算〔現在的寫法、調度者之前的讀法〕，另一條路算；③對方那邊剛好有個跟 meta 同名的檔——推薦當一般成員判〔現在的寫法〕，另一條路也不算成員；④kernel 自己被硬殺、再起時要不要先掃留下的 `.sock`——推薦先不掃、等 fable 那份「硬殺之後誰收孤兒」回來一起定，另一條路再起時先收拾。另告知一個 AI 的讀法：hook「叫不起來就放行」只算程式不在、不能執行、連不上；程式在但當掉或逾時照舊算擋。他說：）

> 都按推薦

（AI 讀法：四題都是現在的寫法，介面通用規範 v0.2、kernel v0.1.8 不用改字；②「meta 在同一層時不算成員」從調度者的讀法變成他定的。④先不掃，等複合領域盟約夾的 06「停的時間差」講給他聽時一起定。hook 叫不起來的界線〔執行中的本體 v0.1.20 第 2 條〕是告知，他沒反對。）

### 第 178 段

（main 講用量與 compact 三個大題：大題一 compact 要不要做成 agent 的指令——甲〔推薦〕`X agent compact [-k K] [指示]` 像 goal 那樣；乙 規範不加、出廠一支腳本；丙 這版只做用量。大題二 要不要自動壓——甲〔推薦〕`compact auto <N>`；乙 不做自動、要的人自己掛 hook 或用 timer 叫 `X agent compact`〔main 註明這跟他今晚對額度、重試的選法同一個路數〕。大題三 agent 自己數不數用量——甲〔推薦〕數，`X agent tokens` 印最近一次與累計、停了再起接著算；丙 不數、只在 llm 事件帶用量；乙 數但再起從 0 算，不推。他說：）

> 1.甲，但這要放在跟goal同個版本。2.乙，但提供腳本做語法糖。3.甲，後續有需要再擴充更多功能。

（AI 讀法：見第 179 段 main 的複述。）

### 第 179 段

（main 複述讀法：第 2 題 規範不加自動壓，出廠附一支掛在 `llm` 事件上的 hook 腳本當語法糖，門檻怎麼帶算實作；第 3 題 這版只做最近一次與累計。第 1 題問「跟 goal 同個版本」的讀法：goal 在本體 v0.1.7、舊版照規矩不改字——甲〔main 的讀法〕開新版、寫明跟 goal 同一類〔語法糖，用現有的 ctl pause、llm、history summarize、ctl resume 組起來，沒有另外的機制〕，條文照 goal 那版的寫法；乙 真的補進 v0.1.7〔破例改舊版〕。另問 5 個細節：4 被摘要換掉的原文留不留〔推薦留、抄到 `X/agent/compacted/<第幾次>`；另一條路不留〕；5 摘要用哪個模型〔推薦 agent 自己的 llm；另一條路多一個 `compact --llm`〕；6 agent 要不要逐筆記帳〔推薦不記、事件帶秒數與用量；另一條路 agent 自己寫帳〕；7 寫摘要那次送給 llm 的內容要不要帶 `"compact": true` 記號〔推薦帶、專區另補「人當腦時看到就回失敗不開題」；另一條路不帶，後果是人當腦時被 compact 會冒一題〕；8 用量的 in 算不算走快取的〔推薦算、llm kernel 補同一句；另一條路不規定、照各家原樣〕。他說：）

> 1.那還是開新版吧。剩下五個細節：4.不留。7.不帶。8.不規定，各家自己處理。剩下按推薦

（AI 讀法：compact 開新版（執行中的本體 v0.1.22），寫法照 goal 那版、是語法糖。4 不留：照 v0.1.2「換掉的內容不留」，`X/agent/compacted/` 不做。5 按推薦：摘要用 agent 自己的 llm，不加 `--llm`。6 按推薦：agent 不逐筆記帳，`llm` 事件帶 `sec`、`usage`，`tool`、`llm_failed` 多帶 `sec`。7 不帶：送給 llm 的 stdin 不帶 `"compact": true`，使用者專區不補那一句；agent 自己的事件帶不帶，調度者照擬稿的另一條路寫成帶（AI 取的）。8 不規定：in 含不含走快取的各家自己處理，llm kernel 不補句。用量另開一版（v0.1.23）。）

### 第 180 段

（main 講 mail 兩個大題：大題一 信怎麼放進對方信箱——丙〔推薦〕一律叫 `R agent mail put`，對方停著時落到對方自己擺的 `R/agent/mail/.exec`；甲 寄件人直接寫檔進 `R/agent/mail/new/`〔proto8 的做法；信箱的夾名、檔名、格式要寫死在規範，跑著的要定時去看〕；乙 只能叫 put、停著寄不到，不推。大題二 信看完留不留——甲〔推薦，跟他 11-10「默認讀完就沒」相反〕都留、`rm` 才刪、`ls --open` 列沒結的；丙 照他原話預設讀完就沒、`--keep` 才留、不做 `--open`，proto8 出過的三個毛病〔compact 後查不回、寄件人沒底、待辦蒸發〕照舊；乙 都留但不做 --open。他說：）

> 1.甲。2.丙，那三個毛病要自己用--keep處理。

（AI 讀法：大題一甲：寄件人直接寫檔進 `R/agent/mail/new/`，信箱的夾名、檔名、格式寫進規範，跑著的定時去看。大題二丙：預設讀完就沒、`--keep` 才留、不做 `--open`；三個毛病由用的人自己用 `--keep` 處理，規範不另外補。mail 的條文這次不寫：細節題還在問。）

### 第 181 段

（main 問 mail 7 個細節：1 `--keep` 放哪；2 腦怎麼知道有信；3 人的身體 U 上那支通知 hook 照不照掛；4 status 六種；5 壞檔；6 寄件人寫誰；7 答案晚到時寄信，mail 條文寫不寫成建議〔推薦不寫〕。他說：）

> 都按你的推薦。不過3.我怎麽不知道有aos-user，這個也在規範中嗎？先不管它吧，我還沒開始規劃這個。5.直接刪。6.對，先這樣，但規定必須是一個符合agent執行期規範的物件。

（AI 讀法：1 照推薦：`show --keep`、`send --keep`，不做 `ls --open`。2 照推薦：收進新信發 `new_mail` 事件，出廠預設掛一支 hook 對自己 say 一行。3「先不管它」：mail 條文不提人的那副身體。4 照推薦：status 只收六種。5 壞檔直接刪；刪時往 log 記一行警告是 AI 的讀法。6 寄件人一律是信箱主人，而且規定寄件人必須是一個符合 agent 執行期規範的物件；收件人不驗這件事是 AI 的讀法。7 照推薦：不寫「答案晚到建議寄信」。第 3 題問的 `aos-user`：main 當面說那句條文在「安裝佈局 v0.1.0」，其實是在「使用者專區規範 v0.1.0」第 5 條〔`$AOS_HOME/bin/aos-user`，名字是 AI 取的；句尾〔安裝佈局v0.1.0〕只是引用「指令放 bin/」〕，要跟他更正；那句先留著，他要撤再開新版。mail 條文照第 180、181 段另寫。）

### 第 182 段

（main 講 fable 的「停的時間差」〔`複合領域盟約調查-1207/06-停的時間差.md`〕兩題：1 proc 被硬殺時，它起的東西要不要由 kernel 一併收〔推薦甲，要〕；2 內層等的時間要不要比外層短〔推薦甲，固定 3 秒〕。他說：）

> 1.乙。要的話自己建議用cgroup處理，倒是可以用一個after_stop的hook做一些處理。2.這塊關於時間的我還需要沉澱思考，先不管

（AI 讀法：兩題都不進條文。1 選乙：proc 被硬殺時它起的東西 kernel 不一併收；要的自己用 cgroup。`after_stop` hook 記成想法：只能掛在 kernel 上，kernel 還沒有 hook 機制，跟 kernel 的 timer 一起列下一版 kernel 規範候選。2 停的時間先不管。fable 那兩個小修〔收尾同時做、agent 收尾 2 秒〕跟時間有關，一起不做；kernel 被硬殺再起時不掃 `.sock`〔第 177 段④等的就是這份〕。以上是調度者當面講過的讀法，他沒反對。）

### 第 183 段

（接著他說：）

> 弄一弄就push。然後今晚就到這邊了

### 第 184 段

（他說：）

> 我想關機睡覺了，差不多差不多就停吧

### 第 185 段

（他說：）

> 我給你五分鐘

（AI 讀法：關機前收尾、push；mail 條文、停的時間差兩題的紀錄、用量與 compact 沒改完的網頁，留到隔天派 opus 做〔wf/HANDOFF.md 12-07 晚上 23:17 那條〕。）

### 第 186 段

（12-08 早上，公司 WSL；新的一天，main 還沒開口。他說：）

> 早上好，現在是在公司WSL。請先看看昨晚我們做了些啥

### 第 187 段

（main 報昨晚做了什麼、還開著的；說打算先派一個 opus 收沒寫完的三項〔mail 條文、停的時間差兩題的紀錄、用量與 compact 的網頁〕、同時開始講 eca 5 題，問要不要照這個順序。他說：）

> 就照這個順訊

（AI 讀法：「順訊」是「順序」，照這個順序做。收尾的三項後來交成 9073031dc、e5eec06f2、27568b19b。）

### 第 188 段

（main 派 opus 收尾，講 eca 5 題〔`eca調查-1207/05-對過今晚的決定.md` 第四節〕：大題 1 eca 怎麼套進 agent 規範〔推甲：另一支本體、讀法寫在 eca 規範自己〕、大題 2 畫面關著時 say〔推甲：起一次不帶畫面的 CLI〕、大題 3 CLI 自己的 Bash 要不要經 before_tool〔推甲：要〕、細節 4 人在畫面上打的一輪算不算〔推甲：算〕、細節 5 eca 上的 X agent compact〔推甲：把 /compact 交給 CLI〕。他說：）

> eca也是一個規範，他承繼於agent規範，並在此之上額外規定一些邊緣狀況下的處理方式，還有open/close等使用方法。重新想想

（AI 讀法：eca 規範承繼 agent 規範：agent 規範在 eca 上照字面成立，eca 規範只在上面加邊緣狀況的處理與 open／close 這類用法，不替 agent 的條文換讀法。05 的大題 1「讀法寫在 eca 規範自己」那條路因此不成立。）

### 第 189 段

（main 重對 agent 條文後說：上一版把 eca 講成「agent 規範有四條做不到、要換讀法」是錯的；只要「eca 的 llm 就是一支 CLI 轉接，照 agent v0.1.3 的 llm 呼叫格式被叫，回一則只有 text、沒有 calls 的回覆，一輪等於問一次 llm」成立，pause、cancel、history／system 改了下次生效、before_llm／llm_failed／llm 事件／tokens、aos 工具經 tools call、compact〔v0.1.22 照字面，-k 照收〕、畫面關著時 say 一定要答，全都照字面成立；原大題 1、大題 2、細節 5 不問，細節 5 原本推的撤回；請他確認這個前提。剩 3 個要定：①你在畫面上自己打一輪〔推甲：算一輪〕②CLI 自己的工具（Bash、Write）不在 tools ls 裡〔推甲：eca 替 Bash 發 before_tool〕③CLI 自己動了它的對話（自動壓、人打 /clear、/compact）〔推甲：history 不跟著改〕。另說「唯一跟 agent 字面擰的」是 done 的工具次數想改成照 CLI 的通知數，「你要守字面的話，這條就不寫」。他說：）

> 1.我自己在畫面上打的，目前是管不著的，以後再看看要不要新開一版規範看看能不能攔截到並處理，比如claude code有hook機制。2.不管，要擋用自己的hook。有需要的話另開規範，規定要提供相關實作。3.不管，同樣，有需要的話另開規範，說明這個要攔截到並提供aos agent hook。 簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著

（AI 讀法：前提照 main 說的成立〔他沒反對，接著答了剩下 3 個〕。第一版 eca 規範純粹把 CLI 當 llm 接口：①人在畫面上自己打的管不著〔不算一輪，status、history、事件都不反映〕；②CLI 自己的工具不經 agent，要擋用 CLI 自己的 hook；③CLI 自己動了它的對話，history 不跟著改；三樣以後有需要另開規範。05 擬稿裡替 Bash 發 before_tool、人打的一輪記進 history、done 的工具次數照 CLI 的通知數，都不寫。寫成 `eca agent規範v0.1.1`，agent 系列不開新版；定案與調度者的讀法見 `eca調查-1207/06-第188到189段定案.md`。）

### 第 190 段

（main 講 mail 選了「直接寫檔」之後多出來的 5 個小題：1 寄件人先寫 `tmp/` 再改名進 `new/`；2 一封一個 `.json` 檔；3 跑著的至少每秒看一次 `new/`；4 `new/`、`tmp/` 由 agent 第一次起來時自己建；5 讀完就沒之後怎麼回信〔推維持現狀：`send --re` 要那封還在，讀完的用 `--to` 回〕。並說兩處 AI 的讀法：「符合agent執行期規範的物件」讀成 agent規範・執行中的本體、收件人也必須是 agent；壞檔刪掉時往 log 記一行警告。他說：）

> 等等，寄信這塊原來是靜態的檔案寫入與讀取嗎？我以為是在通用函數呼叫規範上，去實作類似http, restapi, jsonrpc那種

（AI 讀法：他以為投遞是一次呼叫，不是寫檔；第 180 段選甲時沒意識到甲是寫檔。下一段 main 重列大題一三個選項。）

### 第 191 段

（main 答：對，照現在的條文投遞那一步是寫檔，是第 180 段大題一選甲的結果；指令那層〔send／ls／show／rm〕是呼叫，投遞那層是寫檔。重列大題一三個選項〔甲 直接寫檔；乙 只能呼叫 `R agent mail put`、停著寄不到；丙 一律呼叫 put、對方停著時照呼叫格式第 4 條落到對方自己擺的 `R/agent/mail/.exec`〕，說他講的就是乙或丙，建議改丙：前 4 個小題不用問了、壞信由 put 當場拒收寄件人馬上知道、代價是對方停著時跑的是寄件人那邊的行程去執行對方擺的小程式。問兩題：1 投遞改丙、乙還是維持甲；2 今早剛進條文的 mail v0.1.0 怎麼處理〔推：開 mail v0.1.1 換掉投遞那幾條，v0.1.0 不動〕；另說第 5 小題跟投遞無關、推維持現狀。他說：）

> 丙

（AI 讀法：投遞改丙。第 2 題與第 5 小題他沒答；main 說「你沒回的兩題我照推薦走」，他沒反對——這是調度者的處理：開 `agent規範v0.1.1・mail` 換掉投遞那幾條、v0.1.0 一個字不動；`send --re` 照舊要那封還在。前 4 個小題〔`tmp/`、`.json` 檔、每秒看、何時建夾〕跟著丙不用問了，變成收件人自己的實作。定案見 `mail調查-1207/07-第190到191段改丙.md`。）

### 第 192 段

（main 講安裝 6 題〔`安裝調查-1207/05-對過今晚的決定.md` 第四節〕：大題 1 條文寫多少〔推甲：佈局只補 5 條，安裝程式不寫成條文、只做程式加 README〕；大題 2 介面檢查程式放哪〔推甲：這版不定、不加 env，出廠那支放 `bin/iface-check`，改過的值存到 `$AOS_HOME` 外面〕；細節 3 出廠的 `src/agent` 用哪個 llm〔推甲：不帶〕；4 裝到哪、抄還是連〔推甲：`~/.local/share/aos`、預設抄、`--link`〕；5 `proto9/home`〔推甲：退場〕；6 `aos-directive`〔推甲：先從 `proto8/bin/` 抄〕。另問一處確認：自動壓的 hook「出廠附一支」讀成附著但預設不掛。他說：）

> 都用推薦。

（AI 讀法：6 題都照推薦。自動壓 hook「附不掛」那處他沒另外說，照 AI 的讀法留著。佈局寫成 `aos安裝佈局（$AOS_HOME）v0.1.1`，安裝程式不寫成條文；`proto9/home` 退場要拿掉連結〔算刪檔〕，這次只記決定、沒動。定案見 `安裝調查-1207/06-第192段定案.md`。）

### 第 193 段

（main 講洞 83～99〔`洞83到99-對過今晚的決定.md`〕：11 個已被條文答掉、5 個先不管或當想法，剩 2 題——第 1 題洞 87 `kernel ls -l` 對 add 進來的 proc 狀態那欄寫什麼〔推甲：寫 `added`〕；第 2 題 agent 被停時還在等回答的 `ask` 回 1 還是 3〔推甲：回 3〕。另請他對三處點頭：洞 83 規範不寫、原型的繞法照留；洞 93 `ctl cancel <id>` 只丟停著的、照現在不加；洞 95 `ask -t` 逾時退回不另發事件、照現在不加。接著唸了 eca v0.1.1 條文全文，講三處拿不準、都推先不寫：1 CLI 轉接要叫 `X agent tools call` 得知道替哪隻 X 做事，但 agent 叫 llm 時不給 `AOS_AGENT_SELF`〔推當實作〕；2 eca 的 llm 被換成不是 CLI 轉接的東西時畫面怎樣〔推第一版不寫〕；3 畫面和 llm 那條路是不是同一個對話〔推照現在寫：同一個〕。他說：）

> 都按推薦，洞那兩題也是。不過agent叫llm或tool時給AOS_AGENT_SELF這件事，可以弄成新版規範，有需求的就說必須支援這個規範。

（AI 讀法：洞兩題都照推薦甲——kernel `ls -l` 對 add 進來的寫 `added`；agent 被停時還在等的 `ask` 回 3。洞 83、93、95 三處「照現在、不加」，算被同一句「都按推薦」蓋到，這是調度者的讀法。eca 三處拿不準：第 2、3 處照推薦〔第一版不寫；畫面和 llm 那條路照現在寫同一個〕，條文不動；第 1 處他要另開新版規範——agent 叫 llm 或工具時 env 給 `AOS_AGENT_SELF`，有需要的規範〔例如 eca〕寫明必須支援那版。他說的是「llm或tool」，不只 llm。版號怎麼寫接下來幾段在談，這條條文先不寫。洞的結果見 `洞83到99-對過今晚的決定.md` 檔尾「12-08 的結果」；eca 的見 `eca調查-1207/06-第188到189段定案.md` 檔尾「12-08 之後補記」。）

### 第 194 段

（main 說打算在 agent 本體主線開一小版「叫 llm 時 env 也給 AOS_AGENT_SELF」，eca 開 v0.1.2 寫明要支援那版的 agent，會連帶改到 v0.1.16 第 2 條一句。他說：）

> 版本不一定要下版包含上版，也是可以v0.1.3-k，然後v0.1.6說他只包含v0.1.3-k而不包含v0.1.4。這種方式，其實很好用，以後遇到這類邊緣狀況，需要修改其他規範的時候，就是自己另立一套承襲於某版本的規範。其實就有點類似git的fork

（AI 讀法：版本不必一路下版含上版；可以從某版分出一支〔例如 v0.1.3-k〕，之後別的版本可以點名只含那支、不含主線的下一版。碰到邊緣狀況、要改別份規範時，就自己另立一套承襲於某版的規範，像 git 的 fork。下一段 main 把這個讀法講回給他確認。）

### 第 195 段

（main 回讀法：`AOS_AGENT_SELF` 那條改成 agent 本體的分支版〔例如 v0.1.25-self，承繼 v0.1.25、只多一條〕，主線不動，eca v0.1.2 依那個分支版；沒特別寫的照舊下版含上版；分支版要被點名才算包含；標記用看得懂的短字；eca 依了分支後主線再出新版不會自動跟上。他說：）

> 對，就是這樣。所以可以用類似的方式，去重新整理主線。把一些可能不需要納入主線的東西開分支去處理。版本號則遵循vx.y.z，其中xyz都是數字，表明來自於哪條主線，是有上下版承襲與包含的，含意就是普通的版本號含意，就是x大版本、y小版本那樣。後面用-接一串東西，接啥都好。可以參考的概念為git的主分支、feat/xxx分支、release、hotfix那套正規的。也可以參考遊戲的demo基礎、正式版、熱更新、dlc、模組這種。

（AI 讀法：他確認上一段 main 講的讀法，並要拿同樣的辦法重新整理主線：不一定要進主線的開分支。版號 `vx.y.z` 三個都是數字，是主線、照一般版本號的意思上下版承襲與包含；後面用 `-` 接什麼都可以。參考 git 的主分支、feat/xxx、release、hotfix，或遊戲的 demo、正式版、熱更新、dlc、模組。main 接著派 fable 寫主線重整的提案。這是還在談的做法，還沒寫成條文或慣例。）

### 第 196 段

（main 說已派一個 fable 規劃者寫主線重整的提案〔放 `proto8/thinking/2026-12/08/主線重整-1208/`，只新增檔、不動條文〕，原型第十一輪等重整有結論再談。他說：）

> 啊等等，還是說要學git的tag？不然vx.y.z-qqqq，感覺太長了。學習別人的正規做法或許會更好

（AI 讀法：他改口在想要不要學 git 的 tag，嫌 `vx.y.z-qqqq` 太長、想照別人的正規做法。這句之後還在談，版號怎麼寫還沒定；`AOS_AGENT_SELF` 那條與 eca v0.1.2 都等這件事定了再寫。主線重整的提案在 `proto8/thinking/2026-12/08/主線重整-1208/`。）

### 第 197 段

（main 答第 196 段：值得學現成的。列三樣——語意化版號 semver〔X.Y.Z：X 不相容、Y 加功能、Z 修正〕對到主線；具名擴充〔主線之外的功能各有短名字和自己的版號、寫明要主線幾版以上，要用的人列「主線幾版＋哪幾個擴充」；Vulkan extension、RISC-V 擴充、IMAP capability、遊戲的 DLC 與模組都是〕對到「不需要納入主線的東西」；tag〔給某一刻一整組版本取短名〕對到原型宣告支援哪一組。提醒 semver 裡 `-` 後面是預發行版的意思、git 的 tag 是快照不是分岔。建議：主線用 semver、主線之外用具名擴充、整組用 tag；代價是真的分岔時要另取系列名。問兩題：1 主線之外用具名擴充〔推薦〕、`-` 後綴、還是都留；2 要不要 tag〔推薦要〕。他說：）

> 很好，都按照推薦

（AI 讀法：兩題都照推薦——主線用 X.Y.Z、照普通版號的意思；主線之外用具名擴充，不用 `-` 後綴；一整組版本用 tag。第 194、195 段的「另立一套承襲於某版本的規範」「後面用-接一串東西」改成具名擴充。推薦是 AI 推的。）

### 第 198 段

（main 還沒回，他接著說：）

> 規範這塊乾脆也直接用git管理算了

（AI 讀法：規範本身改用 git 管；怎麼放，下面三段談。）

### 第 199 段

（main 還沒答完，他又補一句：）

> 但是用submodule，感覺又是一堆零零碎碎...有更好的方法嗎？

### 第 200 段

（main 答：不用 submodule、不用另開 repo，規範放這個 repo 的一個夾；主線＝main 上每個系列一個檔、只放現在的全文；版本間改了什麼看 commit 歷史；擴充各自一個檔、檔頭寫要主線幾版以上；一整組版本的短名字用 git tag；草擬照舊放 thinking。現在那份大檔凍結當歷史、舊引用指回它；主線檔頭還是寫 X.Y.Z；tag 併進每天的 push。請他點頭兩件：①同一個 repo 的一個夾、只用 main 加 tag、不開分支；②每個系列一個檔只放現在的全文、大檔凍結。他說：）

> 不過使用submodule感覺也可以...只是說在github上不好管。你覺得呢

（AI 讀法：他還在比 submodule，問 main 的看法；那兩件這段還沒點頭。）

### 第 201 段

（main 答：現在不要用 submodule。會踩到的：兩台機器輪流開發、pull 後忘了更新 submodule 規範就停在舊版；改一次規範要交兩次推兩次；很多 agent 同時做事容易在 submodule 裡交出孤兒 commit；commit-request 不認得 submodule；GitHub 上是兩個 repo。好處〔別人單獨拿規範、獨立 tag、獨立歷史、各走各的節奏〕現在用不到；以後要拆，可以把那個夾連同歷史切出去。仍建議剛才那兩件。他說：）

> 好，就照你的建議

（AI 讀法：第 200 段那兩件都照建議——規範放這個 repo 的一個夾、只用 main 加 tag、不開分支、不用 submodule；每個系列一個檔只放現在的全文、擴充各自一個檔，現在這份大檔到時凍結當歷史。建議是 AI 的。哪天搬、怎麼搬還沒定，條文照舊寫在 UA。）

### 第 202 段

（main 報 opus 交了 kernel v0.1.10、執行中的本體 v0.1.26，講三處 AI 的讀法，問一題：chat 裡等的那一句，agent 被停時回 1 還是 3〔現在 v0.1.12 第 3 條字面是回 1；推改成 3、跟 ask 一樣、開下一小版〕。他說：）

> 按推薦，改成3。然後剛剛那個版本號規則，放入aos基礎通用規範中...先放著，我之後有空會修，但應該只是小修甚至不修。

（AI 讀法：chat 裡等的那句被停時改回 3 → 執行中的本體 v0.1.27（版號 AI 取的，照當時的順序開主線的下一小版）。第 197～201 段定的版本號規則要放進「aos基礎通用規範」；「aos基礎通用規範」指哪一份，調度者正在跟他確認、還沒定，這條條文還沒寫。「先放著，我之後有空會修，但應該只是小修甚至不修」：他之後自己會修。）

### 第 203 段

（main 問第 202 段的「aos基礎通用規範」指哪一份：甲 現在叫「呼叫格式」的那份〔推薦〕；乙 他 12-06 親手寫的「aos基礎規範v0.1」；或另開一份；並列出版號規則打算寫的四點。他說：）

> emmm，應該說，所有領域都要遵守的規範就是了，他由一些概念、通則所組成，他就是一整份，不拆出dlc啥的，頂多分版本。

（AI 讀法：「aos基礎通用規範」不是現有的哪一份，是所有領域都要遵守的那一整份，由概念與通則組成；它自己只分版本、不拆擴充。擴充是領域規範的事。）

### 第 204 段

（main 回讀法：基礎通用規範＝所有領域都要守的那一整份，只分版本、不拆擴充；現在的「呼叫格式」條文是它的主體，版本號規則是裡面的一條；領域規範才有主線加擴充。並說他 12-06 親手寫的那幾條〔物件、路徑、讀寫執行、介面的概念、`.aosm` 保留字〕算不算這份的概念部分，先不動、留給提案列出來。他說：）

> 我親手寫的也補進去

（AI 讀法：他 12-06 親手寫的〔`proto9/user-advice/20261206-aos核心規範.md` 分隔線以上〕也放進基礎通用規範，當概念那部分。哪幾段算、哪幾段不算〔介面通用規範 v0.1 規則 1～5 是另一個系列；「實作方式」「實作規劃」是做法〕是 AI 的讀法。寫成一整份在 `proto9/user-advice/20261208-aos基礎通用規範.md`，等他修。）

### 第 205 段

（main 問：版本號規則寫進基礎通用規範那一步可不可以派。他說：）

> 可以派

（AI 讀法：照派。寫成 `proto9/user-advice/20261208-aos基礎通用規範.md`，版本號規則在第三節。）

### 第 206 段

（main 報主線重整提案〔`proto8/thinking/2026-12/08/主線重整-1208/`〕的結論與兩個大題：大題一 哪些拉成擴充——甲〔推薦〕只拉 goal、compact、tools-call、llm-self；乙 再拉 timer、mail、agent ask、proc 的 pause；丙 拉得更兇。大題二 新全文要不要逐條標誰說的——推薦不標、放 `proto9/spec/` 底下新開的夾、另附對照表、版號第一位維持 0。他說：）

> 都按照推薦

（AI 讀法：大題一甲——只把 agent 執行中的本體拉出四個具名擴充，其他系列〔含 timer、mail〕留主線、各版併成一份全文；大題二照推薦——新全文不逐條標誰說的，放 `proto9/spec/aos/`、夾自己的 README 訂規矩，另附對照表，版號第一位維持 0。推薦是 AI 推的。）

### 第 207 段

（main 報基礎通用規範樣本〔`proto9/user-advice/20261208-aos基礎通用規範.md`〕、提醒 compact，問兩件事：①樣本併成全文的樣子可以的話，就派四個 opus 搬其他 13 份；②eca 新檔頭要不要列 goal、compact〔main 傾向不列〕。他 compact 完說：）

> 剛compact完成。我看了樣本覺得OK，可以派。eca那個要列。

（AI 讀法：樣本的樣子照做，派四個 opus 把其他 13 個系列搬成全文，放 `proto9/spec/aos/`；eca 新檔頭把 goal、compact 也列進去，連同 tools-call、llm-self 四個擴充都列〔不照 main 的傾向〕。UA 要等另一個人逐條對過、他點頭之後才標凍結。）

### 第 208 段

（main 問：這份大檔凍結之後原話記到哪——推薦在 `proto9/spec/aos/` 旁邊另開一份原話檔、段號接著編，凍結的大檔不再動；另一條路是只凍結條文區、原話區照舊往下寫。他說：）

> 按照推薦

（AI 讀法：大檔凍結之後，原話改記在 `proto9/spec/aos/` 旁邊另開的一份原話檔，段號接著編；凍結的大檔不再動。推薦是 AI 推的。那份檔還沒開；大檔還沒凍結，這幾段照舊記在 UA 與這份。）

### 第 209 段

（main 報第 ④ 組回來，說 llm kernel 的檔頭沒列「需要 agent」、但本文好幾處寫「照 agent 本體的 hook 那套」，要等四組到齊再問。他說：）

> 把hook這塊獨立成一套新介面規範。

（AI 讀法：hook 從 agent 執行中的本體與 llm kernel 兩份切出來，另成一個系列「hook 介面」，放 `proto9/spec/aos/hook.md`；llm kernel 改成需要 hook 介面，不必需要 agent。版號 0.1.0 與檔名是 AI 取的。）

### 第 210 段

（main 講打算怎麼切：進 hook 介面的——hook 是什麼、事件 id 的規則、四個指令的寫法與輸出、掛的規矩、只通知的、加 -b 的、被擋時 stdout 當理由、叫不起來時放行；留在各領域的——有哪些事件與事件 JSON、被擋之後怎樣、before_tool 的 -b 能改參數、emit、hook 存在哪；並說字會動、條號直接重排不留空號。他說：）

> 好，就照這個切法

（AI 讀法：照這個切。兩邊字面或意思一樣的進 hook 介面，只有一邊有、或兩邊不一樣的留在那一邊；切法沒講到的句子照這個原則放，記進 `map/hook.md` 的「拿不準的」。切完 agent.md、llm-kernel.md 的每一條都還有自己的內容，條號沒變，所以沒有重排。）

### 第 211 段

（main 報四組搬檔都回來，問四題並各附推薦：1「呼叫 llm 的格式」要不要也像 hook 一樣獨立成一套介面規範——推薦獨立成「llm 介面」，另一條路是留在 agent 本體、llm kernel 檔頭補「需要 agent」；2 基礎通用規範那份檔要不要搬進規範夾——推薦打第一個 tag 前搬成 `proto9/spec/aos/base.md`、內容一個字不動，另一條路是留在原處等他修完再搬；3 第一個 tag 叫什麼、要不要跟下午五點那次一起 push——推薦叫 `spec-1208`、一起推，另一條路是 tag 只留本機；4 他點頭之前要看哪些——推薦只看三樣：檢查的人出的報告、`hook.md`、`agent.md`，其他份由 main 摘「字動了哪些」唸給他聽，另一條路是每一份都自己過目。他說：）

> 都按照推薦

（AI 讀法：四題都照推薦。1 呼叫 llm 的格式從 agent 執行中的本體切出來，另成系列「llm介面」，llm kernel 檔頭不必列 agent；2 打第一個 tag 前把基礎通用規範搬成 `proto9/spec/aos/base.md`，一個字不動；3 第一個 tag 叫 `spec-1208`，下午五點連 tag 一起 push；4 他點頭前只看檢查的人出的報告、`hook.md`、`agent.md`，其他份 main 摘「字動了哪些」唸給他聽。推薦與名字都是 AI 推的、取的。）

### 第 212 段

（main 講 llm 介面打算怎麼切：進 llm 介面的——llm 是可呼叫的東西、stdin 與一則的形狀、stdout 一則回覆、返回碼 0／非0／3〔3 固定是「收下了，還沒有答案」，別的失敗不要用 3〕、多帶的鍵用不到的一方不理、接哪一家由 llm 自己轉換；留在 agent 本體的——`llm`、`llm set`、沒問成或擱著之後這一輪怎樣〔ask、chat、`parked`、`ctl retry`、`llm_failed` 與 `exit`、不自動重試〕、agent 多帶的 `"round"`、`"ids"` 填什麼、用量；留在 llm kernel 的——`llm call` 的旗標、preset、模型名單、金鑰、返回碼 1／2／5、流水帳、`usage` 鍵；eca、使用者專區檔頭改寫需要 llm 介面、指到 agent「呼叫 llm」的改指 llm 介面。並講之後的順序：切 llm 介面 → 換跨組記號 → 沒參與的逐條對 → 給他看三樣 → 他點頭後大檔標凍結、新開原話檔、基礎通用規範搬成 base.md、打 tag spec-1208 → 下午五點連 tag 一起 push。他說：）

> 好，就照這個切法

（AI 讀法：照這個切，寫成 `proto9/spec/aos/llm.md`（aos llm介面 0.1.0，版號與檔名 AI 取的）。講「叫的人與被叫的 llm 之間怎麼講話」的進 llm 介面，講「agent 拿到結果之後自己怎麼辦」的留 agent；切法沒講到的照這個原則放，記進 `map/llm.md` 的「拿不準的」。「回覆裡 agent 不認得的鍵一律不理」主詞是 agent，留在 agent 第15條（AI 的判斷，理由在 `map/llm.md`）。切完 agent.md 每一條都還有內容，條號沒變，沒有重排。）

### 第 213 段

（main 報佔位都換完、三個檢查者在逐條對，並說換記號時發現 `agent.md` 第 27 條原本寫「agent 也合 kernel 規範（kernel v0.1.0～v0.1.5）」，照字面換成新條號會是一長串、而且不含 kernel 後來才加的幾條，可是 agent 別的條文其實要求它照那幾條做；推薦改成「合整份 kernel 規範」，另一條路是照字面留那一長串條號；後果：改成整份讀起來乾淨、跟別的條文一致，但等於把 agent 要合的範圍明文擴大。他說：）

> 按推薦。

（AI 讀法：`agent.md` 第27條括號那段拿掉，寫成「執行中的本體也合kernel規範：…」，照 `map/refs.md`「指整個系列」的寫法，不列條號就是整份。agent 當 kernel 時也照 kernel 第3、10、21、28～33條；這是把 UA 的「當時的整份」照現在讀，推薦是 AI 推的。紀錄在 `proto9/spec/aos/map/agent.md`「字動了哪些」第27條。）

### 第 214 段

（main 報三份檢查報告都回來、結論可以過，一定要修的 4 項都是引用與 README，並列出 8 題與各自的推薦：1 檔頭的「需要」列多細——推薦條文裡直接引到、而且不是舉例的就列，互相需要的照實列（例如 agent 本體與 timer、mail、agent・原始碼彼此都引對方）；2 hook介面裡 llm kernel 多出的 `--name` 與「只通知的 hook 排成一列、照順序跑」——推薦留在共通；3 舊 `proto9/spec/iface.md` 第 2 節以後的細則算不算介面通用規範——推薦不算、不搬，舊檔留著當說明，規範以新的 `proto9/spec/aos/iface.md` 為準；4 打完 tag 之後做什麼——推薦原型第十一輪；5 `kernel.md` 第15條括號裡「就是AOS_PROC_SELF」——推薦拿掉這幾個字；6 mail 第9、11條還帶著寫檔時的字（「壞檔不算」「只寫號碼、檔名與對方」）——推薦這次照原字留，打完 tag 之後開 mail 下一版改；7 README 寫「改內容的那個 commit 要連檔頭的版號一起改」，跟切 hook介面、llm介面時沒升號對不上——推薦 README 加一句「第一個 tag 之前不升號」，各檔維持現在的版號；8 agent 有三份清單散在好幾條（返回碼 3 只用在哪幾處、內建事件有哪些、emit 不能發哪些）——推薦把後來加的項目併回第5、19、20條，後面那幾條改成指回去。他開完會回來先說：）

> 等等，我剛剛去開會，回來就一大堆東西。稍微我一下，我要先看過

（看完回：）

> 都按推薦。不過2.這塊，我這邊補一個，如果一個物件同時是agent和llm kernel，那他們用的是同個hook介面，撞名的風險必須自己承擔。倒是以後可以出一個多頻道hook介面規範，但我們先不討論。

（AI 讀法：8 題都照推薦。第 2 題 `--name` 與「只通知的 hook 排成一列」留在 hook介面共通；他補的那句寫成 `proto9/spec/aos/hook.md` 第13條，字照他的話，括號「（同時採用hook介面的領域不只一個）」是 AI 加的，沒有替他寫怎麼撞、怎麼避；「多頻道hook介面規範」記在 UA「先放著的」。第 1 題哪幾處算「直接引到、不是舉例」是 AI 照「拿掉那個引用、那一條就不知道該怎麼做」判的，拿不準的偏列，寫在各 `map/` 的「檔頭的需要」。第 6 題 mail 那兩句也記在「先放著的」。條號、版號都沒變。）

### 第 215 段

（main 報第二批修正派出去了〔照他第 214 段的回答改各檔頭的「需要」、hook介面加他補的那句、kernel 第 15 條、agent 三份清單併回、README〕，並說：修完會另派一個沒參與的人只對這一批改動，對過沒問題就接著收尾——大檔標凍結、新開原話檔、基礎通用規範搬成 `proto9/spec/aos/base.md`、打 tag `spec-1208`；他剛才看過並回「都按推薦」，main 讀成他對內容點頭了，收尾前想再看一眼修完的樣子就說一聲。他說：）

> 沒關係的，反正之後如果有問題我會再去自己看介面檔

（AI 讀法：不等他看修完的樣子，第 214 段的「都按推薦」就是對內容點頭，照第 208、211 段收尾。UA 從這一段之後凍結，這份的原話也停在這一段；之後的原話記在 `proto9/spec/aos-原話.md`，段號從第 216 段起。）
