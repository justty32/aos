#!/usr/bin/env python3
# ms per agent round with a fake llm, no tool and one tool. usage, inside `wf/tools/scratch run <env>`: agentbench.py <env> (boots and stops <env>/a-time)
import os, sys, time, subprocess, statistics
def cpu_s():      # CPU seconds of the systemd scope this runs in
    cg = open('/proc/self/cgroup').read().strip().split(':')[-1]
    for l in open('/sys/fs/cgroup' + cg + '/cpu.stat'):
        if l.startswith('usage_usec'):
            return int(l.split()[1]) / 1e6
env = os.path.abspath(sys.argv[1]); H = os.environ['AOS_HOME']; R = f'{env}/a-time'
def run(cmd, **kw):
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, **kw)
def must(cmd, **kw):
    r = run(cmd, **kw); assert r.returncode == 0, (cmd, r.returncode, r.stdout, r.stderr); return r.stdout
subprocess.run(['rm', '-rf', R])
must(['aos-boot', R])
try:
    A = f'{R}/kernel/procs/a1'
    must(['aos', 'req', R, 'kernel', 'exec', '--name', 'llm', '--log', 'log.txt', H + '/src/llm'])
    must(['aos', 'req', R, 'kernel', 'exec', '--name', 'a1', '--log', 'log.txt', H + '/src/fsm-text'])
    for i in range(100):
        if run(['aos', 'req', A, 'agent', 'status']).returncode == 0: break
        time.sleep(0.1)
    lines = {'direct': [H + '/lib/llm/fake-llm'], 'llmk': [H + '/bin/aos', 'req', R + '/kernel/procs/llm', 'llm', 'call', '--model', 'fake']}
    for ln, words in lines.items():
        must(['aos', 'req', A, 'agent', 'llm', 'set', *words])
        for name, text in (('0tool', 'hello'), ('1tool', 'use now {}')):
            must(['aos', 'req', A, 'agent', 'clear'])
            out = must(['aos', 'req', A, 'agent', 'ask', text]); print(ln, name, 'reply:', out.strip()[:80])
            ws, cs = [], []
            for b in range(10):
                must(['aos', 'req', A, 'agent', 'clear']); time.sleep(0.3)
                c = cpu_s(); t = time.monotonic()
                for i in range(5): must(['aos', 'req', A, 'agent', 'ask', text])
                ws.append((time.monotonic() - t) / 5); time.sleep(0.5); cs.append((cpu_s() - c) / 5)
            print(f'RESULT {ln} {name} wall/ask ms min {min(ws)*1000:.0f} med {statistics.median(ws)*1000:.0f} '
                  f'| cpu/ask ms (whole scope) min {min(cs)*1000:.0f} med {statistics.median(cs)*1000:.0f} | load {os.getloadavg()[0]:.1f}')
finally:
    run(['aos-shutdown', R])
