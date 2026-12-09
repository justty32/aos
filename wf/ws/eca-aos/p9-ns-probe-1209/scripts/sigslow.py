#!/usr/bin/env python3
# sigslow.py: the inner proc needs 2 s to stop after SIGTERM (kernel rule 3 gives 5 s); does it get them under bwrap, and what exit code does the kernel see (p9-ns-probe-1209).
import os, signal, subprocess, time
D = os.path.dirname(os.path.abspath(__file__))
INNER = f'''trap 'echo "TERM at $(date +%s.%N | cut -c1-14)" >> {D}/root1/slow.log; sleep 2; echo "clean exit at $(date +%s.%N | cut -c1-14)" >> {D}/root1/slow.log; exit 7' TERM
sleep 31.4159 & wait'''
def run(extra, label, target='pgid'):
    open(f'{D}/root1/slow.log', 'w').close()
    cmd = ['bwrap', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--bind', f'{D}/root1', f'{D}/root1', ] + extra + ['bash', '-c', INNER]
    p = subprocess.Popen(cmd, start_new_session=True); time.sleep(0.7)
    t = time.time()
    if target == 'pgid': os.killpg(p.pid, signal.SIGTERM)
    else: os.kill(p.pid, signal.SIGTERM)
    rc = p.wait(); dt = time.time() - t
    time.sleep(2.5)
    left = subprocess.run(['pgrep', '-x', '-f', 'sleep 31.4159'], capture_output=True, text=True).stdout.split()
    print(f'== {label}: bwrap rc={rc} after {dt:.1f}s; inner log: {open(D+"/root1/slow.log").read().strip()!r}; stray: {left}')
    for x in left: os.kill(int(x), signal.SIGKILL)
run([], 'no pid ns, killpg TERM')
run(['--unshare-pid'], 'pid ns, killpg TERM')
run(['--unshare-pid', '--as-pid-1'], 'pid ns --as-pid-1, killpg TERM')
run(['--unshare-pid'], 'pid ns, TERM to bwrap pid only', target='pid')
