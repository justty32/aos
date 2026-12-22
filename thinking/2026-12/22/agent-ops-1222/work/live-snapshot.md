Read-only snapshot of the live tree (company WSL), taken 2026-12-22T09:56:53+08:00 by opus for line agent-ops-1222. Commands and their output, nothing edited.

## kernel help (root kernel)
```
exec [--cwd <abs>] [--name <id>] [--env NAME=VALUE]... [--log <name>] [--ns <list file>]... <target>	start a target as a new proc and print its proc id
kill <id>	stop a proc; it is kept, stopped (an added one is asked to ctl stop)
add <target>	take in a running thing that accepts requests as a proc
rm [--kill] <id>	take a proc out of the list (--kill: stop it and delete its instance)
ls [-l|-j] [-c <count> [-p <page>]]	list the procs, one per line (-l: id, state, target; -j: one JSON object each)
start <id>	start a stopped or sleeping proc again on its instance
sleep <id>	stop a proc and record it sleeping, to be woken when the kernel starts again
wake <id>	start a sleeping proc again
procs <id> <argv...>	send the words after <proc id> to that proc as a request
rename <id> <new id>	give a stopped or sleeping proc a new proc id
help [WORD...]	what this level takes; words after help go down to that level, or explain that action
```

## kernel ls -l (repo-aos kernel)
```
alt	running	/home/guanyu/aos/home/src/eca-claude
argon	running	/home/guanyu/repo/aos-comp-wsl/eca-agy
astra	running	/home/guanyu/repo/aos-comp-wsl/fsm-astra
chores	running	/home/guanyu/repo/aos-private/chores-wsl
comp-wsl	running	/home/guanyu/aos/home/src/eca-claude
fable	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
qwen4	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol2	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol3	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol4	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol5	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol6	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol7	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol8	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
sol9	running	/home/guanyu/repo/aos-comp-wsl/fsm-sol
```

## agent status (full) — sol7 (fsm), argon (eca-agy), alt (eca-claude)
### sol7
```
busy
```
### argon
```
idle
```
### alt
```
idle
```

## agent tokens -j — fable
```
{"last": {"in": 31052, "out": 179, "cached": 30340, "cache_read": 30340}, "total": {"calls": 102, "known": 102, "in": 3897452, "out": 352104, "cache_read": 3158680}}

```

## agent goal — sol7 (busy for another line); timer/hook/ext/ctl/goal help — sol
```
$ agent goal
status: active
reminders: 0
nudges: 3
total: 0
max: none
goal: Finish the fact-check in thinking/2026-12/22/cost-step1-1222/work/facts-brief-a.md and write facts-a.md
$ agent timer ls
$ agent hook ls
new_mail	1
$ agent ext ls
goal
compact
tools-call
$ agent ctl help
pause [-t S]	stop at the next point between two steps; -t S waits at most S seconds
resume	go on after pause
cancel [<id>]	drop the round running and the stopped ones, or one message of them
retry [<id>]	run the stopped or parked rounds again
help [WORD...]	what this level takes; words after help go down to that level, or explain that action
$ agent goal help
set [-n N] [-m M] <words>	the goal; -n reminders a round, -m in all
done	mark the goal done
clear	drop the goal
remind [--tools K]	remind the model of the goal now
help [WORD...]	what this level takes; words after help go down to that level, or explain that action
```

## proc folder shapes
```
	4096
.sock	0
agent	4096
agent/.sock	0
agent/mail	4096
agent/mail/.exec	331
agent/mail/door	4096
agent/mail/meta.json	61
agent/mail/spool	4096
agent/meta.json	94
agent/save.json	56736
agent/state	6
agent/status	5
agent/timer	4096
agent/timer/list.json	22
ext	4096
ext/.sock	0
log	296
meta.json	46
state	8
---
	4096
.sock	0
agent	4096
agent/.sock	0
agent/mail	4096
agent/mail/.exec	331
agent/mail/door	4096
agent/mail/meta.json	61
agent/mail/spool	4096
agent/meta.json	173
agent/save.json	164845
agent/state	6
agent/status	5
agent/timer	4096
agent/timer/list.json	22
eca	4096
eca/.exec	331
eca/meta.json	110
eca/session.json	66
eca/usage.jsonl	16336
ext	4096
ext/.sock	0
meta.json	60
state	8
---
	4096
.sock	0
agent	4096
agent/.sock	0
agent/mail	4096
agent/mail/.exec	331
agent/mail/door	4096
agent/mail/meta.json	61
agent/mail/spool	4096
agent/media	4096
agent/meta.json	173
agent/save.json	516560
agent/state	6
agent/status	5
agent/timer	4096
agent/timer/list.json	22
eca	4096
eca/.exec	331
eca/a2a	4096
eca/a2a/.lock	0
eca/a2a/events.jsonl	9147
eca/a2a/settings.json	3368
eca/claude	4096
eca/claude/meta.json	32
eca/claude/said.json	55
eca/claude/settings-llm.json	1136
eca/claude/system.json	55
eca/mcp.json	166
eca/meta.json	110
eca/session.json	69
eca/slot	184
eca/steps	4096
eca/steps/.lock	21
eca/steps/events.1.jsonl	4193669
eca/steps/events.jsonl	2725911
eca/usage.jsonl	38077
ext	4096
ext/.sock	0
meta.json	60
state	8
---
```

## small files
```
$ cat kernel/procs/repo-aos/kernel/procs/sol7/state
running

$ cat kernel/procs/repo-aos/kernel/procs/sol7/meta.json
{"ext": ["agent"], "ext-original": ["agent"]}

$ cat kernel/procs/repo-aos/kernel/procs/sol7/agent/state
busy

$ cat kernel/procs/repo-aos/kernel/procs/sol7/agent/meta.json
{"ext": ["goal", "compact", "tools-call"], "ext-original": ["goal", "compact", "tools-call"]}

$ cat kernel/procs/repo-aos/kernel/procs/sol7/agent/status
busy

$ cat kernel/procs/repo-aos/kernel/procs/argon/eca/meta.json
{"ext": ["eca-a2a"], "ext-original": ["eca-a2a"], "mapping": {".exec": "$AOS_HOME/lib/agent/eca/eca-attach"}}

```

## save.json top-level keys and sizes (content not copied)
```
sol7 {'n': 1, 'llm': 103, 'llm_timeout': 4, 'system': 639, 'history': 52160, 'tools': 801, 'descs': 2, 'hooks': 270, 'goal': 185, 'cwd_set': 4, 'usage': 142, 'mail': 22, 'original': 1721, 'groups': 159, 'inbox': 2, 'known': 30, 'answers': 428, 'heard': 18}
fable {'n': 2, 'llm': 145, 'llm_timeout': 3, 'system': 1116, 'history': 72063, 'tools': 750, 'descs': 2, 'hooks': 493, 'goal': 4, 'cwd_set': 4, 'usage': 154, 'mail': 22, 'original': 1721, 'groups': 2, 'inbox': 2, 'known': 89, 'answers': 5505, 'heard': 89}
argon {'n': 2, 'llm': 219, 'llm_timeout': 4, 'system': 1172, 'history': 14521, 'tools': 750, 'descs': 2, 'hooks': 274, 'goal': 4, 'cwd_set': 4, 'usage': 143, 'mail': 7580, 'original': 4, 'groups': 2, 'inbox': 2, 'known': 516, 'answers': 173397, 'heard': 516}
```

## argon eca session.json keys, usage.jsonl last line
```
{'cli': 'agy', 'session': '35abc79f-b76e-4782-a785-91c81ce32b23'}
{"at": "2026-12-22T01:33:16Z", "sec": 120.003, "kind": "round", "cli": {"usage": {"inputTokens": 48509, "outputTokens": 15397, "cachedReadTokens": 1139193, "cachedWriteTokens": 0, "thoughtTokens": 11707, "totalTokens": 1203099}}}

```

## a proc log (fable)
```
2026-12-21T07:09:27Z agent: compact (nothing, 4.4 s): nothing to compact
2026-12-21T07:51:23Z agent: compact (compacted, 85.1 s): compacted 50 entries into 1, kept 12
2026-12-21T08:53:57Z agent: compact (compacted, 53.7 s): compacted 14 entries into 1, kept 7
2026-12-21T09:03:29Z timer: stopped
2026-12-21T09:03:29Z agent: stopped
2026-12-22T00:08:47Z kernel: starting /home/guanyu/repo/aos-comp-wsl/fsm-sol
2026-12-22T00:08:47Z agent: restored from /home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/fable/agent/save.json (8 history lines)
2026-12-22T00:08:47Z agent: up: /home/guanyu/aos/run/root/kernel/procs/repo-aos/kernel/procs/fable (src /home/guanyu/repo/aos-comp-wsl/fsm-sol, cwd /home/guanyu/repo/aos)
2026-12-22T00:08:47Z timer: started (0 timer(s))
2026-12-22T01:10:43Z agent: compact (compacted, 58 s): compacted 40 entries into 1, kept 8
2026-12-22T01:30:21Z agent: compact (compacted, 120.8 s): compacted 17 entries into 1, kept 33
2026-12-22T01:36:06Z agent: compact (compacted, 40.8 s): compacted 48 entries into 1, kept 7
```
