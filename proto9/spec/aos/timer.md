這份是 aos agent 的子領域 timer 現在的全文：時間到了，替 agent 去叫一個東西。

aos agent 的子領域 timer 0.2.0（需要 基礎通用規範 ≥ 0.1.0、proc ≥ 0.2.0、agent・執行中的本體 ≥ 0.2.0；agent的子領域，由執行中的本體〔→agent：本體 v0.1.19 第1～5條〕接上）：
    timer：時間到了，替agent去叫一個東西（hook是事件到了，timer是時間到了）。
    切法：X agent timer <子指令>、X/agent timer <子指令>。它的東西都放 X/agent/timer/ 底下，名單怎麼存是實作。

## timer proc

    1.timer proc：agent自己開一隻proc跑timer，算agent自身的一部分；不是另一個根基，沒有自己的ctl、state、log。
        不登記在kernel：不在X/kernel/procs，kernel ls看不到，kernel的start、sleep、wake、kill也不管它。
        上面兩種切法都先到agent（基礎通用規範・呼叫第4條），agent轉給它、把收尾換成自己的（基礎通用規範・呼叫第6條），不等agent閒。它跟agent之間怎麼連是實作，其他切法不保證。

## 子指令

    2.add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]：
        到點照呼叫格式叫 <target> [argv...] 一次；add時的stdin存下來，每次原樣當stdin交過去。返回碼0表示加好了，stdout最後一行爲名字。
        --every D：每D叫一次，第一次在D之後。--after D：D之後叫一次。--at T：在T叫一次；再加--every D，從T起每D一次。
        D：正整數秒，或帶單位s、m、h、d（90、10m、1d）；最少1秒。是固定的秒數，不跟著日曆走。
        T：09:00（下一個09:00），或 2026-12-08T09:00、2026-12-08T09:00:00+08:00（ISO 8601，不帶空白）；沒寫時區就是本機時間。
          只叫一次的T已經過了，返回碼非0，stdout用英文說明；加了--every的照格子排下一個。
        --missed：錯過了補不補（第5條）。once＝補一次，skip＝不補；不給就是once。
        --之後整串是目標，timer不解析；<target>只收絕對路徑（照〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕認）。add時不檢查目標在不在。
        名字照事件id的規則（〔→agent：本體 v0.1.5〕）；不給就編 t1、t2…，接著編、不重用。撞名就失敗。
        -t S：每次最多等S秒，預設60；逾時就收掉，算失敗。
    3.rm <名字>：拿掉；正在叫的那一次不收。沒有這個名字，返回碼非0，stdout用英文說明。
      ls：一行一個（名字 TAB 下次 TAB 排法 TAB 錯過 TAB 上次的返回碼 TAB 目標）。錯過那欄寫once或skip；還沒叫過的返回碼寫-；時刻用本機時間帶時區。-j 一行一個JSON。

## 到點、錯過、失敗

    4.到點：最多晚1秒。只叫一次的，叫完就從名單拿掉。
        同一個timer上一次還沒回完又到點，跳過這一次。不同的timer各叫各的，不互等。
        自己執行的目標：cwd是agent目前的cwd（〔→agent：本體 v0.1.13〕），env多 AOS_AGENT_SELF（同工具，〔→agent：本體 v0.1.4〕）與 AOS_TIMER=名字。交給對方執行的照基礎通用規範・呼叫第7條。
        交給對方執行時，timer自己就是發起端：照〔→agent：本體 v0.1.16 第2條〕補 --from 時，把這隻agent當成自己的AOS_AGENT_SELF。所以到點叫的 agent say、ask、chat 沒寫 --from，就帶上這隻agent（叫的是自己也一樣）。
        目標的stdout不留。成敗只看返回碼：0是成功，其他都算失敗（第6條）。
        到點那一下不經過before_tool；要擋，在add那一步擋。
    5.錯過的（到點時timer沒在跑：agent停著、睡著、機器休眠、時鐘被往後調），照add時的--missed：
        once：回來時補叫一次，錯過幾次都只補一次；之後回到原本的格子排下一個。
        skip：不補，照原本的格子排下一個。
        只叫一次的不看--missed：過期多久都照補一次，補完拿掉。
        要每次起來都叫一次的，不靠timer：在started（〔→agent：本體 v0.1.14〕）掛hook。
    6.失敗（返回碼非0、叫不動、逾時、沒收尾）：不重試，照排的等下一次。
        用emit發事件 timer_failed（內容JSON："agent"、"name"、"target"、"exit"、"output": stdout最後幾行），hook接得到（同goal用emit發事件，〔→ext/goal：本體 v0.1.7〕）。

## log、agent 的狀態、誰能用

    7.log：不另開。timer proc的stderr接在agent的stderr上，記進agent的 X/log（〔→proc：proc v0.1.4 第2、3、8條〕）；行寫成 <時間> timer: <一句話>（〔→proc：proc v0.1.4 第5條〕）。
        只記失敗、跳過、錯過（補了或不補）與它自己起停；成功的不記。目標的輸出、add時存下的stdin不進log（〔→proc：proc v0.1.4 第6條〕）。
    8.agent忙、paused時timer照叫；叫的是say就照〔→agent：本體 v0.1.0 第3條〕（在下次問模型前加進去；要分開答，argv帶--queue）。
        有擱著的輪（〔→agent：本體 v0.1.15〕）時，到點叫的say照〔→agent：本體 v0.1.15〕自己開新的一輪，不併進擱著的。
    9.agent停著、睡著時它的timer也停著，叫不醒自己。要到點叫醒，把timer加在管它的那隻agent上（例如 P agent timer add --at 09:00 -- P kernel wake 3）。
        管它的不是agent（最上層的、或由不是agent的kernel管的）時，這版aos裡沒有東西能定時叫醒它。
    10.誰能對它say，誰就能用timer（同〔→agent：本體 v0.1.6〕的emit、〔→ext/tools-call：本體 v0.1.17〕的tools call）。
