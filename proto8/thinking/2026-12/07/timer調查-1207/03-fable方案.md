這檔是「timer 子領域」調查的 fable 設計稿：各題選項的評估、整包比較表、條文擬稿、例子、給使用者的拍板題、原型要改哪裡。

依據：[02-匯總](02-匯總.md)（F1～F24、Q1～Q13）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照 12-07 下午）。全部是推薦與【擬】，沒有一條已定；沒有改別的檔，沒有動原型。行數都是估的。

## 一、先結論

1. **形狀**：`X agent timer add／rm／ls`，三種切法都通。agent 自己開一隻 timer proc，東西放 `X/agent/timer/`。`X agent timer …` 會先到 agent 的 .sock（淺的先），agent 轉給它、換收尾。它不是另一個根基，沒有自己的 ctl、state、log。
2. **到點**：照呼叫格式叫目標一次，`add … -- <根基> [argv…]`，stdin 在 add 時存下。一句話：hook 是「事件到了叫一次」，timer 是「時間到了叫一次」。這題跟 11-10「改成寄信、不要跑任意函數」有出入，要請使用者確認（拍板題 1）。
3. **時間**：`--every`、`--after`、`--at` 三個；時長寫 `90`、`10m`、`1d`；時刻寫 `HH:MM` 或 ISO 8601（不帶空白）。這版不收 cron。
4. **錯過的補一次**，錯過幾次都只補一次，之後回到原本的格子。**重疊跳過**。**失敗不重試**，記一行 log，再用 emit 發 `timer_failed`。
5. **睡著的 agent 叫不醒自己**（它的 timer proc 也停了）。要「9 點叫醒我」，把 timer 加在管它的那隻 agent 上：`$AOS_KERNEL agent timer add --at 09:00 -- $AOS_KERNEL kernel wake <id>`。
6. **版號**：另開「aos agent timer規範v0.1.0」（26 行），加執行中的本體一小段（5 行，號碼等合併時排）。原型約 450 行（含測試）。
7. proto8 的 on_clock＝`timer add --every 60 -- X agent emit tick`＋hook；mail_notify 是掛在 tick 上的一支 hook。

## 二、逐題評估

### Q1 形狀

| 選項 | 內容 | 評 |
|---|---|---|
| A1 | timer 是另一隻行程，開 `X/agent/timer/.sock`；agent 轉發 | 合第 115 段「agent開這個proc跑timer」。多一段轉發、起停、看顧，原型多約 70 行 |
| A2 | agent 行程裡一個執行緒 | 最省（少約 100 行）。但使用者說的是 proc；agent 卡住時 timer 也卡 |
| A3 | 掛在 kernel | 第 115 段已排除 |

要點：

- 第 4 條「淺的先」：`X agent timer add` 整串交給 `X/.sock`；`X/agent timer add` 交給 `X/agent/.sock`。兩條都先到 agent。agent 要原樣轉給 timer proc，把它的收尾拿掉、換成自己的（第 6 條，跟 kernel procs 同一種）。只有 `X/agent/timer add` 直接到它。
- 轉發不等 agent 閒：agent 正忙、paused 時照樣能 add／rm／ls。
- **不要把 `X/agent/timer` 當成另一個 proc 根基**。當成根基就要照第 9 條包好，名單得放 `X/agent/timer/timer/`，還要有 ctl stop、state、log，都是多的。寫成「agent 領域裡的一個子領域夾、一種切法」就沒這些事：`X/agent/` 底下怎麼擺是 agent 自己的事，layout-check 也不往裡查。
- `X/agent/timer/add`（再切一層）不提供；kernel 有是因為它每個子指令各開一個 sock，timer 不必。

推薦 A1；次佳 A2（條文一樣，只把「一隻 proc」那句改成實作不管）。

### Q2 到點叫什麼

| 選項 | 寫法 | 好處 | 壞處 |
|---|---|---|---|
| 甲 任何呼叫 | `add --every 600 -- X agent say 看信` | 跟 hook 對稱；叫別隻 agent、叫 kernel wake 都一行 | 要多答逾時、重疊、env、cwd（約 8 行）；到點那一下不經過 before_tool |
| 乙 只對自己 | `add --every 600 say 看信`、`add --at 09:00 emit x` | 少 8 行條文、少約 100 行原型；逾時、重疊、env 都不用答（say、emit 收下就回）；合 11-10「寄信」 | 叫別人要多寫一支 hook 腳本（hook 的 target 不帶 argv） |
| 丙 只發事件 | 內建事件 `timer` | 最少 | 最常見的「提醒自己一句」也要寫腳本 |

- 11-10 那句的背景：proto8 的時鐘是整棵樹共用的一個，替大家跑函數風險大。proto9 的 timer 是每隻 agent 自己的，而且 hook 本來就是「照呼叫格式叫任意東西」。所以甲不算違反那句的用意；但字面上有出入，一定要問。
- 甲的一個洞：模型用工具加一個 timer，目標寫 `/bin/sh` 之類，到點時由 timer proc 直接執行，**不經過 before_tool**。對策照 v0.1.5 既有的立場（UA:240）：在「加」的那一步擋（before_tool 看得到那支 timer 工具的參數）。條文寫一句。乙沒有這個洞。
- 帶空白的參數（第 7 條）：`-- X agent say 看 一下 信` 可以，因為 say 會把剩下的 argv 用空白接回一句話。長的、多行的內容走 stdin：add 時存下，每次原樣交過去。
- `--`：前面是 timer 的修正，後面整串是目標，timer 不解析。目標自己的 `-t`、`--queue` 才不會被 timer 吃掉。

推薦甲（12-07 使用者選的甲原文就是這樣）；次佳乙（最省、最安全，值得認真考慮）。

### Q3 時間怎麼寫

- 甲：`--every D`、`--after D`、`--at T`、`--at T --every D`（從 T 起每隔 D）。D＝秒數或帶 s／m／h／d。T＝`HH:MM[:SS]`（下一個這時刻）或 `YYYY-MM-DDTHH:MM[:SS][Z|±HH:MM]`。都不帶空白。約 4 行。
- 乙：甲＋`--cron 0_9_*_*_1-5`（五欄用 `_` 接）。多 3 行條文、約 60 行原型；`*` 在殼裡還要跳脫。
- 丙：只收 ISO 8601（`PT10M`）。人不好打，不合「人主要用 argv」。

邊緣：

- 絕對時刻已過 → 拒絕（proto8 也這樣）。`HH:MM` 已過 → 明天。
- 時區：沒寫就是本機的；存的時候一律換成絕對時刻。
- 日光節約：`--every 1d` 是 86400 秒，換時制那天會差一小時。臺灣沒有；要「每天當地 9 點」「週一到週五」得等 cron 那一版。
- 時鐘被調、機器休眠：只看牆上的鐘。往前跳＝有些錯過了，照 Q4 補一次；往回調＝多等，不會重叫。
- 最小間隔 1 秒，精度「最多晚 1 秒」（跟 proto8 一格一樣）。

推薦甲；次佳乙。

### Q4 錯過的

「錯過」＝到點時 timer 沒在跑：agent 停著、睡著、timer proc 當掉、機器休眠、時鐘往前跳。全部一條規則。

| 選項 | 內容 | 評 |
|---|---|---|
| 甲 錯過才補一次 | 一次性的照叫；重複的不管錯過幾次只叫一次 | 同 proto8 clock_register、業界主流。睡三天不會一口氣叫幾百次 |
| 乙 每次起來都先叫一次 | 重複的 timer，agent 一起來就叫，不管有沒有錯過 | 這是 11-11 on_clock 的原話。但 timer 常是對自己 say，每次重起都多問一次模型 |
| 丙 不補 | 重複的跳過 | 「9 點提醒」睡過頭就沒了 |
| 丁 每個 timer 自己選 | `--catch-up` | 多 2 行，先不需要 |

- 02 寫「這兩條都指向醒來補一次」不太準：on_clock 是「起來一定先跑」，clock_register 是「有錯過才補」，是兩種。所以列成拍板題 2。
- 補完之後：**回到原本的格子**，不是「從現在往後排」。不然 `--at 09:00 --every 1d` 補過一次就變成每天 10:37。代價：補的那一次可能緊接著下一格（09:59 補、10:00 又到）；可以接受。
- 一次性的過期多久都照叫，不設寬限。目標不知道自己晚了多久（見第八節）。
- 起來的順序：先叫醒它起的 proc、再開 timer，補叫時對象才在。

推薦甲；次佳丁（甲＋以後加一個 `--on-start` 修正做出乙）。

### Q5 重疊與逾時

- 同一個 timer 上一次還沒回完又到點：跳過（推薦，ls -j 看得到次數）／照叫（會疊）／排隊（會越積越多）。
- 不同的 timer 各叫各的，不排成一列（不學 notify hook 那一列：一個慢的目標會拖住別人的時刻）。
- 逾時照 hook：預設 60 秒、`-t` 改，逾時收掉、算失敗。目標是 `ask` 會等很久，建議用 `say`。

### Q6 失敗

| 選項 | 內容 | 評 |
|---|---|---|
| 甲 只記 | ls 的上次返回碼＋一行 log，不重試 | 最少。但一次性的叫完就從名單拿掉，失敗只剩 log 一行，沒人會看 |
| 乙 甲＋emit `timer_failed` | 學 goal：用 emit 發，不是內建事件 | 多 1 行條文、約 10 行原型；hook 接得到 |
| 丙 連續失敗就停用 | | 多一個狀態，先不做 |

沒收尾（125）、叫不動（127）、逾時（124）都算失敗，同一條。推薦乙；次佳甲。

### Q7 存與活

- 名單存 `X/agent/timer/` 底下，怎麼存是實作；v0.1.9「接著的設定」加一項。
- agent 停（ctl stop、被 kill、被 sleep）：先停 timer proc，再停它起的 proc。停著、睡著時 timer 不走。
- **叫不醒自己**：sleeping／stopped 的 agent 整隻行程都不在，timer proc 也不在。要定時叫醒，timer 要加在管它的那隻 agent 上（agent 也是 kernel，v0.1.10）。管它的是純 kernel（沒有 agent 領域）時就沒有 timer 可用，得靠系統的 cron／at（見第八節）。
- 管它的那隻也停過：它再起時本來就會叫醒睡著的（kernel v0.1.4 第 4 條），補叫的 `kernel wake` 會回非 0（已經在跑），記成一次失敗，無害。
- agent 正忙、`ctl pause`：timer 照走。對它 say 的照 v0.1.0：下次問模型前加進去，同一輪共用一個回答。paused 一小時、每 10 分鐘一句，resume 後六句一起送、答一次。
- timer proc 當掉：agent 再開，照 Q4 補。連續三次起不來就不再開，警告寫進 status。
- agent 被 kill -9：timer proc 要自己結束，不然會一直對著沒人的 sock 叫。

### Q8 id 與 ls

- id：`--name N`（照事件 id 的規則），沒給就自動編號 1、2、3（接著編、不重用）。撞名失敗。add 的 stdout 最後一行是 id。
- ls：`id TAB 下次時刻 TAB 排法 TAB 上次返回碼 TAB 目標`。時刻寫本機時間帶時差（`2026-12-08T09:00:00+08:00`）。`ls -j` 多帶上次時刻、跳過與錯過次數（跟 tools call 擬稿的 `tools ls -j` 同一個樣子）。

### Q9 輸出與 log

- 目標的 stdout：成功就丟。失敗時最後幾行進 log 與 `timer_failed`。
- log：不另開，記在 `X/log`，行首 `timer:`（跟 log 擬稿相容；log 擬稿沒定也站得住，agent 開 timer proc 時把它的輸出接到 `X/log` 就好）。只記失敗、跳過、錯過；成功不記，不然每秒一個的 timer 一天八萬行。

### Q10 環境

- 自己執行的目標：cwd＝agent 的 cwd（同 hook，v0.1.11）；env 多 `AOS_AGENT_SELF`（同工具）與 `AOS_TIMER`＝id。
- 交給對方執行的：照第 7 條，對方的 env 與 cwd。stdin＝add 時存的那份（可以是空的）。

### Q11 誰能設、模型怎麼設

- 誰能 say 誰就能 add／rm／ls（同 emit）。
- 模型：甲 出廠工具包一支 `tool/agent/timer`（包 `$AOS_AGENT_SELF agent timer …`）；乙 agent 內建一支；丙 不給。推薦甲：規範不用多寫，不想給就不加這支。goal 會內建工具是因為 `goal set` 當下才需要；timer 沒有這種時機。

### Q12 原始碼預設 timer

這版不做。次佳：之後開原始碼新版，`S/agent/timer/`，只准 `--every`、`--after`。

### Q13 版號

另開「aos agent timer規範v0.1.0」。執行中的本體那一小段先寫「v0.1.1x」，三條擬稿誰先合併誰先拿號。

## 三、方案比較表

| 整包 | 到點叫 | 行程 | 叫別人、叫 wake | 到點繞過 before_tool | 合 11-10 字面 | 合第 115 段 | 條文行 | 原型行（含測試） |
|---|---|---|---|---|---|---|---|---|
| **P1（推薦）** | 任何呼叫 | 另一隻 | 一行 | 會（在 add 擋） | 有出入 | 合 | 26＋5 | 約 450 |
| P2 | 只對自己 say／emit | 另一隻 | 要寫 hook 腳本 | 不會 | 合 | 合 | 19＋5 | 約 340 |
| P3 | 任何呼叫 | agent 裡的執行緒 | 一行 | 會 | 有出入 | 不合（他說 proc） | 24＋3 | 約 340 |
| P4 | 只發事件 `timer` | 另一隻 | 要寫 hook 腳本 | 不會 | 合 | 合 | 15＋5 | 約 280 |
| P5 | P1＋cron＋每個 timer 選補法＋原始碼預設 | 另一隻 | 一行 | 會 | 有出入 | 合 | 約 42 | 約 650 |

P1～P4 的時間寫法、補一次、跳過、失敗都一樣。

## 四、條文擬稿

版號、名字都是 AI 取的。

```
aos agent timer規範v0.1.0（agent的子領域，依呼叫格式v0.0.11、執行中的本體v0.1.12）【擬】：
    timer：時間到了，去呼叫一個東西。照呼叫格式呼叫（hook是事件到了，timer是時間到了）。
    切法：X agent timer <子指令>、X/agent timer <子指令>、X/agent/timer <子指令> 都叫得到。
        timer由agent自己開的一隻proc在跑，算agent自身的一部分：不登記在kernel（X kernel ls看不到），不是另一個根基，沒有自己的ctl、state、log。
        它的東西都放 X/agent/timer/ 底下；名單怎麼存是實作。
        前兩種切法先到agent（呼叫格式第4條，淺的先），agent原樣轉給它，把它的收尾換成自己的（第6條）；不等agent閒下來。
    1.add [--name N] [-t S] (--every D | --after D | --at T [--every D]) -- <根基> [argv...]：加一個。stdin在這時存下，每次到點原樣交給目標。
        --every D：每隔D叫一次，第一次在D之後。--after D：D之後叫一次。--at T：在T叫一次；再加--every D，從T起每隔D叫一次。
        D：秒數，或帶單位s、m、h、d（90、10m、1d）；最少1秒。
        T：HH:MM[:SS]（下一個這個時刻），或 YYYY-MM-DDTHH:MM[:SS][Z|±HH:MM]；沒寫時區就是本機的。寫了日期而時刻已經過了，返回碼非0，stdout用英文說明。
        -- 之後整串是目標，timer不解析。<根基>只收絕對路徑（照kernel v0.1.0那條認）。
        名字照事件id的規則（v0.1.5），沒給就自動編號；撞名就失敗。返回碼0表示加好了，stdout最後一行爲它的id。
    2.rm <id>：拿掉；正在叫的那一次不收。沒有這個id，返回碼非0，stdout用英文說明。
    3.ls：一行一個，id TAB 下次時刻 TAB 排法 TAB 上次的返回碼（還沒叫過是-） TAB 目標。-j 輸出JSON，多帶上次時刻、跳過幾次、錯過幾次。
    4.到點：叫目標一次，最多晚1秒。只叫一次的，叫完就從名單拿掉。
        逾時預設60秒，用 -t S 改；逾時就收掉，算失敗。
        同一個timer上一次還沒回完又到點，跳過這一次。不同的timer各叫各的，不互等。
        自己執行的目標：cwd是agent的cwd，env多 AOS_AGENT_SELF（v0.1.4）與 AOS_TIMER=這個timer的id。交給對方執行的照呼叫格式第7條。
    5.錯過的（到點時timer沒在跑：agent停著、睡著、機器休眠、時鐘被調）：回來時補叫一次，錯過幾次都只補一次；之後照原本的間隔排下一次。
    6.失敗（返回碼非0、叫不動、逾時、沒收尾）：不重試，照排的等下一次。記一行log，並用emit發事件 timer_failed（內容JSON："agent"、"id"、"target"、"exit"、"output": stdout最後幾行）。
        成功時目標的stdout不留。
    7.log：不另開，記在 X/log，行首寫 timer:。只記失敗、跳過、錯過；成功的不記。
    8.誰能對它say，誰就能add、rm、ls（同v0.1.6的emit）。
        timer叫目標時不經過before_tool；要擋，在加的那一步擋（v0.1.5：在before_tool掛-b的hook）。
    9.agent正忙或paused時，timer照走；對它say的照v0.1.0（下次問模型前加進去，同一輪共用一個回答）。

aos agent規範v0.1.1x・執行中的本體（接上timer；號碼等合併時排）【擬】：
    1.v0.1.9「接著的設定」加一項：timer的名單。停了再起名單照舊，錯過的照timer v0.1.0第5條補。
    2.agent停時（ctl stop、被kill、被sleep）先停timer（不再到點，正在叫的收掉），再照v0.1.10停它起的proc；再起時，叫醒它起的proc之後才開timer。
    3.timer那隻proc自己當掉，agent再開；連續三次起不來就不再開，警告寫進status（v0.1.1），這時 X agent timer … 返回碼非0，stdout用英文說明。
    4.agent沒了（例如被kill -9），timer那隻proc自己結束。
    5.agent停著、睡著時它的timer不走，叫不醒自己。要到點被叫醒，把timer加在管它的那隻agent上：$AOS_KERNEL agent timer add --at T -- $AOS_KERNEL kernel wake <proc id>。
```

英文說明的例子（AI 取的）：

```
timer: --at 2026-12-06T09:00 is in the past (now 2026-12-07T16:20:11+08:00).
timer: the target must be an absolute path, got "./x". Use an absolute path, e.g. $(realpath ./x).
timer: no timer named "9". Use "X agent timer ls" to see the list.
timer is not running (it failed to start 3 times). See X log.
```

## 五、例子

X＝這隻 agent 的根基（工具裡是 `$AOS_AGENT_SELF`）。

1. 每 10 分鐘叫自己看信：
   `X agent timer add --every 10m --name mail -- X agent say 看一下信箱`
   正忙時這句併進下一次問模型；閒著時就開一輪。
2. 明早 9 點提醒一次（內容長，走 stdin）：
   `echo "九點了：把昨天的報告寄出去" | X agent timer add --at 09:00 -- X agent say`
   指定日期：`--at 2026-12-08T09:00`。叫完自動從名單拿掉。
3. proto8 的 on_clock：
   `X agent timer add --every 60 --name tick -- X agent emit tick`
   `X agent hook tick add /abs/path/on-tick`
   mail_notify 就是掛在 tick 上的一支 hook：看信箱，有新信才 `X agent say`。差別：proto8 是「每次醒來一定先跑一次」，這裡是「有錯過才補一次」（拍板題 2）。
4. 父 agent P 定時叫醒睡著的子 agent（proc id 3）：
   `P agent timer add --at 09:00 -- P kernel wake 3`
   子 agent 自己要睡到 9 點：先 `$AOS_KERNEL agent timer add --at 09:00 -- $AOS_KERNEL kernel wake 3`，再 `$AOS_KERNEL kernel sleep 3`（3 是自己的 proc id，`AOS_PROC_SELF` 的最後一段）。wake 只叫得動 sleeping 的；stopped 的要用 `kernel start`。

## 六、拍板題初稿

**第 1 題　到點叫什麼**
- 甲【推薦】：任何呼叫（`-- <根基> [argv…]`）。叫自己、叫別隻、叫 kernel wake 都一行。後果：條文多 8 行；到點那一下不經過 before_tool，要擋得在 add 那一步擋。
- 乙：只對自己 say 或 emit。最省、最安全，合 11-10「改成寄信」的字面。後果：叫別人要寫一支 hook 腳本。
- 丙：只發一個事件，全部靠 hook。
- 理由：12-07 選的甲原文是「到點照呼叫格式叫一次」，而且 hook 已經是任意呼叫；但跟 11-10 那句有出入，所以要問。

**第 2 題　錯過的**
- 甲【推薦】：有錯過才補一次。
- 乙：重複的 timer 每次起來都先叫一次（11-11 on_clock 原樣）。後果：每次重起多問一次模型。
- 丙：不補。
- 理由：timer 多半是對自己 say，要花錢；on_clock 當年便宜才每次都跑。

**第 3 題　時間寫法收不收 cron**
- 甲【推薦】：這版只有 `--every`、`--after`、`--at`。後果：「週一到週五 9 點」寫不出來。
- 乙：加 `--cron`，五欄用 `_` 接。後果：多 3 行條文、約 60 行程式。
- 理由：先求短；cron 可以之後加，不會打破舊的。

**第 4 題　失敗誰知道**
- 甲：只記（ls 的上次返回碼、log 一行）。
- 乙【推薦】：再用 emit 發 `timer_failed`，hook 接得到。
- 理由：一次性的叫完就不在名單上，沒有事件就沒人知道它失敗了。學 goal 用 emit，不加內建事件。

**第 5 題　模型怎麼設 timer**
- 甲【推薦】：出廠工具包附一支，要用的 agent 自己加。
- 乙：agent 內建，一起來就有。
- 丙：不給模型設。
- 理由：規範不用多寫；不想給就不加那支。

**第 6 題　timer 那隻 proc 算不算一隻 aos proc**
- 甲【推薦】：不算。它是 agent 的一部分，沒有自己的 ctl、state、log；`X/agent/timer` 只是一種切法。
- 乙：算（照 proc 規範有 ctl stop、state、log）。後果：它成了根基，名單得照第 9 條放 `X/agent/timer/timer/`，還要多寫誰能停它。
- 理由：第 115 段說「就算做自身的一部分」。

**不問，AI 取的**（做了會報）：

- 名字：子指令 add／rm／ls；修正 `--every`、`--after`、`--at`、`--name`、`-t`；env `AOS_TIMER`；事件 `timer_failed`。
- 目標一定寫在 `--` 後面；根基只收絕對路徑；add 時不檢查目標在不在。
- id 沒給就編 1、2、3，接著編、不重用。
- 最小間隔 1 秒；最多晚 1 秒；逾時預設 60 秒。
- ls 五欄與時刻格式（本機時間帶時差）；`ls -j`。
- 補完回到原本的格子；一次性的過期多久都照叫。
- 重疊跳過；不同 timer 不互等。
- log 只記失敗、跳過、錯過，行首 `timer:`。
- 當掉重開、連續三次就停、警告進 status；agent 沒了自己結束。
- 起來時先叫醒子 proc 再開 timer；停時先停 timer。
- 沒有 `timer pause`、次數上限、cron、原始碼預設；之後要再開版。
- 版號另開一個系列。

## 七、原型改動估計（只估，不動）

資料夾 `proto9/experiments/agent-1207/`：

| 檔 | 改什麼 | 約幾行 |
|---|---|---|
| `timer.py`（新） | timer proc：開 `X/agent/timer/.sock`、解析 add／rm／ls、時間寫法、名單存檔（先寫暫存再換名）、每秒看一次、到點用 `call_capture` 叫、跳過與補一次、失敗時 log 與 emit、父行程沒了就結束 | 220 |
| `agent.py` | `h_agent` 多 `timer`：轉發、換收尾；起來時開它、停時先停它；當掉重開與三次上限、警告；把 cwd 告訴它 | 70 |
| `aoslib.py` | 轉發用的小函數（拿掉收尾、原樣回）若現成的不夠用 | 15 |
| `tools/timer/`（新） | 給模型的工具：tooldef＋一支包 `$AOS_AGENT_SELF agent timer` 的小殼 | 25 |
| `run.sh` | 測試：三種切法、三種時間、已過的時刻、撞名、rm、ls、到點叫到、重疊跳過、逾時、失敗事件、停了再起補一次、當掉重開、忙時 say 併入 | 110 |
| `README.md` | 一段說明 | 15 |

合計約 450 行。`layout-check`、`kernlib.py` 不用動。選乙（P2）少約 110 行。

## 八、證據不足與風險

1. **業界那份全憑記憶**，沒上網查；這份只用了它的大方向（補一次、跳過、不重試），沒引細節。
2. **純 kernel 沒有 timer**：timer 是 agent 的子領域。最上層的 agent、或由純 kernel 管的 agent，睡著後 aos 裡沒有東西能定時叫醒它，只能靠系統的 cron／at。要不要讓 kernel 也有 timer，沒人問過使用者。
3. **晚了多久，目標不知道**：補叫時 stdin 是 add 當時存的那份。proto8 的信裡有 `due`、`late by`。要的話之後加 env 或在 say 的句子後面補一行，這版沒寫。
4. **paused 時會積句子**：同一句被 say 很多次，resume 後一起送。這版沒有 `timer pause`。
5. **到點繞過 before_tool**（只在第 1 題選甲時）：靠 add 那一步擋；直接叫 `X agent timer add` 的外人本來就不經過工具這關。
6. **自己叫自己叫個不停**：`--every 1 -- X agent say …` 會一直花錢。只有最小間隔 1 秒，沒有別的上限。
7. **agent 換 cwd 之後 timer proc 怎麼知道**：條文只說「cwd 是 agent 的 cwd」，做法是實作（每次到點問一次，或 agent 通知）。
8. **跟三條擬稿的關係**：log 擬稿沒定時，「記在 X/log、行首 timer:」是自己先這樣做；tools call 的返回碼 4、專區線的返回碼 3 跟 timer 沒有衝突；版號先不拿 v0.1.13。
9. **agent 沒有「起來了」的事件**：要原樣做出 on_clock「每次醒來先跑一次」，得選第 2 題的乙，或之後加一個 `--on-start`。
10. **人在終端機直接打 `X agent timer add`**：stdin 要等到結束才算存完（跟 say 一樣），原型的 aoscall 怎麼處理終端機輸入沒有查。
