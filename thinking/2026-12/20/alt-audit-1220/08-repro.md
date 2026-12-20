Second reproduction batch of alt-audit-1220: findings from 07-call-contract, 07-repro, 01-tool, 01-agent-core, 01-proc, 05-quality and 01-llm re-run in a scratch tree, with commands, output and a verdict each (continued in 08-repro-2.md and 08-repro-3.md).

# 08 — reproductions, second batch

Setup: `wf/tools/scratch up --line alt-audit-1220 --name repro2 --overlay-changed` (repo 690c5f5e2 + the uncommitted files) → `E=~/aos/scratch/alt-audit-1220/repro2`, root `R=$E/r`. Every aos command ran as `wf/tools/scratch run $E -- …` (below written as plain `aos …`), stdin `</dev/null` unless a body is piped. Fixtures in `$E/t/`, client scripts in `/tmp/repro08.sLf1/`. Agents used only `lib/llm/fake-llm` (or a wrapper around it). HTTP stubs listened on 127.0.0.1, random ports, stopped by pid. Before: `pgrep -u $USER -af $HOME/aos/run | wc -l` = 25.

Agent `X=$R/kernel/procs/ag` = `kernel exec --name ag --log log.txt $E/home/src/fsm-text`, then `agent llm set $E/home/lib/llm/fake-llm fake`. llm kernel `L=$R/kernel/procs/L` = a copy of `home/src/llm` with `.exec → lib/llm/kernel/llm-kernel` and its own `conf.json`.

## Verdicts

| # | Finding | Verdict |
|---|---|---|
| 1 | 07-call-contract H1: a name `help` cannot be acted on | REPRODUCED in kernel, agent tools, agent hook, agent timer, llm hook, llm preset |
| 2 | 07-call-contract M1: mail send exits 124/125/126/127 | REPRODUCED (all four) |
| 3 | 07-call-contract M4: `agent ask -t nan/inf` | REPRODUCED (exit 1 "internal error" after the message was answered) |
| 4 | 07-call-contract M5: agent hook `-t 0` / `-1` / `nan` | REPRODUCED |
| 5 | 07-call-contract M2/M3: peer `hold help`, `help <word>`, `hold 3000000d` | REPRODUCED (a local port with a hand-made conf.json; no second machine) |
| 6 | 07-repro kill‖start race | REPRODUCED 8/8 with a deterministic trigger; lines below |
| 7 | 01-tool H1: blueprint build writes through a folder link | REPRODUCED (and build says `there`) |
| 8 | 01-tool M1: tool exiting 124/130 by itself | REPRODUCED |
| 9 | 01-tool M2: tools call of an uncallable tool fires no `tool` event | REPRODUCED |
| 10 | 01-tool M3: folder tool's `X tooldef` never run | REPRODUCED |
| 11 | 01-tool M4: `leave_set {"time":"help"}`; mail_send title with TAB | REPRODUCED (both) |
| 12 | 01-tool M10: p9ft.sh trusts a stale `.pid` | REPRODUCED (pid reuse simulated) |
| 13 | 01-tool M11: watchdog and a mount path with a blank | REPRODUCED |
| 14 | 01-tool M12: aos-unmount hangs on a stopped p9ft | REPRODUCED (lock wait itself not checked) |
| 15 | 01-agent-core M2 (#2): compact accepts `media` | REPRODUCED |
| 16 | 01-agent-core M3 (#3): compact skips the wait after `pause -t` | REPRODUCED |
| 17 | 01-agent-core M4 (#4): seen note blocks an identical later one | REPRODUCED |
| 18 | 01-agent-core M5 (#5): noted items not put behind | REPRODUCED |
| 19 | 01-agent-core M6 (#6): limit before duplicate | REPRODUCED |
| 20 | 01-agent-core L1 (#7): stop with a long blocking before_llm hook | REPRODUCED (ctl stop: ask waits for the hook; kernel kill: ask gets 125) |
| 21 | 01-proc M2: stop during wake_all | REPRODUCED (27 untracked processes left) |
| 22 | 01-proc M4: ns without `ps` leaves processes | REPRODUCED (both examples) |
| 23 | 01-proc L1: ns probe makes exec miss 1 s | NOT REPRODUCED here (first ns exec 0.87–0.89 s; probes fast on this machine) |
| 24 | 01-proc L2: failed start already rewrote `ns/list.json`, emptied `ns/tmp` | REPRODUCED |
| 25 | 01-proc L3 / L4: hook name with `.`; stderr in the reason | REPRODUCED (both) |
| 26 | 01-proc L6: top kernel says `running` after ctl stop | PARTLY: `state` was `running` 3 ms after the stop reply; an `exec` then was refused (not started) |
| 27 | 05-quality-dead MED: damaged webchat `sessions.json` reset | REPRODUCED |
| 28 | 05-quality-dup MED: userstate fixed temp file | REPRODUCED (6 of 300 concurrent writes crash; temp left on failure) |
| 29 | 01-llm MED-3: assistant images refused | REPRODUCED (direct and kernel; nothing POSTed) |
| 30 | 01-llm MED-4: `media_out` ignored | REPRODUCED |
| 31 | 01-llm MED-5: folder tooldef | REPRODUCED (same code as #10) |
| 32 | 01-llm MED-6: images / list content in reply | REPRODUCED (direct and kernel) |
| 33 | 01-llm-2 LOW-1: cut during TCP connect still POSTs | REPRODUCED |
| 34 | 01-llm-2 LOW-2: upstream model name in error | REPRODUCED |
| 35 | 01-llm-2 LOW-3: `--from` with TAB/blank | REPRODUCED |
| 36 | 01-llm-2 LOW-4: timeout per read, not total | REPRODUCED (direct and kernel) |

Not run: 07-call-contract M6, M7 (not in this batch); 01-proc L5 (done in 07). New misbehaviour: 08-repro-3.md "New observations".

## 1. 07-call-contract H1 — `help` as a name

```
aos req $R kernel exec --name help $E/t/slow.sh          → help  rc=0   (ls -l: help running)
aos req $R kernel kill|start|sleep|wake|rm help          → each prints its help line, rc=0; ls -l still: help running
aos req $R kernel kill -- help                           → error: usage: kernel kill <id>  rc=2
aos req $R kernel procs help state / rename help x       → "not a word this level takes" rc=2
aos req $R kernel rm --kill help                         → rc=0, process gone (only way)
X agent tools add --name help $E/t/tool                  → help rc=0 (tool prints a tooldef)
X agent tools get|call|rm help                           → help line, rc=0; tools ls still lists help; `rm -- help` rc=2
X agent hook before_tool add -b --name help $E/t/hk      → help; `hook before_tool rm help` → help line rc=0, hook stays; `rm -- help` rc=2
X agent timer add --name help --after 1h -- $E/t/hk      → taken; `timer rm help` → help line rc=0, timer stays; `rm -- help` rc=2
L: conf preset {"name":"help","model":"fake"} loaded ("1 presets")
echo '{…"hi"…}' | aos req $L llm call help               → the call help text (6 lines), rc=0, no reply JSON
aos req $L llm call -- help                              → unknown flag "--" rc=2
aos req $L llm hook before_call add -b --name help …     → help; `hook before_call rm help` → help line rc=0, still in ls -a; `rm -- help` rc=2
```
REPRODUCED everywhere the finding lists. (Aside: `agent timer add` reads its stdin as the timer's stdin, so without `</dev/null` it waits for EOF; not a finding.)

## 2. 07-call-contract M1 — mail send codes

`/tmp/repro08.sLf1/fakedoor.py ROOT MODE` makes `ROOT/agent/mail/door/{spool,.sock}` and serves the socket: `cut` reads and closes with no frame, `x127` answers `x 127`, `noaccept` listen(0) with the queue filled, `silent` reads and never answers.
```
echo hi | aos req $X agent mail send --to /no/such hello      → "nothing is at /no/such (no such folder)"  rc=127
  … --to $E/t/fr_cut       → "cut its answer short (no closing frame …)"          rc=125
  … --to $E/t/fr_x127      → "did not take the letter (its put exited 127)"       rc=127
  … --to $E/t/fr_noaccept  → "is busy (it lets no more callers wait now …)"       rc=126
  … --to $E/t/fr_silent    → "did not answer within 20 s …"                       rc=124 (20.06 s)
```
REPRODUCED. A receiver's own put exit code is passed through unchanged (x127 case).

## 3–4. 07-call-contract M4, M5

```
aos req $X agent ask -t nan hello-nan  → error: internal error: ValueError('Invalid value NaN (not a number)')  rc=1
aos req $X agent ask -t inf hello-inf  → error: internal error: OverflowError('timestamp out of range …')      rc=1
history ls → 1 user hello-nan / 2 assistant echo: hello-nan / 3 user hello-inf / 4 assistant echo: hello-inf
log: "agent: BUG in 'agent ask': ValueError" / "… OverflowError"
```
REPRODUCED: refused with 1 but taken in and answered; a resend per main.md:72 answers it twice.

Hook `$E/t/slowhook` sleeps 8 s, exits 0; tool call via `agent ask -t 60 'use now {}'`:
```
hook before_tool add -b -t 0   → rc=0; ask: "tool results: <now>" after 8.25 s (hook ran its 8 s: no limit)
hook before_tool add -b -t -1  → rc=0; ask: "tool results: blocked: timed out after -1 s" after 0.19 s
hook before_tool add -b -t nan → rc=0; ask: tool ran after 8.24 s (no limit); save.json holds "timeout": NaN
```
REPRODUCED.

## 5. 07-call-contract M2, M3 — peer

`N=$E/t/ports/other`, `N/peer/conf.json` = `{"self":"thisbox","addr":N,"root":$R,"repo":$E/t/hub}`, `N/peer/.exec → home/lib/peer/peer`.
```
aos exec $N/peer hold help        → "hold: sending to other is held by a shell until … (help) …" rc=0; hold.json why "help"
aos exec $N/peer help frobnicate  → the full 6-line list, rc=0
aos exec $N/peer hold 3000000d    → Traceback … OverflowError: date value out of range (stderr), rc=1
```
REPRODUCED.
