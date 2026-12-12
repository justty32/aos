aos agent・執行中的本體 第67條（llm 的上限：問模型一次最多跑多久、逾時怎麼辦、再送時的提醒）。
← [入口 agent.md](../agent.md)｜上一份 [06-給圖](06-給圖.md)

## llm 的上限

    67.問模型一次（第14條的呼叫llm）最多跑多久：上限，預設300秒。
        X agent llm timeout：印出現在的上限（秒），與它是設的還是預設。
        X agent llm timeout <秒數>：設一個（大於0的數）；X agent llm timeout default：回到預設。不合的返回碼非0，stdout印用法。
          設的算第26條「接著的設定」：停了再起還在。
        原始碼夾也可以先給：S/agent/llm-timeout，一行秒數（找檔規則同agent・原始碼第4條）；讀不懂的不用，警告一行（寫進status）。
        別的規範可以給它的agent另一個預設（例如eca 第12條）；設了的（上面兩種）優先。
      到了上限還沒回：連同它起的整組行程一起殺掉，算第14條的沒問成：這一輪停下、話留著、下一句來時一起送；不自動重試（第16條）。
        在X/log寫一行明講，例如 llm timed out after 300 s (round m3 m4): killed。
        llm_failed（第16條）的exit是124，事件JSON多帶 "timeout": 那時的上限（秒）；只有被上限殺掉的才帶。llm自己回124不算逾時。
        ask、chat照第14條（ask馬上以返回碼3結束，原因寫 llm failed: timed out after <秒數> s …）。
      這樣停下的話再送給llm時（下一句來時一起送，或ctl retry），在那一輪第一句的前面加一行英文提醒，原文：
            (the last try at this was cut off after N s; check what is already done before doing it again)
          N是被殺時的上限。理由：被殺的那一次可能已經做了一半（例如CLI已經改了檔），llm再收到同樣的話會從頭再做一次。
          只加在送出去的那份（stdin的 "round" 那一項，與stdin的history裡那一則），history本身不改：它不是誰說的話。
          只有被上限切斷的輪才加；別的原因停下的（llm回非0、被before_llm擋下、agent被停）不加。
          那一輪答完或被ctl cancel丟掉就不再加；再送又沒問成，下次照樣加（被殺時做的一半還沒查過）。停了再起還記得（跟停著的輪一起存，第34條）。
      compact（擴充compact第3條）問摘要的那一次用同一個上限；逾時同樣殺掉、寫那行log、發llm_failed帶 "timeout"，照擴充compact第6條算失敗；它不是一輪，沒有要再送的，不加提醒。
