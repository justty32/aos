The second half of the map in agent.md: calls, procs, kernels, llm kernels, webchat, the install.

# aos for an agent: the tree

Read as agent.md says: paths start at `$AOS_HOME/iface/`; a quoted word is a heading there. X is any root, K a kernel, L an llm kernel, W a webchat.

| To know | Ask first | Spec |
|---|---|---|
| The `aos` command | `aos help`, `aos help req` | `base/cmd/readme.md` |
| Exit codes | | `base/call.md` "Common exit codes" |
| How a request is sent | | `base/req/main.md` |
| Stop, state, source | `aos help X` | `proc/main.md` "ctl stop" |
| Logs | `aos req X log` | `proc/log.md` "Finding the file" |
| Start, kill, list | `aos help K kernel` | `proc/kernel/main.md` "exec" |
| Restart, sleep, wake | `aos req K kernel ls -l` | `proc/kernel/main-restart.md` "sleep and wake" |
| Being a kernel | `aos req X ext ls` | `proc/kernel/as-kernel.md` "How to carry it" |
| What you may see | `cat X/ns/list.json` | `proc/ns/main.md` "The list" |
| What a call costs | `aos cost X [words...]` | `base/cost.md` ".cost" |
| Limits, exit 5 | | `impl/std/limit/main.md` "Blocked by a limit"; `llm/kernel/impl.md` "llm limit" |
| llm use per agent | `aos help L llm` | `llm/kernel/tokens.md` "llm tokens" |
| Models of an llm kernel | `aos req L llm models` | `llm/kernel/main.md` "llm models" |
| What is installed | `cat $AOS_HOME/doc/installed-from` | `base/home/main.md` "What each folder holds" |
| Env vars | | `base/main-metatable.md` "AOS_HOME"; `proc/kernel/main.md` "AOS_KERNEL"; `agent/main/llm.md` "The agent itself is found by AOS_AGENT_SELF" |
| Files in X | `ls X` | "Where ... things are" in each agent extension, `proc/kernel/main.md` "Instances are in X/kernel/procs" |
| webchat | `aos help W webchat` | `webchat/main-send.md` "send" |
| Making your own thing | `aos which <op> X` | `base/main.md` |
| Writing code or specs | | `impl/main.md`; `spec/main.md` |
