#!/usr/bin/env bash
# tree-agent-timer.sh: the fixture builder of the timers an agent source carries (S/agent/timer/timers.json): start, change, restart, a broken file; no object of its own, only needs.
AT_S=$W/at-src; AT_T=$AT_S/agent/timer; AT_TOUCH=$(command -v touch)
mkdir -p "$AT_T"; ln -sf "$H/lib/agent/agent-src" "$AT_S/.exec"
printf '{"ext": ["agent"]}\n' > "$AT_S/meta.json"; printf '{"ext": []}\n' > "$AT_S/agent/meta.json"
at_json() {   # at_json KEEP_NOTE WITH_TICK: write timers.json
  python3 - "$AT_T/timers.json" "$1" "$2" "$AT_TOUCH" "$W/at-hit" <<'PY'
import json, sys
p, note, tick, touch, hit = sys.argv[1:]
d = {}
if tick == '1':
    d['tick'] = {'every': '1', 'run': [touch, hit]}
d['keep'] = {'every': '1h', 'run': '/bin/true', 'note': note}
d['rel'] = {'every': '1h', 'run': 'noop'}
if tick == '1':
    d['bad'] = {'every': '1h'}
else:
    d['new'] = {'every': '2h', 'run': ['/bin/true']}
open(p, 'w').write(json.dumps(d))
PY
}
at_json one 1
AT_ID=$(aos req "$R" kernel exec "$AT_S"); AT_X=$R/kernel/procs/$AT_ID
waitfor 10 aos req "$AT_X" agent status
waitfor 20 aos req "$AT_X" agent timer ls
at_ls() { aos req "$AT_X" agent timer ls -j; }
at_row() {   # at_row NAME EXPR: the row of timer NAME in ls -j satisfies the python expression EXPR over r
  at_ls | python3 -c 'import json,sys
for l in sys.stdin:
    r = json.loads(l)
    if r["name"] == sys.argv[1]:
        sys.exit(0 if eval(sys.argv[2]) else 1)
sys.exit(1)' "$1" "$2"
}
at_next() { at_ls | python3 -c 'import json,sys
for l in sys.stdin:
    r = json.loads(l)
    if r["name"] == "keep":
        print(r["next"])'; }
at_restart() {
  aos req "$AT_X" ctl stop >/dev/null 2>&1
  waitfor 10 test ! -S "$AT_X/.sock"
  waitfor 10 aos req "$R" kernel start "$AT_ID" >/dev/null   # the sock goes before the proc ends: start is refused until the kernel has it stopped
  waitfor 10 aos req "$AT_X" agent status
  waitfor 20 aos req "$AT_X" agent timer ls    # ready only once the timer proc said {"ready": true}; its warnings are in by then
}
at_warn() { aos req "$AT_X" agent status | grep -F "$1"; }
need agent-timer at_row tick 'r["source"] is True'
need agent-timer at_row keep 'r["source"] is True'
need agent-timer at_row rel 'r["source"] is True and r["target"] == "'"$AT_T"'/noop"'
need agent-timer at_warn '"bad"'
need agent-timer waitfor 4 test -e "$W/at-hit"
aos req "$AT_X" agent timer add --name mine --every 1h -- /bin/true </dev/null >/dev/null
aos req "$AT_X" agent timer add --name new --every 3h -- /bin/true </dev/null >/dev/null
AT_NEXT=$(at_next)
aos req "$AT_X" agent timer rm rel >/dev/null
at_json two 0
at_restart
need agent-timer test -n "$AT_NEXT"
need agent-timer test "$(at_next)" = "$AT_NEXT"
need agent-timer sh -c '! aos req "$1" agent timer ls | grep -q "^tick"' x "$AT_X"
need agent-timer sh -c '! aos req "$1" agent timer ls | grep -q "^rel"' x "$AT_X"      # rm of one from the source is kept
need agent-timer at_row new 'r["source"] is True and r["schedule"] == "every 2h"'
need agent-timer at_row mine 'r["source"] is False'
printf '{"keep": ' > "$AT_T/timers.json"
at_restart
need agent-timer at_row keep 'r["source"] is True'
need agent-timer sh -c '! aos req "$1" agent timer ls | grep -q "^rel"' x "$AT_X"      # rm of one from the source is kept
need agent-timer at_row new 'r["source"] is True'
need agent-timer at_warn timers.json
