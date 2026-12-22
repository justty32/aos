#!/usr/bin/env bash
# compact-hold.sh: harness compact-hold: compact holds the agent by itself, apart from ctl pause ("compact pauses first" in aos-spec/agent/compact):
# a resume or a pause during compact, a request from inside the agent's own round refused at once (tool, blocking hook, the llm call; not a notify hook),
# the time limit before the model call (a stop between steps, before_llm hooks), one compact at a time, a caller that left, ctl stop in each phase,
# status; and wca's three warnings and wcllmtext.cut (python level). Boots a root of its own at <work>/r; the fake llm only (a wrapper holds a call on a file).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init compact-hold "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'for f in "$W"/*.started; do : > "${f%.started}.go"; done; aos-shutdown "$R" >/dev/null 2>&1' EXIT      # free what is still held, then shut down
exec </dev/null      # a request that reads its stdin (compact with no words does) must not wait on ours
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
nochk() {   # nochk NAME UNWANTED-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then fail=$((fail+1)); echo "FAIL $1"; printf '  unwanted /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  else pass=$((pass+1)); echo "PASS $1"; fi
}
# barriers are files: X.started (said by the one held), X.go (said by us); waits are polls of a file with an upper bound, never a sleep as a guard
waitfile() { local i; for i in $(seq 400); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }      # up to 40 s
waitst() { local i; for i in $(seq 400); do grep -Eq "$2" "$1/agent/status" 2>/dev/null && return 0; sleep 0.1; done; return 1; }
waitgrep() { local i; for i in $(seq 400); do grep -Eq "$2" "$1" 2>/dev/null && return 0; sleep 0.1; done; return 1; }
go() { : > "$W/$1.go"; }
TS='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z'
AOSBIN=$(command -v aos)
FAKE=$H/lib/llm/fake-llm
printf '{"aos": "%s", "fake": "%s"}\n' "$AOSBIN" "$FAKE" > "$W/env.json"

# the wrapper llm: logs the call (calls.txt: "<history length> S|R", S = compact's summary, R = a round's call); a user text with "hold NAME" holds
# the call (first time) until NAME.go; "selfcompact" asks compact from inside the llm call (R4); then the fake llm answers
cat > "$W/wllm" <<'PY'
#!/usr/bin/env python3
import json, os, re, subprocess, sys, time
W = os.path.dirname(os.path.realpath(__file__))
conf = json.load(open(W + '/env.json'))
raw = sys.stdin.buffer.read()
hist = (json.loads(raw).get('history') or [])
last = hist[-1].get('text', '') if hist and hist[-1].get('role') == 'user' else ''
with open(W + '/calls.txt', 'a') as fh:
    fh.write('%d %s\n' % (len(hist), 'S' if last.startswith('Write a summary') else 'R'))
m = re.search(r'\bhold (\w+)', last)
if m and not os.path.exists('%s/%s.started' % (W, m.group(1))):
    open('%s/%s.started' % (W, m.group(1)), 'w').close()
    end = time.time() + 120
    while not os.path.exists('%s/%s.go' % (W, m.group(1))) and time.time() < end:
        time.sleep(0.05)
if 'selfcompact' in last and not os.path.exists(W + '/llmself.out'):
    r = subprocess.run([conf['aos'], 'req', os.environ['AOS_AGENT_SELF'], 'agent', 'compact', '-k', '0'], capture_output=True, text=True, timeout=120)
    open(W + '/llmself.out', 'w').write('%d\n%s' % (r.returncode, r.stdout))
p = subprocess.run([conf['fake']] + sys.argv[1:], input=raw, capture_output=True)
sys.stdout.buffer.write(p.stdout)
sys.exit(p.returncode)
PY
# the tool: mode hold (touch NAME.started, wait for NAME.go), nop, compact (ask compact from inside the tool; the answer into NAME.out)
cat > "$W/ttool" <<'PY'
#!/usr/bin/env python3
import json, os, subprocess, sys, time
W = os.path.dirname(os.path.realpath(__file__))
if sys.argv[1:] == ['tooldef']:
    print(json.dumps({'name': 'ttool', 'description': 'test tool: hold on a file, do nothing, or ask compact from inside',
                      'inputSchema': {'type': 'object', 'properties': {'name': {'type': 'string'}, 'mode': {'type': 'string'}}, 'additionalProperties': False}}))
    sys.exit(0)
a = json.load(sys.stdin)
name, mode = a.get('name', 'x'), a.get('mode', 'hold')
if mode == 'compact':
    conf = json.load(open(W + '/env.json'))
    r = subprocess.run([conf['aos'], 'req', os.environ['AOS_AGENT_SELF'], 'agent', 'compact', '-k', '0'], capture_output=True, text=True, timeout=120)
    open('%s/%s.out' % (W, name), 'w').write('%d\n%s' % (r.returncode, r.stdout))
    print('tool saw rc=%d' % r.returncode)
elif mode == 'hold':
    open('%s/%s.started' % (W, name), 'w').close()
    end = time.time() + 120
    while not os.path.exists('%s/%s.go' % (W, name)) and time.time() < end:
        time.sleep(0.05)
    print('held %s' % name)
else:
    print('nop %s' % name)
PY
# hooks: hbar (a barrier on the event named in AOS_HOOK_EVENT, only while arm-<event> is there; once), hself <out> (ask compact from inside the hook;
# the answer into <out>.out, once), rec (appends the event it got to ev-<event>.txt)
cat > "$W/hbar" <<'PY'
#!/usr/bin/env python3
import os, sys, time
W = os.path.dirname(os.path.realpath(__file__))
ev = os.environ.get('AOS_HOOK_EVENT', '')
sys.stdin.read()
if os.path.exists('%s/arm-%s' % (W, ev)) and not os.path.exists('%s/h-%s.started' % (W, ev)):
    open('%s/h-%s.started' % (W, ev), 'w').close()
    end = time.time() + 120
    while not os.path.exists('%s/h-%s.go' % (W, ev)) and time.time() < end:
        time.sleep(0.05)
PY
cat > "$W/hself" <<'PY'
#!/usr/bin/env python3
import json, os, subprocess, sys
W = os.path.dirname(os.path.realpath(__file__))
sys.stdin.read()
out = W + '/' + sys.argv[1] + '.out'
if not os.path.exists(out):
    conf = json.load(open(W + '/env.json'))
    r = subprocess.run([conf['aos'], 'req', sys.argv[2], 'agent', 'compact', '-k', '0'], capture_output=True, text=True, timeout=120)
    open(out, 'w').write('%d\n%s' % (r.returncode, r.stdout))
PY
cat > "$W/rec" <<'PY'
#!/bin/sh
cat >> "$(dirname "$0")/ev-$AOS_HOOK_EVENT.txt"; echo >> "$(dirname "$0")/ev-$AOS_HOOK_EVENT.txt"
PY
chmod +x "$W/wllm" "$W/ttool" "$W/hbar" "$W/hself" "$W/rec"

out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
up() {   # up NAME: an agent from the shipped source with the wrapper llm, the test tool, and hooks that record compacted / compact_failed; sets X
  X=$R/kernel/procs/$1
  aos req "$R" kernel exec --name "$1" --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die "exec-$1" "kernel exec $1 failed"
  local i; for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$X" agent llm set "$W/wllm" --model fake >/dev/null 2>&1
  aos req "$X" agent tools add --name ttool "$W/ttool" >/dev/null 2>&1 || die "tools-$1" "tools add"
  aos req "$X" agent hook compact_failed add --name rec-cf "$W/rec" >/dev/null 2>&1
  aos req "$X" agent hook compacted add --name rec-ok "$W/rec" >/dev/null 2>&1
}
ask() { aos req "$X" agent ask -t 30 "$1" 2>&1; }      # ask TEXT: the answer
hist() { aos req "$X" agent history ls -a 2>&1; }
ncomp() { grep -c 'compact (compacted' "$X/log.txt" 2>/dev/null; }      # the compacts that went through: one X/log line each, written before the reply
line1() { head -1 "$X/agent/status"; }
bgc() {   # bgc NAME [words]: compact -k 0 in the background; NAME.out, NAME.rc
  ( aos req "$X" agent compact -k 0 "${@:2}" > "$W/$1.out" 2>&1; echo $? > "$W/$1.rc" ) &
}
rc_of() { waitfile "$W/$1.rc"; cat "$W/$1.rc" 2>/dev/null; }

# ===== agent a1: resume, pause, one at a time, a caller that left =====
up a1
for t in 'hello 1' 'hello 2' 'hello 3'; do ask "$t" >/dev/null; done
chk seed-calls '^3$' "$(grep -c R "$W/calls.txt")"

# (1, 5, 6) compact held at the model call: status, a second caller, resume (R1), say; no second model call until it is done
bgc c1 'hold sum1'
waitfile "$W/sum1.started" || die sum1-started "the summary call never started"
chk c1-line1-paused '^paused$' "$(line1)"
chk c1-status-model "^compacting: model call since $TS, asked $TS, gives up at $TS\$" "$(sed -n 2p "$X/agent/status")"
chk c1-second-refused '^1$' "$(aos req "$X" agent compact -k 0 >/dev/null 2>&1; echo $?)"
chk c1-second-text 'compact refused: one is running already \(model call for [0-9.]+ s, asked [0-9.]+ s ago\); it finishes by itself' "$(aos req "$X" agent compact -k 0 2>&1)"
M1=$(aos req "$X" agent say 'hello again') || die say-1 "$M1"
res=$(aos req "$X" agent ctl resume 2>&1; echo "rc=$?")
chk c1-resume-reply '^rc=0$' "$res"
# an observation window, not a guard: the broken way starts the round within milliseconds
for i in $(seq 15); do sleep 0.1; done
chk c1-no-second-call '^4$' "$(wc -l < "$W/calls.txt" | tr -d ' ')"
chk c1-still-paused '^paused$' "$(line1)"
go sum1
chk c1-rc '^0$' "$(rc_of c1)"
chk c1-text '^compacted 6 entries into 1, kept 0$' "$(cat "$W/c1.out")"
chk c1-answered 'echo: .*hello again' "$(timeout 30 aos req "$X" agent listen "$M1" 2>&1)"
chk c1-order '^R R R S R$' "$(awk '{print $2}' "$W/calls.txt" | tr '\n' ' ' | sed 's/ $//')"
nochk c1-status-gone '^compacting' "$(cat "$X/agent/status")"
chk c1-event '"replaced": 6' "$(cat "$W/ev-compacted.txt" 2>/dev/null)"
ask 'hello 4' >/dev/null

# (2) ctl pause during compact: returns 0, stays paused after; paused before: stays paused
bgc c2 'hold sum2'
waitfile "$W/sum2.started" || die sum2-started "no summary call"
chk c2-pause-rc '^rc=0$' "$(timeout 20 aos req "$X" agent ctl pause 2>&1; echo "rc=$?")"
go sum2
chk c2-rc '^0$' "$(rc_of c2)"
chk c2-compacted '^compacted' "$(cat "$W/c2.out")"
chk c2-stays-paused '^paused$' "$(line1)"
chk c2-resume-rc '^0$' "$(aos req "$X" agent ctl resume >/dev/null 2>&1; echo $?)"
chk c2-resumed '^idle$' "$(line1)"
aos req "$X" agent ctl pause >/dev/null 2>&1
for t in 'entry a' 'entry b' 'entry c'; do printf '%s\n' "$t" | aos req "$X" agent history append >/dev/null 2>&1; done
chk c2b-compact '^compacted' "$(timeout 60 aos req "$X" agent compact -k 0 2>&1)"
chk c2b-paused-before-stays '^paused$' "$(line1)"
aos req "$X" agent ctl resume >/dev/null 2>&1

# (7) the caller leaves during the model call: compact goes on, the result is in the history and X/log
before=$(ncomp)
for t in 'hello 5' 'hello 6'; do ask "$t" >/dev/null; done
aos req "$X" agent compact -k 0 'hold sum7' >/dev/null 2>&1 & cpid=$!
waitfile "$W/sum7.started" || die sum7-started "no summary call"
kill "$cpid" 2>/dev/null; wait "$cpid" 2>/dev/null
go sum7
for i in $(seq 400); do [ "$(ncomp)" -gt "$before" ] && break; sleep 0.1; done      # the result line is the end of it
chk c7-in-log 'compact \(compacted, [0-9.]+ s\): compacted [0-9]+ entries into 1' "$(grep 'compact (' "$X/log.txt" | tail -1)"
chk c7-one-more-compact '^1$' "$(( $(ncomp) - before ))"
chk c7-summary-in-history 'summary of' "$(hist)"
chk c7-idle '^idle$' "$(line1)"

# ===== a request from inside the round (3, R4): refused at once =====
n0=$(ncomp)
chk c3-tool-ask 'tool results: tool saw rc=1' "$(ask 'use ttool {"name":"s1","mode":"compact"}')"
chk c3-tool-text "^1\$" "$(head -1 "$W/s1.out")"
chk c3-tool-refused "compact refused: this request comes from inside this agent's running round \(tool ttool\), and compact can start only when that step is over" "$(cat "$W/s1.out")"
chk c3-tool-no-compact "^$n0\$" "$(ncomp)"
aos req "$X" agent hook before_tool add -b --name hselfb -- "$W/hself" hselfb "$X" >/dev/null 2>&1
chk c3-hook-ask 'tool results: nop s2' "$(ask 'use ttool {"name":"s2","mode":"nop"}')"
aos req "$X" agent hook before_tool rm hselfb >/dev/null 2>&1
chk c3-hook-refused "^1\$" "$(head -1 "$W/hselfb.out")"
chk c3-hook-text "running round \(hook hselfb\)" "$(cat "$W/hselfb.out")"
chk c3-hook-no-compact "^$n0\$" "$(ncomp)"
chk c11-llm-ask 'echo: selfcompact' "$(ask 'selfcompact now')"
chk c11-llm-refused "^1\$" "$(head -1 "$W/llmself.out")"
chk c11-llm-text "running round \(the model call\)" "$(cat "$W/llmself.out")"
chk c11-llm-no-compact "^$n0\$" "$(ncomp)"
# a notify hook is not the round: compact_auto stays possible
aos req "$X" agent hook tool add --name hselfn -- "$W/hself" hselfn "$X" >/dev/null 2>&1
chk c3-notify-ask 'tool results: nop s3' "$(ask 'use ttool {"name":"s3","mode":"nop"}')"
waitfile "$W/hselfn.out" || true
aos req "$X" agent hook tool rm hselfn >/dev/null 2>&1
chk c3-notify-not-refused '^0$' "$(head -1 "$W/hselfn.out")"
chk c3-notify-compacted 'compacted [0-9]+ entries' "$(cat "$W/hselfn.out")"
chk c3-notify-summary "^$((n0 + 1))\$" "$(ncomp)"
chk c3-idle '^idle$' "$(line1)"

# ===== (4, 5) the time limit before the model call =====
aos req "$X" agent llm timeout 3 >/dev/null 2>&1
# 4a: a tool holds the round; compact never gets its stop
( aos req "$X" agent ask -t 60 'use ttool {"name":"b1","mode":"hold"}' > "$W/b1.ask" 2>&1 ) &
bpid=$!
waitfile "$W/b1.started" || die b1-started "the tool never started"
h0=$(hist)
bgc c4a
waitst "$X" '^compacting: waiting for a stop between steps since ' || echo "(no stop-wait status)"
snap=$(cat "$X/agent/status")
chk c4a-round '^round: [^ ]+ tool [^ ]+ since '"$TS"' step [0-9]+' "$(printf '%s\n' "$snap" | sed -n 2p)"
chk c4a-status "^compacting: waiting for a stop between steps since $TS, asked $TS, gives up at $TS\$" "$(printf '%s\n' "$snap" | sed -n 3p)"
chk c4a-line1-busy '^busy$' "$(printf '%s\n' "$snap" | head -1)"
chk c4a-rc '^1$' "$(rc_of c4a)"
chk c4a-text '^error: compact failed: timed out after 3 s before the model call, while waiting for a stop between steps \(stop [0-9.]+ s\); history is unchanged\.' "$(cat "$W/c4a.out")"
if [ "$h0" = "$(hist)" ]; then pass=$((pass+1)); echo "PASS c4a-history-identical"; else fail=$((fail+1)); echo "FAIL c4a-history-identical"; fi
nochk c4a-status-gone '^compacting' "$(cat "$X/agent/status")"
chk c4a-event 'timed out after 3 s before the model call' "$(cat "$W/ev-compact_failed.txt" 2>/dev/null)"
chk c4a-still-busy '^busy$' "$(line1)"
go b1
wait "$bpid"
chk c4a-round-ran 'tool results: held b1' "$(cat "$W/b1.ask")"
chk c4a-next-round 'echo: hello after 4a' "$(ask 'hello after 4a')"
# 4a, paused before: still paused afterwards
( aos req "$X" agent ask -t 60 'use ttool {"name":"b2","mode":"hold"}' > "$W/b2.ask" 2>&1 ) &
bpid=$!
waitfile "$W/b2.started" || die b2-started "the tool never started"
chk c4p-pause-3 '^3$' "$(aos req "$X" agent ctl pause -t 0.5 >/dev/null 2>&1; echo $?)"
rm -f "$W/c4p.rc"; bgc c4p
chk c4p-rc '^1$' "$(rc_of c4p)"
chk c4p-text 'timed out after 3 s before the model call, while waiting for a stop between steps' "$(cat "$W/c4p.out")"
go b2
waitst "$X" '^paused$' || true
chk c4p-stays-paused '^paused$' "$(line1)"
aos req "$X" agent ctl resume >/dev/null 2>&1
wait "$bpid"
chk c4p-round-ran 'tool results: held b2' "$(cat "$W/b2.ask")"
# 4b: a blocking before_llm hook holds compact (R6: the limit 5 s, the phase is matched, not the seconds)
aos req "$X" agent llm timeout 5 >/dev/null 2>&1
rm -f "$W/ev-compact_failed.txt"
aos req "$X" agent hook before_llm add -b --name hbar "$W/hbar" >/dev/null 2>&1
: > "$W/arm-before_llm"
h0=$(hist)
rm -f "$W/c4b.rc"; bgc c4b
waitfile "$W/h-before_llm.started" || die hook-started "the hook never started"
snap=$(cat "$X/agent/status")
chk c4b-status "^compacting: before_llm hooks since $TS, asked $TS, gives up at $TS\$" "$(printf '%s\n' "$snap" | sed -n 2p)"
chk c4b-line1-paused '^paused$' "$(printf '%s\n' "$snap" | head -1)"
chk c4b-rc '^1$' "$(rc_of c4b)"
chk c4b-text '^error: compact failed: timed out after 5 s before the model call, while running before_llm hooks \(stop [0-9.]+ s, hooks [0-9.]+ s\); history is unchanged$' "$(cat "$W/c4b.out")"
if [ "$h0" = "$(hist)" ]; then pass=$((pass+1)); echo "PASS c4b-history-identical"; else fail=$((fail+1)); echo "FAIL c4b-history-identical"; fi
nochk c4b-status-gone '^compacting' "$(cat "$X/agent/status")"
waitgrep "$W/ev-compact_failed.txt" 'while running before_llm hooks' || true
chk c4b-event 'while running before_llm hooks' "$(cat "$W/ev-compact_failed.txt" 2>/dev/null)"
nochk c4b-no-hook-warning 'hook|blocked' "$(grep -i '^warning' "$X/agent/status")"
rm -f "$W/arm-before_llm"
aos req "$X" agent hook before_llm rm hbar >/dev/null 2>&1
chk c4b-next-round 'echo: hello after 4b' "$(ask 'hello after 4b')"
chk c4b-idle '^idle$' "$(line1)"
aos req "$X" agent llm timeout default >/dev/null 2>&1

# ===== (9) ctl stop in each phase before the model call: abandoned, no compact_failed =====
stop_in() {   # stop_in NAME PHASE: a second agent; compact held in PHASE; ctl stop; compact says "agent stopped"; no compact_failed
  local n=$1 ph=$2
  up "$n"
  ask 'hello 1' >/dev/null; ask 'hello 2' >/dev/null
  rm -f "$W/ev-compact_failed.txt"
  case $ph in
    stop) ( aos req "$X" agent ask -t 60 "use ttool {\"name\":\"st-$n\",\"mode\":\"hold\"}" >/dev/null 2>&1 ) & ;;
    hooks) aos req "$X" agent hook before_llm add -b --name hbar "$W/hbar" >/dev/null 2>&1; : > "$W/arm-before_llm"; rm -f "$W/h-before_llm.started" "$W/h-before_llm.go" ;;
  esac
  [ "$ph" = stop ] && { waitfile "$W/st-$n.started" || die "$n-started" "tool never started"; }
  bgc "$n"
  if [ "$ph" = hooks ]; then waitfile "$W/h-before_llm.started" || die "$n-hook" "hook never started"
  else waitst "$X" '^compacting: waiting for a stop' || echo "(no stop-wait status)"; fi
  aos req "$X" ctl stop >/dev/null 2>&1
  chk "c9-$ph-rc" '^1$' "$(rc_of "$n")"
  chk "c9-$ph-text" '^error: agent stopped$' "$(cat "$W/$n.out")"
  rm -f "$W/arm-before_llm"
}
stop_in a2 stop
nochk c9-stop-no-event 'reason' "$(cat "$W/ev-compact_failed.txt" 2>/dev/null)"
stop_in a3 hooks
nochk c9-hooks-no-event 'reason' "$(cat "$W/ev-compact_failed.txt" 2>/dev/null)"

# ===== (8, 10) python level: wca's three warnings, wcllmtext.cut =====
cat > "$W/py-check.py" <<'PY'
import os, random, sys, threading, time
H = sys.argv[1]
sys.path.insert(0, os.path.join(H, 'lib', 'base'))
import aos_path      # puts the module folders on sys.path
import agentwca
import agentcompact
import agentecacall
import wcllmtext as T
res = []


class Stub:
    stopping = False

    def __init__(self, kind, text):
        self.kind, self.text, self.warnings, self.ctls, self.history = kind, text, [], [], [{'text': 'S' * 7}]
        self.cv = threading.RLock()

    def has_ext(self, n):
        return True

    def compact_run(self, keep, note, caller=None, who=False):
        return {'compacted': 0, 'nothing': 0}.get(self.kind, 1), self.text, self.kind

    def warn(self, m):
        self.warnings.append(m)

    def ctl(self, what, timeout=None, mid=None):
        self.ctls.append((what, mid))
        return 0, ''


def run(kind, text, stopping=False):
    s = Stub(kind, text)
    s.stopping = stopping
    agentwca.WcaMixin.wca_compact_retry(s, ['m1'])
    return s


s = run('compacted', 'compacted 6 entries into 1, kept 0')
res.append(('wca-compacted', s.warnings == ['wca: a turn was over the page limit and was compacted (forced)'] and s.ctls == [('retry', 'm1')], s.warnings))
s = run('nothing', 'nothing to compact')
res.append(('wca-nothing', s.warnings == ['wca: a turn was over the page limit and there was nothing to compact'] and s.ctls == [('retry', 'm1')], s.warnings))
s = run('failed', 'compact failed: the summary is empty (the history is as it was)')
res.append(('wca-failed', s.warnings == ['wca: a turn was over the page limit and forced compacting failed: compact failed: the summary is empty (the history is as it was)']
            and s.ctls == [('retry', 'm1')], s.warnings))
s = run('refused', 'compact refused: one is running already (model call for 3 s, asked 4 s ago); it finishes')
res.append(('wca-refused', len(s.warnings) == 1 and 'forced compacting failed: compact refused' in s.warnings[0], s.warnings))
s = run('failed', 'x', stopping=True)
res.append(('wca-stopping-silent', s.warnings == [] and s.ctls == [], s.warnings))

# who is the round's: the pid itself or one of its parents (the process running this check is under its shell: that pid stands for the round's tool); 0, None, gone: not
class Procs:
    def __init__(self, pid):
        self.pid = pid


class Own:
    inside_round = agentcompact.CompactMixin.inside_round

    def __init__(self, pid):
        self.round_procs = {Procs(pid): 'tool x'}


res.append(('self-by-ancestry', Own(os.getppid()).inside_round(os.getpid()) == 'tool x', ''))
res.append(('self-by-pid-itself', Own(os.getpid()).inside_round(os.getpid()) == 'tool x', ''))
res.append(('self-not-other', Own(2 ** 22 + 5).inside_round(os.getpid()) is None, ''))
res.append(('self-not-0-none-gone', all(Own(os.getppid()).inside_round(p) is None for p in (0, None, 2 ** 22 + 7, -3)), ''))


# llm_begin with until: out of time or stopping while the screen opens -> False and not marked; no until: as before
class Screen(agentecacall.CallMixin):
    def __init__(self, opening, stopping=False):
        self.cv, self.screen_opening, self.stopping = threading.Condition(threading.RLock()), opening, stopping
        self.begun = 0

    def interject_begin(self, what):
        self.begun += 1


t0 = time.monotonic()
s = Screen(True)
r1 = s.llm_begin('compact', time.monotonic() + 0.6)
res.append(('screen-until-false', r1 is False and not getattr(s, 'llm_calls', []) and s.begun == 0 and time.monotonic() - t0 < 5, (r1, time.monotonic() - t0)))
s = Screen(False, True)
res.append(('screen-stopping-false', s.llm_begin('compact', time.monotonic() + 5) is False and not getattr(s, 'llm_calls', []), ''))
s = Screen(False)
res.append(('screen-free-true', s.llm_begin('compact', time.monotonic() + 5) is True and len(s.llm_calls) == 1 and s.begun == 1, ''))
s = Screen(False)
res.append(('screen-no-until-as-before', s.llm_begin('round') is True and len(s.llm_calls) == 1, ''))

# wcllmtext.cut: the old way (a sum per k) and the new one (suffix sums) give the same answer
OLD = '''
def cut_old(req, limit, s):
    hist = req['history']
    base = chars(paste(req, hist[:s], 0)) + 2
    rest = [chars(render(m)) + 2 for m in hist]
    for k in range(1, len(hist) - s):
        marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2
        if base + marker + sum(rest[s + k:]) <= limit:
            return paste(req, hist[:s] + hist[s + k:], k, s), k, False
    k = len(hist) - 1 - s
    last = hist[-1]
    marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2 if k else 0
    mark2 = '\\n[aos: the middle of this message was cut to fit the page limit]\\n'
    hd = render({**last, 'text': ''}).rstrip('\\n')
    room = limit - base - marker - chars(hd) - 1 - chars(mark2)
    text = last.get('text', '')
    if room < 1 or not text:
        raise TooBig(f'the system text and the tools note alone are {chars(paste(req, [], 0))} chars; the page limit is {limit}')
    cutm = {**last, 'text': head_fit(text, room // 2) + mark2 + tail_fit(text, room - room // 2)}
    return paste(req, hist[:s] + [cutm], k, s), k, True
'''
exec(OLD, T.__dict__)
rnd = random.Random(7)
same = n = 0
for _ in range(300):
    hist = [{'role': rnd.choice(['user', 'assistant']), 'text': 'w' * rnd.randint(0, 300)} for _ in range(rnd.randint(1, 14))]
    req = {'system': 'sys ' * rnd.randint(0, 20), 'history': hist, 'tools': []}
    s = rnd.choice([0, 1]) if len(hist) > 1 else 0
    limit = rnd.randint(200, 2500)
    try:
        a = ('ok', T.cut_old(req, limit, s))
    except Exception as e:
        a = ('err', type(e).__name__, str(e))
    try:
        b = ('ok', T.cut(req, limit, s))
    except Exception as e:
        b = ('err', type(e).__name__, str(e))
    n += 1
    same += a == b
res.append(('cut-same', same == n and n == 300, '%d of %d equal' % (same, n)))
for name, ok, info in res:
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + str(info)))
PY
python3 -I "$W/py-check.py" "$H" > "$W/py-check.out" 2>&1; prc=$?
while IFS= read -r line; do
  case $line in
    PASS*) pass=$((pass+1)); echo "$line";;
    FAIL*) fail=$((fail+1)); echo "$line";;
    *) echo "  | $line";;
  esac
done < "$W/py-check.out"
chk py-check-exit '^0$' "$prc"      # a crash of the python part is a failure too
finish
