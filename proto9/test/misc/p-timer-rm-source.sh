#!/usr/bin/env bash
# p-timer-rm-source.sh: rm of a timer from the source is kept over restarts, until add of that name or the file drops it.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init timer-rm-source "$1" "$2"
rm -rf "$W"; mkdir -p "$W/agent/timer" "$W/x"
D=$H/lib/agent/timer
F=$W/agent/timer/timers.json
file() { echo "$1" >"$F"; }
# one start of the timer proc: apply the file, then the calls given (stdin of the python)
start() { PYTHONPATH= python3 -c "
import sys, os, importlib.machinery, importlib.util
sys.path.insert(0, '$H/lib/base'); sys.path.insert(0, '$D')
import aos_path
ld=importlib.machinery.SourceFileLoader('timerproc','$D/timerproc'); sp=importlib.util.spec_from_loader('timerproc',ld)
tp=importlib.util.module_from_spec(sp); ld.exec_module(tp)
T=tp.Timers('$W/x'); T.load(); tp.apply_source(T, '$W')
for c in sys.argv[1:]:
    rc, out = T.cmd(c.split(), b'')
    print(rc, out.strip())
print('list', *sorted(T.timers))
" "$@" 2>&1 | grep -v '^20[0-9-]*T[0-9:]*Z timer: '; }
file '{"m": {"every": "1h", "run": "/bin/true"}, "k": {"every": "1h", "run": "/bin/true"}}'
t rm-says 0 1 '' eval 'start "rm m" | grep -c "stays removed at later starts.*timer add --name m"'
t stays-out 0 'list k' '' start
t again 0 1 '' eval 'start "rm m" | grep -c "^1 .*it stays removed"'
file '{"m": {"every": "2h", "run": "/bin/true"}, "k": {"every": "1h", "run": "/bin/true"}}'
t changed-def-stays-out 0 'list k' '' start
t auto-name 0 'list k t1' '' eval 'start "add --every 1h -- /bin/true" | grep list'
t add-ends 0 'list k m t1' '' eval 'start "add --name m --every 3h -- /bin/true" | grep list'
t back-is-the-file 0 1 '' eval 'start "ls" | grep -c "^m	.*every 2h"'
start "rm m" >/dev/null
rm "$F"; start >/dev/null      # the source away for one start: the rm is still known
file '{"m": {"every": "2h", "run": "/bin/true"}, "k": {"every": "1h", "run": "/bin/true"}}'
t kept-while-away 0 'list k t1' '' start
file '{"k": {"every": "1h", "run": "/bin/true"}}'
t dropped 0 'list k t1' '' start
file '{"m": {"every": "1h", "run": "/bin/true"}, "k": {"every": "1h", "run": "/bin/true"}}'
t dropped-forgotten 0 'list k m t1' '' start
finish
