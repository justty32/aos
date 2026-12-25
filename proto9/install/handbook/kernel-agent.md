How to start an agent under you, give it work, and stop it: the steps in order, with the spec rule behind each. In your own shell (you are not an agent), write that agent's root in place of `$AOS_AGENT_SELF`.

# steps

1. Pick the kernel K. If you carry the kernel domain, K is you and the new agent sits under you; else K is `$AOS_KERNEL` and it sits next to you. `spec/agent/main/restart.md#/Starting other procs`
2. To be a kernel yourself, add the domain; `ext rm kernel` takes it off again and puts yours to sleep. `spec/proc/kernel/as-kernel.md#/How to carry it`
3. Start it from a source folder with `kernel exec`; the last line printed is its proc id. `--cwd` is its working folder, which it can write; without it, its own root. `spec/proc/kernel/main.md#/exec`
4. Its root is `K/kernel/procs/<id>`. `spec/proc/kernel/main.md#/Where instances live`
5. Give it work with `say` and `--from`, so it knows who to answer. `spec/agent/from.md#/--from`
6. Watch with `kernel ls -l`; stop it with `kernel kill`, and start it again on its instance with `kernel start`. `spec/proc/kernel/main-restart.md#/start`

# lines

```
aos req "$AOS_AGENT_SELF" ext add kernel        # once, to have it under you
K=$AOS_AGENT_SELF; aos req "$K" ext ls | grep -qx kernel || K=$AOS_KERNEL
W=~/repo/x                                      # the folder it is to work in: a project, not K or your own root
id=$(aos req "$K" kernel exec --cwd "$W" "$AOS_HOME/src/eca-claude" | tail -1)
sub=$K/kernel/procs/$id
aos req "$sub" agent say --from "$AOS_AGENT_SELF" 'work; mail me when done'
aos req "$K" kernel ls -l                       # all of them, with their state
aos req "$K" kernel kill "$id"                  # stop; kernel start "$id" starts it again
```

# fork yourself

`aos-fork` makes a new agent from your saved state: your history, tools, settings and repeating timers, not your mail, goal or open messages. In your own tool call your round is open, so give `--finished`: the copy's history ends at your last finished round. Without `--apply` it only prints what it would do.

```
K=${AOS_AGENT_SELF%/kernel/procs/*}             # next to you
"$AOS_HOME/bin/aos-fork" "$K" "${AOS_AGENT_SELF##*/}" NEW --finished --apply --start
"$AOS_HOME/bin/aos-fork" "$AOS_AGENT_SELF" . NEW --finished --apply --start      # under you, if you carry kernel
```

Mind: when you are shut in, the `shell` tool cannot do this (it sends no aos requests); an eca's own shell can, for "under you", and for "next to you" only if your list names the kernel over you.
Mind: the copy does not know what you want of it; tell it with `say`, as in step 5.
Mind: an eca adds `--recap FILE` to either line: write in that file, first, all the copy must know; it sees nothing else of your conversation, which stays in your CLI. `spec/agent/fork.md`, "--recap"
Spec: `spec/agent/fork.md#/Finished rounds only`

# mail from a shut-in agent

An agent you shut in (`kernel exec --ns`, `"rest": "hidden"`) reaches of you only what its list names. To let it mail you, name your mail door; K is your root, written out:

```
"ro": ["K/agent/mail/door"], "hide": ["K/agent/mail/door/spool"]
```

`hide` keeps letters of others that wait there from it. It then sends as any agent does, with `mail_send` or `agent mail send --to K`.

Mind: give it a `--cwd` that is not K, in K or above K. Your own `$PWD` may be your root. With `"rest": "hidden"` a cwd that is or holds K gives the files and folders that lie there, but nothing of the kernel itself (socks, `kernel/`, `agent/`, ...) and no new files right in K; a cwd in `K/agent` or `K/kernel` gives that folder, socks included.
Mind: `ro` and `rw` paths must exist when it starts; a `hide` of what is not there yet hides nothing.
Mind: tell it K; its own `$AOS_KERNEL` is itself when it carries kernel. Naming `K/.sock`, `K/kernel/.sock` or a folder above them lets it ask you to start things that are not shut in: you, the parent, decide; leave them out unless you mean that.
Spec: `spec/proc/ns/kernel.md#/The kernel is a path like any other`, `spec/proc/ns/kernel.md#/A working folder is no way round the list`

# let a shut-in agent see one more folder

A list is read at each start only. Add the folder to the list file it was started with (`kernel ls -j` names it under `"ns"`), such as `"ro": ["/abs/folder"]`, with a `hide` for parts it must not see. Then start it again; `$K` and `$id` as in "lines":

```
aos req "$K" kernel sleep "$id" && aos req "$K" kernel wake "$id"
```

Mind: the sleep breaks off its round and closes its screen; its conversation stays. When `$id` is a kernel, all under it sleep and wake with it.
Mind: a symlink put where it can see does not help: the target stays hidden until the list names it.
Mind: it gets no more than the kernel over it. When that kernel is shut in, add the folder to that kernel's list too, and sleep and wake that kernel.
Spec: `spec/proc/ns/kernel.md#/Shutting in again on a start after a stop`

# a model for a shut-in agent

To let it call your llm kernel and do nothing else there, name its door; L is that kernel, written out:

```
{"net": "off", "fs": {"rest": "hidden", "ro": ["L/llm/door"]}}
```

A short name for the door may stand in the agent's own folder; the list still names the door. `$sub` as in "lines", M a model of `aos req L llm models`:

```
ln -s L/llm/door "$sub/llm-door"
aos req "$sub" agent llm set $AOS_HOME/bin/aos req "$sub/llm-door" call --model M      # or L/llm/door itself
```

Mind: no `llm` before `call`, and no pictures through the door.
Mind: name the folder, never its `.sock`: the sock is new after L starts again.
Mind: a symlink that the list names must lie where the agent cannot write, such as beside the list file.
Mind: L must have run once, or the path is not there.
Mind: it reaches every model and preset of L. One that acts by itself (a CLI with tools, eca-llm) runs outside the box: give the door only of an L whose list you let it use.
Spec: `spec/llm/kernel/door.md#/What a namespace list gives`, `spec/llm/kernel/door.md#/What the door does not stop`

# after

- See or change its model:
  `aos req "$sub" agent llm`
- Hear from it when it is done:
  the page `doc/handbook/mail.md`
- Stop being a kernel, and put the ones under you to sleep:
  `aos req "$AOS_AGENT_SELF" ext rm kernel`

Mind: when you stop, the agents under you stop too, and wake when you start again. `spec/proc/kernel/as-kernel.md#/How to carry it`
Spec: `spec/proc/kernel/as-kernel.md`
Spec, which source to start from: `doc/handbook/source.md`

## change source, keep history

An agent K runs can move to another source folder NEW (full path); `$sub`, `$K`, `$id` as in "lines".

```
aos req "$K" kernel kill "$id"
aos req "$K" kernel set "$id" -- NEW
aos req "$K" kernel start "$id"
aos req "$sub" src diff                        # what NEW has differently
aos req "$sub" src merge                       # take it
```

Before `src merge` it keeps its old llm, system, tools, hooks and extensions. `take` is taken; `keep` and `conflict` (changed on the agent) stay as the agent has them; naming a `conflict` overwrites the agent's own (page proc, `src merge`). Tools and hooks that are files in the source show as `take` even when the files are the same. A domain only NEW lists shows as `take ext <name>`.
Spec: `spec/proc/kernel/set.md#/set`
Spec: `spec/proc/updatable/main.md#/The three-way rule`
