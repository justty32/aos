Item 7 of alt-audit-1220: the important 01-* findings re-checked by running them in a scratch tree, with commands, output and a verdict each (continued in 07-repro-2.md).

# 07 — reproductions of 01-* findings

Setup: `wf/tools/scratch up --line alt-audit-1220 --name repro --overlay-changed` (repo d3b7b4525 + the uncommitted working-tree files) → env `E=~/aos/scratch/alt-audit-1220/repro`, root `R=$E/r`, home `$E/home`. Every aos command ran as `wf/tools/scratch run $E -- …` (AOS_* cleared, `AOS_HOME=$E/home`). Targets and fixtures in `$E/t/`; throwaway client scripts in `/tmp/repro07.Aaxg/` (`race.py`: N threads behind a barrier each send one request with `aosreq.capture`; `race2.py`: sends `kernel kill X`, sleeps d seconds, sends `kernel start X`). Agents used only `lib/llm/fake-llm`; the HTTP stub was on 127.0.0.1 (random port). Live tree untouched; `pgrep -u $USER -af $HOME/aos/` before: 132 lines.

## Verdicts

| # | Finding | Verdict |
|---|---|---|
| 1 | 01-proc H1 two concurrent `start` → two processes | REPRODUCED via the kill/start window (stale `stopped` while running, up to 4 orphan processes on one root); NOT REPRODUCED for start‖start (hold() takes the same lock, see 1a) |
| 2 | 01-proc M1 kill in flight at kernel stop saved `sleeping` | REPRODUCED (woken at next boot); cut-off reply not seen |
| 3 | 01-proc M3 proclib proc keeps `.sock` while stopping | REPRODUCED (llm-kernel) |
| 4 | 01-proc L5 unreadable hooks file drops all hooks | REPRODUCED (guard stops blocking; next add overwrites) |
| 5 | 01-base F1 decl time limit not kept | REPRODUCED (limit 2000 ms, returned after 6013 ms) |
| 6 | 01-base F2 background child holding stdout → timeout | REPRODUCED |
| 7 | 01-base F3 `timeout_ms: 0` = no limit | REPRODUCED |
| 8 | 01-base F4 unresolvable `$ref` still runs the other requires | REPRODUCED |
| 9 | 01-base F6 `aos help <plain folder> <word>` silent | REPRODUCED |
| 10 | 01-agent-core M1 (#1) queued say lost after kill -9, `listen` hangs | REPRODUCED |
| 11 | 01-agent-core L3 (#9) `history set` keeps calls/ids | REPRODUCED |
| 12 | 01-agent-core L4 (#10) quoted message parsed as flags | REPRODUCED |
| 13 | 01-agent-core L5 (#11) save overwritten by older snapshot | COULD NOT TEST (sub-ms window, no hook to widen it) |
| 14 | 01-ext MED-1 failed `ext add kernel` leaves kernel live | REPRODUCED |
| 15 | 01-ext MED-2 failed `ext add attention` leaves its hooks | REPRODUCED (hooks saved, survive restart) |
| 16 | 01-agent-ext H1 mail send ignores `R/agent/mail/.exec` | REPRODUCED (a, b and c) |
| 17 | 01-agent-ext L3 `mail ls -j` overwrites n/dir/seen | REPRODUCED |
| 18 | 01-eca-kernel 1 slot given while stopping | REPRODUCED (2 of 6 tries) |
| 19 | 01-eca-kernel 5 / 6 (failed press unlogged, reason squashed; `claude\n`) | REPRODUCED (both; also bypasses a claude limit) |
| 20 | 01-llm MED-1 / MED-2 malformed upstream reply | REPRODUCED (both) |
Sections 14–20 and new observations: 07-repro-2.md.

"#9–#11" was read as the 9th–11th finding of 01-agent-core in file order (M1–M3, L1–L8 → L3, L4, L5), matching "#1" = M1.

## 1. 01-proc H1 — two processes on one proc root

1a. start ‖ start. `t/slow.sh` appends `$$` to `$AOS_PROC_SELF/pids` and `exec sleep 300` (never opens `.sock`, so launch waits its full 0.8 s).
```
aos req $R kernel exec --name h1 $E/t/slow.sh ; aos req $R kernel kill h1
python3 race.py $R 2 "kernel|start|h1" "kernel|start|h1"     # 10 tries, then 6 tries with 20 threads
```
Every try: one `(0,'')` in 0.807 s, all others `(1,'… h1 is running, not stopped or sleeping')` in 1–3 ms, one pid in `pids`. Also with a first-time ns probe under the lock (`--ns` list switched to `"net":"off"`, then `"mem":"1G"`): the second caller waited 8 ms / 23 ms and was still refused. Reason: `hold()` (`kerncalls.py:63-72`) takes `self.lock`, which `launch` holds through Popen and the `status='running'` write, so the second call's status check runs after the first launch. The only gap left is between the first call's `hold()` returning and `launch` taking the lock (pure Python, microseconds). Not reproduced; the claim "both pass the status check" is wrong in practice.

1b. kill ‖ start (the "smaller window" in H1) — reproduced, and it gives the same end state H1 describes:
```
for d in 0 0.0005 0.001 … 0.004: python3 race2.py $R h1 $d; sleep 0.9; kernel ls -l; kill -0 each pid in pids
```
```
0.0005 {'kill': (0, ''), 'start': (0, '')}    status=stopped live: 524801
0.001  {'kill': (0, ''), 'start': (0, '')}    status=stopped live: 524801 524991
0.0015 {'kill': (0, ''), 'start': (0, '')}    status=running live: 524801 524991 525127
0.001  {'kill': (0, ''), 'start': (0, '')}    status=stopped live: 524801 524991 526234 526713
```
Both calls return 0 and the kernel records `stopped` while the new process runs; the next `start` passes the check and runs a second process on the same root. After 17 tries four `sleep 300` (ppid = kernel 487813) were running untracked next to the tracked one; `kernel kill h1` stopped only the tracked one and I killed the four by pid. With d ≥ 0.0015 the race was lost the other way (fine). Verdict REPRODUCED (via `c_kill` writing `status='stopped'` after `terminate()` returns, `kerncalls.py:200-202`).

## 2. 01-proc M1 — kill in flight at kernel stop

`t/stubborn.sh`: bash, `trap 'sleep 3; exit 0' TERM`, loops on `sleep 0.2`.
```
aos req $R kernel exec --name m1 $E/t/stubborn.sh
(aos req $R kernel kill m1; echo "kill rc=$?") & sleep 0.5; aos req $R ctl stop
```
```
ctl stop rc=0 at 14:20:04.211
kill rc=0 at 14:20:08.228        (end frame arrived)
kernel gone 14:20:08.43
registry.json m1: {'kind': 'exec', …, 'status': 'sleeping', …}
pids: start 598.567 / TERM 603.709 (kill) / TERM 605.211 (shutdown) / exit 608.212
aos-boot $R  → up (pid 530208);  kernel ls -l → m1  running   (new pid 530212 started)
```
REPRODUCED: a killed proc is recorded `sleeping` and woken at the next boot (spec `kernel/main-restart.md:27`). The kill caller did get rc 0 with an end frame in this run; the cut-off reply was not seen (thread order). Side note: the proc got SIGTERM twice (kill, then shutdown), which restarted its own 3 s exit handler.

## 3. 01-proc M3 — llm-kernel keeps `.sock` while stopping

`t/Lsrc`: `.exec` → `$E/home/lib/llm/kernel/llm-kernel`, `llm/conf.json` with model `fake` = `lib/llm/fake-llm`.
```
aos req $R kernel exec --name L --log log.txt $E/t/Lsrc
(aos req $L llm call --model fake < slow.json) &     # user text "slow 6"
sleep 1; aos req $L ctl stop &; sleep 1
cat $L/state; ls -a $L $L/llm; aos req $L llm status; echo '{…"hi"…}' | aos req $L llm call --model fake
```
```
ctl stop rc=0
stopping
L: … .sock state      L/llm: … .sock status
stopping              status rc=0
llm kernel …/L: stopping      new call rc=1
{"text": "echo: slow 6", …}   call rc=0           (afterwards L/.sock gone, L stopped)
```
REPRODUCED: one second into stopping, `L/.sock` and `L/llm/.sock` still exist and accept connections; the new call gets the domain's exit 1 "stopping" instead of a failed connect (`proc/main-detail.md:13`).

## 4. 01-proc L5 — broken hooks file

```
aos req $L llm hook before_call add -b --name guard $E/t/guard     # guard prints "blocked by guard", exit 1
echo '{…hi…}' | aos req $L llm call --model fake  → "blocked by before_call hook guard: blocked by guard", rc=5
# hand edit: same JSON plus a trailing comma, then kernel kill L; kernel start L
aos req $L llm hook ls -a       → (nothing), rc=0
llm call --model fake           → {"text": "echo: hi", …}, rc=0
grep -i hook $L/log.txt         → only the old "hook guard added" line
aos req $L llm hook before_call add --name other $E/t/note
cat $L/llm/hooks.json           → {"before_call": {"other": {…}}}     (guard gone from disk)
```
REPRODUCED: the blocking guard silently stops blocking, nothing is logged, and the next add overwrites the file.

## 5–9. 01-base F1–F4, F6

Fixtures `$E/t/decl/F*/decl.json`, X = empty `$E/t/decl/X`; command `aos decl --check X --spec F<n> -v`.

- F1 `{"requires": [["sh","-c","trap \"\" TERM; sleep 6; exit 0"]]}`: `fail … timeout 2000ms 6013ms`, rc=1, wall 6.05 s. REPRODUCED.
- F2 `{"use_way":"shell","requires": ["sleep 4 & exit 0"]}`: `fail … timeout 2000ms 2002ms`, rc=1 (the require exited 0 at once). REPRODUCED.
- F3 `{"requires": [{"argv":["sh","-c","sleep 4; exit 0"],"timeout_ms":0}]}`: `ok … exit 0 4016ms`, summary `fits`, rc=0 (spec limit 1000 ms). REPRODUCED.
- F4 `{"requires": [["true"], ["sh","-c","echo ran1 >> F4/ran.txt"], {"$ref":"nope.json#/a"}]}`: requires 0 and 1 `ok` (ran.txt holds `ran1`), `fail decl.json#/requires/2 not run 0ms bad $ref: cannot read …nope.json`, summary `2 passed, 1 failed, 1 files, 0 bad`, rc=1. REPRODUCED (should be one `bad file` line, nothing run, `1 bad`).
- F6 `mkdir $E/t/plain`: `aos help $E/t/plain` → the sentence "… takes no requests now and has no exec metatable …", rc=1; `aos help $E/t/plain foo` → 0 bytes on stdout and stderr, rc=1. REPRODUCED.

## 10–13. 01-agent-core

Agent: `kernel exec --log log.txt $E/home/src/fsm-text` → `fsm-text`; `agent llm set $E/home/lib/llm/fake-llm fake`.

#1 (M1):
```
aos req $X agent say "slow 20"                 → m1
aos req $X agent say --queue later-message-xyz → m2
save.json: "m2" in known → True; "later-message-xyz" anywhere → False
kill -9 <agent pid 531599>; aos req $R kernel start fsm-text
agent status    → idle / waiting: m1 (their round stopped: the agent was cut off; …)
history ls      → 1 user slow 20
timeout 15 aos req $X agent listen m2  → rc=124 after 15 s    (listen m9 → "unknown id", rc=1)
```
REPRODUCED: m1 (taken in) survives as waiting; m2 (accepted, queued) is gone and `listen m2` waits forever. Side note: the in-flight `fake-llm` child (pid 531746) outlived the SIGKILLed agent and ran to its end.

#9 (L3): after `ask "use now {}"`, history line 3 is `{"role":"assistant","text":"","calls":[{"id":"c2-1","name":"now",…}]}` and line 5 has `"ids":["m1","m3"]`. `echo … | agent history set 3` and `set 5` → rc 0, and the lines become `{"role":"assistant","text":"…","calls":[…]}` and `{…,"ids":["m1","m3"]}`. REPRODUCED.

#10 (L4):
```
agent ask "-t2 bug: fix it"        → error: argument -t/--timeout: invalid float value: '2 bug: fix it', rc=2
agent ask -t 10 "-k is it done?"   → error: unrecognized arguments: - is it done?, rc=2
agent say --q "abbrev queue"       → m5; history text "abbrev queue" (--q taken as --queue)
agent say -5                       → m6; history text "-5" (not refused)
```
REPRODUCED. (`say "-k is it done?"` → m4 rc 0: say has no `-k`.)

#11 (L5): COULD NOT TEST — the window is between two Python statements in two threads; no input widens it.
