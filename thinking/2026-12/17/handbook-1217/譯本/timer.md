審閱用譯本，譯自 proto9/install/handbook/timer.md（未 commit 的工作樹，12-17），不是正本、不裝。

Timer：agent X 到時間就替自己跑一支程式，一次或一再地跑。你問的是 X 的根；要給自己設，X 就是 `$AOS_AGENT_SELF`。`--` 後面接的是寫完整路徑的程式，不能直接放一個請求。

# what

## timer

X 到時間要跑的程式清單，跟著 X 存，重起後還在。只在 X 跑著時才會跑。
Spec: `iface/agent/timer/readme.md`

## missed

X 停著或電腦睡著時到期的那一次。`--missed once` 回來後補跑一次，`--missed skip` 不補。
Spec: `iface/agent/timer/main.md#/Missed`

# req

## timer add

- Run a program once, ten minutes from now, named check:（十分鐘後跑一次程式，取名 check）
  `aos req X agent timer add --name check --after 10m -- <program> [argv...]`
- Have X told something every hour:（每小時對 X 說一句話）
  `aos req X agent timer add --every 1h -- $AOS_HOME/bin/aos req X agent say --from X 'look at the build'`
- Run a program every day at nine:（每天九點跑一支程式）
  `aos req X agent timer add --at 09:00 --every 1d -- <program> [argv...]`
- Wake sleeping agent 3 at nine, from P, the agent that is its kernel:（九點叫醒睡著的 agent 3，由當它 kernel 的那隻 agent P 來設）
  `aos req P agent timer add --at 09:00 -- $AOS_HOME/bin/aos req P kernel wake 3`

Mind: 要送請求，就照第二行那樣跑 `aos req`，X 寫成完整路徑。
Mind: X 停著時 timer 也停，而且叫不醒它；要從它的 kernel 叫醒，像最後一行。`iface/agent/timer/main.md#/It cannot wake itself`
Spec: `iface/agent/timer/main.md#/timer add`
Spec: `iface/agent/timer/main-detail.md#/timer add`

## timer ls

- See the timers, when each runs next and how it last ended:（看各個 timer、下次什麼時候跑、上次怎麼結束）
  `aos req X agent timer ls`

Spec: `iface/agent/timer/main-detail.md#/timer rm and ls`

## timer rm

- Take the timer named check out:（拿掉叫 check 的 timer）
  `aos req X agent timer rm check`

Mind: 正在跑的那次不會被殺掉。`iface/agent/timer/main.md#/timer rm and ls`
Spec: `iface/agent/timer/main.md#/timer rm and ls`

# works

## timer

timer 怎麼跑，照發生的順序：

1. X 在自己的一個 proc 裡跑 timer，那個 proc 不在 kernel 的清單上。`iface/agent/timer/main.md#/The timer proc`
2. 到時間時，程式在 X 的 cwd 跑，env 裡有 `AOS_AGENT_SELF` 和 `AOS_TIMER`，stdin 是 `add` 當時收到的。`iface/agent/timer/main.md#/Due`
3. 上一次還沒結束的話，這一次跳過。`iface/agent/timer/main.md#/Due`
4. 只看退出碼；失敗時發出 `timer_failed`，等下一次。`iface/agent/timer/main.md#/Failure`
5. X 忙著或暫停時它照樣跑；它送的 `say` 會併進那一輪。`iface/agent/timer/main.md#/Calls go on when agent is busy`
6. X 停下時它的 timer 也停；X 起來時照 `--missed` 補跑錯過的。`iface/agent/timer/main.md#/timer when agent stops and starts`
