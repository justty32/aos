這份是 aos agent 的擴充 goal 的現在全文：給 agent 一個目標、它自己停下來時就提醒它；從 agent・執行中的本體切出來的，UA 哪條到這裡哪條看 [../map/agent.md](../map/agent.md)。

aos agent 擴充 goal 0.2.0（需要 agent・執行中的本體 ≥ 0.4.0）：
    1.goal：給它一個目標，它自己停下來時就提醒它，直到目標完成。是hook＋tool＋emit的語法糖，沒有另外的機制。
        X agent goal：印出目前的goal（狀態、內容、連續提醒了幾次）；沒有就不印。
        goal set [-n|--nudges N] [-m|--max M]：設一個新的，內容走stdin，也可以直接寫在argv後面；提醒次數從0算；N是連續沒進展幾次就暫停，預設3；M是從set起總共最多提醒幾次，到了就暫停，沒設就沒有上限。
            內容寫在argv後面時，跟旗標怎麼分照agent・執行中的本體第1條（內容就是那條說的話）。
            同時掛上一個notify hook與一支工具，hook ls、tools ls看得到：
              done事件 → 呼叫 X agent goal remind，並把事件的 "tools" 交給它（催）；goal_done工具 → 呼叫 X agent goal done（讓它自己說做完了）。
        goal done：標成完成，不再提醒。goal clear：刪掉，並拿掉那個hook與工具。
        goal remind [--tools K]：K>0（這一輪用過工具）就算有進展，連續次數歸0，但照樣催；若沒有排隊的話、goal還在進行，就對它say一句「goal：內容（第N次提醒）」；連續提醒N次都沒有進展、或總共提醒滿M次，就暫停goal（再提醒一句說暫停了）；goal set重新開始。
        這是給hook叫的，人也能叫（不帶--tools就當0）。計數記在agent裡（X agent goal印得出來）。
        goal用emit發三個事件：goal_set（設了新的）、goal_done（標成完成）、goal_paused（沒進展暫停）；內容是目前goal的JSON（"agent"、狀態、內容、連續提醒了幾次）。
        hook或工具在goal clear前已被別人拿掉，自己處理。
        goal_done工具靠env的AOS_AGENT_SELF找回那隻agent（agent・執行中的本體第17條）。
    2.goal（第1條）催的那句「goal：內容（第N次提醒）」：N是從goal set起總共的第幾次提醒，不是連續的第幾次；用過工具、連續次數歸0照催的，N照樣往上加。
        跟goal set -m M的「總共提醒滿M次」數的是同一個數；說暫停了的那一句不是提醒，不算進去。
        X agent goal 與goal的三個事件的JSON，除了連續提醒了幾次，也帶總共提醒了幾次。
    3.agent・執行中的本體第26條「接著原本體裡的history與設定」的設定，也包括goal。
