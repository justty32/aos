已搬到 proto9/spec-new/base/hook，這裡凍結。這份是 aos hook介面的現在全文：某件事發生時去跑一支程式，怎麼掛、怎麼叫、怎麼擋；agent・執行中的本體與 llm kernel 都照它。

aos hook介面 0.2.0（需要 基礎通用規範 ≥ 0.5.0、proc ≥ 0.2.0；承繼基礎通用規範・操作的exec，加上事件、掛法與擋）：

## hook 是什麼、誰採用

    1.hook：某件事發生時，去跑一支程式（基礎通用規範・操作第2條的exec），事件內容JSON走stdin。
        叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名，一支hook掛在好幾個事件上也分得出來。
    2.哪個領域採用hook介面，就在自己的規範裡寫：掛在哪個領域名底下、有哪些事件、事件JSON、被擋之後怎樣。
        以下把掛hook的那一隻的根基寫成R、掛在的領域名寫成D：R D hook …。例如agent是 X agent hook …，llm kernel是 L llm hook …。
    3.事件：一個id，只有英文、數字、底線、-，沒有空白；必須明確指定，沒有預設。

## 掛上、拿掉、列出

    4.R D hook <事件> add [-b|--blockable] [-t|--timeout S] <target>：掛上。名字取自target的檔名，同一個事件裡撞名就失敗（要換名用 --name N）。記的是路徑，不複製。
        <target>只收絕對路徑：是unix路徑卻是相對路徑時，返回碼非0，stdout用英文說明並提醒改用絕對路徑（例如 $(realpath x)）。
        <target>是要跑的程式（可執行檔，或照基礎通用規範・操作第5條找得到exec的metatable的資料夾）。要發請求的，登記一支會發請求的小殼（例如裡面一行 exec aos req …）。
    5.R D hook <事件> rm <名字>
    6.R D hook <事件> ls：一行一個（名字 TAB blockable或notify TAB target）。
    7.R D hook ls：只列出有哪些事件，以及各事件底下有幾個（事件 TAB 個數）；ls -a 或 ls --all 列出全部（事件 TAB 名字 TAB blockable或notify TAB target）。所以事件不能叫ls。

## 只通知的與擋得下的

    8.不加-b（--blockable）：只通知，不看它回什麼，R也不等它做完。
        只通知的hook有順序：同一個R的notify hook排成一列，照事件發生的順序一個跑完才跑下一個（同一事件上有好幾個，照ls的順序）。逾時一樣預設60秒、-t改，逾時就收掉、換下一個。
    9.加-b（--blockable）：等它跑完；返回碼非0就不做那件事，hook自己當掉或逾時也算擋。只能掛在before_開頭的事件上。逾時預設60秒，用 -t S（--timeout S）改。
        -b返回碼0時stdout不看，改不到；領域的規範另寫了要看的除外（例如agent的before_tool能改參數）。
    10.同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。
    11.被擋下時，hook的stdout當理由。

## hook 叫不起來

    12.hook叫不起來：hook指的那支程式不見了、或跑不起來，放行，不算擋。
        叫不起來＝根本沒跑起來：target不在（含斷掉的連結）；是檔，但不能執行（沒有執行權、系統說它不是程式、#!指的程式不在）；是資料夾，但照基礎通用規範・操作第5條找不到exec的metatable。
        跑起來了、沒好好結束（當掉、被訊號收掉、逾時）照第9條算擋；跑完回非0照第9條算擋。第9條「hook自己當掉或逾時也算擋」照舊，這條只補「叫不起來」。
            hook是發請求的小殼（第4條）時，它要發請求的對方連不上或不收請求，算那支程式跑了而且失敗（回非0）：-b的照第9條擋下，不算叫不起來。
        叫不起來時，R往自己的stderr印一行英文警告（照proc 第11、14條進 R/log），例如（前一行是agent的，後一行是llm kernel的）
            <時間> agent: before_tool hook guard could not be started (/home/u/guard: no such file); let it through
            <時間> llm: before_call hook quota could not be started (/home/u/quota: no such file); let the call through
        同一個事件上好幾支-b：叫不起來的那支當成放行，照ls的順序接著跑下一支（第10條），後面那支照樣能擋。
        不帶-b的（只通知）本來就不看它回什麼（第8條），叫不起來一樣不影響；也記同一行警告。

## 一個物件同時是 agent 和 llm kernel

    13.如果一個物件同時是agent和llm kernel，那他們用的是同個hook介面，撞名的風險必須自己承擔。
