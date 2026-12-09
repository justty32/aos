這夾是「llm kernel 規範」的調查與擬稿（agent 第 40 段使用者說「以後可能有llm kernel的實作規範」，第 122 段派正規流程去擬，第 124 段「剩下的都得做」），使用者第 158～161 段答完、已定案（llm kernel 規範 v0.1.0～v0.1.3，加 agent 規範・執行中的本體 v0.1.18）；這份是給使用者看的入口：答案、寫進 user-advice 的條文、答題前的方案比較與拍板題、各檔連結。

題目原話：
- 第 40 段（題單頁 B1：金鑰放哪；甲＝規範寫明 llm 用 `.sock`、金鑰只在 llm 那邊，乙＝規範不管、記成設計原則）：「乙。以後可能有llm kernel的實作規範，到時候就會有甲了。」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」（這是六條裡的第二條）
- 第 124 段：「…但剩下的都得做。」

## 使用者第 158～161 段已答完（12-07 晚上在家）

條文已寫進 `proto9/user-advice/20261207-aos呼叫格式.md`：**llm kernel 規範 v0.1.0～v0.1.3**（新系列，擺在使用者專區規範後面）與 **agent 規範・執行中的本體 v0.1.18**，全文在下面「條文（已寫進 user-advice）」。擬稿原本是什麼、他改了什麼、還有哪些要他決定，看 [05-第158到161段定案](05-第158到161段定案.md)。原型還沒動。

| 題 | 答案 | 跟推薦一樣嗎 |
|---|---|---|
| 1 是什麼 | 甲：一隻 proc 擋在端點前面。定位照第 158 段重寫：llm 領域的 kernel，管資源和排程，端點前的降壓器（第 159 段「都按推薦」） | 一樣（定位句重寫） |
| 2 怎麼叫 | `L llm call <preset> [旗標…]`；不用 preset 就 `L llm call --model <模型> [旗標…]`；沒有預設模型。常用旗標補齊、`--reason` 改 `--effort`（第 160、161 段） | **不是原選項**（`llm call` 那半照甲） |
| 3 做到哪 | 甲：全做；順序改成 名單＋preset＋call＋排隊＋返回碼 → 金鑰 → 記帳 → hook（第 160 段、第 161 段邊緣 e） | 一樣（順序重排） |
| 4 排隊 | 甲：先來先送、不分先後；上限只管同時幾個在送（第 159 段邊緣一、第 160 段） | 一樣 |
| 5 誰在叫 | 甲：`--from` 自報、不驗、可不寫（第 160 段）；拉到「通用函數規範」只記成想法 | 一樣 |
| 6 額度 | 只記不擋；要擋自己掛 hook（第 160 段「額度這塊先只記不擋，啊對，可以加上hook機制，要擋的話自己設」） | **不一樣**（近乙，加 hook） |
| 7 返回碼 | 甲：0／1／2；被 hook 擋下專用 **5**（不用 3、4）；後面回 3 原樣轉（第 160 段、第 161 段邊緣 d） | 一樣（第三個數換成「被擋」） |

另外：
- 第 159 段「邊緣二這塊，重試確實該agent這邊處理。」：L 不自己重試，上游說太快了也直接回 1。agent 那邊現在沒有自動重試的條文，這題要你定（05 第六節）。→ 第 168 段「1.按推薦」：agent 不加自動重試，`llm_failed` 多帶 `"exit"`，要重試的掛 hook 叫 `ctl retry`（執行中的本體 v0.1.20 第 1 條）。
- 第 159 段問的「全名 aos proc kernel 要不要寫進 kernel 規範」你沒答，kernel 規範沒動。
- 第 160 段「--from這塊感覺可以拉抬到通用函數規範那邊...初步想法啦，先幫我記起來」：記進 user-advice「先放著的」，沒寫條文。

下面「結論」「方案比較」「拍板題」是答題前的草擬，留著當過程；以「條文（已寫進 user-advice）」與 05 為準。答題前的五版擬稿（v0.1.0～v0.1.4【擬】，含額度 `budget` 與返回碼 4）已經拿掉，原文在 git 歷史 `09302c02b` 這份 README。網頁：[`proto9/docs/pages/drafts-1207/llm-kernel.html`](../../../../proto9/archive/docs/pages/drafts-1207/llm-kernel.html)（已改成定案版）。

## 條文（已寫進 user-advice）

名字、數字、旗標與版號是 AI 取的，清單在 [05 第四節](05-第158到161段定案.md#四ai-取的與-ai-讀法)。

```
aos llm kernel規範v0.1.0（依呼叫格式v0.0.11、proc規範v0.1.4，領域爲llm；第一版：定位、模型名單、preset、call、排隊、返回碼）：
    llm kernel是llm領域的kernel：kernel就是管資源和排程的東西，llm kernel管的是「問模型」。
        大家都直接叫某個llm端點，背後那個實際的端點就要承壓；llm kernel擋在中間當降壓器，請求進到最後的端點之前，先在它這裡排程。
        它管的不是proc，所以沒有kernel規範的exec、kill、ls、procs。
    llm kernel是一隻proc，背後接真正的端點；它的 llm call 就是一個llm（agent規範v0.1.3・執行中的本體說的那種可呼叫的東西）。以下根基寫成L。
        L本身叫得動（.sock）；state（status）、log、ctl stop照proc規範。state第一行是 idle、busy、stopping 其中一個：有在送或排著的是busy，都沒有是idle，開始停之後是stopping。
        切法：L llm <子指令>。llm kernel自己的檔都放 L/llm/ 底下（呼叫格式v0.0.10第9條）。
        log照proc規範v0.1.4：L自己記的行寫成 <時間> llm: …；不記對話內容。
    1.模型名單：L只認登記過的模型。一個模型名字背後綁著送去哪裡、金鑰（v0.1.1）、它收哪些旗標；先登記才叫得到。怎麼登記、名單怎麼改是實作。
        名字是L自己取的，上游的真名不印。名字背後接什麼是實作：可以是另一個llm（根基與帶的參數），也可以L自己去問上游。
        llm models：列出登記過的模型，一行一個：名字 TAB 一句話。可讀檔 L/llm/models 的內容跟它一樣。沒有預設模型。
    2.preset：在一個登記過的模型上再套參數，是一組預先配好的東西（模型名字＋旗標）。怎麼設是實作。
        llm presets：一行一個：preset名字 TAB 模型名字 TAB 帶的旗標（照argv寫，例如 --temperature 0.2 --effort high）。可讀檔 L/llm/presets 的內容跟它一樣。
        preset名字不以 - 開頭，不含空白與TAB。
    3.llm call [<preset>] [--model <名字>] [旗標...] [--from <名>]：問一次模型。stdin、stdout照agent規範v0.1.3的「呼叫llm」：
        stdin {"system", "history", "tools"}，stdout一則回覆 {"text", "calls"}。stdin與一則裡多的鍵（例如agent v0.1.15的 "round"），原樣交給後面，L不看。
        用哪個模型：給了preset，以它爲底，後面的旗標蓋過preset裡的值；--model也一樣，換掉preset的模型，preset的其他旗標照帶。
            沒給preset就一定要給--model。兩個都沒給，叫法不對。沒有預設模型。
        旗標：規範定下面這幾個，其他由實作自己加。
            --model <名字>：登記過的模型名字（第1條）。
            --temperature <數>、--top-p <數>、--top-k <整數>：取樣。
            --max-tokens <整數>：這次最多吐出多少token。
            --effort <程度>：思考程度（例如 low、medium、high；那個模型收哪些照登記）。
          L不認得的旗標，或那個模型不收的旗標（preset與後面的旗標合起來之後，照那個模型看），算叫法不對，不偷偷丟掉。
        --from <名>：呼叫的人自己報的名字，不驗，誰都可以報別人的；可以不寫，沒寫就記成 -。只給排隊、記帳與看的人用。
            名字不含空白與TAB，最多256字；可以是一個詞，也可以是agent的根基。
            agent叫llm時沒有人替它補（agent v0.1.16第2條的「發起端補」只管say、ask、chat）：要帶就寫在 llm set 那行。
        agent這樣接：X agent llm set /abs/L llm call <preset> [--from <自己的名字>]；不用preset就是 X agent llm set /abs/L llm call --model <名字> [旗標...]。
        不做串流：一次呼叫一則回覆。
    4.排隊：同時往後面送的有上限，上限只管同時幾個在送（幾個是實作，可設定；要不要再加別種上限也是實作）。超過的排隊，先來先送，不分先後。
        排著的不設逾時。呼叫的人整個斷線（不是只關了寫的那一半），就從隊伍拿掉；已經送出去的，L把後面那邊也斷掉。
        llm queue：第一行 running <在送的個數>/<上限> waiting <排著的個數>；之後一行一個，先列在送的、再照順序列排著的：
                running|waiting TAB 已經幾秒 TAB 模型名字 TAB 報的名字
            不印對話內容。
        停（proc規範v0.1.3第2條）：排著的、停的途中新來的，馬上回 stopping、返回碼1；在送的等它回完再停。
            被kernel kill（kernel v0.1.6，最多5秒）而在送的等不到時，斷掉後面那邊，一樣回 stopping、返回碼1，送完收尾。
    5.返回碼：0表示回了。1表示沒問成（後面失敗、上游說太快了、L正在停；晚點再試可能會好）。
        2表示叫法不對（argv不認得、preset或模型不在名單裡、preset與--model都沒給、旗標不認得或那個模型不收、stdin不是JSON物件；改了才會好）。
        L自己不用3；後面回3時原樣轉回（3的意思由agent規範v0.1.15定），回其他非0時一律轉成1。
        非0時stdout用英文說明。L自己的原因第一行寫成 llm kernel <L的根基>: …；後面失敗的，寫出是哪個模型名字、它回的返回碼，再接它印的（最多20行）。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: unknown preset "x"; presets: fast, strong
        L不自己重試：上游說太快了也直接回1，不放回隊伍再送。要不要再問，由呼叫的人決定。

aos llm kernel規範v0.1.1（金鑰）：
    1.金鑰只在L這邊：L從自己的env讀，或從登記模型時指的一個檔讀。
        那個檔不放在任何根基底下（呼叫格式第4條：根基底下的普通檔叫得到，就是印出內容），權限只給自己（0600）。
    2.金鑰不出現在：argv、stdin、stdout、state、log、L/llm/ 底下的任何檔。L沒有收金鑰或印金鑰的子指令。
    3.後面回的錯誤與它印的東西，轉給呼叫的人之前，裡面跟金鑰一樣的字串換成 ***。
    4.後面是自己執行的（呼叫格式第2條）：金鑰靠env傳給它，不寫在登記帶的參數裡。是交給對方執行的（.sock、.in/.out）：金鑰在對方那邊，L不給。
    5.這只擋失手：agent、工具、hook照規矩叫L就碰不到金鑰。同一個Linux帳號的程式照樣讀得到那個檔與L的env，要擋住用執行環境。
        kernel exec會把kernel的env傳給它起的每一隻：起L的那個kernel的env不要放金鑰，用第1條的檔。

aos llm kernel規範v0.1.2（用量；只記不擋）：
    1.llm call的回覆可以多帶 "usage": {"in": N, "out": N}：這次送進去與吐出來的token數。上游沒給就不帶這個鍵。可以再多帶別的鍵（例如 "cached"）。
    2.流水帳：每次llm call結束（回了、沒問成、呼叫的人斷線），往 L/llm/ledger/<日期> 加一行JSON；叫法不對（返回碼2）的不記。日期是UTC的 YYYY-MM-DD，一天一檔。
            {"t": 時間, "from": 報的名字, "preset": preset名字或null, "model": 模型名字, "in": N, "out": N, "sec": 花了幾秒, "rc": 返回碼}
        時間寫成 2026-12-07T14:46:38Z（同proc v0.1.4第5條）。沒有用量時in、out是null。呼叫的人斷線、沒回出去的，rc是null。
        只加不改。不記對話內容、不記金鑰。這不是log（proc v0.1.4第8條的建議）。舊的檔誰清、留幾天不管，刪掉只是加總變少。
    3.llm tokens [--day <YYYY-MM-DD>]：印那一天（不給是今天，UTC）的加總，一行一組：模型名字 TAB 報的名字 TAB 次數 TAB in TAB out；最後一行 total TAB - TAB 次數 TAB in TAB out。
        加總每次從流水帳算，不另外存。帳裡讀不懂的行跳過，在total之前多印一行 (N bad lines skipped)；沒有用量的次數照算，in、out當0。
        查用量的子指令叫tokens，不叫usage（eca的peek usage是另一件事）。
    4.只記不擋：用了多少都照送，L不因爲用量拒絕誰。

aos llm kernel規範v0.1.3（hook；照agent規範・執行中的本體的hook那套）：
    hook照agent規範v0.1.5：某件事發生時，去呼叫一個東西，事件內容JSON走stdin；叫hook時env多一個 AOS_HOOK_EVENT=這次的事件名。只是掛在L的llm領域：
        L llm hook <事件> add [-b|--blockable] [-t|--timeout S] <target>、L llm hook <事件> rm <名字>、L llm hook <事件> ls、L llm hook ls [-a]。
        寫法、輸出、名字取自target的檔名、同一個事件裡撞名就失敗、記路徑不複製、<target>只收絕對路徑、逾時預設60秒，都照agent v0.1.5。
        掛的hook存在 L/llm/ 底下，怎麼存是實作；L停了再起照舊掛著。
    1.事件先只有一個：before_call，一次llm call進隊伍之前問一次。叫法不對（v0.1.0第5條的2）的直接回2，不發。
        沒有emit。掛在before_call以外的事件上，返回碼非0，stdout用英文說明並列出現有的事件。
        事件JSON：{"llm": L的根基, "from": 報的名字（沒寫是 -）, "preset": preset名字或null, "model": 模型名字, "args": 合起來之後的旗標}。
            "args" 的鍵是旗標名去掉前面的 --、中間的 - 換成 _，例如 {"temperature": 0.2, "top_p": 0.9, "effort": "high"}；--model、--from 不在裡面（各有自己的鍵）。
            不帶對話內容（stdin的system、history、tools都不帶）。
    2.加-b（--blockable）：等它跑完；返回碼非0就擋下這次呼叫，hook自己當掉或逾時也算擋（照agent v0.1.5）。stdout當理由。
        返回碼0時stdout不看：L的hook只擋、不改參數。
        同一個事件上好幾支-b：照ls的順序一支接一支，任何一支擋下就停，後面的不跑。
        不加-b：只通知，不看它回什麼，L也不等它做完（照agent v0.1.5）。
    3.被擋下：返回碼5，意思是「被擋下，再試也沒用」（不是1那種晚點再試可能會好）。v0.1.0第5條從這版起多這一個數。
        stdout用英文說明是哪個hook擋的，後面接它的理由。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
        被擋下的不進隊伍、不送；流水帳（v0.1.2第2條）照記一行，rc是5，in、out是null。
    4.要擋額度的，hook裡自己叫 L llm tokens（v0.1.2第3條）看數字，自己決定擋不擋。
        能叫L的都能掛、能拿掉hook；名字是自己報的（v0.1.0第3條的--from），換一個名字就躲得過看名字的hook。這只擋失手。

aos agent規範v0.1.18・執行中的本體（依呼叫格式v0.0.11；llm回覆多帶的鍵）：
    llm的回覆（v0.1.3的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（llm kernel規範v0.1.2）。回覆裡agent不認得的鍵一律不理，不算錯。
```

設計原則 3 那句「以後可能有llm kernel的實作規範，到時候才寫成條文」舊字不改，下面加了一句「金鑰只在llm那邊的一種寫法，已經寫成llm kernel規範v0.1.1」。

例子（L 用最上層 kernel 起成 `/home/u/.aos/k/kernel/procs/2`）：

```
$ aoscall /home/u/.aos/k/kernel/procs/2 llm models
chatgpt-gpt-6-sol	the strong one
gpt-fast	quick and cheap; effort: low only
$ aoscall /home/u/.aos/k/kernel/procs/2 llm presets
strong	chatgpt-gpt-6-sol	--effort high
fast	gpt-fast	--temperature 0.2
$ X agent llm set /home/u/.aos/k/kernel/procs/2 llm call fast --from alice
$ Y agent llm set /home/u/.aos/k/kernel/procs/2 llm call --model chatgpt-gpt-6-sol --effort medium --top-p 0.9
$ aoscall /home/u/.aos/k/kernel/procs/2 llm queue
running 2/2 waiting 1
running	14	chatgpt-gpt-6-sol	bob
running	3	gpt-fast	alice
waiting	2	gpt-fast	carol
$ aoscall /home/u/.aos/k/kernel/procs/2 llm tokens
chatgpt-gpt-6-sol	bob	12	80113	9021
gpt-fast	alice	40	51200	6400
total	-	52	131313	15421
$ aoscall /home/u/.aos/k/kernel/procs/2 llm hook before_call add -b /home/u/bin/quota
```

想擋額度的 hook 長這樣（範例，不進規範、不進原型）：讀 stdin 的事件，叫 `L llm tokens` 加總這個 `from` 今天的 in＋out，超過就印一行理由、回 1；L 就回呼叫的人返回碼 5。

```sh
#!/bin/sh
# quota: block a caller once it used more than 200000 tokens today (example)
ev=$(cat)
from=$(printf '%s' "$ev" | python3 -c 'import json,sys; print(json.load(sys.stdin)["from"])')
L=$(printf '%s' "$ev" | python3 -c 'import json,sys; print(json.load(sys.stdin)["llm"])')
used=$(aoscall "$L" llm tokens | awk -F'\t' -v f="$from" '$2==f {s+=$4+$5} END {print s+0}')
[ "$used" -lt 200000 ] && exit 0
echo "$from used $used tokens today"
exit 1
```

## 要你決定的（寫條文時碰到，沒擅自定；甲乙與後果在 [05 第六節](05-第158到161段定案.md#六要使用者決定的題)）

- **agent 那邊的重試**：你說重試歸 agent，但 agent 現行條文沒有自動重試（沒問成就停下、等下一句話或 `ctl retry`），而且 agent 不分 llm 的 1（晚點再試）與 5（被擋、再試沒用）。
- **L 的 hook 掛法字序**：條文照 agent 寫成 `L llm hook before_call add -b <程式>`；轉述的推薦是 `L llm hook add -b before_call <程式>`。
- **hook 找不到算不算擋**：agent v0.1.5 只寫「當掉或逾時也算擋」，L 照抄；找不到沒寫。

第 168 段答了其中兩題（「1.按推薦。2.放行。」）：重試選乙（agent 不自動重試，`llm_failed` 多帶 `"exit"`，執行中的本體 v0.1.20 第 1 條）；hook 找不到**放行**、記一行警告（不照推薦；執行中的本體 v0.1.20 第 2 條與新開的 **llm kernel 規範 v0.1.4**，當掉、逾時照舊算擋）。字序那題還沒問。

## 結論（答題前）

1. **llm kernel 是什麼**：一隻 proc（叫它 L），給多隻 agent 共用模型。agent 照現在的規矩把它當一個 llm 來接：`X agent llm set /abs/L llm call --model <名字>`。agent 一個字不用改。
2. **它只做四件事**：藏金鑰、排隊、記用量、管額度。要接哪一家模型，交給它名單背後的另一個 llm（原型的 `llm/litellm` 小殼原樣能用）。
3. **它不是 kernel 領域的 kernel**：沒有 exec、kill、ls。名字照你的叫法留著，條文第一句寫明。
4. **「誰在叫」只能自己報**（`--from <名>`）。`.sock` 看不出是誰，同一個 Linux 帳號也分不出來。所以排隊、記帳、每人額度都只擋失手；擋得住的只有總量那一條。金鑰也一樣：照規矩叫就碰不到，存心讀檔的擋不住。
5. **跟別的線對過後改的兩件大事**：
   - 返回碼 3 留給使用者專區的「擱著」，額度用完改用 **4**。
   - 問模型改成 `L llm call`，不放在 L 本身。這樣跟人腦 B 的 `B user brain` 同一個形狀（第 2 題）。
6. **改動量**：llm kernel 規範五小版（v0.1.0～v0.1.4）約 50 行；agent 配一小版 2 行（回覆可以多帶 `usage`）。原型約新寫 235 行、新測項約 30 個，agent.py 不動。

## 方案比較（答題前）

| 方案 | 金鑰只在 llm 那邊 | 共用隊伍／帳／額度 | agent 規範要改 | 綁一家產品 | 新子指令 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|
| **A 一隻 proc，`llm call` 就是一個 llm（推薦）** | 是 | 是 | 不必（`usage` 是配套） | 否 | 6 個（`call`、`models`、`queue`、`tokens`、`budget`、`budget set／rm`） | 約 50 行 | 約 235 行 |
| A 但問模型放在 L 本身（`L --model x`） | 是 | 是 | 不必 | 否 | 5 個 | 約 50 行 | 約 230 行 |
| B 真的 kernel（`L kernel exec` 起各後面） | 是（還能分後面） | 是 | 不必 | 否 | kernel 整套＋5 個 | 70 行以上 | 約 400 行 |
| C 不做，交給 LiteLLM | 是（真金鑰）；每人的鑰匙會進 `llm set` 的參數 | 交給 LiteLLM | 不必 | 是 | 0 | 2 行 | 0 |
| 只到 v0.1.1 | 是 | 否 | 不必 | 否 | 2 個 | 約 20 行 | 約 90 行 |

次佳：只到 v0.1.1（等於 C 加一張名單），你覺得排隊、額度現在還用不到時選這個；後面三版留著擬稿，要時再開。不建議 B：要的東西 A 都有，多出來的是 kernel 規範整套的實作；而且 A 的名單本來就能接到「用 kernel 起的 llm」，以後要 B 的好處不用改條文。

## 拍板題（7 題，答題前；答案在最上面）

「第 N 段」指你這次回答的段號。在終端說「llm kernel 第 1 題 甲」這樣就好；沒意見的可以說「照推薦」。

**第 1 題　llm kernel 是什麼**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 一隻 proc，它的 `llm call` 就是一個 llm；管理在 `L llm <子指令>`、資料在 `L/llm/` | agent 不用改；金鑰、隊伍、帳、額度都在這一隻 | 「kernel」在這裡是另一個意思（條文寫明）；L 掛了大家都問不成 |
| 乙 | 真的 kernel：`L kernel exec` 起每個後面一隻 proc | 名字對得上；後面一個壞了不拖別的 | kernel 規範整套要做，條文、程式多一倍；隊伍與帳照樣要另寫 |
| 丙 | 不做，交給 LiteLLM；規範只寫一句「金鑰只在 llm 那邊」 | 不用寫程式 | 規範綁一家；要分人就得把它發的鑰匙放進 agent 的 `llm set` 參數 |

理由：第 9 段你已經定「llm 是一個可呼叫的東西」，甲只是讓它多做幾件事；以後要乙的好處，把後面用 kernel 起、名單指過去就好。

**第 2 題　問模型的那一下怎麼叫**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | `L llm call --model x` | 所有呼叫都是「領域＋子指令」，沒有例外；跟使用者專區人腦的 `B user brain` 同形狀；人只打 `L llm` 會印用法 | `llm set` 多打 `llm call` |
| 乙 | `L --model x`（argv 空或以 `-` 開頭就是問模型） | 「L 自己就是一個 llm」最好懂，`llm set` 最短 | 多一條「第一個字是不是 `-`」的規則；人只打 `L` 會卡著等 stdin |

理由：兩個功能完全一樣；甲多兩個字，換到一致。

**第 3 題　做到哪一版**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 五版都要，一版一版做：名單 → 金鑰 → 排隊 → 用量 → 額度 | 多隻共用、查得到誰用多少、有上限 | 條文約 50 行、原型約 235 行 |
| 乙 | 只到 v0.1.1（名單與金鑰） | 第 40 段的「金鑰只在 llm 那邊」成立 | 沒有隊伍與帳；多隻一起問時上游限流就各自失敗 |

理由：每一版都能單獨停；第 124 段「剩下的都得做」。

**第 4 題　排隊要不要分先後**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 不分，先來先送，整隻一個同時上限 | 最好懂 | 有人在等的那隻，可能排在跑背景的後面 |
| 乙 | 加 `--pri high`，排前面，不搶正在送的 | 有人等的可以先 | 誰都能自己加，大家都加就等於沒有 |
| 丙 | 排滿就拒（排隊上限） | 不會越排越長 | agent 那一輪直接失敗，要等人再說話 |

理由：proto9 還沒有「誰比較急」的來源，有了再開一版。

**第 5 題　怎麼知道是誰在叫**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 自己報 `--from <名>`，不驗；可以是一個詞或 agent 的根基 | 隊伍、帳看得到名字；每人額度擋得住失手；跟使用者專區【擬】的 `say --from` 同一個字 | 可以冒名、可以不報 |
| 乙 | 不分 | 少一個修正 | 查不出是哪一隻燒的；額度只能設總量 |
| 丙 | 每人一個入口 `L/llm/as/<名>.sock` | 不用每次帶名字 | 同一個帳號照樣能連別人的；多一堆 sock |

理由：`.sock` 本來就看不出是誰；甲最省，而且不假裝擋得住。

**第 6 題　額度的單位與用完怎麼辦**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | token、每天 UTC 0 點（台灣早上 8 點）重新算、用完就擋（返回碼 4，說何時重新算） | 有真的上限 | 到頂之後那隻當天問不成，要人去 `budget set` |
| 乙 | 只記不擋 | 不會有人被卡住 | 燒過頭要靠人自己看 `tokens` |
| 丙 | 用錢算 | 跟帳單對得上 | 要一張價目表，還要跟著上游改價 |

理由：token 是上游直接給的數字，不用另外維護東西。

**第 7 題　失敗的返回碼分不分**

| | 做法 | 結果 | 代價 |
|---|---|---|---|
| 甲【推薦】 | 分：1 沒問成（晚點再試）、2 叫法不對（改了才會好）、4 額度用完（明天才會好）；3 L 自己不用，後面回 3 原樣轉 | 腳本與掛在 `llm_failed` 的 hook 知道要不要等、要不要改 | 條文多三行 |
| 乙 | 只分 0 與非 0（同 kernel）；後面回 3 照樣原樣轉 | 最短 | 要分只能讀英文訊息 |

理由：使用者專區【擬】已把 llm 的 3 定成「擱著」、寫明別的失敗不用 3；原型 `litellm` 小殼現在就是 1＝上游失敗、2＝叫法不對。

**不問，AI 取的（做了會報）**：
- 名字：領域 `llm`；子指令 `call`、`models`、`queue`、`tokens`、`budget`（`set`、`rm`）；修正 `--model`、`--effort`、`--from`；用量鍵 `in`、`out`（可多帶 `cached`）。
- 檔：名單與設定 `L/llm/conf.json`（`L/llm/models` 由它生）、帳 `L/llm/ledger/<UTC 日期>`、額度設定 `L/llm/limits`（不叫 `budget`，免得 `L/llm budget` 印出設定檔而不是 `L llm budget` 的結果）。
- 金鑰檔不放在任何根基底下：照呼叫格式第 4 條，`L/llm/secret/key` 這種檔，`L/llm secret key` 一叫就印出來。
- 訊息：L 自己的原因首行 `llm kernel <L的根基>:`；後面失敗時寫出名字、返回碼，再接它印的最多 20 行。
- 帳：一行一筆 JSON；返回碼 2 的不記；斷線的 `rc` 是 null。時間寫法 `2026-12-07T14:46:38Z`。
- 額度：進隊伍時與要送時各看一次；不預扣。
- 指到它：照舊寫絕對路徑、不加新 env；L 用最上層 kernel `kernel exec` 起一次，停了用 `start`，路徑不變（03 原本把這題拿來問，kernel v0.1.4 的 start 不換 id，所以不必問）。
- 同時上限預設 2；L 等後面 120 秒；被 kill 時在送的最多等 4 秒；state 三個字 `idle`、`busy`、`stopping`；`.sock` 0600；log 照 log【擬】（行首 `<時間> llm:`，不印對話與金鑰）。
- 版號：llm kernel v0.1.0～v0.1.4；agent 那一小版佔位 v0.1.14。

全部細節見 04-細化（中間稿已刪，看 git 歷史） 第七節；跟現行條文與另兩條線對出來的 15 處補正在第二節。

提醒：名單別指回 L 自己（會佔著一格等自己）。人腦 B 不放進 L 的名單，U 直接 `llm set` 到 B。

## 證據不足（答題前）

- 你對這題只說過第 40、122 段兩句。排隊、用量、額度是從 proto8 與匯總推的；你心裡的 llm kernel 也可能是真的 kernel（第 1 題乙）。
- 業界那份全憑記憶、沒上網查；`usage` 的上游欄位名要對一次真的回覆。
- agent 等 llm 的 300 秒是原型的數字，排隊時間算在裡面；隊伍一長，agent 會自己斷線、那一輪算沒問成。這次沒處理。
- 第 2 題改了 03 的推薦，理由是一致，不是功能。
- 返回碼 3、`--from`、log 的寫法跟使用者專區、log 規範兩條【擬】綁著；它們改了這份要跟。
- 原型沒改、沒跑；行數是讀程式估的。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 現行條文裡跟 llm 有關的逐字、原型怎麼叫 llm、`litellm` 小殼、12-05 舊草稿、搬家調查 I7／I10、log 草稿要 llm 照的、接點與空白 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | proto8 `kernel_llm`：格數、排隊、能力包、額度與帳、金鑰在哪、出過的事、你的原話 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | LiteLLM proxy、OpenAI 相容 API、其他 gateway、限流、金鑰隔離（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F20、要回答的 12 題、約束、方案 A／B／C | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 各方案評估、比較表、推薦 A、五版擬稿、拍板題初稿 7 題、原型估計 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03（補正 K1～K15）、邊緣 E1～E12、條文定稿、原型改動清單、拍板題定稿 7 題 | opus |
| [05-第158到161段定案](05-第158到161段定案.md) | 第 158～161 段怎麼答、擬稿改了什麼、AI 取的與讀法、要你決定的、其他草擬對不上的、原型改動清單 | fable |
