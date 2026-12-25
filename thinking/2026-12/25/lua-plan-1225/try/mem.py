#!/usr/bin/env python3
# Pss and Rss (kB) of an idle kernel, llm kernel and agent, per process. usage, inside `wf/tools/scratch run <env>`: mem.py <env> (boots and stops <env>/m)
import os, sys, subprocess, time, json, glob
env = os.path.abspath(sys.argv[1]); H = os.environ['AOS_HOME']; R = env + '/m'
def run(*c): return subprocess.run(c, stdin=subprocess.DEVNULL, capture_output=True, text=True)
def mem(p):
    d = {l.split()[0][:-1]: int(l.split()[1]) for l in open(f'/proc/{p}/smaps_rollup') if l.endswith('kB\n')}
    return d['Pss'], d['Rss'], d.get('Private_Dirty', 0)
def kids():
    k = {}
    for d in glob.glob('/proc/[0-9]*'):
        try: s = open(d + '/stat').read().rsplit(')', 1)[1].split()
        except OSError: continue
        k.setdefault(int(s[1]), []).append(int(d[6:]))
    return k
def cmd(p): return open(f'/proc/{p}/cmdline', 'rb').read().replace(b'\0', b' ').decode().replace(env, 'E')[:110]
subprocess.run(['rm', '-rf', R]); assert run('aos-boot', R).returncode == 0
try:
    for name, args in (('llm', [H + '/src/llm']), ('agent', [H + '/src/fsm-text']), ('agent2', [H + '/src/fsm-text'])):
        opt = args[:-1]; r = run('aos', 'req', R, 'kernel', 'exec', '--name', name, *opt, '--log', 'log.txt', args[-1]); print(name, r.returncode, r.stdout.strip()[:200])
    def show(label):
        ls = {d['id']: d for d in map(json.loads, run('aos', 'req', R, 'kernel', 'ls', '-j').stdout.splitlines())}
        k = kids(); kpid = int(open(R + '/kernel/pid').read().split()[0])
        print('---', label)
        def tree(p): return [p] + [y for x in k.get(p, []) for y in tree(x)]
        rows = [('kernel', [kpid])] + [(n, tree(d['pid'])) for n, d in ls.items() if d.get('pid')]
        for n, pids in rows:
            tp = tr = 0
            for p in pids:
                try: ps, rs, pd = mem(p)
                except OSError: continue
                tp += ps; tr += rs
                print(f'  {n:10s} pid {p} Pss {ps} Rss {rs} PrivDirty {pd}  {cmd(p)}')
            print(f'  {n:10s} TOTAL procs {len(pids)} Pss {tp} kB Rss-sum {tr} kB')
    time.sleep(3); show('idle, agents without timer')
    A = R + '/kernel/procs/agent'
    r = run('aos', 'req', A, 'agent', 'timer', 'add', '--name', 't', '--after', '1h', '--', '/bin/true'); print('timer add', r.returncode, r.stdout.strip())
    run('aos', 'req', A, 'agent', 'llm', 'set', H + '/lib/llm/fake-llm', 'fake')
    for i in range(5): run('aos', 'req', A, 'agent', 'ask', 'use now {}')
    time.sleep(2); show('agent: timer added, 5 rounds with a tool done')
finally:
    run('aos-shutdown', R)
