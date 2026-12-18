這份是 timer 規範的主線：timer proc 與 agent 怎麼接上，`add`、`rm`、`ls`，到點、錯過、失敗，log、agent 忙時、叫醒、誰能用。

# timer：主線

← [timer](readme.md)

請求、在哪收請求、收尾、「之後要跑的程式」見 aos規範/base/req；exec、「檔名與找法」見 aos規範/base；proc、`ctl stop`、log 見 aos規範/proc；kernel 的 `kill`、`sleep`、`wake`、`X/kernel/procs`、`ls` 見 aos規範/proc/kernel；事件 id 見 aos規範/proc/hook。say、`--queue`、status、cwd、`AOS_AGENT_SELF`、`before_tool`、`started`、emit、擱著、「接著本體裡的東西」見 aos規範/agent。下面的 X 是一隻 agent 的根基。

## 跑在哪

### 在哪收 timer 的請求

timer 的叫法是 `X agent timer <子指令>`（見 aos規範/base 的「字的順序」）。`X/agent` 收同樣的字、不帶開頭的 `agent`（`X/agent timer <子指令>`）：這是同一個呼叫，用 X 的 agent 面向夾的路徑來寫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範與例子都寫 `X agent timer …`。它的東西都放 `X/agent/timer/` 底下，名單怎麼存是實作。

### timer proc

agent 自己開一隻 proc 跑 timer，算 agent 自身的一部分；不是另一個根基，沒有自己的 `ctl`、`state`、log。

- 不登記在 kernel：不在 `X/kernel/procs`，kernel 的 `ls` 看不到，kernel 的 start、sleep、wake、kill 也不管它。
- 給 timer 的請求，發在 X 或 `X/agent` 的，都先到 agent，agent 轉給它、把收尾換成自己的，不等 agent 閒。它跟 agent 之間怎麼連是實作，其他路徑不保證。

## 接上 agent

### timer 算接著的設定

timer 算 agent 的「接著本體裡的東西」：名單、編號、各自的排法與格子、錯過了補不補（`--missed`）、上次的返回碼；還沒叫的只叫一次的也留著。再起時錯過的照「錯過的」。

### agent 起停時的 timer

- agent 停時（`ctl stop`、被 kernel kill、被 sleep）先停 timer：不再到點，正在叫的收掉。整個停照 aos規範/proc 的「停之前先回完手上的呼叫」與 kernel 的 kill（最多 5 秒）。
- 再起時的順序：能收話、發 `started`、開 timer。第一次起來也是發 `started` 之後才開 timer。
- timer 還沒開好時收到的 `X agent timer …`（例如 `started` 的 hook 叫的），agent 等它開好再轉。

### timer proc 當掉

timer 那隻 proc 自己當掉，agent 再開；連續三次起不來就不再開，警告寫進 status。這時 `X agent timer …` 返回碼非 0，stdout 用英文說明。

什麼算起不來由實作定；agent 停了再起時，連續起不來的次數從頭算。

### agent 沒了

agent 沒了（例如被 `kill -9`），timer 那隻 proc 自己結束，不留下來亂叫。

## 子指令

### timer add

`add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]`：到點跑 `<target> [argv...]` 一次（exec）；這一串照 aos規範/base/req 的「之後要跑的程式」寫。add 時的 stdin 存下來，每次原樣當 stdin 交過去。返回碼 0 表示加好了，stdout 最後一行是名字。

- `--every D`：每 D 叫一次，第一次在 D 之後。`--after D`：D 之後叫一次。`--at T`：在 T 叫一次；再加 `--every D`，從 T 起每 D 一次。
- `--missed`：錯過了補不補（見「錯過的」）。`once` 補一次，`skip` 不補；不給就是 `once`。
- `-t S`：每次最多等 S 秒，預設 60；逾時就收掉，算失敗。
- 名字照事件 id 的規則；不給就編 `t1`、`t2`…，接著編、不重用。撞名就失敗。

D、T 的寫法與 `<target>` 見細項。

### timer rm 與 ls

- `rm <名字>`：拿掉；正在叫的那一次不收。沒有這個名字，返回碼非 0，stdout 用英文說明。
- `ls`：一行一個；欄見細項。`-j` 一行一個 JSON。

## 到點、錯過、失敗

### 到點

到點最多晚 1 秒。

- 只叫一次的，叫出去那一下就從名單拿掉，不等目標回完；目標還在跑時 agent 被停，那一次就沒了，不補。
- 同一個 timer 上一次還沒回完又到點，跳過這一次。不同的 timer 各叫各的，不互等。
- 跑目標時：cwd 是 agent 目前的 cwd，env 多 `AOS_AGENT_SELF`（同工具）與 `AOS_TIMER`＝名字。
- 目標的 stdout 不留。成敗只看返回碼：0 是成功，其他都算失敗。
- 到點那一下不經過 `before_tool`；要擋，在 add 那一步擋。

### 錯過的

到點時 timer 沒在跑（agent 停著、睡著、機器休眠、時鐘被往後調），照 add 時的 `--missed`：

- `once`：回來時補叫一次，錯過幾次都只補一次；之後回到原本的格子排下一個。
- `skip`：不補，照原本的格子排下一個。
- 只叫一次的不看 `--missed`：過期多久都照補一次，補完拿掉。

要每次起來都叫一次的，不靠 timer：在 `started` 掛 hook。晚多少算錯過由實作定（timer 一直在跑時，分不出機器休眠、時鐘被往後調，只看得到晚了）。

### 失敗

失敗（返回碼非 0、叫不起來、逾時）：不重試，照排的等下一次。叫不起來見 aos規範/base/req 的「叫不起來與跑了失敗」。用 emit 發事件 `timer_failed`，內容 JSON：`"agent"`、`"name"`、`"target"`、`"exit"`、`"output"`：stdout 最後幾行。`"target"` 印沒換的樣子，同 `ls` 的目標那一欄。叫不起來時 `"exit"` 是 null，`"output"` 用英文說原因。

## log、agent 忙時、叫醒、誰能用

### timer 的 log

不另開。timer proc 的 stderr 接在 agent 的 stderr 上，記進 agent 的 `X/log`；行寫成 `<時間> timer: <一句話>`（照 aos規範/proc 的 log「格式」）。

只記失敗、跳過、錯過（補了或不補）與它自己起停；成功的不記。目標的輸出、add 時存下的 stdin 不進 log。

### agent 忙時照叫

agent 忙、paused 時 timer 照叫；叫的是 say 就照 agent 的「一輪收幾句」，在下次問模型前加進去；要分開答，argv 帶 `--queue`。

有擱著的輪時，到點叫的 say 照 agent 的擱著自己開新的一輪，不併進擱著的。

### 叫不醒自己

agent 停著、睡著時它的 timer 也停著，叫不醒自己。要到點叫醒，把 timer 加在管它的那隻 agent 上（例子見細項）。

管它的不是 agent（最上層的、或由不是 agent 的 kernel 管的）時，aos 裡沒有東西能定時叫醒它。

### 誰能用 timer

誰能對它 say，誰就能用 timer，同 agent 的 emit。
