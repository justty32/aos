這夾是「llm kernel 規範」的調查與擬稿（agent 第 40 段使用者說「以後可能有llm kernel的實作規範」，第 122 段派正規流程去擬，第 124 段「剩下的都得做」），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 40 段（題單頁 B1：金鑰放哪；甲＝規範寫明 llm 用 `.sock`、金鑰只在 llm 那邊，乙＝規範不管、記成設計原則）：「乙。以後可能有llm kernel的實作規範，到時候就會有甲了。」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」（這是六條裡的第二條）
- 第 124 段：「…但剩下的都得做。」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動，沒有跑任何模型。網頁：[`proto9/docs/pages/drafts-1207/llm-kernel.html`](../../../../../proto9/docs/pages/drafts-1207/llm-kernel.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **llm kernel 是什麼**：一隻 proc（叫它 L），給多隻 agent 共用模型。agent 照現在的規矩把它當一個 llm 來接：`X agent llm set /abs/L llm call --model <名字>`。agent 一個字不用改。
2. **它只做四件事**：藏金鑰、排隊、記用量、管額度。要接哪一家模型，交給它名單背後的另一個 llm（原型的 `llm/litellm` 小殼原樣能用）。
3. **它不是 kernel 領域的 kernel**：沒有 exec、kill、ls。名字照你的叫法留著，條文第一句寫明。
4. **「誰在叫」只能自己報**（`--from <名>`）。`.sock` 看不出是誰，同一個 Linux 帳號也分不出來。所以排隊、記帳、每人額度都只擋失手；擋得住的只有總量那一條。金鑰也一樣：照規矩叫就碰不到，存心讀檔的擋不住。
5. **跟別的線對過後改的兩件大事**：
   - 返回碼 3 留給使用者專區的「擱著」，額度用完改用 **4**。
   - 問模型改成 `L llm call`，不放在 L 本身。這樣跟人腦 B 的 `B user brain` 同一個形狀（第 2 題）。
6. **改動量**：llm kernel 規範五小版（v0.1.0～v0.1.4）約 50 行；agent 配一小版 2 行（回覆可以多帶 `usage`）。原型約新寫 235 行、新測項約 30 個，agent.py 不動。

## 擬稿（全部【擬】；版號 AI 取的）

L＝llm kernel 的根基。llm kernel 是新系列，從 v0.1.0 起；agent 那一小版佔位 v0.1.14（v0.1.13 已被 before_shell、tools call、使用者專區三條線取了），寫進 UA 時照當時順序重編。

```
aos llm kernel規範v0.1.0【擬】（依呼叫格式v0.0.11、proc規範v0.1.3，領域爲llm）：
    llm kernel是一隻proc，給多隻agent共用模型；它的 llm call 就是一個llm（agent規範v0.1.3・執行中的本體說的那種可呼叫的東西）。以下根基寫成L。
        它不是kernel規範的kernel：沒有exec、kill、ls、procs。名字照舊叫llm kernel。
        L本身叫得動（.sock）；state（status）、log、ctl stop照proc規範。state第一行是 idle、busy、stopping 其中一個。
        切法：L llm <子指令>。llm kernel自己的檔都放 L/llm/ 底下（呼叫格式v0.0.10第9條）。
    1.llm call [--model <名字>] [--effort <程度>]：問一次模型。stdin、stdout照agent規範v0.1.3的「呼叫llm」：
        stdin {"system", "history", "tools"}，stdout一則回覆 {"text", "calls"}。stdin與一則裡多的鍵，原樣交給後面，L不看。
        --model：用哪個模型，不給就用預設。--effort：思考程度，交給那個模型；那個名字不收或已經定死，算叫法不對。
        其他的（溫度、長度上限、上游是哪一家、網址）由名單定，呼叫的人不能給。
        agent這樣接：X agent llm set /abs/L llm call --model <名字>。
    2.llm models：列出叫得到的模型，一行一個：名字 TAB 一句話。第一行是預設。可讀檔 L/llm/models 的內容跟它一樣。
        名字是L自己取的，上游的真名不印。名字背後接什麼是實作：可以是另一個llm（根基與帶的參數），也可以L自己去問上游。名單怎麼改也是實作。
    3.返回碼：0表示回了。1表示沒問成（後面失敗、L正在停；晚點再試可能會好）。2表示叫法不對（argv不認得、stdin不是JSON物件、名字不在名單裡；改了才會好）。
        L自己不用3；後面回3時原樣轉回（3的意思由agent規範定），回其他非0時一律轉成1。
        非0時stdout用英文說明。L自己的原因第一行寫成 llm kernel <L的根基>: …；後面失敗的，寫出是哪個名字、它回的返回碼，再接它印的（最多20行）。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: unknown model "x"; models: chatgpt-gpt-6-sol, gpt-fast
        L不自己重試；要不要再問由呼叫的人決定。
    4.不做串流：一次呼叫一則回覆。

aos llm kernel規範v0.1.1【擬】（金鑰）：
    1.金鑰只在L這邊：L從自己的env讀，或從名單設定指的一個檔讀。
        那個檔不放在任何根基底下（呼叫格式第4條：根基底下的普通檔叫得到，就是印出內容），權限只給自己（0600）。
    2.金鑰不出現在：argv、stdin、stdout、state、log、L/llm/ 底下的任何檔。L沒有收金鑰或印金鑰的子指令。
    3.後面回的錯誤與它印的東西，轉給呼叫的人之前，裡面跟金鑰一樣的字串換成 ***。
    4.後面是自己執行的（呼叫格式第2條）：金鑰靠env傳給它，不寫在名單帶的參數裡。是交給對方執行的（.sock、.in/.out）：金鑰在對方那邊，L不給。
    5.這只擋失手：agent、工具、hook照規矩叫L就碰不到金鑰。同一個Linux帳號的程式照樣讀得到那個檔與L的env，要擋住用執行環境。
        kernel exec會把kernel的env傳給它起的每一隻：起L的那個kernel的env不要放金鑰，用第1條的檔。

aos llm kernel規範v0.1.2【擬】（排隊）：
    1.同時往後面送的有上限（幾個是實作，可設定）。超過的排隊，先來先送。
    2.排著的不設逾時。呼叫的人整個斷線（不是只關了寫的那一半），就從隊伍拿掉；已經送出去的，L把後面那邊也斷掉。
    3.llm call --from <名>：呼叫的人自己報的名字，不驗，誰都可以報別人的。只給排隊、記帳、額度看。不給就記成 -。
        名字不含空白與TAB，最多256字；可以是一個詞，也可以是agent的根基。
        agent這樣帶：X agent llm set /abs/L llm call --model <名字> --from <自己的名字>。
    4.llm queue：第一行 running <在送的個數>/<上限> waiting <排著的個數>；之後一行一個，先列在送的、再照順序列排著的：
            running|waiting TAB 已經幾秒 TAB 模型名字 TAB 報的名字
        不印對話內容。
    5.停（proc規範v0.1.3第2條）：排著的、停的途中新來的，馬上回 stopping、返回碼1；在送的等它回完再停。
        被kernel kill（kernel v0.1.6，最多5秒）而在送的等不到時，斷掉後面那邊，一樣回 stopping、返回碼1，送完收尾。
    state：有在送或排著的是busy，都沒有是idle，開始停之後是stopping。

aos llm kernel規範v0.1.3【擬】（用量）：
    1.llm call的回覆可以多帶 "usage": {"in": N, "out": N}：這次送進去與吐出來的token數。上游沒給就不帶這個鍵。可以再多帶別的鍵（例如 "cached"）。
    2.流水帳：每次llm call結束（回了、沒問成、被額度擋、呼叫的人斷線），往 L/llm/ledger/<日期> 加一行JSON；叫法不對（返回碼2）的不記。日期是UTC的 YYYY-MM-DD，一天一檔。
            {"t": 時間, "from": 報的名字, "model": 模型名字, "in": N, "out": N, "sec": 花了幾秒, "rc": 返回碼}
        沒有用量時in、out是null。呼叫的人斷線、沒回出去的，rc是null。
        只加不改。不記對話內容、不記金鑰。這不是log。舊的檔誰清、留幾天不管，刪掉只是加總變少。
    3.llm tokens [--day <YYYY-MM-DD>]：印那一天（不給是今天，UTC）的加總，一行一組：模型名字 TAB 報的名字 TAB 次數 TAB in TAB out；最後一行 total TAB - TAB 次數 TAB in TAB out。
        加總每次從流水帳算，不另外存。帳裡讀不懂的行跳過，在total之前多印一行 (N bad lines skipped)；沒有用量的次數照算，in、out當0。
    查用量的子指令叫tokens，不叫usage（eca的peek usage是另一件事）。

aos llm kernel規範v0.1.4【擬】（額度）：
    1.額度的單位是token（in加out），每天UTC 0點重新算。可以設三種：total（全部加起來）、<名>（某個報的名字）、default（沒有自己那一條的名字，每個各自適用）。
        --from 從這版起不能報 total、default、-：返回碼2。
    2.llm budget：一行一條：total|default|<名> TAB 今天已經用的 TAB 上限。沒設的不列；default那行已經用的寫 -。
      llm budget set <total|default|名> <N>：設上限。llm budget rm <total|default|名>：拿掉。
      設定存在 L/llm/limits（一行一條：名 TAB 上限）；已經用的每次從流水帳算。
    3.進隊伍時與輪到要送時各看一次：total或這個名字適用的那一條，已經用的到了上限，就不送：返回碼4，stdout用英文說明是哪一條、用了多少、什麼時候重新算。例如：
            llm kernel /home/u/.aos/k/kernel/procs/2: budget used up for "alice": 200000/200000 tokens today; resets at 2026-12-08T00:00:00Z
        不預扣：看的時候還沒到頂就送，同時在送的幾個可能一起超過一點。到頂之後不替人換模型。沒有用量的那幾次不算進額度。
    4.名字是自己報的，換一個名字就躲得過<名>與default；擋得住的只有total。能叫L的都能budget set。額度只擋失手。
    返回碼4只用在額度用完（加進v0.1.0第3條）。

aos agent規範v0.1.14・執行中的本體【擬】（llm回覆的用量；版號佔位，寫進UA時照當時順序重編）：
    llm的回覆可以多帶 "usage": {"in": N, "out": N}（llm kernel規範v0.1.3）。回覆裡agent不認得的鍵一律不理，不算錯。
    agent要不要把用量記下來、要不要發事件，另外定（用量與compact那條）。
```

設計原則 3 那句「以後可能有llm kernel的實作規範，到時候才寫成條文」：v0.1.1 定下來之後，改成指到 llm kernel 規範 v0.1.1。

例子（L 用最上層 kernel 起成 `/home/u/.aos/k/kernel/procs/2`）：

```
$ aoscall /home/u/.aos/k/kernel/procs/2 llm models
chatgpt-gpt-6-sol	default: the strong one
gpt-fast	quick and cheap; effort fixed to low
$ X agent llm set /home/u/.aos/k/kernel/procs/2 llm call --model gpt-fast --from alice
$ aoscall /home/u/.aos/k/kernel/procs/2 llm queue
running 2/2 waiting 1
running	14	chatgpt-gpt-6-sol	bob
running	3	gpt-fast	alice
waiting	2	gpt-fast	carol
$ aoscall /home/u/.aos/k/kernel/procs/2 llm tokens
chatgpt-gpt-6-sol	bob	12	80113	9021
gpt-fast	alice	40	51200	6400
total	-	52	131313	15421
```

## 方案比較

| 方案 | 金鑰只在 llm 那邊 | 共用隊伍／帳／額度 | agent 規範要改 | 綁一家產品 | 新子指令 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|
| **A 一隻 proc，`llm call` 就是一個 llm（推薦）** | 是 | 是 | 不必（`usage` 是配套） | 否 | 6 個（`call`、`models`、`queue`、`tokens`、`budget`、`budget set／rm`） | 約 50 行 | 約 235 行 |
| A 但問模型放在 L 本身（`L --model x`） | 是 | 是 | 不必 | 否 | 5 個 | 約 50 行 | 約 230 行 |
| B 真的 kernel（`L kernel exec` 起各後面） | 是（還能分後面） | 是 | 不必 | 否 | kernel 整套＋5 個 | 70 行以上 | 約 400 行 |
| C 不做，交給 LiteLLM | 是（真金鑰）；每人的鑰匙會進 `llm set` 的參數 | 交給 LiteLLM | 不必 | 是 | 0 | 2 行 | 0 |
| 只到 v0.1.1 | 是 | 否 | 不必 | 否 | 2 個 | 約 20 行 | 約 90 行 |

次佳：只到 v0.1.1（等於 C 加一張名單），你覺得排隊、額度現在還用不到時選這個；後面三版留著擬稿，要時再開。不建議 B：要的東西 A 都有，多出來的是 kernel 規範整套的實作；而且 A 的名單本來就能接到「用 kernel 起的 llm」，以後要 B 的好處不用改條文。

## 拍板題（7 題）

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

全部細節見 [04-細化](04-細化.md) 第七節；跟現行條文與另兩條線對出來的 15 處補正在第二節。

提醒：名單別指回 L 自己（會佔著一格等自己）。人腦 B 不放進 L 的名單，U 直接 `llm set` 到 B。

## 證據不足

- 你對這題只說過第 40、122 段兩句。排隊、用量、額度是從 proto8 與匯總推的；你心裡的 llm kernel 也可能是真的 kernel（第 1 題乙）。
- 業界那份全憑記憶、沒上網查；`usage` 的上游欄位名要對一次真的回覆。
- agent 等 llm 的 300 秒是原型的數字，排隊時間算在裡面；隊伍一長，agent 會自己斷線、那一輪算沒問成。這次沒處理。
- 第 2 題改了 03 的推薦，理由是一致，不是功能。
- 返回碼 3、`--from`、log 的寫法跟使用者專區、log 規範兩條【擬】綁著；它們改了這份要跟。
- 原型沒改、沒跑；行數是讀程式估的。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 現行條文裡跟 llm 有關的逐字、原型怎麼叫 llm、`litellm` 小殼、12-05 舊草稿、搬家調查 I7／I10、log 草稿要 llm 照的、接點與空白 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | proto8 `kernel_llm`：格數、排隊、能力包、額度與帳、金鑰在哪、出過的事、你的原話 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | LiteLLM proxy、OpenAI 相容 API、其他 gateway、限流、金鑰隔離（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F20、要回答的 12 題、約束、方案 A／B／C | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估、比較表、推薦 A、五版擬稿、拍板題初稿 7 題、原型估計 | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K15）、邊緣 E1～E12、條文定稿、原型改動清單、拍板題定稿 7 題 | opus |
