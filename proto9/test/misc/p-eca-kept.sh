#!/usr/bin/env bash
# p-eca-kept.sh: checks what an eca's agent does with a CLI on record: status, eca close and open, agent clear and compact, how it ends.
# Boots a root of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (never a real CLI). The
# CLI "that stays" is a record made by hand over two `sleep`s (keeper and CLI), or by a stub llm that leaves one.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-kept "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"; W=$(realpath "$W")
R=$W/r
SLEEPS=
trap 'aos-shutdown "$R" >/dev/null 2>&1; for p in $SLEEPS; do kill "$p" 2>/dev/null; done' EXIT
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude. -p: answers the first message (one saying "hang": nothing for 60 s); else (a screen): waits.
import json, sys, time

if "-p" not in sys.argv:
    time.sleep(60)
    sys.exit(0)
first = json.loads(sys.stdin.readline())
if "hang" in json.dumps(first["message"]["content"]):
    time.sleep(60)
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "stub ok", "num_turns": 1,
                  "usage": {"input_tokens": 5, "output_tokens": 2}, "user_message_uuids": [first["uuid"]]}), flush=True)
sys.stdin.read()
PY
cat > "$W/record.py" <<'PY'
# record.py: record.py <X> <keeper pid> <cli pid> [<start of both>]: the record of a CLI that stays, over those processes.
import json, os, sys

X, pids = sys.argv[1], [int(a) for a in sys.argv[2:4]]


def start(pid):
    if len(sys.argv) > 4:
        return sys.argv[4]
    with open("/proc/%d/stat" % pid) as fh:
        return fh.read().rsplit(")", 1)[1].split()[19]


d = os.path.join(X, "eca", "interject")
os.makedirs(d, exist_ok=True)
with open(os.path.join(d, ".cli.tmp"), "w") as fh:
    json.dump({"keeper": [pids[0], start(pids[0])], "cli": [pids[1], start(pids[1])], "agent": None}, fh)
os.replace(os.path.join(d, ".cli.tmp"), os.path.join(d, "cli"))
PY
cat > "$W/leave" <<PY
#!/usr/bin/env python3
# stub llm: leaves a record over two sleeps that are no longer below it; a round saying "hang" then waits 60 s.
import json, os, subprocess, sys, time

req = json.load(sys.stdin)
pids = [subprocess.run(["sh", "-c", "setsid sleep 60 </dev/null >/dev/null 2>&1 & echo \$!"], capture_output=True,
                       text=True).stdout.strip() for _ in range(2)]
with open("$W/left", "w") as fh:
    fh.write(" ".join(pids))
time.sleep(0.2)
subprocess.run([sys.executable, "$W/record.py", os.environ["AOS_AGENT_SELF"]] + pids, check=True)
if "hang" in json.dumps(req.get("round")):
    time.sleep(60)
print(json.dumps({"text": "left one"}))
PY
printf '#!/bin/sh\ncat >> "%s/events"\necho >> "%s/events"\n' "$W" "$W" > "$W/rec"
chmod +x "$W/stub/claude" "$W/leave" "$W/rec"
export PATH="$W/stub:$PATH"
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
die() { echo "FAIL $1"; echo "$2" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
start() {   # start LOG: an eca -> P, its folder; N, its name
  local i
  N=$(aos req "$R" kernel exec --log "$1" "$H/src/eca-claude" 2>&1) || die exec "$N"
  P=$R/kernel/procs/$N
  for i in $(seq 100); do A status >/dev/null && break; sleep 0.1; done
  # its start ends a CLI on record (after it has said its process): a record made before that would be taken for a leftover
  for i in $(seq 100); do [ -e "$P/eca/agent-proc.json" ] && break; sleep 0.1; done
  sleep 0.5
}
A() { aos req "$P" agent "$@" </dev/null 2>&1; }
E() { aos req "$P" eca "$@" </dev/null 2>&1; echo "rc=$?"; }
one() { tr '\n' ' '; }
alive() { [ -n "$1" ] && [ -e "/proc/$1/stat" ] && ! grep -q '^State:[[:space:]]*Z' "/proc/$1/status" 2>/dev/null; }
gone_within() {   # gone_within SECONDS PID...: yes when none of them is alive by then, else the ones left
  local n=$(($1 * 10)) i p left; shift
  for i in $(seq "$n"); do
    left=; for p in "$@"; do alive "$p" && left="$left $p"; done
    [ -z "$left" ] && { echo yes; return; }
    sleep 0.1
  done
  echo "left:$left"
}
both_alive() { alive "$K" && alive "$C" && echo yes || echo no; }
stays() {   # stays SECONDS: a record by hand over two sleeps -> K (the keeper's), C (the CLI's)
  setsid sleep "$1" </dev/null >/dev/null 2>&1 & K=$!
  setsid sleep "$1" </dev/null >/dev/null 2>&1 & C=$!
  SLEEPS="$SLEEPS $K $C"
  sleep 0.1
  python3 "$W/record.py" "$P" "$K" "$C"
}
background() {   # background TURN TASKS-JSON: the keeper's "background" file, by hand
  printf '{"since": 1700000000, "turn": %s, "tasks": %s}' "$1" "$2" > "$P/eca/interject/.bg"
  mv "$P/eca/interject/.bg" "$P/eca/interject/background"
}
bgl() { A status | grep '^background:'; }
wait_bg() {   # wait_bg REGEX: the background: line once it matches, 4 s at most
  local i s
  for i in $(seq 40); do s=$(bgl); printf '%s' "$s" | grep -Eq -- "$1" && break; sleep 0.1; done
  echo "$s"
}
wait_nobg() {
  local i
  for i in $(seq 40); do [ -z "$(bgl)" ] && { echo none; return; }; sleep 0.1; done
  bgl
}
logged() { grep -h -- "$1" "$P"/*.log 2>/dev/null | tail -1; }
folder() { ls -d "$P/eca/interject" 2>/dev/null || echo none; }
STAMP='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'
T='[{"type": "local_bash", "what": "make all"}]'

start eca.log
chk agent-said '"agent": \['"[0-9]+"', ".*"\], "limit": [0-9]+' "$(cat "$P/eca/agent-proc.json" 2>&1)"
chk ask 'stub ok' "$(A ask -t 30 first)"
chk nothing-stays '^idle none$' "$(A status | head -1) $(bgl || echo none)"
chk close-nothing '^no screen open rc=0 $' "$(E close | one)"

# eca close
stays 60
got=$(E close | one)
chk close-ends '^closed the CLI that stayed .*conversation is kept rc=0 $' "$got"
chk close-gone '^yes$' "$(gone_within 1 "$K" "$C")"
chk close-folder '^none$' "$(folder)"
chk close-logged 'the CLI on record was ended \(closed by eca close\); it ran: nothing listed' "$(logged 'CLI on record')"

# agent clear is refused, and status says it, in both forms, until it is gone
stays 60
background false "$T"
n0=$(A history ls -a | wc -l)
got=$(aos req "$P" agent clear </dev/null 2>&1; echo "rc=$?")
chk clear-refused "^error: cannot clear: a CLI stays since 2023-11-14T22:13:20Z, .*1 \\(local_bash make all\\).*eca close.* rc=1 \$" "$(echo "$got" | one)"
chk clear-nothing-changed "^$n0\$" "$(A history ls -a | wc -l)"
chk line-jobs '^background: only background work left since 2023-11-14T22:13:20Z: 1 \(local_bash make all\)$' "$(bgl)"
chk line-under-idle '^idle background:' "$(A status | head -2 | cut -d' ' -f1 | one)"
background true '[]'
chk line-own-turn "^background: a turn of the CLI's own since 2023-11-14T22:13:20Z\$" "$(wait_bg 'own since')"
background true "$T"
chk line-own-turn-jobs "^background: a turn of the CLI's own since $STAMP: 1 \\(local_bash make all\\)\$" "$(wait_bg 'own since .*make')"
kill "$K" "$C"
chk line-gone-with-it '^none$' "$(wait_nobg)"
chk folder-gone-with-it '^none$' "$(folder)"
chk clear-after 'rc=0' "$(aos req "$P" agent clear </dev/null 2>&1; echo "rc=$?")"

# agent compact is refused: nothing held, nothing started, no compact_failed
A ext add compact >/dev/null
A hook compact_failed add --name rec-cf "$W/rec" >/dev/null
A hook status add --name rec-st "$W/rec" >/dev/null
chk compact-ready 'stub ok' "$(A ask -t 30 one; A ask -t 30 two)"
sleep 0.5; rm -f "$W/events"
stays 60
got=$(aos req "$P" agent compact </dev/null 2>&1; echo "rc=$?")
chk compact-refused "^error: cannot compact: a CLI stays since $STAMP, .*eca close.* rc=1 \$" "$(echo "$got" | one)"
sleep 1
chk compact-no-event '^none$' "$(cat "$W/events" 2>/dev/null | grep . || echo none)"
chk compact-kept-it '^yes$' "$(both_alive)"

# eca open: refused; --wait has a deadline; --wait opens once it is gone
got=$(E open | one)
chk open-refused "^error: eca open: a CLI stays since $STAMP, .*nothing opened.*eca close.*--wait.* rc=1 \$" "$got"
t0=$(date +%s%N)
got=$(E open --wait 2 | one)
ms=$((($(date +%s%N) - t0) / 1000000))
chk open-wait-gives-up "^error: eca open --wait: waited 2 s and a CLI still stays since $STAMP, .* rc=1 \$" "$got"
chk open-wait-deadline '^yes$' "$([ "$ms" -ge 1900 ] && [ "$ms" -lt 5000 ] && echo yes || echo "$ms ms")"
chk open-wait-kept-it '^yes$' "$(both_alive)"
kill "$K" "$C"
stays 3
t0=$(date +%s%N)
got=$(E open --wait 20 | one)
ms=$((($(date +%s%N) - t0) / 1000000))
chk open-wait-opens 'attach: .* rc=0 $' "$got"
chk open-wait-waited '^yes$' "$([ "$ms" -ge 2000 ] && [ "$ms" -lt 15000 ] && echo yes || echo "$ms ms")"
E close >/dev/null

# the agent stopping ends it
start eca2.log
stays 60
aos req "$P" ctl stop </dev/null >/dev/null 2>&1
chk stop-ends '^yes$' "$(gone_within 5 "$K" "$C")"
chk stop-logged 'ended \(the agent is stopping\)' "$(sleep 0.3; logged 'CLI on record')"

# the agent killed -9 and started again ends it
start eca3.log
stays 60
AGENT=$(sed -n 's/^{"agent": \[\([0-9]*\),.*/\1/p' "$P/eca/agent-proc.json")
kill -9 "${AGENT:-999999999}"
sleep 1
chk killed-agent-left-it '^yes$' "$(both_alive)"
aos req "$R" kernel start "$N" >/dev/null 2>&1
chk restart-ends '^yes$' "$(gone_within 8 "$K" "$C")"
chk restart-logged 'ended \(left by an earlier run of this agent\)' "$(sleep 0.3; logged 'CLI on record')"

# a record of a dead pid, and one whose pid now is another process: ignored, removed, nothing killed
start eca4.log
mkdir -p "$P/eca/interject"
python3 "$W/record.py" "$P" 999999999 999999998 1
chk dead-ignored '^no screen open rc=0 $' "$(E close | one)"
chk dead-removed '^none$' "$(folder)"
stays 60
python3 "$W/record.py" "$P" "$K" "$C" 1
chk other-ignored '^no screen open rc=0 $' "$(E close | one)"
chk other-removed '^none$' "$(folder)"
chk other-not-killed '^yes$' "$(both_alive)"
python3 "$W/record.py" "$P" "$K" "$C" 1
chk other-clear-ok 'rc=0' "$(aos req "$P" agent clear </dev/null 2>&1; echo "rc=$?")"
python3 "$W/record.py" "$P" "$K" "$C" 1
aos req "$P" ctl stop </dev/null >/dev/null 2>&1
sleep 1
chk other-not-killed-at-stop '^yes$' "$(both_alive)"
kill "$K" "$C"

# a call that leaves one: status says so with no request asking; a round cancelled or out of time ends it
start eca5.log
A llm set "$W/leave" >/dev/null
chk leave-answer 'left one' "$(A ask -t 30 go)"
read -r K C < "$W/left"; SLEEPS="$SLEEPS $K $C"
chk after-call-line "^background: a CLI stays since $STAMP\$" "$(wait_bg 'stays')"
chk after-call-idle '^idle$' "$(A status | head -1)"
E close >/dev/null
rm -f "$W/left"
aos req "$P" agent ask -t 40 hang </dev/null > "$W/ans" 2>&1 & ASK=$!
for i in $(seq 100); do [ -e "$W/left" ] && break; sleep 0.1; done
sleep 1
read -r K C < "$W/left"; SLEEPS="$SLEEPS $K $C"
chk busy-close-refused '^error: eca close: it is answering .* rc=1 $' "$(E close | one)"
chk in-call-no-line '^none$' "$(bgl || echo none)"
A ctl cancel >/dev/null
chk cancel-ends '^yes$' "$(gone_within 5 "$K" "$C")"
chk cancel-logged 'ended \(round m[0-9]+ cancelled\)' "$(sleep 0.3; logged 'CLI on record')"
wait $ASK
A llm timeout 3 >/dev/null
rm -f "$W/left"
aos req "$P" agent ask -t 40 hang </dev/null > "$W/ans" 2>&1 & ASK=$!
for i in $(seq 100); do [ -e "$W/left" ] && break; sleep 0.1; done
read -r K C < "$W/left"; SLEEPS="$SLEEPS $K $C"
chk limit-ends '^yes$' "$(gone_within 8 "$K" "$C")"
chk limit-logged 'ended \(round m[0-9]+ .*timed out\)' "$(sleep 0.3; logged 'CLI on record')"
wait $ASK

# the keeper of a round's call gets the limit, and counts as that call for compact's "asked from inside"
start eca6.log
aos req "$P" agent ask -t 40 hang </dev/null > "$W/ans" 2>&1 & ASK=$!
for i in $(seq 100); do [ -e "$P/eca/interject/call.in" ] && break; sleep 0.1; done
chk call-has-limit '"limit": 10800' "$(cat "$P/eca/interject/call.in" 2>&1)"
A ctl cancel >/dev/null
wait $ASK
got=$(python3 - "$H/lib" "$W/inside" 2>&1 <<'PY'
import os, subprocess, sys
sys.path.insert(0, sys.argv[1] + '/base')
import aos_path  # noqa: F401
import aos_kill as K
import ecainterject as I
from agentkept import KeptMixin
from agentcompact import CompactMixin
X = sys.argv[2]
p = subprocess.Popen(['sleep', '5'])


class A(KeptMixin, CompactMixin):
    proc, llm_call, round_procs = X, {'what': 'round'}, {}
    def ext_here(s, name): return True


a = A()
print('none-without', a.inside_round(p.pid, a.kept_procs()))
I.put_record(X, K.proc_id(os.getpid()), None, None)
print('keeper', a.inside_round(p.pid, a.kept_procs()))
a.llm_call = None
print('between', a.kept_procs())
p.kill()
p.wait()
PY
)
chk inside-keeper '^none-without None keeper the model call between \{\} $' "$(echo "$got" | one)"
finish
