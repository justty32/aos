#!/usr/bin/env bash
# p-eca.sh: checks the eca kernel hands no slot while it stops, refuses a <cli> with a trailing newline, and that eca open still sees a round's call after compact's call ended.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init eca "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
aos-boot "$R" >/dev/null 2>&1 || { echo "FAIL boot"; exit 1; }
aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" >/dev/null 2>&1
K=$R/kernel/procs/eca-kernel
for i in $(seq 100); do aos req "$K" eca-kernel queue >/dev/null 2>&1 && break; sleep 0.1; done
echo '[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 1, "then": "wait"}]' > "$K/eca-kernel/limits.json"

# 1. <cli> must be exactly one allowed word: a trailing newline is a wrong call (exit 2), also in eca-run and a limit row
aos req "$K" eca-kernel take $'claude\n' --nowait >"$W/o1" 2>&1; chk cli-newline-take-rc '^2$' "$?"
chk cli-newline-no-slot '^none$' "$(grep -q '^slot' "$W/o1" && echo slot || echo none)"
aos-eca-run --eca-kernel "$K" --nowait $'claude\n' -- true >"$W/o2" 2>&1; chk cli-newline-run-rc '^(2|125)$' "$?"
chk cli-newline-queue-empty 'running 0 waiting 0' "$(aos req "$K" eca-kernel queue 2>&1 | head -1)"

# 2. while K stops, a waiting caller gets stopping (1) and no slot line (race: several rounds)
bad=0
for r in 1 2 3 4 5; do
  aos req "$K" eca-kernel take claude >"$W/h$r" 2>&1 & H1=$!
  for i in $(seq 50); do grep -q '^slot' "$W/h$r" && break; sleep 0.1; done
  aos req "$K" eca-kernel take claude >"$W/w$r" 2>&1 & W1=$!
  for i in $(seq 50); do aos req "$K" eca-kernel queue 2>&1 | head -1 | grep -q 'waiting 1' && break; sleep 0.1; done
  aos req "$K" ctl stop >/dev/null 2>&1
  wait $H1 $W1 2>/dev/null
  grep -q '^slot' "$W/w$r" && bad=$((bad+1))
  break
done
chk waiting-gets-no-slot-while-stopping '^0$' "$bad"
chk waiting-gets-stopping 'stopping' "$(cat "$W/w1")"

# 3. a round's call and compact's call overlap: after compact's ends the round's still counts for eca open
out=$(python3 - "$H/lib/agent/eca" <<'PY' 2>&1
import sys, threading
sys.path.insert(0, sys.argv[1])
from agentecacall import CallMixin
class A(CallMixin):
    stopping = False
    def __init__(s): s.cv = threading.Condition(); s.llm_call = None
    def interject_begin(s, w): pass
    def interject_end(s): pass
a = A()
a.llm_begin('round')
t = threading.Thread(target=lambda: (a.llm_begin('compact'), a.llm_end())); t.start(); t.join()
print('after-compact-end', a.screen_claim(None) is not None)
a.llm_end()
print('after-round-end', a.screen_claim(None) is None)
PY
)
chk open-refused-while-round-runs 'after-compact-end True' "$out"
chk open-ok-after-round 'after-round-end True' "$out"
finish
