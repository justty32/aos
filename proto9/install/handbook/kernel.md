Kernel: what starts procs, stops them and starts them again. K is a kernel's root: the top one, `$AOS_KERNEL` over you, or an agent that carries kernel. Each proc under K has its root at `K/kernel/procs/<id>`.

# what

## kernel

A proc that starts procs, kills them, lists them and starts them again; each has its root at `K/kernel/procs/<id>`. Any agent can carry kernel and be one too.
Spec: `spec/proc/kernel/readme.md`

## states

In `ls -l` a proc is `running`, `stopped`, `sleeping`, or `added` when K took it in. A sleeping one wakes when K starts again.
Spec: `spec/proc/kernel/main-restart.md#/Each proc's state`
Spec, added: `spec/proc/kernel/main-restart.md#/Added procs in ls -l`

## registry

K's list of its procs, kept after they stop so they can start again. `{"registry": "off"}` in `K/kernel/conf.json` keeps it in memory only.
`{"log_max": N, "log_keep": N}` in the same file sets at what size a log K opens is cut and how much stays (bytes; 0 = never).
Spec: `spec/proc/kernel/registry.md#/Switch for saving the registry list`

## AOS_KERNEL

Every proc a kernel starts gets `AOS_KERNEL`, that kernel's root, to start more with.
Spec: `spec/proc/kernel/main.md#/AOS_KERNEL`

# req

## exec

- Start a running thing from a source folder S under kernel K:
  `aos req K kernel exec --cwd "$PWD" S`
- Give it an id, a log file and one more env name:
  `aos req K kernel exec --name worker --log log.txt --env NAME=VALUE S`
- Shut it in, with a list of what it may see:
  `aos req K kernel exec --ns /abs/list.json S`
- Only cap its memory and CPU, shutting nothing in, with this list:
  `{"mem": "2G", "cpu": 2}`
- Hide a folder and give back one child (`home/x` is `x` in the home folder):
  `{"fs": {"rest": "open", "hide": ["home"], "rw": ["home/work"]}}`
- Give a device, named one by one, in `rw`:
  `{"fs": {"rw": ["/dev/kvm"]}}`
- Let the `shell` tool of the agent in it use the network and one root's sock too (it gets the `ro` and `rw` paths by itself):
  `{"fs": {"ro": ["sys", "/x/.sock"]}, "shell": {"net": "on", "sock": ["/x/.sock"]}}`
- Give the program arguments, at every start:
  `aos req K kernel exec -- /abs/program one two`
- Say what it does when K starts again (`wake`, `stay`, `always`):
  `aos req K kernel exec --boot-behavior always S`
- Have K start it again when it fails (`always`: after any end):
  `aos req K kernel exec --end-behavior on-failure S`
- Give it 60 seconds to stop by itself before it is killed:
  `aos req K kernel exec --grace-wait 60 S`
- Start an agent under you, step by step: `doc/handbook/kernel-agent.md`

Mind: the last line it prints is the id, and the new root is `K/kernel/procs/<id>`. S is a full path.
Spec: `spec/proc/kernel/main.md#/exec`
Spec, its flags: `spec/proc/kernel/exec.md`
Spec: `spec/proc/kernel/end-behavior.md#/exec --end-behavior`
Spec: `spec/proc/kernel/log.md#/exec --log`
Spec: `spec/proc/ns/kernel.md#/exec --ns`
Spec, the list: `spec/proc/ns/main.md#/The list`

## set

- Change one env name of stopped or sleeping `<id>`, the others stay:
  `aos req K kernel set <id> --env NAME=VALUE`
- Give it a whole new list:
  `aos req K kernel set <id> --ns /abs/list.json`
- Change its log file:
  `aos req K kernel set <id> --log new.txt`
- Take its list away:
  `aos req K kernel set <id> --ns ''`

Mind: stopped or sleeping only (`--end-behavior` alone: running too); it counts from the next start. To change a list in use: page kernel-agent. One that ran shut in, if not shut in next, runs with all it wrote while shut in.
Spec: `spec/proc/kernel/set.md#/set`
Spec: `spec/proc/kernel/set.md#/set on a proc that ran shut in`

## kill

- Stop proc `<id>`, keeping its root:
  `aos req K kernel kill <id>`

Mind: it first lets the proc stop itself. `spec/proc/kernel/main.md#/kill lets it stop itself first`
Spec: `spec/proc/kernel/main.md#/kill`

## start

- Start a stopped or sleeping one again on its root:
  `aos req K kernel start <id>`

Spec: `spec/proc/kernel/main-restart.md#/start`

## sleep

- Stop one now, to be woken when K starts again:
  `aos req K kernel sleep <id>`

Spec: `spec/proc/kernel/main-restart.md#/sleep and wake`

## wake

- Wake a sleeping one now:
  `aos req K kernel wake <id>`

Mind: it refuses a stopped one; use `start`.
Spec: `spec/proc/kernel/main-restart.md#/sleep and wake`

## ls

- List the ids:
  `aos req K kernel ls`
- See states and sources:
  `aos req K kernel ls -l`
- Get one JSON a line:
  `aos req K kernel ls -j`
- Twenty at a time, page 2:
  `aos req K kernel ls -l -c 20 -p 2`
- Find an agent's root (`path`) by its project's name, in the whole tree:
  `$AOS_HOME/bin/aos-top -j "${AOS_KERNEL%%/kernel/procs/*}" | grep NAME`

Spec: `spec/proc/kernel/main-restart.md#/ls -l`
Spec: `spec/proc/kernel/ls.md#/ls paging and -j`

## rm

- Delete a proc and its root:
  `aos req K kernel rm --kill <id>`
- Take a stopped or sleeping one off the list, its root moved to a folder not there yet:
  `aos req K kernel rm --mv /abs/folder <id>`
- Take an added one off the list, its root left where it is:
  `aos req K kernel rm <id>`

Mind: without `--kill` or `--mv`, one that K started is refused. `spec/proc/kernel/main.md#/rm does not delete exec-started procs`
Spec: `spec/proc/kernel/main.md#/add and rm`
Spec: `spec/proc/kernel/main.md#/rm --mv`

## add

- Put a running thing that takes requests under K:
  `aos req K kernel add /abs/root`

Mind: K neither starts nor cleans up an added one, and `kill` only asks it to `ctl stop`. `spec/proc/kernel/main-restart.md#/Added procs are not cleaned up`
Spec: `spec/proc/kernel/main.md#/add and rm`

## procs

- Send a request to proc `<id>` through K:
  `aos req K kernel procs <id> state`

Spec: `spec/proc/kernel/main.md#/procs`

## rename

- Give a stopped or sleeping one a new id:
  `aos req K kernel rename <id> <new id>`

Spec: `spec/proc/kernel/rename.md#/rename`

## link

- Give something that may move a fixed path: name the place and the target in `K/kernel/links.json`, both relative to K, then make the links:
  `{"kernel/srv/<name>": "kernel/procs/<id>"}`
  `aos-link <root>`
- See what each place leads to and what answers there:
  `aos-link --check <root>`

Mind: after a move, edit the file and run it again; `aos-boot` runs it too.
Spec: `spec/proc/kernel/link.md#/links.json`

## ext add kernel

- Be a kernel yourself:
  `aos req "$AOS_AGENT_SELF" ext add kernel`
- Stop being one, your procs put to sleep:
  `aos req "$AOS_AGENT_SELF" ext rm kernel`

Spec: `spec/proc/kernel/as-kernel.md#/How to carry it`
Spec: `spec/proc/kernel/as-kernel.md#/Remove`

# works

## exec

How K starts a proc, in the order it happens:

1. K runs the target once, with only the arguments given and `AOS_PROC_SELF` set to the new root. `spec/proc/kernel/main.md#/exec`
2. The proc also gets `AOS_KERNEL`, the root of K. `spec/proc/kernel/main.md#/AOS_KERNEL`
3. With `--log`, K opens the log file before the start. `spec/proc/kernel/log.md#/Opening the file before start`
4. If the target exits at once, exec fails and gives no id. `spec/proc/kernel/main.md#/target exits right after start`
5. Otherwise the last line is the id, and the proc is on the list as `running`. `spec/proc/kernel/main-restart.md#/Each proc's state`

Ours, not the spec's: `spec/proc/kernel/impl.md`

## restart

How procs stop and start again with their kernel:

1. A proc that is killed or ends by itself is recorded `stopped`, and its root is kept. `spec/proc/kernel/main-restart.md#/Kept after stopping`
2. When K stops, it kills the procs still running and records them `sleeping`. `spec/proc/kernel/main-restart.md#/When the kernel stops and starts again`
3. When K starts again, it wakes the sleeping ones; `stopped` ones stay stopped. `spec/proc/kernel/main-restart.md#/When the kernel stops and starts again`
   `--boot-behavior stay` leaves one sleeping, `--boot-behavior always` starts a stopped one too. `spec/proc/kernel/exec.md#/exec --boot-behavior`
4. A kernel under a kernel does the same, level by level down. `spec/proc/kernel/main-restart.md#/A kernel under a kernel`
5. An agent that is a kernel stops its procs when it stops and wakes them when it starts. `spec/proc/kernel/as-kernel.md#/How to carry it`
