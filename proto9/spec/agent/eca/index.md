This file lists the contents of the eca spec folder.

# eca: contents

← [eca](readme.md)

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | CLI adapter, images, the same conversation, blocked while the screen is open, joining a running turn, three things left alone, history rm, set and summarize refused, `AOS_AGENT_SELF` |
| Main | [main-screen.md](main-screen.md) | The screen: `open` (`-a`, `--wait`), `close`, `watch`, `peek` |
| Branch | [screen-relay.md](screen-relay.md) | How `open -a` puts a terminal on the screen: the request `eca tty`, its records, the leave keys, what the caller does |
| Branch | [as-eca.md](as-eca.md) | as-eca: which agent is an eca, where its things are, when it is stopped, extensions at the eca level |
| Branch | [background.md](background.md) | Background work after the answer: the CLI stays, the next round goes into it, its own turns, what ends it, what refuses meanwhile |
| Branch | [yield.md](yield.md) | Giving way to a person: `open -a` stops the running round and keeps it, the hold while the person has the screen, what runs first after |
| Branch | [timeout.md](timeout.md) | The llm time limit: the CLI adapter has a longer default of its own |
| Branch | [usage-limit.md](usage-limit.md) | At a used-up usage limit: one letter to each sender, going on by itself once after the reset |
| Branch | [ledger.md](ledger.md) | The usage record: `X/eca/usage.jsonl` |
| Branch | [restart.md](restart.md) | A new conversation every round |
| Branch | [clear.md](clear.md) | `clear` on an eca: the CLI's conversation is forgotten and the next round starts a new one; refused while the screen is open |
| Branch | [events.md](events.md) | Event files written by hooks: write only what is read, the steps event file and its limit |
| Branch | [guard.md](guard.md) | The guard: a hook that stops three slips before a Bash step of the CLI, its mode, every start of the CLI, when it cannot be attached |
| Branch | [eca-usage.md](eca-usage.md) | The command `eca-usage`: read the Claude account's used quota from `/usage` in an idle screen, through the request `eca quota`; output and exit codes |
| Subdomain | [eca-a2a/](eca-a2a/readme.md) | The eca-a2a extension: while the screen is open, put messages into the CLI in the screen |
| Subdomain | [claude/](claude/readme.md) | The claude extension: when the CLI is Claude Code, which duties its own features take over and how aos stays in charge |
| Subdomain | [kernel/](kernel/readme.md) | The eca kernel: one per computer, how many coding CLIs run at once and their cpu and memory; take a slot before starting a CLI |
| Declaration | [decl/](decl/check-main) | Read-only checks of an eca: a program a page (`check-main`, `check-main-screen`, `check-as-eca`, `check-eca-usage`, `check-ledger`) and [events.json](decl/events.json); optional files and lines pass when absent. The probe is `eca help` (on base call-help). Calls that open or close the screen, need a round or a real CLI (so all of background.md) are not asked |
| Implementation | [impl/](impl/readme.md) | Not required by the spec, the standard eca's choices: the screen is a tmux session (name, keys, env), closing it and noticing it gone, peek's lines, how a message joins a running turn (`X/eca/interject/`), `aos-eca-run` in front of each CLI and the screen's slot handed to it, the default time limits, how a usage limit's reset time is read, what it reads from Claude Code's replies, the `--fresh` flag, how `eca-usage` reads the screen, how the guard is attached |

Runnable files: none. The implementation is outside this folder: the eca in `proto9/lib/agent/eca` (eca-llm and others).
