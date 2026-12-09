這夾是「timer：替 agent 定時叫一次」的調查與擬稿（搬移調查的介面 I8；agent 第 115 段定位、第 124 段「剩下的都得做」），使用者第 163、164 段答完、已定案（agent規範v0.1.0・timer，加 agent 規範・執行中的本體 v0.1.19）；這份是給使用者看的入口：答案、寫進 user-advice 的條文、答題前的方案比較與拍板題、各檔連結。

題目原話：
- 第 115 段（搬移第 7 題，選甲＝新開 `timer` 領域，一隻 proc 管 `timer add／rm／ls`，到點照呼叫格式叫一次）：「mail領域和timer領域我覺得是agent的子領域。timer這塊...因為沒登記在kernel的proc，就算做自身的一部分，所以agent開這個proc跑timer，這個timer proc就和kernel無關，我覺得甲就好。」
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」

## 使用者第 163、164 段已答完（12-07 晚上在家）

條文已寫進 `proto9/user-advice/20261207-aos呼叫格式.md`：**agent規範v0.1.0・timer**（新的一份，跟「・原始碼」「・執行中的本體」並排）與 **agent 規範・執行中的本體 v0.1.19**（接上 timer），全文在下面「條文（已寫進 user-advice）」。擬稿原本是什麼、改了什麼、還有哪些要你決定，看 [05-第163到164段定案](05-第163到164段定案.md)。原型還沒動。

原話：
- 第 163 段（第 1 題）：「甲」
- 第 164 段（第 2～5 題，與 main 提的「kernel 要不要也有 timer」）：「有需要的話再去提供before_timer_exec就好，以後再說。這四題都按推薦。不過2.錯過了要不要補，我希望能有選項。kernel可以有timer，但等有需要的時候再去弄，添入下一版規範中」

| 題 | 答案 | 跟推薦一樣嗎 |
|---|---|---|
| 1 到點能叫什麼 | 甲：任何呼叫（`-- <根基> [argv…]`，add 時的 stdin 存下來每次交過去）；到點那一下不經過 before_tool | 一樣 |
| 2 錯過的 | 甲＋選項：預設有錯過才補一次、錯過幾次都一次、之後回到原本的格子；`timer add --missed skip` 改成不補 | 一樣，**多一個選項**（旗標名 AI 取的） |
| 3 timer proc 對外算什麼 | 甲：agent 的一部分、不是根基，外面一律經 agent | 一樣 |
| 4 cron | 甲：這版不收，只有 `--every`、`--after`、`--at` | 一樣 |
| 5 失敗了誰知道 | 乙：不重試；記下上次返回碼、log 一行，再用 emit 發 `timer_failed` | 一樣 |

另外：
- 到點那一下要攔：「有需要的話再去提供before_timer_exec就好，以後再說」。這版不做，記進 user-advice「先放著的」。
- kernel 的 timer：「kernel可以有timer，但等有需要的時候再去弄，添入下一版規範中」。這版不寫條文，記成下一版 kernel 規範要加的。這版最上層的 agent 睡著後，aos 裡照樣沒有東西叫得醒它（條文第 9 條寫明）。
- 「不問，AI 取的」那一串照擬稿（「這四題都按推薦」蓋到），仍標 AI 取的。
- 擬稿寫的時候還沒有的版本，這次都對過：started（v0.1.14）、擱著（v0.1.15）、`--from`（v0.1.16）、tools call（v0.1.17）、log 併進 proc（proc v0.1.4）、kernel kill 的 5 秒（kernel v0.1.6）。對出來的改動在 05 第五節。

下面「結論」「方案比較」「拍板題」是答題前的草擬，留著當過程；以「條文（已寫進 user-advice）」與 05 為準。答題前的擬稿（timer v0.1.0【擬】＋執行中的本體 v0.1.14【擬】）已經拿掉，原文在 git 歷史 `6466bcda4` 這份 README。網頁：[`proto9/docs/pages/drafts-1207/timer.html`](../../../../proto9/archive/docs/pages/drafts-1207/timer.html)（已改成定案版）。

## 條文（已寫進 user-advice）

名字、數字、旗標與版號是 AI 取的，清單在 [05 第四節](05-第163到164段定案.md#四ai-取的與-ai-讀法)。

```
aos agent規範v0.1.0・timer（agent的子領域；依呼叫格式v0.0.11、proc規範v0.1.4、agent規範・執行中的本體到v0.1.18，由執行中的本體v0.1.19接上）：
    timer：時間到了，替agent去叫一個東西（hook是事件到了，timer是時間到了）。
    切法：X agent timer <子指令>、X/agent timer <子指令>。它的東西都放 X/agent/timer/ 底下，名單怎麼存是實作。
    1.timer proc：agent自己開一隻proc跑timer，算agent自身的一部分；不是另一個根基，沒有自己的ctl、state、log。
        不登記在kernel：不在X/kernel/procs，kernel ls看不到，kernel的start、sleep、wake、kill也不管它。
        上面兩種切法都先到agent（呼叫格式第4條），agent轉給它、把收尾換成自己的（第6條），不等agent閒。它跟agent之間怎麼連是實作，其他切法不保證。
    2.add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]：
        到點照呼叫格式叫 <target> [argv...] 一次；add時的stdin存下來，每次原樣當stdin交過去。返回碼0表示加好了，stdout最後一行爲名字。
        --every D：每D叫一次，第一次在D之後。--after D：D之後叫一次。--at T：在T叫一次；再加--every D，從T起每D一次。
        D：正整數秒，或帶單位s、m、h、d（90、10m、1d）；最少1秒。是固定的秒數，不跟著日曆走。
        T：09:00（下一個09:00），或 2026-12-08T09:00、2026-12-08T09:00:00+08:00（ISO 8601，不帶空白）；沒寫時區就是本機時間。
          只叫一次的T已經過了，返回碼非0，stdout用英文說明；加了--every的照格子排下一個。
        --missed：錯過了補不補（第5條）。once＝補一次，skip＝不補；不給就是once。
        --之後整串是目標，timer不解析；<target>只收絕對路徑（照kernel v0.1.0那條認）。add時不檢查目標在不在。
        名字照事件id的規則（v0.1.5）；不給就編 t1、t2…，接著編、不重用。撞名就失敗。
        -t S：每次最多等S秒，預設60；逾時就收掉，算失敗。
    3.rm <名字>：拿掉；正在叫的那一次不收。沒有這個名字，返回碼非0，stdout用英文說明。
      ls：一行一個（名字 TAB 下次 TAB 排法 TAB 錯過 TAB 上次的返回碼 TAB 目標）。錯過那欄寫once或skip；還沒叫過的返回碼寫-；時刻用本機時間帶時區。-j 一行一個JSON。
    4.到點：最多晚1秒。只叫一次的，叫完就從名單拿掉。
        同一個timer上一次還沒回完又到點，跳過這一次。不同的timer各叫各的，不互等。
        自己執行的目標：cwd是agent目前的cwd（v0.1.13），env多 AOS_AGENT_SELF（同工具，v0.1.4）與 AOS_TIMER=名字。交給對方執行的照呼叫格式第7條。
        交給對方執行時，timer自己就是發起端：照v0.1.16第2條補 --from 時，把這隻agent當成自己的AOS_AGENT_SELF。所以到點叫的 agent say、ask、chat 沒寫 --from，就帶上這隻agent（叫的是自己也一樣）。
        目標的stdout不留。成敗只看返回碼：0是成功，其他都算失敗（第6條）。
        到點那一下不經過before_tool；要擋，在add那一步擋。
    5.錯過的（到點時timer沒在跑：agent停著、睡著、機器休眠、時鐘被往後調），照add時的--missed：
        once：回來時補叫一次，錯過幾次都只補一次；之後回到原本的格子排下一個。
        skip：不補，照原本的格子排下一個。
        只叫一次的不看--missed：過期多久都照補一次，補完拿掉。
        要每次起來都叫一次的，不靠timer：在started（v0.1.14）掛hook。
    6.失敗（返回碼非0、叫不動、逾時、沒收尾）：不重試，照排的等下一次。
        用emit發事件 timer_failed（內容JSON："agent"、"name"、"target"、"exit"、"output": stdout最後幾行），hook接得到（同goal用emit發事件，v0.1.7）。
    7.log：不另開。timer proc的stderr接在agent的stderr上，記進agent的 X/log（proc v0.1.4第2、3、8條）；行寫成 <時間> timer: <一句話>（proc v0.1.4第5條）。
        只記失敗、跳過、錯過（補了或不補）與它自己起停；成功的不記。目標的輸出、add時存下的stdin不進log（proc v0.1.4第6條）。
    8.agent忙、paused時timer照叫；叫的是say就照v0.1.0第3條（在下次問模型前加進去；要分開答，argv帶--queue）。
        有擱著的輪（v0.1.15）時，到點叫的say照v0.1.15自己開新的一輪，不併進擱著的。
    9.agent停著、睡著時它的timer也停著，叫不醒自己。要到點叫醒，把timer加在管它的那隻agent上（例如 P agent timer add --at 09:00 -- P kernel wake 3）。
        管它的不是agent（最上層的、或由不是agent的kernel管的）時，這版aos裡沒有東西能定時叫醒它。
    10.誰能對它say，誰就能用timer（同v0.1.6的emit、v0.1.17的tools call）。

aos agent規範v0.1.19・執行中的本體（依呼叫格式v0.0.11、proc規範v0.1.4；接上timer，另補tools call的id）：
    1.有timer子領域（agent規範v0.1.0・timer）：X agent timer <子指令>、X/agent timer <子指令>。
    2.v0.1.9「接著的設定」加一項timer：名單、編號、各自的排法與格子、錯過了補不補（timer第2條的--missed）、上次的返回碼；還沒叫的只叫一次的也留著。再起時錯過的照timer第5條。
    3.agent停時（ctl stop、被kernel kill、被sleep）先停timer（不再到點，正在叫的收掉），再照v0.1.10停它起的proc；整個停照proc v0.1.3第2條、kernel v0.1.6（最多5秒）。
      再起時（v0.1.9）的順序：能收話、叫醒它起的proc（v0.1.10）、發started（v0.1.14）、開timer。第一次起來也是發started之後才開timer。
      timer還沒開好時收到的 X agent timer …（例如started的hook叫的），agent等它開好再轉。
    4.timer那隻proc自己當掉，agent再開；連續三次起不來就不再開，警告寫進status（v0.1.1），這時 X agent timer … 返回碼非0，stdout用英文說明。
    5.agent沒了（例如被kill -9），timer那隻proc自己結束，不留下來亂叫。
    6.tools call（v0.1.17第6條）外面叫的id：建議避開這隻agent正在跑的工具呼叫的id（模型叫的、外面叫的都算）。只是建議，撞了不算錯。
        v0.1.17第6條「外面叫的之間不重複」照舊。
```

例子（`X` 實際要寫絕對路徑；在工具裡就是 `$AOS_AGENT_SELF`）：

```
$ echo "看一下信箱，有新信就處理" | aoscall X agent timer add --name mail --every 10m -- X agent say
mail
$ echo "提醒：10 點開會" | aoscall X agent timer add --at 2026-12-08T09:00 -- X agent say --queue
t1
$ aoscall X agent timer add --missed skip --every 60 -- X agent emit tick     # proto8 的 on_clock；錯過的不補
t2
$ aoscall X agent hook tick add /home/u/hooks/check-usage                      # 再在 tick 上掛 hook
$ aoscall X agent timer ls
mail	2026-12-07T16:10:00+08:00	every 600	once	0	X agent say
t1	2026-12-08T09:00:00+08:00	at 2026-12-08T09:00:00+08:00	once	-	X agent say --queue
t2	2026-12-07T16:01:00+08:00	every 60	skip	0	X agent emit tick
```

子 agent 自己要睡到 9 點：`$AOS_KERNEL agent timer add --at 09:00 -- $AOS_KERNEL kernel wake 3`，再 `$AOS_KERNEL kernel sleep 3`（3 是自己的 proc id）。

到點叫的 `X agent say` 會帶上 `--from X`（timer 照 v0.1.16 第 2 條替它補，叫的是自己也一樣；AI 讀法）。

## 要你決定的（寫條文時碰到，沒擅自定；甲乙與後果在 [05 第六節](05-第163到164段定案.md#六要使用者決定的題)）

1. `--missed skip` 管不管只叫一次的（現在寫：不管，只叫一次的過期多久都補一次）。
2. 到點叫的返回碼是 3（例如目標是 `ask`、那一輪被擱著）算不算失敗（現在寫：算，會發 `timer_failed`）。

**已答**（第 171 段「都按推薦。然後整理一下，我要compact」）：兩題都選甲、照現在寫，條文不改。

## 結論（答題前）

1. **怎麼叫**：`X agent timer add --every 10m -- <根基> [argv…]`，另有 `rm`、`ls`。add 時的 stdin 存下來，每次到點原樣交過去，所以要說的話放 stdin，不怕空白。
2. **到點叫什麼**：照呼叫格式叫任何一個根基一次。叫自己就寫自己的根基：`… -- X agent say`、`… -- X agent emit tick`。proto8 的 clock_register、on_clock、定時叫醒都拼得出來。
3. **timer proc 是 agent 的一部分**：agent 起來時開它，停、睡時一起停，再起時再開，名單照留。`X/kernel/procs` 裡沒有它，kernel 也不管它。外面一律經 agent 叫，東西放在 `X/agent/timer/`。
4. **錯過的補一次，然後回到原本的格子**：agent 停著、睡著、機器休眠時到點的，起來後只叫一次。同一個 timer 上次還沒回完又到點，這次跳過。失敗了不重試，記下上次返回碼，再用 emit 發 `timer_failed`。
5. **它叫不醒自己**：agent 停著時它的 timer 也停著。要定時叫醒一隻睡著的，把 timer 加在父 agent 上（父 agent 也是 kernel）：`P agent timer add --at 09:00 -- P kernel wake 3`。
6. **改動量**：新開「agent規範v0.1.0・timer」約 31 行，執行中的本體 v0.1.14 補 6 行。呼叫格式、kernel、proc、原始碼都不用動。原型約 430 行（新的 timer proc 約 220 行）。

## 方案比較（答題前）

| 整套 | 到點叫 | 錯過 | 外面怎麼進來 | 失敗 | 條文 | 原型 |
|---|---|---|---|---|---|---|
| **A（推薦）** | 任何呼叫 | 補一次、回到格子 | 只經 agent | 記下＋emit `timer_failed` | 約 31＋6 行 | 約 430 行 |
| B 只寄信 | 只對自己 say／emit | 同 A | 同 A | 同 A | 約 24＋6 行 | 約 330 行 |
| C 起來就跑 | 同 A | 每次起來先叫一次（11-11 on_clock） | 同 A | 同 A | 同 A | 同 A |
| D 自己是根基 | 同 A | 同 A | `X/agent/timer` 也直通，或照 proc 規範有 ctl、state、log | 同 A | 約 34 行起，log 擬稿要開例外 | 約 450 行 |
| E 用系統 cron | 任何 | 看 cron | — | 看 cron | 0（第 115 段已選甲） | 0 |

次佳：B（你如果還是要守 11-10「時鐘這塊幫我改成寄信好了，不要用跑任意aos函數」）。

## 拍板題（5 題，答題前；答案在最上面）

「第 N 段」指你這次回答的段號。

**第 1 題　到點能叫什麼**
- 甲【推薦】任何呼叫：`-- <根基> [argv…]`，stdin 存下來每次交過去。叫自己、叫別隻、叫 `kernel wake`、跑程式都一行。代價：到點那一下不經過 before_tool。
- 乙　只對自己 say 或 emit。合 11-10「改成寄信、不要跑任意aos函數」的字面；條文少約 7 行、原型少約 100 行；叫別人、叫醒子 agent 要多寫一支 hook。
- 丙　只發一個事件，全部靠 hook。

理由：第 115 段的甲原文就是「到點照呼叫格式叫一次」；11-10 是在 proto8 說的，那時寄信和跑函數是兩條路，proto9 裡 say 本身就是一次呼叫。`hook add` 本來就能掛任意程式，沒有多開洞。

**第 2 題　agent 停著、睡著時錯過的**
- 甲【推薦】有錯過才補一次，錯過幾次都一次，之後回到原本的格子。
- 乙　重複的每次起來都先叫一次（你 11-11 給 on_clock 定的「一起來立刻跑一次…每次睡醒、重起也都會先跑一次」）。「每天 9 點提醒」每次重起也會多叫一次。
- 丙　不補：重複的跳過，只叫一次的照叫。

理由：proto8 的 clock_register 就是甲（睡著錯過的醒來補一次，cron 錯過多次也一次）。乙那種「起來就跑」，以後用 started 事件（B5）掛 hook 就有。

**第 3 題　timer proc 對外算什麼**
- 甲【推薦】agent 的一部分、不是根基，沒有自己的 ctl、state、log；只保證 `X agent timer`、`X/agent timer`，都經 agent 轉。它掛了，agent 自己回錯、再開一隻。
- 乙　同甲，但也保證 `X/agent/timer <子指令>` 直通。少轉一手；它掛了時直通的人連不上，沒人回英文說明。
- 丙　算一隻 aos proc（ctl stop、state、log）。名單得放 `X/agent/timer/timer/`；沒收尾時呼叫的人被叫去看 `X/agent/timer/log`，跟 log 擬稿「子領域不另開 log」打架。

理由：你說它「就算做自身的一部分」，對外就只有 agent 一張臉。

**第 4 題　時間寫法收不收 cron**
- 甲【推薦】這版只有 `--every`、`--after`、`--at`。「每天 9 點」寫成 `--at 09:00 --every 1d`；「平日 9 點」寫不出來。
- 乙　加 `--cron`，五欄用 `_` 接（`0_9_*_*_1-5`；參數不能帶空白）。多約 3 行條文、約 60 行程式。

理由：proto8 出廠的定時全是「每隔多久」（mail_notify 1 分、context_wrap 5 秒、timer 5 分）；以後加 cron 不會打破舊的。

**第 5 題　叫失敗了，誰知道**
- 甲　只記：ls 的上次返回碼、log 一行。
- 乙【推薦】甲＋用 emit 發 `timer_failed`（名字、目標、返回碼、輸出最後幾行），hook 接得到。
- 丙　連續失敗 N 次就自己停用。

理由：只叫一次的叫完就不在名單上，不發事件就沒人知道它失敗了。用 emit，不加內建事件名，跟 goal 的 goal_paused 同一招。

**不問，AI 取的（做了會報）**：
- 名字照事件 id 規則，不給就 `t1`、`t2`…，停了再起也接著編；撞名失敗。
- 目標一律寫在 `--` 後面，只收 unix 絕對路徑；add 時不檢查目標在不在。
- 最少 1 秒、最多晚 1 秒、每次逾時預設 60 秒（同 hook）。
- ls 五欄、時刻用本機時間帶時區；log 照 log 擬稿用 UTC、行首 `timer:`，只記失敗、跳過、錯過、起停。目標的 stdout 不留。
- 時間倒退照牆鐘重算、不補；往後跳照「錯過的」。
- timer proc 當掉就重開，連續三次起不來就停、警告進 status；agent 沒了它自己結束；停時先停 timer，起來時最後才開。
- 給模型用的 timer 工具不進規範（第 124 段「工具先不管」），以後出廠工具包補一支。
- 原始碼這版不帶預設 timer；沒有 `timer pause`、次數上限。
- 版號：「aos agent規範v0.1.0・timer」＋執行中的本體 v0.1.14。

全部細節見 04-細化（中間稿已刪，看 git 歷史） 第三、五節。

## 證據不足（答題前）

- 你對 timer 只說過第 115 段那一句（定位），細節全是這次擬的。11-10 那句跟第 115 段的甲有點出入，第 1 題就是在確認。
- **最上層的 agent、或由純 kernel（不是 agent）管的 agent，睡著後 aos 裡沒有東西能定時叫醒它**，只能靠系統的 cron／at。要不要讓 kernel 也有 timer，這次沒開題。
- 補的那一次，目標分不出是遲到的（proto8 會在信裡寫 `late by 2h 5m`）。要的話以後加一個 env。
- agent paused 很久時，同一句會被 say 好幾次、resume 後一起送；這版沒有 `timer pause`。
- 業界那份全憑記憶，沒有上網查。原型沒改、沒跑；行數是讀程式估的。
- log 規範、tools call、before_shell 也都還是擬稿；這份照它們現在的樣子對齊，它們改了要回頭對。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| 01-蒐集-規範與原型（中間稿已刪，看 git 歷史） | 各系列最高版號；呼叫格式第 4、6、9 條、kernel、proc、執行中的本體相關條文逐字；第 115、124 段；原型的 sleep／wake、存檔、emit、根基擺法；三份擬稿會碰到 timer 的句子 | sonnet |
| 01-蒐集-proto8（中間稿已刪，看 git 歷史） | aos-clock、clock_register（四種排法、補一次、不重試）、on_clock（各自除頻、起來先跑）、mail_notify（每分鐘輪詢）、使用者 11-10～11-13 原話 | sonnet |
| 01-蒐集-業界（中間稿已刪，看 git 歷史） | cron、anacron、systemd timer、at、ISO 8601、K8s CronJob、APScheduler、Quartz 等（憑記憶） | sonnet |
| 02-匯總（中間稿已刪，看 git 歷史） | 事實表 F1～F24、要回答的 13 個問題、約束、方案空間 | opus（帶隊） |
| 03-fable方案（中間稿已刪，看 git 歷史） | 逐題評估、比較表、推薦整套、條文擬稿、例子、拍板題初稿、原型改動估計、風險 | fable |
| 04-細化（中間稿已刪，看 git 歷史） | 核對 03（K1～K12）、邊緣 E1～E28、條文定稿、原型改動清單、拍板題定稿 5 題 | opus |
| [05-第163到164段定案](05-第163到164段定案.md) | 第 162～164 段之後怎麼定案：5 題的答案（第 2 題多 `--missed`）、擬稿改了什麼、跟今晚已進的版本對過的、AI 取的與讀法、要你決定的 2 題（第 171 段已答）、其他草擬對不上的、原型改動清單 | fable |
