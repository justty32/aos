aos llm kernel 第6～19條（金鑰；用量（只記不擋）；hook）：llm-kernel.md 拆出來的分件，字照原樣搬。
← [入口 llm-kernel.md](../llm-kernel.md)｜上一份 [01-定位與模型名單](01-定位與模型名單.md)

## 金鑰

    6.金鑰只在L這邊：L從自己的env讀，或從登記模型時指的一個檔讀。
        那個檔不放在任何根基底下（基礎通用規範・呼叫第4條：根基底下的普通檔叫得到，就是印出內容），權限只給自己（0600）。
        從env讀的，讀完就從L自己的env拿掉；L叫的hook拿不到金鑰。
    7.金鑰不出現在：argv、stdin、stdout、state、log、L/llm/ 底下的任何檔。L沒有收金鑰或印金鑰的子指令。
    8.後面回的錯誤與它印的東西，轉給呼叫的人之前，裡面跟金鑰一樣的字串換成 ***。
    9.後面是自己執行的（基礎通用規範・呼叫第2條）：金鑰靠env傳給它，不寫在登記帶的參數裡。是交給對方執行的（.sock、.in/.out）：金鑰在對方那邊，L不給。
    10.這只擋失手：agent、工具、hook照規矩叫L就碰不到金鑰。同一個Linux帳號的程式照樣讀得到那個檔與L的env，要擋住用執行環境。
        kernel exec會把kernel的env傳給它起的每一隻：起L的那個kernel的env不要放金鑰，用第6條的檔。

## 用量（只記不擋）

    11.llm call的回覆可以多帶 "usage": {"in": N, "out": N}：這次送進去與吐出來的token數。上游沒給就不帶這個鍵。可以再多帶別的鍵（例如 "cached"）。
    12.流水帳：每次llm call結束（回了、沒問成、呼叫的人斷線），往 L/llm/ledger/<日期> 加一行JSON；叫法不對（返回碼2）的不記。日期是UTC的 YYYY-MM-DD，一天一檔。
            {"t": 時間, "from": 報的名字, "preset": preset名字或null, "model": 模型名字, "in": N, "out": N, "sec": 花了幾秒, "rc": 返回碼}
        "t"是這次結束的時間；"sec"從L收到這次呼叫算到結束，含hook與排隊。
        時間寫成 2026-12-07T14:46:38Z（同proc 第14條）。沒有用量時in、out是null。呼叫的人斷線、沒回出去的，rc是null。
        只加不改。不記對話內容、不記金鑰。這不是log（proc 第17條的建議）。舊的檔誰清、留幾天不管，刪掉只是加總變少。
    13.llm tokens [--day <YYYY-MM-DD>]：印那一天（不給是今天，UTC）的加總，一行一組：模型名字 TAB 報的名字 TAB 次數 TAB in TAB out；最後一行 total TAB - TAB 次數 TAB in TAB out。
        次數是帳裡的行數，沒問成、被擋下的也算一次。加總每次從流水帳算，不另外存。帳裡讀不懂的行跳過，在total之前多印一行 (N bad lines skipped)；沒有用量的次數照算，in、out當0。
        查用量的子指令叫tokens，不叫usage（eca的peek usage是另一件事）。
    14.只記不擋：用了多少都照送，L不因爲用量拒絕誰。

## hook

    hook照hook介面，掛在L的llm這個領域名底下：
        L llm hook <事件> add [-b|--blockable] [-t|--timeout S] <target>、L llm hook <事件> rm <名字>、L llm hook <事件> ls、L llm hook ls [-a]（hook介面第4～7條）。
        掛的hook存在 L/llm/ 底下，怎麼存是實作；L停了再起照舊掛著。
    15.事件先只有一個：before_call，一次llm call進隊伍之前問一次。叫法不對（第5條的2）的直接回2，不發。
        沒有emit。掛在before_call以外的事件上，返回碼非0，stdout用英文說明並列出現有的事件。
        事件JSON：{"llm": L的根基, "from": 報的名字（沒寫是 -）, "preset": preset名字或null, "model": 模型名字, "args": 合起來之後的旗標}。
            "args" 的鍵是旗標名去掉前面的 --、中間的 - 換成 _，例如 {"temperature": 0.2, "top_p": 0.9, "effort": "high"}；--model、--from 不在裡面（各有自己的鍵）。
            不帶對話內容（stdin的system、history、tools都不帶）。
    16.加-b、不加-b照hook介面第8～11條；加-b的擋下的是這次llm call。
        返回碼0時stdout不看（hook介面第9條）：L的hook只擋、不改參數。
    17.被擋下：返回碼5，意思是「被擋下，再試也沒用」（不是1那種晚點再試可能會好）。第5條的返回碼另有這一個數。
        stdout用英文說明是哪個hook擋的，後面接它的理由。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
        被擋下的不進隊伍、不送；流水帳（第12條）照記一行，rc是5，in、out是null。
    18.要擋額度的，hook裡自己叫 L llm tokens（第13條）看數字，自己決定擋不擋。
        能叫L的都能掛、能拿掉hook；名字是自己報的（第3條的--from），換一個名字就躲得過看名字的hook。這只擋失手。
    19.hook（第15～18條）指的那支程式不見了、或叫不動，照hook介面第12條：放行，不算擋；L往自己的stderr印一行英文警告，進 L/log。
        放行的那次照常進隊伍、照常記流水帳（第12條）。
        後果：掛來擋額度的hook，檔被刪了或搬走，大家照送，只有L的log多一行。
