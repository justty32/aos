#!/usr/bin/env bash
# p-timer.sh: checks that timer --at HH:MM and daily timers keep the wall-clock time across DST changes, and that an exception in the clock does not stop the timers.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init timer "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
D=$H/lib/agent/timer
[ -d "$D" ] || D=$(dirname "$(realpath "$H/lib/agent/timer/timerproc")")
py() { TZ=America/New_York PYTHONPATH= python3 -c "
import sys, os, time, datetime, importlib.machinery, importlib.util
sys.path.insert(0, '$H/lib/base'); sys.path.insert(0, '$D')
import aos_path
$1" 2>&1 | grep -v '^20[0-9-]*T[0-9:]*Z timer: ' || true; }
LOC="f=lambda s: datetime.datetime.strptime(s, '%Y-%m-%d %H:%M').timestamp()
g=lambda x: datetime.datetime.fromtimestamp(x).strftime('%Y-%m-%d %H:%M')"
t "at-before-spring-dst" 0 "2026-03-08 09:00" "" py "$LOC
import timerwhen; print(g(timerwhen.when('09:00', f('2026-03-07 12:00'))))"
t "at-before-fall-dst" 0 "2026-11-01 08:00" "" py "$LOC
import timerwhen; print(g(timerwhen.when('08:00', f('2026-11-01 00:30'))))"
t "at-today-later" 0 "2026-03-07 18:00" "" py "$LOC
import timerwhen; print(g(timerwhen.when('18:00', f('2026-03-07 12:00'))))"
t "daily-grid-spring" 0 "2026-03-08 09:00 2026-03-09 09:00" "" py "$LOC
import timercmds as c
a=f('2026-03-07 09:00'); n=c.next_on_grid(a, 86400, f('2026-03-07 12:00')); m=c.next_on_grid(a, 86400, n)
print(g(n), g(m))"
t "daily-grid-fall" 0 "2026-11-01 08:00 2026-11-02 08:00 2026-11-05 08:00" "" py "$LOC
import timercmds as c
a=f('2026-10-31 08:00'); n=c.next_on_grid(a, 86400, f('2026-10-31 09:00')); m=c.next_on_grid(a, 86400, n)
print(g(n), g(m), g(c.next_on_grid(a, 86400, f('2026-11-04 09:00'))))"
t "hourly-grid-unchanged" 0 "3600" "" py "import timercmds as c
print(int(c.next_on_grid(1000, 3600, 1500)-1000))"
# M2: an exception in save() (disk full) must not stop the clock: the timer still runs, and the clock thread lives
t "clock-survives-save-error" 0 "ran alive" "" py "
ld=importlib.machinery.SourceFileLoader('timerproc','$D/timerproc'); sp=importlib.util.spec_from_loader('timerproc',ld)
tp=importlib.util.module_from_spec(sp); ld.exec_module(tp)
import base64, threading
T=tp.Timers('$W/x'); os.makedirs('$W/x', exist_ok=True)
def bad(): raise OSError('disk full')
T.save=bad; T.send=lambda d: None
now=time.time()
T.timers['a']=dict(name='a', target='/usr/bin/touch', argv=['$W/marker'], stdin=base64.b64encode(b'').decode(), timeout=10, period=3600, anchor=now+0.5, next=now+0.5, missed='skip', sched='every 1h')
th=threading.Thread(target=T.clock, daemon=True); th.start()
for i in range(40):
    if os.path.exists('$W/marker'): break
    time.sleep(0.1)
time.sleep(1.5)
print('ran' if os.path.exists('$W/marker') else 'not-run', 'alive' if th.is_alive() and not T.quit.is_set() else 'dead')
T.quit.set()"
# M2: a bug inside due() (not only save) is logged and the next tick tries again
t "clock-survives-due-error" 0 "2 alive" "" py "
ld=importlib.machinery.SourceFileLoader('timerproc','$D/timerproc'); sp=importlib.util.spec_from_loader('timerproc',ld)
tp=importlib.util.module_from_spec(sp); ld.exec_module(tp)
import threading
T=tp.Timers('$W/y'); os.makedirs('$W/y', exist_ok=True)
n=[0]; orig=T.due
def due(startup=False):
    n[0]+=1
    if n[0]<3: raise ValueError('boom')
T.due=due
th=threading.Thread(target=T.clock, daemon=True); th.start()
time.sleep(0.5); T.cv.acquire(); T.cv.notify_all(); T.cv.release(); time.sleep(2.5)
print(min(n[0],2), 'alive' if th.is_alive() and not T.quit.is_set() else 'dead'); T.quit.set()"
# a timer named help is reached by rm after -- ("put it ... after --" in aos-spec/base/call-help)
t "rm-dashdash-help" 0 "0 False" "" py "
ld=importlib.machinery.SourceFileLoader('timerproc','$D/timerproc'); sp=importlib.util.spec_from_loader('timerproc',ld)
tp=importlib.util.module_from_spec(sp); ld.exec_module(tp)
T=tp.Timers('$W/z'); os.makedirs('$W/z', exist_ok=True)
T.save=lambda: None
T.timers['help']=dict(name='help', next=time.time()+999)
rc, txt = T.cmd(['rm', '--', 'help'], b'')
print(rc, 'help' in T.timers)"
# run_capture keep=: only the last keep bytes are held while the target keeps running (not stopped as maxout does); keep=None as before
t "run-capture-keep-big" 0 "0 True True True" "" py "import resource, aos_lib as L
r0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
rc, out = L.run_capture('/bin/sh', ['-c', 'yes | head -c 50000000; echo; echo last-line'], keep=65536, timeout=60)
r1=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(rc, out.endswith('last-line\\n'), len(out) <= 65536, (r1-r0) < 100000)"
t "run-capture-keep-partial" 0 "124 True True" "" py "import aos_lib as L
rc, out = L.run_capture('/usr/bin/yes', [], keep=1000, timeout=0.5, partial=True)
print(rc, 0 < len(out) <= 1000, out.endswith('y\\n'))"
t "run-capture-keep-none" 0 "0 a b c" "" py "import aos_lib as L
rc, out = L.run_capture('/bin/sh', ['-c', 'echo a; echo b; echo c'])
print(rc, out.replace(chr(10), ' ').strip())"
finish
