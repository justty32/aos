#!/usr/bin/env bash
# p-timer-odd.sh: checks that odd times and values are refused or shown without breaking the timers, and that a call belongs to its timer, not to its name.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init timer-odd "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
D=$H/lib/agent/timer
[ -d "$D" ] || D=$(dirname "$(realpath "$H/lib/agent/timer/timerproc")")
# py CODE ARGS...: the timerproc module loaded as tp, then CODE; the timer log lines are left out
py() { local code=$1; shift; PYTHONPATH= timeout 30 python3 -c "
import sys, os, time, json, base64, threading, importlib.machinery, importlib.util
sys.path.insert(0, '$H/lib/base'); sys.path.insert(0, '$D')
import aos_path
ld=importlib.machinery.SourceFileLoader('timerproc','$D/timerproc'); sp=importlib.util.spec_from_loader('timerproc',ld)
tp=importlib.util.module_from_spec(sp); ld.exec_module(tp)
W='$W'
$code" "$@" 2>&1 | grep -v '^20[0-9-]*T[0-9:]*Z timer: ' || true; }

# 1. an odd entry of the source is left out with one warning line; the good one is applied
# src DIR KEY ENTRY: a timers.json with good and the entry KEY (both as written in the file) -> list, warnings, one line, path in it, name in it
src() { mkdir -p "$W/$1/agent/timer"
  printf '{"good": {"every": "1h", "run": "/bin/true"}, "%s": %s}\n' "$2" "$3" >"$W/$1/agent/timer/timers.json"
  py "S=W+'/$1'; T=tp.Timers(S+'/x'); os.makedirs(T.dir, exist_ok=True)
w=tp.apply_source(T, S)
print(*sorted(map(repr, T.timers)), len(w), all(len(x.splitlines())==1 for x in w), all(S+'/agent/timer/timers.json' in x for x in w), all('\"odd' in x for x in w))"; }
OK="'good' 1 True True True"
t "src-at-year-9999" 0 "$OK" "" src s1 odd '{"at": "9999-12-31T23:59", "run": "/bin/true"}'
t "src-at-year-1-daily" 0 "$OK" "" src s2 odd '{"at": "0001-01-01T00:00", "every": "1d", "run": "/bin/true"}'
t "src-every-huge" 0 "$OK" "" src s3 odd '{"every": "999999999d", "run": "/bin/true"}'
t "src-timeout-inf" 0 "$OK" "" src s4 odd '{"every": "1h", "timeout": 1e999, "run": "/bin/true"}'
t "src-stdin-surrogate" 0 "$OK" "" src s5 odd '{"every": "1h", "stdin": "\ud800", "run": "/bin/true"}'
t "src-name-newline" 0 "$OK" "" src s6 'odd\n' '{"every": "1h", "run": "/bin/true"}'

# 2. timer add: exit 2 and nothing added for what cannot be held
# add OPTS...: -> exit code, number of timers
add() { rm -rf "$W/add"; py "T=tp.Timers(W+'/add'); os.makedirs(T.dir, exist_ok=True)
rc, out = T.cmd(['add'] + sys.argv[1:] + ['--', '/bin/true'], b'')
print(rc, len(T.timers))" "$@"; }
NINES=$(printf '9%.0s' $(seq 400)); LONG=$(printf '9%.0s' $(seq 5000)); AHEAD=$(date -d '+1 year' +%Y-%m-%dT%H:%M)
t "add-every-huge" 0 "2 0" "" add --every 999999999d
t "add-every-400-digits" 0 "2 0" "" add --every "${NINES}d"
t "add-every-5000-digits" 0 "2 0" "" add --every "$LONG"
t "add-after-huge" 0 "2 0" "" add --after 999999999d
t "add-at-year-1-daily" 0 "2 0" "" add --at 0001-01-01T00:00 --every 1d
t "add-at-year-1-zone-daily" 0 "2 0" "" add --at 0001-01-01T00:00+14:00 --every 1d
t "add-at-year-9999" 0 "2 0" "" add --at 9999-12-31T23:59
t "add-at-ahead-every-huge" 0 "2 0" "" add --at "$AHEAD" --every 999999999d
t "add-timeout-nan" 0 "2 0" "" add -t nan --every 1h
t "add-timeout-inf" 0 "2 0" "" add -t inf --every 1h
t "add-timeout-1e999" 0 "2 0" "" add -t 1e999 --every 1h
t "add-name-newline" 0 "2 0" "" add --name $'n\n' --every 1h
t "add-every-newline" 0 "2 0" "" add --every $'90\n'
t "add-every-long-still" 0 "0 1" "" add --every 1000000d
t "add-at-past-daily-still" 0 "0 1" "" add --at 2020-01-01T09:00 --every 1d
t "add-timeout-half-still" 0 "0 1" "" add -t 0.5 --every 1h

# 3. a list kept from before with a time that cannot be printed, or an endless timeout
KEPT="T=tp.Timers(W+'/kept'); os.makedirs(T.dir, exist_ok=True)
base=dict(missed='once', timeout=60, target='/bin/true', argv=[], stdin='', last=None)
far=dict(base, period=86399999913600, anchor=86402000000000.0, next=86402000000000.0, sched='every 999999999d', name='far')
n=time.time()+3600
inf=dict(base, timeout=float('inf'), period=3600, anchor=n, next=n, sched='every 1h', name='inf')
open(T.path, 'w').write(json.dumps({'n': 0, 'timers': [far, inf]}))
T.load()
def strict(s):
    def no(c): raise ValueError('not JSON: '+c)
    return json.loads(s, parse_constant=no)"
t "kept-ls-far" 0 "0 -" "" py "$KEPT
rc, out = T.cmd(['ls'], b'')
print(rc, *[l.split(chr(9))[1] for l in out.splitlines() if l.startswith('far'+chr(9))])"
t "kept-ls-j-far-next" 0 '0 "next": null' "" py "$KEPT
rc, out = T.cmd(['ls', '-j'], b'')
print(rc, *['\"next\": null' for l in out.splitlines() if '\"name\": \"far\"' in l and '\"next\": null' in l])"
t "kept-ls-j-inf-timeout" 0 '0 "timeout": null' "" py "$KEPT
rc, out = T.cmd(['ls', '-j'], b'')
print(rc, *['\"timeout\": null' for l in out.splitlines() if '\"name\": \"inf\"' in l and '\"timeout\": null' in l])"
t "kept-ls-j-strict-json" 0 "0 far inf" "" py "$KEPT
rc, out = T.cmd(['ls', '-j'], b'')
print(rc, *[strict(l)['name'] for l in out.splitlines()])"
t "grid-past-the-calendar" 0 "True" "" py "import timercmds as c
after=time.time()
print(c.next_on_grid(time.time()-1, 999999999*86400, after) > after)"

# 4. the same name again while the old timer's call runs; the real clock thread
CLOCK="T=tp.Timers(W+'/'+sys.argv[1]); os.makedirs(T.dir, exist_ok=True); T.send=lambda d: None
th=threading.Thread(target=T.clock, daemon=True); th.start()
def add(every, *run):
    rc, out = T.cmd(['add', '--name', 'x', '--every', every, '--'] + list(run), b'')
    assert rc == 0, out
def poll(f):
    for i in range(100):
        if f(): return True
        time.sleep(0.05)
    return False
def end():
    T.quit.set()
    with T.cv: T.cv.notify_all()
    th.join(5)
    for c in list(T.calls): c.join(5)"
t "rm-add-exit-not-taken-over" 0 "True True -" "" py "$CLOCK
add('1s', '/bin/sh', '-c', 'sleep 3; exit 7')
a=poll(lambda: T.running)
T.cmd(['rm', 'x'], b''); add('1h', '/bin/true')
b=poll(lambda: not T.running)
print(a, b, T.cmd(['ls'], b'')[1].split(chr(9))[4]); end()" r1
t "rm-add-new-one-called" 0 "True True True" "" py "$CLOCK
add('1s', '/bin/sh', '-c', 'sleep 3; exit 7')
a=poll(lambda: T.running and T.calls)
first=T.calls[0]
T.cmd(['rm', 'x'], b''); add('1s', '/usr/bin/touch', W+'/marker')
b=poll(lambda: os.path.exists(W+'/marker'))
print(a, b, first.is_alive()); end()" r2
t "running-one-not-called-again" 0 "True 1" "" py "$CLOCK
add('1s', '/bin/sh', '-c', 'echo a >>'+W+'/n; sleep 3')
a=poll(lambda: T.running)
time.sleep(2.5)
print(a, len(open(W+'/n').readlines())); end()" r3
finish
