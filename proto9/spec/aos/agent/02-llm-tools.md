aos agent・執行中的本體 第14～18條（llm；tools）。
← [入口 agent.md](../agent.md)｜上一份 [01-對話-ctl-history](01-對話-ctl-history.md)｜下一份 [03-hook與事件](03-hook與事件.md)

## llm

    14.llm：它用的模型，照llm介面（llm介面第1條）。
        X agent llm：印出現在用的llm（路徑與帶的參數）。
        X agent llm set <路徑> [參數與修正...]：換一個；後面的參數一起記下，每次呼叫都帶上。換model、effort就是同一個路徑換參數。
            <路徑>是要跑的程式（可執行檔，或照基礎通用規範・操作第5條找得到exec的metatable的資料夾）；每次問模型，就跑一次 <路徑> [參數...]（exec）。
            要對收請求的llm（例如llm kernel）發請求，就登記一支會發請求的程式，例如 X agent llm set $AOS_HOME/bin/aos req /abs/L llm call fast。
            <路徑>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
      呼叫llm：stdin、stdout、返回碼照llm介面第3～5條。
        沒問成（或被第19條的before_llm擋下）時：這一輪停下、回到idle，觸發的那幾句留在history裡，下次有人說話時一起送；listen那幾句會一直等到被答到。
        正在ask的人不乾等：ask碰到這一輪沒問成（或被擋），馬上以返回碼3結束（第5條：已收下，不要重送）；stdout用英文寫原因（llm failed 或 blocked，原因照原樣，幾行都可以），說明這句還留著、下一輪會一起答、之後可以 listen <id>，最後一行爲這句的id。listen照樣一直等。
          ask加 -k（--keep-waiting）就不馬上結束：照樣等到被答到或 -t 逾時。
        正在chat的人也不乾等：chat碰到這一輪沒問成，印一行 (llm failed: <原因>)（被擋就是 (llm blocked: <原因>)），接著讀下一句；下一句送出時，停下的那句跟著一起送、共用一個回答。
          chat加 -k（--keep-waiting）就照樣等（同ask）。
    15.llm的回覆可以多帶別的鍵（llm介面第7條）：回覆裡agent不認得的鍵一律不理，不算錯。
    16.重試：agent不自動重試問模型。第14條的沒問成照舊：這一輪停下，等下一句話來時一起送，或有人叫 ctl retry（第31條）。
        llm_failed（第19條）的事件JSON多帶返回碼：{"agent", "exit": 這次呼叫llm的返回碼}。
            exit就是llm回的數；接的是llm kernel時，1＝晚點再試可能會好，2＝叫法不對，5＝被llm kernel的hook擋下、再試也沒用（llm kernel 第5、17條）。
            125是llm那支程式自己發請求、對方沒收尾時回的（請求規範第6條）。llm回了0、回覆卻不是一則 {"text", "calls"}，exit是0。沒設llm、llm跑不起來（路徑不在、不能跑），exit是null。
            llm回3不發llm_failed，照第30條發parked。
        要重試的，在llm_failed掛一支hook，自己看 "exit" 決定要不要叫 "agent" 的 ctl retry；隔多久、最多幾次都由那支hook定。
        agent本身不分1與5：被llm kernel擋下的那一輪照第14條停下，下一句話來時照樣一起再送。

## tools

    17.tools：它能用的工具。工具就是函數，註冊工具就是註冊函數。
        add <target>：target要合tooldef介面（tooldef 第1、2條），而且要跑得動（可執行檔，或照基礎通用規範・操作第5條找得到exec的metatable的資料夾），否則加不進去。名字取自tooldef的name，撞名就失敗（要換名用 --name N）。記的是target的路徑，不複製。
            <target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
            送給模型的說明預設照tooldef的description原樣；--desc TEXT 改用加的人自己寫的（不信任那支工具的說明時用）。
        rm <名字>；ls：一行一支（名字 TAB 說明）；get <名字>：印那份tooldef。
      叫工具就是跑一次target（exec）。要發請求的工具，登記一支會發請求的小殼（例如裡面一行 exec aos req …）。
      叫工具前，先拿inputSchema驗參數；驗不過，把錯誤當這次的結果回給模型，不執行。
      叫工具時，env多一個 AOS_AGENT_SELF=這隻的根基（絕對路徑）；工具要回頭找它（例如goal_done叫goal done）就用這個。這是agent規範自己加的，不是基礎操作exec的預設。
      呼叫llm時，stdin的tools就是各支的tooldef。
    18.tools ls -j：一行一份tooldef的json，就是送給模型的那份（name是登記的名字，description是 --desc 蓋過的）。讀不到的那支不列，警告寫進status。
      S agent tools ls -j 有。
