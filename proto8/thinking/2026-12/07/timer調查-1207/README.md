這夾是「timer：替 agent 定時叫一次」的調查與擬稿（搬移調查的介面 I8；agent 第 115 段定位、第 124 段「剩下的都得做」），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 115 段（搬移第 7 題，選甲＝新開 `timer` 領域，一隻 proc 管 `timer add／rm／ls`，到點照呼叫格式叫一次）：「mail領域和timer領域我覺得是agent的子領域。timer這塊...因為沒登記在kernel的proc，就算做自身的一部分，所以agent開這個proc跑timer，這個timer proc就和kernel無關，我覺得甲就好。」
- 第 124 段：「proto8的工具，裡面很多都是我覺得其實不需要的，這塊之後可以慢慢磨，先不管。全景頁這塊也先不管，這是一個爛攤子，我之後會整個重新規劃。但剩下的都得做。」

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/timer.html`](../../../../../proto9/docs/pages/drafts-1207/timer.html)（桌面 `aos-規範草擬-1207/` 也有一份）。

## 結論

1. **怎麼叫**：`X agent timer add --every 10m -- <根基> [argv…]`，另有 `rm`、`ls`。add 時的 stdin 存下來，每次到點原樣交過去，所以要說的話放 stdin，不怕空白。
2. **到點叫什麼**：照呼叫格式叫任何一個根基一次。叫自己就寫自己的根基：`… -- X agent say`、`… -- X agent emit tick`。proto8 的 clock_register、on_clock、定時叫醒都拼得出來。
3. **timer proc 是 agent 的一部分**：agent 起來時開它，停、睡時一起停，再起時再開，名單照留。`X/kernel/procs` 裡沒有它，kernel 也不管它。外面一律經 agent 叫，東西放在 `X/agent/timer/`。
4. **錯過的補一次，然後回到原本的格子**：agent 停著、睡著、機器休眠時到點的，起來後只叫一次。同一個 timer 上次還沒回完又到點，這次跳過。失敗了不重試，記下上次返回碼，再用 emit 發 `timer_failed`。
5. **它叫不醒自己**：agent 停著時它的 timer 也停著。要定時叫醒一隻睡著的，把 timer 加在父 agent 上（父 agent 也是 kernel）：`P agent timer add --at 09:00 -- P kernel wake 3`。
6. **改動量**：新開「agent規範v0.1.0・timer」約 31 行，執行中的本體 v0.1.14 補 6 行。呼叫格式、kernel、proc、原始碼都不用動。原型約 430 行（新的 timer proc 約 220 行）。

## 擬稿（全部【擬】；版號是 AI 取的）

另開一份「agent規範・timer」，跟現有的「・原始碼」「・執行中的本體」並排。執行中的本體那段取 v0.1.14，因為 v0.1.13 已被 before_shell、tools call 兩份擬稿用掉；進 UA 時照當時順序再對一次。

```
aos agent規範v0.1.0・timer（agent的子領域；依呼叫格式v0.0.11、執行中的本體v0.1.12）【擬】：
    timer：時間到了，替agent去叫一個東西（hook是事件到了，timer是時間到了）。
    切法：X agent timer <子指令>、X/agent timer <子指令>。它的東西都放 X/agent/timer/ 底下，名單怎麼存是實作。
    1.timer proc：agent自己開一隻proc跑timer，算agent自身的一部分；不是另一個根基，沒有自己的ctl、state、log。
        不登記在kernel：不在X/kernel/procs，kernel ls看不到，kernel的start、sleep、wake、kill也不管它。
        上面兩種切法都先到agent（呼叫格式第4條），agent轉給它、把收尾換成自己的（第6條），不等agent閒。它跟agent之間怎麼連是實作，其他切法不保證。
    2.add [--name N] [-t S] (--every D | --after D | --at T [--every D]) -- <target> [argv...]：
        到點照呼叫格式叫 <target> [argv...] 一次；add時的stdin存下來，每次原樣當stdin交過去。返回碼0表示加好了，stdout最後一行爲名字。
        --every D：每D叫一次，第一次在D之後。--after D：D之後叫一次。--at T：在T叫一次；再加--every D，從T起每D一次。
        D：正整數秒，或帶單位s、m、h、d（90、10m、1d）；最少1秒。是固定的秒數，不跟著日曆走。
        T：09:00（下一個09:00），或 2026-12-08T09:00、2026-12-08T09:00:00+08:00（ISO 8601，不帶空白）；沒寫時區就是本機時間。
          只叫一次的T已經過了，返回碼非0，stdout用英文說明；加了--every的照格子排下一個。
        --之後整串是目標，timer不解析；<target>只收絕對路徑（照kernel v0.1.0那條認）。add時不檢查目標在不在。
        名字照事件id的規則（v0.1.5）；不給就編 t1、t2…，接著編、不重用。撞名就失敗。
        -t S：每次最多等S秒，預設60；逾時就收掉，算失敗。
    3.rm <名字>：拿掉；正在叫的那一次不收。沒有這個名字，返回碼非0，stdout用英文說明。
      ls：一行一個（名字 TAB 下次 TAB 排法 TAB 上次的返回碼 TAB 目標），還沒叫過的返回碼寫-，時刻用本機時間帶時區；-j 一行一個JSON。
    4.到點：最多晚1秒。只叫一次的，叫完就從名單拿掉。
        同一個timer上一次還沒回完又到點，跳過這一次。不同的timer各叫各的，不互等。
        自己執行的目標：cwd是agent目前的cwd，env多 AOS_AGENT_SELF（同工具，v0.1.4、v0.1.11）與 AOS_TIMER=名字。交給對方執行的照呼叫格式第7條。
        目標的stdout不留。到點那一下不經過before_tool；要擋，在add那一步擋。
    5.錯過的（到點時timer沒在跑：agent停著、睡著、機器休眠、時鐘被往後調）：回來時補叫一次，錯過幾次都只補一次；之後回到原本的格子排下一個。只叫一次的，過期多久都照補。
    6.失敗（返回碼非0、叫不動、逾時、沒收尾）：不重試，照排的等下一次。
        用emit發事件 timer_failed（內容JSON："agent"、"name"、"target"、"exit"、"output": stdout最後幾行），hook接得到（同goal用emit發事件，v0.1.7）。
    7.log：不另開，記在agent的 X/log，行首寫 timer:。只記失敗、跳過、錯過與它自己起停；成功的不記。
    8.agent忙、paused時timer照叫；叫的是say就照v0.1.0第3條併進下一輪（要分開答，argv帶--queue）。
    9.agent停著、睡著時它的timer也停著，叫不醒自己。要到點叫醒，把timer加在管它的那隻agent上（例如 P agent timer add --at 09:00 -- P kernel wake 3）。
    10.誰能對它say，誰就能用timer（同v0.1.6的emit）。

aos agent規範v0.1.14・執行中的本體（接上timer）【擬】：
    1.有timer子領域（agent規範v0.1.0・timer）。
    2.v0.1.9「接著的設定」加一項timer：名單、編號、各自的格子與上次返回碼；還沒叫的一次也留著。再起時錯過的照timer第5條補。
    3.agent停時（ctl stop、被kill、被sleep）先停timer（不再到點，正在叫的收掉），再照v0.1.10停它起的proc；再起時，叫醒它起的proc之後才開timer。
    4.timer那隻proc自己當掉，agent再開；連續三次起不來就不再開，警告寫進status（v0.1.1），這時 X agent timer … 返回碼非0，stdout用英文說明。
    5.agent沒了（例如被kill -9），timer那隻proc自己結束，不留下來亂叫。
```

例子（`X` 實際要寫絕對路徑；在工具裡就是 `$AOS_AGENT_SELF`）：

```
$ echo "看一下信箱，有新信就處理" | aoscall X agent timer add --name mail --every 10m -- X agent say
mail
$ echo "提醒：10 點開會" | aoscall X agent timer add --at 2026-12-08T09:00 -- X agent say --queue
t1
$ aoscall X agent timer add --every 60 -- X agent emit tick       # proto8 的 on_clock
t2
$ aoscall X agent hook tick add /home/u/hooks/check-usage          # 再在 tick 上掛 hook
$ aoscall X agent timer ls
mail	2026-12-07T16:10:00+08:00	every 600	0	X agent say
t1	2026-12-08T09:00:00+08:00	at 2026-12-08T09:00:00+08:00	-	X agent say --queue
t2	2026-12-07T16:01:00+08:00	every 60	0	X agent emit tick
```

子 agent 自己要睡到 9 點：`$AOS_KERNEL agent timer add --at 09:00 -- $AOS_KERNEL kernel wake 3`，再 `$AOS_KERNEL kernel sleep 3`（3 是自己的 proc id）。

## 方案比較

| 整套 | 到點叫 | 錯過 | 外面怎麼進來 | 失敗 | 條文 | 原型 |
|---|---|---|---|---|---|---|
| **A（推薦）** | 任何呼叫 | 補一次、回到格子 | 只經 agent | 記下＋emit `timer_failed` | 約 31＋6 行 | 約 430 行 |
| B 只寄信 | 只對自己 say／emit | 同 A | 同 A | 同 A | 約 24＋6 行 | 約 330 行 |
| C 起來就跑 | 同 A | 每次起來先叫一次（11-11 on_clock） | 同 A | 同 A | 同 A | 同 A |
| D 自己是根基 | 同 A | 同 A | `X/agent/timer` 也直通，或照 proc 規範有 ctl、state、log | 同 A | 約 34 行起，log 擬稿要開例外 | 約 450 行 |
| E 用系統 cron | 任何 | 看 cron | — | 看 cron | 0（第 115 段已選甲） | 0 |

次佳：B（你如果還是要守 11-10「時鐘這塊幫我改成寄信好了，不要用跑任意aos函數」）。

## 拍板題（5 題）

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

全部細節見 [04-細化](04-細化.md) 第三、五節。

## 證據不足

- 你對 timer 只說過第 115 段那一句（定位），細節全是這次擬的。11-10 那句跟第 115 段的甲有點出入，第 1 題就是在確認。
- **最上層的 agent、或由純 kernel（不是 agent）管的 agent，睡著後 aos 裡沒有東西能定時叫醒它**，只能靠系統的 cron／at。要不要讓 kernel 也有 timer，這次沒開題。
- 補的那一次，目標分不出是遲到的（proto8 會在信裡寫 `late by 2h 5m`）。要的話以後加一個 env。
- agent paused 很久時，同一句會被 say 好幾次、resume 後一起送；這版沒有 `timer pause`。
- 業界那份全憑記憶，沒有上網查。原型沒改、沒跑；行數是讀程式估的。
- log 規範、tools call、before_shell 也都還是擬稿；這份照它們現在的樣子對齊，它們改了要回頭對。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 各系列最高版號；呼叫格式第 4、6、9 條、kernel、proc、執行中的本體相關條文逐字；第 115、124 段；原型的 sleep／wake、存檔、emit、根基擺法；三份擬稿會碰到 timer 的句子 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | aos-clock、clock_register（四種排法、補一次、不重試）、on_clock（各自除頻、起來先跑）、mail_notify（每分鐘輪詢）、使用者 11-10～11-13 原話 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | cron、anacron、systemd timer、at、ISO 8601、K8s CronJob、APScheduler、Quartz 等（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F24、要回答的 13 個問題、約束、方案空間 | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 逐題評估、比較表、推薦整套、條文擬稿、例子、拍板題初稿、原型改動估計、風險 | fable |
| [04-細化](04-細化.md) | 核對 03（K1～K12）、邊緣 E1～E28、條文定稿、原型改動清單、拍板題定稿 5 題 | opus |
