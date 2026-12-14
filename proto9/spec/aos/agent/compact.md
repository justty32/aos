這份是 aos agent 的擴充 compact 的現在全文：對話太長時把前面一大段換成一則摘要；UA 哪條到這裡哪條看 [../map/agent.md](../map/agent/README.md)。

aos agent 擴充 compact 0.2.3（需要 agent・執行中的本體 ≥ 0.11.0、proc ≥ 0.2.0）：
    compact：對話太長時，把前面一大段換成一則摘要。跟goal（擴充goal第1條）一樣是語法糖：ctl pause（agent・執行中的本體第7條）＋問一次自己的llm（agent・執行中的本體第14條）＋history summarize（agent・執行中的本體第13條）＋ctl resume（agent・執行中的本體第7條），再用emit（agent・執行中的本體第20條）發事件，沒有另外的機制。system不動。
        X agent compact [-k|--keep K] [指示]：壓一次，等做完才回。指示也可以走stdin（同goal set），是給寫摘要的模型看的（例如「檔案路徑與還沒做完的事都要留」）。
            指示寫在argv後面時，跟旗標怎麼分照agent・執行中的本體第1條（指示就是那條說的話）。
        1.停：先ctl pause，停在兩步之間（idle就馬上停；正在一輪中間，等到下一個兩步之間）。停著的期間新來的話照收，做完才收進來（就是pause）。
            叫的時候已經是paused（別人pause住的）：不再pause，做完也不resume，照樣停著。
            做的期間 X agent status 第一行是paused（就是ctl pause）；第二行之後多一行 compacting。
            同時只做一次：已經有一次在做，返回碼非0，stdout用英文說明。
        2.換掉哪一段：最後K則留著（預設6），前面的換成一則摘要。
            不拆開：切的地方落在一則帶calls的assistant與它的tool結果中間，往前移到那則assistant之前。
            還沒答到的話（正在做的這一輪的、agent・執行中的本體第14條停著的、第30條擱著的）不換：要換的那段只到第一則還沒答到的話之前為止。
            之前的摘要落在那段裡的，一起重寫成新的一則。
            要換掉的不到2則：不做，返回碼0，stdout一行 nothing to compact，不發事件；照第5條接著做。
        3.寫摘要：問一次它自己的llm（X agent llm印的那個，帶著llm set記下的參數），照agent・執行中的本體第14條：
                stdin {"system": 它的system, "history": [要換掉的那一段..., 最後一則user：請它寫摘要的英文說明＋指示], "tools": []}
            不帶agent・執行中的本體第29條的 "round"（這不是一輪），也不另加記號：llm看到的就是一次普通的呼叫。最後那則請求不進history。
            要換掉的那一段照原樣送，帶圖的則照樣帶 "media"（agent・執行中的本體第63條）；llm不收圖，就是第6條的沒問成，history不改。
            這次跟它平常問模型走同一條路：照樣發before_llm（-b擋得下）、llm_failed，事件JSON多帶 "compact": true。
        4.換：照agent・執行中的本體第13條的history summarize，把那一段換成一則 {"role": "user", "text": "(summary of N earlier entries, compacted <時間>)\n<摘要>"}。
            第一行是固定的英文，看得出這是摘要；不另加鍵。時間照proc 第14條，寫成 2026-12-07T15:02:11Z。
            摘要是純文字：換掉的那幾則帶的圖照agent・執行中的本體第64條不留；留下來的最後K則，圖照舊。
            換掉的原文不留（agent・執行中的本體第13條「被rm、set、summarize換掉的內容不留」）。
            換之前再讀一次那一段：跟問模型時不一樣（被history rm、set，或ctl cancel拿掉了一輪…），不換，算第6條的失敗。
                這是先比再換：比完到換之間又被改，照agent・執行中的本體第13條「改到一半接不上，自己處理」。
            成功時stdout一行，例如：
                compacted 58 entries into 1, kept 7
        5.接著做：ctl resume，從停住的地方接著做（第1條叫的時候已經是paused的除外）。
            做的期間別人也叫了ctl pause：分不出來（pause不記是誰叫的），照樣resume；要它停著的，等compact回了再pause。
        6.失敗：沒設llm、沒問成（llm回非0都算，3也是）、被before_llm擋下、摘要是空的、回覆帶了calls、history被改了——history一個字不改；返回碼1，原因在stdout（英文）；照第5條接著做原本的事。
            llm回3時不擱著、不發parked（agent・執行中的本體第30條管的是一輪，這次不是一輪）。
            llm回3時也不發llm_failed（同agent・執行中的本體第16條），只發compact_failed（第7條）。
            不自動重試（同agent・執行中的本體第16條）：要再壓就再叫一次。掛在llm_failed上叫ctl retry的hook，看到 "compact": true 就別叫（沒有停著的輪，ctl retry會回非0）。
            做到一半碰到ctl stop：這次放棄，history不改；叫的人照agent・執行中的本體第43條拿到 agent stopped。
            這樣放棄的不發compact_failed（第7條）。
            叫的人中途斷線：照樣做完，不因此放棄。
        7.compact用emit發兩個事件（同goal，名字不保留）：
                compacted：{"agent", "replaced": 換掉幾則, "kept": 留了幾則}
                compact_failed：{"agent", "reason": 原因}
            沒有before_compact：要擋，掛-b在before_llm，看 "compact": true。
        8.規範不做自動壓：要的人自己掛hook（看用量的，見agent・執行中的本體第41條的llm事件）或用timer（timer 第2條）去叫 X agent compact。出廠附一支這樣的hook當語法糖；放哪、門檻怎麼帶、怎麼防重複觸發是實作，不在這份條文。那支hook遇到每輪都是新對話的agent（例如帶 --fresh 的eca，eca 第14條）不叫 compact。
            看用量判斷對話多長時，usage有ctx（agent・執行中的本體第38條）就看ctx，沒有才看in：in可能是一次裡每一趟加起來的（例如eca），比對話大好幾倍，會誤觸發。出廠那支照這樣看。
        9.沒有要存進本體的東西：停了再起時（agent・執行中的本體第26條）沒做完的compact不接著做，history照停時的樣子。
        10.（已拿掉）
        11.用量（agent・執行中的本體第39條）：
            last：compact寫摘要那一次不算；compact換過對話之後也變成不知道，下一次問模型才又有。
            total：compact那幾次也算。
        12.內建事件 llm（agent・執行中的本體第41條）：compact寫摘要那一次也發，事件JSON多帶 "compact": true（同第3條的before_llm、llm_failed）。
