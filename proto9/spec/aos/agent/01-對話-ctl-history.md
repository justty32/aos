aos agent・執行中的本體 第1～13條（對話：say、ask、listen、chat 與返回碼；agent ctl 與 status；history 與 system）。
← [入口 agent.md](../agent.md)｜下一份 [02-llm-tools](02-llm-tools.md)

## 對話：say、ask、listen、chat 與返回碼

    1.say：交一句話給它。話走stdin；人用的時候也可以直接寫在argv後面（X agent say 幫我看一下log）。
      寫在argv後面時，話跟旗標這樣分：從第一個不是旗標的字起算話，好幾個字用空白接回一句；話後面又碰到-開頭的字，就當旗標讀（帶值的旗標吃掉後面那個字當值），其餘不是旗標的字都是話。例如 X agent ask hi -t 5：話是 hi，-t 5 是旗標。旗標寫在話前面也一樣。
        話裡要有-開頭的字：整句加引號成一個參數（X agent ask "fix the -t bug"：一個參數裡面的-t不算旗標；走.sock、.in/.out時發起端照請求規範第3條a把引號加回去），或在話前面寫 --（X agent ask -- fix the -t bug：--之後全算話）。
        不認得的-開頭的字（例如 -x）：返回碼2（叫法不對，同第12條），不收下，stdout用英文說明。
        附圖的 --image 見第62條。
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
    5.成敗：看返回碼，跑（exec）、.sock、.in/.out都一樣（請求規範第6條）。失敗時stdout用英文說明原因，幾行都可以。
      返回碼3：這句話（或這個要求）已經收下，只是還沒做完，不要重送；跟話有關的，stdout最後一行爲這句話的id，之後用 listen <id> 拿回答。只用在ask（第14條的沒問成或被擋、上面的逾時退不了）、chat（最後一句停在沒問成的那輪）、第7條的 ctl pause -t 逾時、llm回3時的ask、chat（第30條）、agent被停時還在等回答的ask（第44條）與agent被停時chat裡還在等回答的那一句（第47條）。
      其他非0：沒收下或沒做，要的話可以再送一次。
    6.chat結束時（第4條）同時有被拒或失敗的句子（返回碼1）與停在沒問成那輪的句子（返回碼3），回3；stdout最後一行是還停著的那句的id（不一定是chat讀到的最後一句）。

## agent ctl 與 status

    7.X agent ctl：agent自己的控制，跟proc的X ctl各管各的（X ctl stop照樣是proc的；X agent ctl沒有stop）。跑著時才用得到的：
        pause：在兩步之間停住，它還活著；改history前先pause就安全。
          -t S（--timeout S）：最多等S秒，不給就不設上限；逾時返回碼3（第5條：pause的要求照留，之後照樣停住），stdout用英文說明。
        resume：從pause停住的地方接著做。
        cancel：丟掉正在做的這一輪，回去等下一句。這一輪寫進history的全部拿掉（包括觸發這一輪的那幾句話），等於這一輪沒發生過。
        把停掉的叫起來（start／wake）要碰kernel，由kernel 第22、23條接上。
    8.X agent status（＝X agent state）：agent自己的狀態，跟proc的X/state各管各的。第一行是 idle、busy、paused、stopping 其中一個；後面怎麼寫不管。
        要細看它正在呼叫工具、正在產字等，後續再說。
        agent結束了（停完、被收掉）就跟X/state一起（proc 第2條）拿掉擺成檔的X/agent/status；所以對結束了的agent叫 X agent status 叫不到（返回碼非0）。
        警告：agent的指令一律不往stderr印東西（stderr預設跟stdout混在一起，會混進答案），警告寫進status第二行之後；失敗的原因照第5條寫在stdout。
    9.ctl cancel：不給id照舊全丟——正在做的這一輪照第7條丟掉；這一輪已經停下（第14條的沒問成或被擋）時，丟掉停著的那幾句（從history拿掉）。
      不管丟的是正在跑的那一輪還是停著的話，都發內建事件 cancelled：事件JSON帶 "agent"（第19條）與 "ids": [被丟掉的話的id, ...]。
    10.ctl cancel <id>：只丟停著的那一句（從history拿掉；其他停著的照留），一樣發 cancelled，"ids"只有這一個。
      那句不是停著的（在正在跑的這一輪裡、還在排隊、已經答完、或沒有這個id），返回碼非0，stdout用英文說明（正在跑的那一輪要丟，用不帶id的cancel）。
    11.被丟掉的話，listen照舊返回碼1、stdout cancelled …。
      cancelled 是內建事件名，列在第19條的現有事件裡（所以第20條的emit不能發它）。
    12.X ctl pause、X ctl resume（proc 第7條，可選）跟 X agent ctl pause、X agent ctl resume（第7條）是不同的東西。agent這版不做前兩個。
        X ctl pause、X ctl resume：返回碼2（叫法不對），不做任何事，stdout一行英文，例如
            ctl pause is not supported by this agent; "agent ctl pause" is a different thing
        要停住agent的那一輪，照舊用 X agent ctl pause（第7條）。
      X agent ctl pause 停住的是agent的那一輪，不是proc的pause：X/state 不因它改；paused 看 X agent status（第8條「跟proc的X/state各管各的」）。
      proc 第7條照舊（可選、各管各的），不改；以後agent要做，另開一版寫它在agent上是什麼意思。

## history 與 system

    13.history：它的對話。
        ls：一則一行（行號、角色、內容），行號從1算。預設印最後20則；-a 全部、-n K 最後K則，或給範圍 N、A-B、A-。
            太長的一則截到200字；-l 不截，-j 輸出JSON（格式同llm介面第3條的「一則」）。
            工具呼叫有三種顯示：跳過、濃縮（一行，只說用了哪支工具、成功與否）、完整；預設濃縮，用 --tools skip|brief|full 設定。
            帶圖的那一則怎麼印，見第65條。
        append：在最後加一則，內容走stdin，--role 指定角色（預設user）。可加 --image，見第65條。
        rm <範圍>：刪掉一段。
        set <行號>：換掉那一則，新內容走stdin。換上去的是純文字，原本那一則帶的圖不留（第64、65條）。
        summarize <範圍>：把一段換成一則，內容走stdin。
        被rm、set、summarize換掉的內容不留。它跑著時對話被改，從它下一次問模型起生效；改到一半接不上，自己處理。
      system：它的系統提示文字（跟history放在一起）。
        X agent system：印出來。
        X agent system set：整份換掉，新內容走stdin。跑著時被改，同樣從它下一次問模型起生效。
