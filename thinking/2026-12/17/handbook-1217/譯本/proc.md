審閱用譯本，譯自 proto9/install/handbook/proc.md（未 commit 的工作樹，12-17），不是正本、不裝。

Proc：任何跑著的東西，agent、kernel、llm kernel 或 webchat。不管它還是什麼，每一個都收這一頁的字。X 是它的根，一個夾。

# what

## proc

一個跑著的東西：一個夾，也就是它的根，收 `ctl stop` 和 `state`，收請求的還收 `log`。起它的那一方才能再起它。
Spec: `iface/proc/readme.md`

## state

`X/state` 第一行是 `running` 或 `stopping`，X 結束後這個檔就不在了。結束的是停了還是睡著，問它的 kernel。
Spec: `iface/proc/main.md#/state`

## files

proc 的根放它自己的檔，例如 `X/state`、`X/log`；其他的應該放在 `X/<domain>/` 底下，帶一個領域一個夾。
Spec: `iface/base/req/top.md#/Wrap the endpoint's top level`

## exit codes

0 做完，1 沒做成，2 呼叫寫錯、什麼都沒做，3 收下了還沒完成，所以不要再送。4 以上歸各領域；125 到 127 是你自己這邊出的。
Spec: `iface/base/call.md#/Common exit codes`

## exit 5

被上限擋下的呼叫退 5，什麼都沒做；再送一次也沒用。回答的第一行寫是哪個上限。
Spec: `iface/impl/std/limit/main.md#/Blocked by a limit`

## ns

proc 能看到、能用什麼：路徑、網路、行程、記憶體、CPU、環境變數名，來自起的時候給的清單。它拿到的清單記在 `X/ns/list.json`。
Spec: `iface/proc/ns/main.md#/The list`
Spec，kernel 怎麼給：`iface/proc/ns/kernel.md#/exec --ns`

## cost

X 說一次呼叫要多少錢，叫之前從它的 `.cost` 讀出來。那是 X 自己的說法，問一下不會叫到任何東西。
Spec: `iface/base/cost.md#/.cost`

# req

## ctl stop

- Stop X:（停掉 X）
  `aos req X ctl stop`

Mind: 要暫停 agent 的一輪用 `agent ctl pause`；`ctl pause` 是選配的，agent 會拒絕。`iface/proc/main.md#/ctl and state belong to proc`
Spec: `iface/proc/main.md#/ctl stop`
Spec，選配的暫停：`iface/proc/pause.md#/ctl pause, ctl resume`
Spec，由它的 kernel 停：`doc/handbook/kernel.md#/req/kill`

## state

- See whether X runs:（看 X 在不在跑）
  `aos req X state`
- Read it without a request:（不送請求直接讀）
  `cat X/state`

Spec: `iface/proc/main.md#/state`

## src

- See the source folder X was started from:（看 X 是從哪個原始碼夾起的）
  `aos req X src`

Spec: `iface/proc/main.md#/src`

## log

- See the last lines of X's log:（看 X 的 log 最後幾行）
  `aos req X log`
- Read all of it:（全部讀）
  `cat X/log`

Mind: kernel 起的 proc，沒用 `--log` 起就不寫 log。`iface/proc/kernel/log.md#/No log by default`
Spec: `iface/proc/log.md#/How to read it`
Spec，哪個檔：`iface/proc/log.md#/Finding the file`

## cwd

- See the folder X works in:（看 X 在哪個夾工作）
  `aos req X cwd`
- Change it from now on:（從現在起換掉）
  `aos req X cwd set "$PWD"`

Mind: 不是每個 proc 都收 `cwd`；`aos help X` 會說。
Spec: `iface/proc/cwd.md#/cwd and cwd set`

## ext ls

- See the domains X carries:（看 X 帶了哪些領域）
  `aos req X ext ls`
- Take one on now:（現在帶上一個）
  `aos req X ext add <name>`
- Take one off now:（現在拿掉一個）
  `aos req X ext rm <name>`

Spec: `iface/base/ext/main.md#/List: ls`
Spec: `iface/base/ext/main.md#/Add now: add`
Spec: `iface/base/ext/main.md#/Remove now: rm`

# exec

## cost

- See what a request would cost, without sending it:（不送出，看一個請求要多少錢）
  `aos cost X req agent ask hello`
- See what running X costs:（看跑 X 要多少錢）
  `aos cost X exec`
- See all X declares:（看 X 宣告的全部）
  `aos cost X`

Mind: 退 1 表示 X 對這些字什麼都沒宣告。
Spec: `iface/base/cmd/cost.md#/aos cost`

# works

## req

一個請求怎麼到 X，照發生的順序：

1. 請求是一個根、幾個字和 stdin；回答是 stdout 和一個退出碼。`iface/base/req/main.md#/What a request is`
2. 呼叫的一方連到 `X/.sock`，或寫 `X/.in` 再讀 `X/.out`。`iface/base/req/main.md#/Two ways to send a request`
3. 字放第一行，接著是 stdin。`iface/base/req/main.md#/sock`
4. 只送字和 stdin：X 用它自己的 env 和 cwd。`iface/base/req/main.md#/Only argv and stdin go with a request`
5. 回答一框一框回來，最後一框帶退出碼。`iface/base/req/main.md#/Exit codes and frames`
6. 連不上的話呼叫就失敗，不會改成直接跑 X。`iface/base/req/main.md#/No falling back between run and request`

## stop

X 停下時會怎樣：

1. 收到 `ctl stop`，或被它的 kernel 殺時，X 先把手上的呼叫答完。`iface/proc/main.md#/Answer pending calls before stopping`
2. 它的狀態寫 `stopping`，然後 X 拿掉 `X/state`。`iface/proc/main.md#/state`
3. kernel 清掉 X 留下的、收請求用的東西。`iface/proc/kernel/main-restart.md#/Cleanup when a proc ends`
4. kernel 把它記成 `stopped`，根留著。`iface/proc/kernel/main-restart.md#/Each proc's state`
