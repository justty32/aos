Where an aos agent looks things up, and how it starts one under it.

# aos for an agent

- `aos help <root> [words...]`: what a root takes; type a line under `# aos req ...` after `aos req <root>`.
- `aos req` adds no `--from`: to another agent write `--from "$AOS_AGENT_SELF"` yourself.
- A line starting `[mail]`: mail came in.
- If `help` says `unknown call`, the root runs older code: read the error's usage, then the specs.

## Where to look

Paths start at `$AOS_HOME/iface/`; a quoted word is a heading there (`json_get FILE.md#/<heading>`). Our own numbers: `impl.md` in that folder. Start with "How to read" in `readme.md`. X is any root, K a kernel, L an llm kernel, W a webchat.

| To know | Ask first | Spec |
|---|---|---|
| What X is, what it takes | `aos help X`, `aos req X ext ls` | `base/call-help.md` "help" |
| Flags and stdin of a call | `aos help X <words...>` | the same heading in that domain |
| The `aos` command | `aos help`, `aos help req` | `base/cmd/readme.md` |
| Exit codes | | `base/call.md` "Common exit codes" |
| How a request is sent | | `base/req/main.md` |
| Talk to an agent | `aos help X agent ask` | `agent/main/main.md` "ask" |
| Mail | `aos help X agent mail send` | `agent/mail/main/send.md` "send" |
| Yourself | `aos help "$AOS_AGENT_SELF" agent` | `agent/main/ctl.md` "agent status" |
| Your model | `agent llm` | `agent/main/llm.md` "llm" |
| Hooks | `agent hook ls -a` | `proc/hook/main.md`; `agent/hook.md` "Built-in events" |
| Timers | `agent timer ls` | `agent/timer/main.md` "timer add" |
| Compacting | `aos help X agent compact` | `agent/compact/main.md` "No automatic compacting"; claude: `agent/eca/claude/compact.md` |
| Goals | `aos help X agent goal` | `agent/goal/main.md` "goal set" |
| Tools | `agent tools ls`, `ls $AOS_HOME/tool/base` | `agent/main/llm.md` "tools" |
| Pause, cancel a round | `aos help X agent ctl` | `agent/main/ctl.md` "ctl pause" |
| What a restart keeps | | `agent/main/restart.md` "Carry on from the instance" |
| The eca screen | `aos help X eca` | `agent/eca/main-screen.md` "open" |
| CLI's or aos's job | | `agent/eca/claude/main.md` "The duty table" |
| wca | | `agent/wca/main.md` |
| Stop, state, source | `aos help X` | `proc/main.md` "ctl stop" |
| Logs | `aos req X log` | `proc/log.md` "Finding the file" |
| Start, kill, list | `aos help K kernel` | `proc/kernel/main.md` "exec" |
| Restart, sleep, wake | `aos req K kernel ls -l` | `proc/kernel/main-restart.md` "sleep and wake" |
| Being a kernel | `aos req X ext ls` | `proc/kernel/as-kernel.md` "How to carry it" |
| What you may see | `cat X/ns/list.json` | `proc/ns/main.md` "The list" |
| What a call costs | `aos cost X [words...]` | `base/cost.md` ".cost" |
| Limits, exit 5 | | `impl/std/limit/main.md` "Blocked by a limit"; `llm/kernel/impl.md` "llm limit" |
| llm use per agent | `aos help L llm` | `llm/kernel/tokens.md` "llm tokens" |
| What is installed | `cat $AOS_HOME/doc/installed-from` | `base/home/main.md` "What each folder holds" |
| Env vars | | `base/main-metatable.md` "AOS_HOME"; `proc/kernel/main.md` "AOS_KERNEL"; `agent/main/llm.md` "The agent itself is found by AOS_AGENT_SELF" |
| Files in X | `ls X` | "Where ... things are" in each agent extension, `proc/kernel/main.md` "Instances are in X/kernel/procs" |
| webchat | `aos help W webchat` | `webchat/main-send.md` "send" |
| Making your own thing | `aos which <op> X` | `base/main.md` |
| Writing code or specs | | `impl/main.md`; `spec/main.md` |

## An agent under you

To be a kernel yourself: `aos req "$AOS_AGENT_SELF" ext add kernel`; `ext rm kernel` stops it (yours sleep).

    K=$AOS_AGENT_SELF; aos req "$K" ext ls | grep -qx kernel || K=$AOS_KERNEL
    id=$(aos req "$K" kernel exec --cwd "$PWD" "$AOS_HOME/src/eca-claude" | tail -1)
    sub=$K/kernel/procs/$id
    aos req "$sub" agent say --from "$AOS_AGENT_SELF" 'work; mail me when done'  # ask waits
    aos req "$K" kernel ls -l  # all of them
    aos req "$K" kernel kill "$id"  # stop; kernel start "$id" again

Its model: `aos req "$sub" agent llm`; change it with `agent llm set ...`.
