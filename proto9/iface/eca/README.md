這份是 aos eca agent 規範現在的全文：eca（external coding agent），一隻有畫面的 agent，承繼 agent 規範，把畫面裡的 CLI 當 llm 接口用。

aos eca agent 0.20.1（需要 基礎通用規範 ≥ 0.5.0、請求規範 ≥ 0.1.0、擴充通用規範 ≥ 0.11.0、agent・執行中的本體 ≥ 0.12.0、llm介面 ≥ 0.3.0；擴充 goal、compact、tools-call、llm-self、aos-mcp 各 ≥ 0.1.0；另一份，專門給eca，領域爲eca；承繼agent規範，第一版：把CLI當llm接口用）：
    這是一隻有畫面的agent：畫面是跑在tmux裡的CLI（例如Claude Code），一個畫面開在自己的一台tmux伺服器。
    在哪裡收請求：只有X（字以eca開頭）。
    eca承繼agent規範：agent規範每一條在eca上照舊，不換讀法。這份只加eca自己的。

## 畫面

    1.open：把畫面開起來（已經開著就不重開）。畫面開在它自己的一台tmux伺服器，伺服器的名字就是畫面的名字（不是使用者平常那台）。
        stdout最後一行爲畫面的名字xxx，用 tmux -L xxx attach -t xxx 接上。
        不帶-a的open是對X發請求（X eca open）。
        -a／--attach：開完把叫的人的終端機接上畫面。接上只有在叫的人這邊做得到（agent那邊沒有終端機），所以open -a不是請求，是跑eca本體附的程式（請求規範第11條說的包裝）：
            本體裡擺 X/eca/.exec（X/eca 的exec的metatable）。叫的人跑它，argv是 open -a（X/eca open -a，基礎通用規範・操作第6條）。
            叫的人的stdin、stdout都是終端機時，它對X發請求 eca open，拿stdout最後一行的畫面名xxx，在叫的人的終端機接上（人已經在tmux裡也照接）；
                open失敗時返回碼是它的、不接；接上之後返回碼是接畫面那支的。
            叫的人的stdin、stdout不都是終端機：返回碼非0，stdout一句英文說明只有在終端機上跑才接得上，畫面不開。
            它只收 open -a（--attach）；別的字返回碼非0，stdout印用法，請人改成對X發請求（X eca …）。
            對X發請求帶-a（X eca open -a）：返回碼非0，stdout一句英文說明要在終端機上跑 X/eca open -a 才接得上，畫面不開。
        畫面關著、有一次問模型正在畫面外跑（第6條：畫面關著時llm那條路另起CLI答）時，不開：
            返回碼非0，stdout一句英文：有一輪在畫面外跑、從幾點起、怎麼辦（等它答完再open，或用 --wait）。不開畫面、什麼都不動。
            理由：畫面裡的CLI跟畫面外那次是同一個對話，兩個會同時在上面做事，同一件事做兩遍。
            --wait [秒數]：等那一次問模型結束再開；最多等那麼久，不給秒數等600秒。等到了照常開；等不到返回碼非0，stdout說明還在跑，不開。
              -a可以一起用（X/eca open -a --wait [秒數]，附的程式照樣轉給 eca open --wait）。
            「正在畫面外跑」看agent這邊有沒有一次問模型還沒回：一輪的那一次，與compact問摘要的那一次（擴充compact第3條，CLI轉接一樣起CLI）都算；CLI在那一次裡自己叫工具（第5條），也算。
              不算的：收件匣有話在排、還沒有一輪在跑；一輪在兩次問模型之間（before_llm的hook、paused、agent跑llm回的calls）。這些之後的那一次開頭照第6條先看畫面，畫面開著就不另起CLI。
              畫面開著時起的那一次（投進畫面，擴充eca-a2a），畫面不在了還沒回的，也算（少見，照樣擋）。
            畫面正在開的那一下子，新的一次問模型等畫面開好才起：不會有一次在open查過之後、畫面開好之前，在畫面外起來。
    2.close：關掉畫面（連那一台tmux伺服器整個收掉），對話保留。正在回答時拒絕關，返回碼非0。
        畫面不在了之後，畫面開著時照第6條擋下而停著的輪，自動照 X agent ctl retry 重跑（agent・執行中的本體第31條）；別的原因停著的、擱著的（agent・執行中的本體第30條）不管。close不等重跑做完，返回碼只看畫面關掉了沒有。
        畫面不在了＝第6條的「畫面開著」不成立了：close關的，或不是close（那台tmux被關掉、CLI自己結束）都算。不是close關的，多久發現、怎麼發現，是實作。
    3.watch：跟著看它在做什麼，這一輪答完就結束。隨時可以退出，退出不影響它。
    4.peek <指令>：馬上回那個指令的結果，不排隊、不進對話。前面的/可以省略，會自動補上：peek status 就是 peek /status。
        現有：status、usage。
        status的第一行跟 X agent status 的第一行一樣，後面怎麼寫是實作；usage跟 X agent tokens 一樣。
        其他指令（context要問活著的畫面；compact、clear會改對話）不能peek：返回碼非0，stdout說請改用 X agent say /xxx，並列出能peek的。不會自動轉成排隊。
        要peek context之類的，以後另開新版本。

## llm：CLI 轉接

    5.eca的llm（X agent llm印的那個）是一支CLI轉接：照llm介面第3～5條被叫，把這一次交給CLI（例如Claude Code）做完才回。
        CLI自己叫工具，所以回覆不帶calls，text是CLI這次最後的回答。stdin的tools那幾支，CLI要用時經 aos-mcp（擴充aos-mcp）叫，它再經 X agent tools call（擴充tools-call第1條）叫。
        CLI轉接收圖：這一輪要交給CLI的話帶 "media"（llm介面第3條）時，把每張圖的path寫在那句話後面，一張一行（帶mime與原檔名），由CLI用它自己的讀檔工具去讀（第 414、415 段）。有圖沒有話的句子照樣交。那幾行怎麼寫、哪幾種CLI收圖，是實作。
          交之前先查每張圖讀不讀得到；有一張讀不到，或這種CLI不收圖，照llm介面第8條整次不交：返回碼2，stdout用英文寫出哪一則、哪一張、為什麼。
          這一步在看畫面開著沒（第6條）之前：不算第6條的擋掉，畫面關了也不照第2條自動重跑。查得過的，畫面關著照上面交，開著照擴充eca-a2a第8條投。
          只交這一輪的話帶的圖：history裡更早的不再交（CLI在同一個對話裡，第6條）；同一輪重跑照樣再寫一次，CLI可能讀到兩次。
          CLI讀放圖那個夾的權限，由轉接在起CLI、開畫面時安排，是實作。CLI拿到路徑卻沒讀到：轉接查得出來的，返回碼非0（不用3）；查不出來的這版不管。
    6.畫面（第1條的open）裡跑的就是這支CLI，跟llm那條路是同一個對話。畫面關著時，話照樣要答（say、ask照agent規範）。
        怎麼接同一個對話、轉接怎麼對上history，是實作。
        畫面開著時，llm那條路直接擋掉，不另起CLI：返回碼非0（不用3，llm介面第5條），stdout一句英文說明畫面開著。agent那邊就是一次沒問成（agent・執行中的本體第14條：那一輪停下、話留著）；信照樣收進信箱。
        畫面開著＝第1條印的那個畫面xxx還在（名字叫xxx的那台tmux伺服器裡有xxx）；有沒有人接上不管。
        把話接進開著的畫面，見擴充eca-a2a：帶了它的，畫面開著時先投進畫面，投不進去才照上面擋掉。
        還沒有對話時就open：畫面上那段算不算同一個對話是實作；從llm那條路的第一輪起，才保證是同一個對話。
    7.這版不管下面三樣，以後有需要另開規範：
        人在畫面上自己打的：不算一輪，status、history、事件都不反映。
        CLI自己的工具（例如Bash、Write）：不經agent，不驗參數，不發before_tool、tool；要擋，用CLI自己的hook。
        CLI自己動了它的對話（例如自己壓、人打/clear、/compact）：history不跟著改。
    8.CLI轉接從env的 AOS_AGENT_SELF 知道自己替哪隻agent做事（擴充llm-self）。

## 哪一隻是 eca

    9.是不是eca以實際為準，不是純看清單（擴充通用規範第7條）：例如llm是CLI轉接（第5條）、原始碼夾最上層清單沒寫eca的agent，也算eca，起來後照實際登記。
        要它起來就是eca，就把eca寫進原始碼夾的最上層清單（擴充通用規範第5條），跟agent同一套；本體的清單是登記。
        eca的llm（X agent llm印的那個）是CLI轉接（第5條）。
        清單寫了eca、llm卻不是CLI轉接：不算eca、不登記，警告一行。對不是eca的agent叫 X eca …，返回碼非0。

## eca 被停

    10.eca被停（agent・執行中的本體第44條那幾種：ctl stop，或被kernel收掉時讓它自己停）時，畫面開著就跟著關：做法同第2條的close（連那一台tmux伺服器整個收掉），對話保留。
        正在回答時照樣停、照樣關，不照第2條拒絕；那一輪照agent・執行中的本體第26條（停的時候還沒答完的話留著，再起後跟下一句一起送）。
        再起時（agent・執行中的本體第26條）不自動開畫面，要畫面自己open。
        畫面開著時照第6條擋下而停著的輪：再起時畫面不在，照第2條自動重跑；畫面還在（停的時候沒關成，例如被SIGKILL收掉），照第2條等畫面不在了再重跑。

## 帶哪些 eca 的擴充

    11.eca那一級照擴充通用規範接上ext：X eca ext ls、X eca ext add <名字>、X eca ext rm <名字> 看、當場帶上、當場拿掉eca自己的擴充（例如eca-a2a）。
        拿掉eca-a2a：下一次問模型起不再投進畫面，畫面開著時照第6條直接擋掉；已經投進去、還在等回答的那一次照樣等到答完。開著的畫面不替他關；再add回來，下一次問模型起又投。
        一開始帶哪些，寫在eca那一級自己的meta：預設 S/eca/meta.json（擴充通用規範第5條）；列了的才帶，沒列的不帶。agent的擴充寫在agent那一級的（agent・原始碼第7條）。
        要它起來就帶eca，寫進最上層清單（第9條）；是不是eca以實際為準（第9條）。

## llm 的上限

    12.eca的llm（CLI轉接，第5條）問一次的上限，預設10800秒（三小時），不是agent・執行中的本體第67條的300秒：CLI在那一次裡自己做完整件事（叫工具、改檔），常常超過幾分鐘。
        是不是eca照第9條（以實際為準：llm是CLI轉接）。要改照agent・執行中的本體第67條（X agent llm timeout、S/agent/llm-timeout），設了的優先。
        逾時照agent・執行中的本體第67條：連CLI整組殺掉、算沒問成、寫log；再送時前面加那行提醒（CLI那邊的對話裡可能已經做了一半，提醒就是叫它先查）。
        再送時畫面開著、照擴充eca-a2a投進畫面的，投進去的話前面一樣加那行提醒。
        compact問摘要的那一次也用這個上限（同第67條）。

## 用量的紀錄

    13.CLI轉接（第5條）每次拿到CLI回的一包用量（例如Claude Code的 claude -p --output-format json 回的JSON，裡面有usage），就在 X/eca/usage.jsonl 後面加一行（JSON）：
            {"at": 這次完的時間（UTC，寫成 2026-12-12T07:30:00Z）, "sec": 這次花了幾秒（可以有小數）, "kind": "round" 或 "compact", "cli": CLI回的那包原樣，只拿掉回答本文（Claude Code的 "result"）}
        kind：問一輪的是round；compact寫摘要那一次（擴充compact第3條，stdin不帶 "round"）是compact。CLI說這次失敗、可是有回用量的，照樣記。
        CLI沒回這樣一包、或那包裡沒有用量：不記。畫面開著時投進畫面的（擴充eca-a2a）拿不到用量，不記。
        檔案超過 1 MiB：先把它改名成 X/eca/usage.jsonl.1（原有的 .1 蓋掉，只留一份），再開新的寫這一行。
        寫不進去不影響這一次：照樣回答，只在 X/log 寫一行警告。
        CLI轉接回給agent的usage（agent・執行中的本體第38條），知道的帶上 cache_read、cache_write、fresh、turns、ctx；Claude Code的對法是實作（它回的usage.iterations只有最後一趟：數它的筆數不是來回幾趟）。
        這是給人與現況頁看的帳（例如距上次問模型多久、快取還熱不熱）；agent不讀它。

## 每一輪一段新對話

    14.CLI轉接可以設成「每一輪一段新對話」（例如 eca-llm 自己的 --fresh）：畫面關著時，每一輪都另起一段新的對話，不接上一輪。
        新的那段的識別照樣記下來（同第6條）：之後開畫面，畫面接的是最後一輪那一段。
        畫面開著時照第6條與擴充eca-a2a：話投進畫面裡那一段，這個設定不管。
        agent這邊照舊：history照記，llm介面不變；它記得什麼只看CLI那一段，所以要跨輪記的東西由agent自己寫進檔（例如工位的notes.md）。
        怎麼設（轉接自己的旗標或別的）、設了以後 X agent llm 印出來長什麼樣，是實作。
        帶 --fresh 的eca不壓縮：X agent compact 不問模型、不改history，返回碼0，stdout一行 nothing to compact 開頭、說明這一隻每輪是新對話（擴充compact第2條「不做」的那一種：不發事件，照第5條接著做）。
