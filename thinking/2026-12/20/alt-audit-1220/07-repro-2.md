Item 7 of alt-audit-1220, part 2: reproductions of the ext, agent-ext, eca-kernel and llm findings, plus new misbehaviour seen while running (setup and verdict table in 07-repro.md).

# 07 — reproductions (part 2)

Same scratch env `E=~/aos/scratch/alt-audit-1220/repro`, `R=$E/r`; all aos commands through `wf/tools/scratch run $E -- …`.

## 14. 01-ext MED-1 — failed `X ext add kernel`

Agent `extk` = `kernel exec --name extk --log log.txt $E/home/src/fsm-text`, llm set to fake-llm. To make the bind fail: `mkdir -p $X/kernel/.sock/blocker` (a non-empty folder where the socket goes).
```
aos req $X ext add kernel
  error: ext add: its kernel part could not be made ([Errno 21] Is a directory: '…/extk/kernel/.sock'); nothing registered   rc=1
aos req $X ext ls                        → agent
aos req $X kernel exec --name inner $E/t/slow.sh   → inner  rc=0
aos req $X kernel ls -l                  → inner  running  …/t/slow.sh   rc=0
rm -rf $X/kernel/.sock; aos req $X ext add kernel   → carries kernel now  rc=0
aos req $X ext ls                        → agent, kernel
ls -a $X/kernel                          → pid procs registry.json   (no .sock)
aos req $X/kernel ls -l                  → "…/extk/kernel takes no requests now (no .sock …)" rc=127
```
REPRODUCED end to end: the refused add still runs procs, and the second add registers kernel with no `X/kernel/.sock`.

## 15. 01-ext MED-2 — failed `X ext add attention`

```
aos req $X agent hook ls                 → new_mail 1
mkdir -p $X/attention/.sock/blocker; aos req $X ext add attention
  error: ext add: attention could not be made ([Errno 21] Is a directory: '…/extk/attention/.sock'); nothing registered   rc=1
aos req $X ext ls                        → agent, kernel
aos req $X agent hook ls                 → new_mail 2 / parked 1
save.json "hooks": new_mail {mail_notify, mail_to_user → lib/agent/attention/mail_to_user}, parked {talk_to_user …}
kernel kill extk; kernel start extk; agent hook ls → new_mail 2 / parked 1     (still there, attention not carried)
```
REPRODUCED (hooks installed by a refused add, saved, and kept across a restart). A letter sent to X afterwards gave no log line at all, so the claimed failing `attention forward` per letter is not visible: the agent does not log notify-hook outcomes.

## 16. 01-agent-ext H1 — mail send and `R/agent/mail/.exec`

`$E/t/r1/agent/mail/.exec`: a script that appends its argv and stdin to `got.txt` and exits 0 (a receiver per `mail/main/main.md:44-49`).
```
(a) echo hi | aos req $F agent mail send --to $E/t/r1 hello-r1
    error: mail send: not sent, nothing kept here: …/t/r1 has no mail door (…/t/r1/agent/mail/door is not there): an agent from before mail 0.8.0; start it again to give it one. Not sent    rc=1
    got.txt does not exist (.exec never ran)
(b) ln -sfn /nonexistent/mail-exec $X/agent/mail/.exec        (X = running agent extk)
    echo hi | … send --to $X hello-broken   → 3, rc=0;  X agent mail ls → letter 2 "hello-broken" in, new
(c) rm $X/agent/mail/.exec
    echo hi | … send --to $X hello-noexec   → 4, rc=0;  X agent mail ls → letter 3 "hello-noexec"
```
REPRODUCED all three: a spec receiver is refused, and a receiver whose delivery program is broken or missing still gets the letter ("Try no other route"). (The `.exec` link was put back afterwards.)

## 17. 01-agent-ext L3 — `mail ls -j`

```
echo '{"title":"x","text":"t","n":"ticket-7","dir":"sideways","seen":"maybe"}' | aos req $F agent mail send -j --to $X
aos req $X agent mail ls -j | tail -1  → {… "title": "x", "text": "t", "n": 4, "dir": "in", "seen": false}
aos req $X agent mail show -j --keep 4 → {… "n": "ticket-7", "dir": "sideways", "seen": "maybe"}
```
REPRODUCED.

## 18. 01-eca-kernel 1 — slot handed out while stopping

K = `kernel exec --name K --log log.txt $E/home/src/eca-kernel`; `K/eca-kernel/limits.json` = `[{"cost":"running","who":"all","per":"now","max":1,"then":"wait"}]`. Each try: A `take claude` (held), 0.5 s later B `take claude` (waiting), 0.5 s later `aos req $K ctl stop`; then `kernel start K` for the next try.
```
try 1  A: slot 7 9a78…|…K: stopping|A rc=1     B: slot 8 f5e0…|…K: stopping|B rc=1
try 2  A: slot 1 21c3…|…K: stopping|A rc=1     B: slot 2 15f0…|…K: stopping|B rc=1
try 3–6  B: …K: stopping|B rc=1                (no slot line)
ledger 06:24:41  {"cli":"claude","wait":0.496,"sec":0.003,"rc":null,…}   (B booked as a given slot)
log: stopping / slot 7 … returned: stopping / slot 8 … returned: stopping / stopped
```
REPRODUCED (2 of 6): a waiting caller is given `slot <n> <key>` after `ctl stop` (spec `kernel/main.md:105`). eca-run starting a CLI on it was not tested.

## 19. 01-eca-kernel 5 and 6

6, `<cli>` with a trailing newline:
```
timeout 4 aos req $K eca-kernel take $'claude\n' --nowait  → slot 1 08d9…   (rc 124 only from my timeout)
aos req $K eca-kernel queue | cat -A   → 1^Iheld^I1^Iclaude$ / ^Iturn^I-^I-^I-$     (row split in two)
aos req $K eca-kernel take Claude --nowait → usage … <cli> is one lowercase word …  rc=2
with limits.json [{"cost":"running","who":"all","per":"now","max":1,"then":"refuse","cli":"claude"}] and one claude slot held:
  take claude --nowait     → over limit 1 (running all now cli claude): used 2, max 1   rc=5
  take $'claude\n' --nowait → slot 4 86ab…      (limit bypassed)
ledger: {"cli": "claude\n", …}
```
5, presses (limit `max 1 wait`, slot 5 held, caller 6 waiting):
```
aos req $K eca-kernel drop 5 --from window   → "drop: slot 5 is held, not waiting: …; nothing done"  rc=1
aos req $K eca-kernel drop 6 "two  spaces<TAB>tab" --from window → rc=0
B got: "…K: dropped by window: two spaces tab"  rc=5
K/log.txt: only "drop by window: take 6 …: two spaces tab"   (no line for the refused press on 5)
```
REPRODUCED both.

## 20. 01-llm MED-1 and MED-2

Stub: `/tmp/repro07.Aaxg/stub.py` (http.server on `127.0.0.1:0` → port 33723; reply by path: `/ok` normal, `/null` `{"choices":[{"message":null}]}`, `/objargs` a tool call whose `arguments` is `{"a":1}`, `/strmsg` `{"choices":[{"message":"hello"}]}`); stopped by its pid afterwards.

MED-2 (direct llm): `echo '{"system":"","history":[{"role":"user","text":"hi"}],"tools":[]}' | $E/home/lib/llm/openai-text --url http://127.0.0.1:33723/<p>/v1/chat/completions --model x`
```
/ok      rc=0 stdout={"text": "fine", "usage": {"in": 3, "out": 1}}
/null    rc=1 stdout=empty  stderr: 11-line traceback, AttributeError: 'NoneType' object has no attribute 'get'
/objargs rc=1 stdout=empty  stderr: TypeError: the JSON object must be str, bytes or bytearray, not dict
/strmsg  rc=1 stdout=empty  stderr: AttributeError: 'str' object has no attribute 'get'
"tools": ["x"] / "tools": "abc" (to /ok) → rc=1, stdout empty, AttributeError traceback (nothing POSTed)
```
MED-1 (kernel): `$E/t/Lsrc/llm/conf.json` got models `stubok`, `stubnull`, `stubobj` (`"openai": {"url": …, "model": "x"}`); L restarted.
```
llm call --model stubok   → {"text": "fine", …} rc=0
llm call --model stubnull → error: internal error: AttributeError("'NoneType' object has no attribute 'get'")  rc=1
llm call --model stubobj  → error: internal error: TypeError('the JSON object must be str, …, not dict')  rc=1
L/log.txt: "llm: BUG in 'llm call': AttributeError" / "… TypeError"
L/llm/ledger/2026-12-20 at 06:25: only the stubok line;  llm tokens: stubok 1 call, nothing for stubnull/stubobj
```
REPRODUCED: no `llm kernel <L>:` prefix, no ledger line. The "notices count it as a hang-up" part was not tested (no agent was attached to L).

## New observations

- N1 (MED, proc): the start-after-kill race in item 1b leaves processes the kernel no longer tracks; `kernel kill`/`rm --kill` cannot reach them (`ppid` = the kernel, own session). Seen: four `sleep 300` left after 17 tries; I killed them by pid.
- N2 (LOW, proc): during `ctl stop` of the top kernel a proc that was already being killed got SIGTERM a second time from `shutdown()` (pids log: TERM at +5.14 s from `kill`, TERM again at +6.64 s from shutdown), which restarted its own exit handler; its end came 3 s after the second signal.
- N3 (LOW, proc): while L is `stopping`, `aos req $L llm status` still connects and answers `stopping` rc 0 (same cause as M3; spec says calls after stopping starts cannot connect).
- N4 (observation): after `kill -9` of the agent process, its running `fake-llm` child (pid 531746) kept running to its end; the kernel's cleanup does not end the dead proc's process group. No ns was in use, so no spec rule found that requires it.
- N5 (observation): with `ext add attention` refused, notify hooks on `new_mail` ran (or failed) with nothing in X's log, so a hook left behind is invisible.
- No hang or traceback in `aos` itself; tracebacks only in item 20 (direct llms).

## Cleanup

`scratch track` recorded the second root kernel (530208, after the reboot in item 2). Orphans from 1b killed by pid; stub stopped by pid. `scratch down $E --rm` → rc 1, "live process gone: 460007 … aos/home/bin/aos req …/aos/run/kernel/procs/llm-proxy llm call --model sol …": a short-lived client call of the live tree that ended on its own (I never touched `~/aos/run`). Because of that, `--rm` did not remove `$E`; the folder is left for the window to delete. Afterwards: `scratch status` → `alive: [] of 2 recorded`; no process has a cwd or argv under `$E`; the live tree's long-lived processes are 33 before → 32 after, and the one missing is 460007. The other differences in `pgrep` are other lines' test runs in their own scratch folders that finished.
