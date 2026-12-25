#!/usr/bin/env python3
# Idle agents with a timer process against the timer folded in (fold.py): Pss, firing, kill -9. usage, inside scratch run: timer.py ENV (ENV/r a running kernel, ENV/home, ENV/home-fold)
import os, signal, subprocess, sys, time
E = sys.argv[1]; R = E + '/r'
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60); return r.returncode, (r.stdout + r.stderr).strip()
def procs():                                  # pid -> (ppid, state, argv) of processes whose cmdline or cwd is under my scratch
    out = {}
    for p in os.listdir('/proc'):
        if not p.isdigit(): continue
        try:
            cmd = open(f'/proc/{p}/cmdline', 'rb').read().decode(errors='replace').split('\0')
            stat = open(f'/proc/{p}/stat').read().rsplit(')', 1)[1].split()
        except OSError: continue
        out[int(p)] = (int(stat[1]), stat[0], ' '.join(cmd))
    return out
def pss(p):
    for l in open(f'/proc/{p}/smaps_rollup'):
        if l.startswith('Pss:'): return int(l.split()[1])
def tree(root):
    ps = procs(); t = [root]
    for x in t: t += [p for p, v in ps.items() if v[0] == x]
    return [(p, ps[p][2]) for p in t]
def start(name, home, *extra):
    rc, o = run('aos', 'req', R, 'kernel', 'exec', '--name', name, '--env', f'AOS_HOME={home}', '--log', 'log.txt', f'{home}/src/fsm-text')
    assert rc == 0, o
def pid_of(name):
    import json
    rc, o = run('aos', 'req', R, 'kernel', 'ls', '-j')
    return {d['id']: d for d in map(json.loads, o.splitlines())}[name].get('pid')
names = []
try:
    for kind, home in (('sep', E + '/home'), ('fold', E + '/home-fold')):
        for i in range(3):
            n = f'{kind}{i}'; names.append(n); start(n, home)
        time.sleep(3)
    time.sleep(3)
    print('uptime', open('/proc/loadavg').read().strip())
    for n in names:
        t = tree(pid_of(n)); v = [(pss(p), os.path.basename(c.split()[1]) if len(c.split()) > 1 else c) for p, c in t]
        th = [len(os.listdir(f'/proc/{p}/task')) for p, _ in t]
        print(n, 'Pss kB', v, 'total', sum(a for a, _ in v), 'threads', th)
    # a timer works, and fires, in both
    for n in ('sep0', 'fold0'):
        A = f'{R}/kernel/procs/{n}'; f = f'{E}/fired-{n}'
        if os.path.exists(f): os.unlink(f)
        print(n, 'add', run('aos', 'req', A, 'agent', 'timer', 'add', '--name', 'f', '--after', '2s', '--', '/usr/bin/touch', f))
        time.sleep(3.5); print(n, 'fired', os.path.exists(f))
    # after the module imports and use: again
    for n in ('sep0', 'fold0'):
        v = [pss(p) for p, _ in tree(pid_of(n))]; print(n, 'after one fired timer Pss', v, sum(v))
    # kill -9 of the agent while a target runs: is the target left?
    for n in ('sep1', 'fold1'):
        A = f'{R}/kernel/procs/{n}'; mark = '31' + n[-1] + ('7' if n[0] == 's' else '8')
        run('aos', 'req', A, 'agent', 'timer', 'add', '--name', 'k', '--after', '1s', '--', '/usr/bin/sleep', mark)
        time.sleep(2.5); a = pid_of(n); t = tree(a); tg = [p for p, c in t if c.startswith('/usr/bin/sleep ' + mark)]
        print(n, 'tree', [c[-60:] for _, c in t])
        cg = open(f'/proc/{a}/cgroup').read().strip()
        assert n in ' '.join(t[0][1].split()) or E in t[0][1]
        os.kill(a, signal.SIGKILL); time.sleep(3)
        ps = procs()
        for p in tg:
            left = p in ps and ps[p][2].startswith('/usr/bin/sleep ' + mark) and ps[p][1] != 'Z'
            print(n, 'kill -9 agent: target alive afterwards:', left)
            if left: os.kill(p, signal.SIGKILL)
    # crash of the timer part alone
    A = f'{R}/kernel/procs/sep2'
    tp = [p for p, c in tree(pid_of('sep2')) if 'timerproc' in c and E in c]
    run('aos', 'req', A, 'agent', 'timer', 'add', '--name', 'c', '--after', '1h', '--', '/bin/true')
    time.sleep(5); os.kill(tp[0], signal.SIGKILL); time.sleep(2)
    print('sep2 kill -9 timerproc: new pids', [p for p, c in tree(pid_of('sep2')) if 'timerproc' in c], 'old', tp, run('aos', 'req', A, 'agent', 'timer', 'ls'))
    for n in ('sep0', 'fold0'):
        print(n, 'log tail', run('aos', 'req', f'{R}/kernel/procs/{n}', 'log')[1][-300:])
finally:
    for n in names:
        print('kill', n, run('aos', 'req', R, 'kernel', 'kill', n)[0], end='; ')
        run('aos', 'req', R, 'kernel', 'rm', '--kill', n)
