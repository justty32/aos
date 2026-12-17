審閱用譯本，譯自 proto9/install/handbook/kernel.md（未 commit 的工作樹，12-17），不是正本、不裝。

Kernel：起 proc、停 proc、再把它們起來的東西。K 是一個 kernel 的根：最上層那個、你上面的 `$AOS_KERNEL`，或帶著 kernel 的 agent。K 底下每個 proc 的根在 `K/kernel/procs/<id>`。

# what

## kernel

一個會起、殺、列 proc、再把它們起來的 proc；每個 proc 的根在 `K/kernel/procs/<id>`。任何 agent 都能帶 kernel，自己也當一個。
Spec: `iface/proc/kernel/readme.md`

## states

在 `ls -l` 裡，proc 是 `running`、`stopped`、`sleeping`，或 K 收進來的就是 `added`。睡著的在 K 再起來時醒。
Spec: `iface/proc/kernel/main-restart.md#/Each proc's state`
Spec，added：`iface/proc/kernel/main-restart.md#/Added procs in ls -l`

## registry

K 底下 proc 的名單，它們停了也留著，之後才能再起來。在 `K/kernel/conf.json` 寫 `{"registry": "off"}` 就只放記憶體裡。
Spec: `iface/proc/kernel/registry.md#/Switch for saving the registry list`

## AOS_KERNEL

kernel 起的每個 proc 都拿到 `AOS_KERNEL`，也就是那個 kernel 的根，拿來再起別的。
Spec: `iface/proc/kernel/main.md#/AOS_KERNEL`

# req

## exec

- Start a running thing from a source folder S under kernel K:（在 kernel K 底下從原始碼夾 S 起一個跑著的東西）
  `aos req K kernel exec --cwd "$PWD" S`
- Give it an id, a log file and one more env name:（給它 id、log 檔、多一個環境變數）
  `aos req K kernel exec --name worker --log log.txt --env NAME=VALUE S`
- Shut it in, with a list of what it may see:（把它關起來，給一張它能看到什麼的清單）
  `aos req K kernel exec --ns /abs/list.json S`
- Start an agent under you and give it work, step by step:（一步一步在你底下起一隻 agent 並給它工作）
  見頁 `doc/handbook/kernel-agent.md`

Mind: 它印的最後一行是 id，新的根是 `K/kernel/procs/<id>`。S 是完整路徑。
Spec: `iface/proc/kernel/main.md#/exec`
Spec，它的旗標：`iface/proc/kernel/exec.md`
Spec: `iface/proc/kernel/log.md#/exec --log`
Spec: `iface/proc/ns/kernel.md#/exec --ns`

## kill

- Stop proc `<id>`, keeping its root:（停掉 proc `<id>`，根留著）
  `aos req K kernel kill <id>`

Mind: 它會先讓 proc 自己停。`iface/proc/kernel/main.md#/kill lets it stop itself first`
Spec: `iface/proc/kernel/main.md#/kill`

## start

- Start a stopped or sleeping one again on its root:（把停了或睡著的在它的根上再起來）
  `aos req K kernel start <id>`

Spec: `iface/proc/kernel/main-restart.md#/start`

## sleep

- Stop one now, to be woken when K starts again:（現在停掉一個，等 K 再起來時叫醒）
  `aos req K kernel sleep <id>`

Spec: `iface/proc/kernel/main-restart.md#/sleep and wake`

## wake

- Wake a sleeping one now:（現在叫醒一個睡著的）
  `aos req K kernel wake <id>`

Mind: 停了的用 `start` 起；`wake` 會拒絕。
Spec: `iface/proc/kernel/main-restart.md#/sleep and wake`

## ls

- List the ids:（列出 id）
  `aos req K kernel ls`
- See each one's state and source:（看每個的狀態和來源）
  `aos req K kernel ls -l`
- Get one JSON a line:（一行一個 JSON）
  `aos req K kernel ls -j`
- See them twenty at a time, page 2:（一次二十個，看第 2 頁）
  `aos req K kernel ls -l -c 20 -p 2`

Spec: `iface/proc/kernel/main-restart.md#/ls -l`
Spec: `iface/proc/kernel/ls.md#/ls paging and -j`

## rm

- Delete a proc and its root:（刪掉一個 proc 和它的根）
  `aos req K kernel rm --kill <id>`
- Take an added one off the list, its root left where it is:（把收進來的那種從名單拿掉，根留在原地）
  `aos req K kernel rm <id>`

Mind: 不加 `--kill` 的話，K 自己起的會被拒絕。`iface/proc/kernel/main.md#/rm does not delete exec-started procs`
Spec: `iface/proc/kernel/main.md#/add and rm`

## add

- Put a running thing that takes requests under K:（把一個收請求、跑著的東西放到 K 底下）
  `aos req K kernel add /abs/root`

Mind: K 不起它、也不清它，`kill` 只是請它 `ctl stop`。`iface/proc/kernel/main-restart.md#/Added procs are not cleaned up`
Spec: `iface/proc/kernel/main.md#/add and rm`

## procs

- Send a request to proc `<id>` through K:（透過 K 對 proc `<id>` 送一個請求）
  `aos req K kernel procs <id> state`

Spec: `iface/proc/kernel/main.md#/procs`

## rename

- Give a stopped or sleeping one a new id:（給停了或睡著的換個新 id）
  `aos req K kernel rename <id> <new id>`

Mind: 跑著的要先停掉或讓它睡。
Spec: `iface/proc/kernel/rename.md#/rename`

## ext add kernel

- Be a kernel yourself:（自己當 kernel）
  `aos req "$AOS_AGENT_SELF" ext add kernel`
- Stop being one, your procs put to sleep:（不當了，你的 proc 都睡）
  `aos req "$AOS_AGENT_SELF" ext rm kernel`
- See whether X is one:（看 X 是不是 kernel）
  `aos req X ext ls`

Spec: `iface/proc/kernel/as-kernel.md#/How to carry it`
Spec: `iface/proc/kernel/as-kernel.md#/Remove`

# works

## exec

K 怎麼起一個 proc，照發生的順序：

1. K 跑目標一次，不帶任何字，`AOS_PROC_SELF` 設成新的根。`iface/proc/kernel/main.md#/exec`
2. proc 也拿到 `AOS_KERNEL`，就是 K 的根。`iface/proc/kernel/main.md#/AOS_KERNEL`
3. 有 `--log` 的話，K 在起之前先開好 log 檔。`iface/proc/kernel/log.md#/Opening the file before start`
4. 目標一起來就結束的話，exec 失敗，不給 id。`iface/proc/kernel/main.md#/target exits right after start`
5. 不然最後一行就是 id，proc 以 `running` 上名單。`iface/proc/kernel/main-restart.md#/Each proc's state`

我們自己的做法，不是規範的：`iface/proc/kernel/impl.md`

## restart

proc 怎麼跟著它的 kernel 停下再起來：

1. 被殺或自己結束的 proc 記成 `stopped`，根留著。`iface/proc/kernel/main-restart.md#/Kept after stopping`
2. K 停下時，把還在跑的殺掉並記成 `sleeping`。`iface/proc/kernel/main-restart.md#/When the kernel stops and starts again`
3. K 再起來時，叫醒睡著的；`stopped` 的照樣停著。`iface/proc/kernel/main-restart.md#/When the kernel stops and starts again`
4. kernel 底下的 kernel 也一樣，一層一層往下。`iface/proc/kernel/main-restart.md#/A kernel under a kernel`
5. 當 kernel 的 agent 停下時停掉它的 proc，起來時叫醒它們。`iface/proc/kernel/as-kernel.md#/How to carry it`
