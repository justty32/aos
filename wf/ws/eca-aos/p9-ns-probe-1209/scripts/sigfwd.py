#!/usr/bin/env python3
# sigfwd.py: bwrap --info-fd gives the sandboxed child's pid as seen outside; send SIGTERM only to it and see if bwrap waits and passes its exit code on (p9-ns-probe-1209).
import json, os, signal, subprocess, time
D = os.path.dirname(os.path.abspath(__file__))
INNER = f'''trap 'echo "TERM at $(date +%s.%N | cut -c1-14)" >> {D}/root1/slow.log; sleep 2; echo "clean exit" >> {D}/root1/slow.log; exit 7' TERM
sleep 31.4159 & wait'''
for extra in ([], ['--unshare-pid'], ['--unshare-pid', '--die-with-parent', '--as-pid-1']):
    open(f'{D}/root1/slow.log', 'w').close()
    r, w = os.pipe()
    cmd = ['bwrap', '--info-fd', str(w), '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--bind', f'{D}/root1', f'{D}/root1'] + extra + ['bash', '-c', INNER]
    p = subprocess.Popen(cmd, start_new_session=True, pass_fds=(w,)); os.close(w)
    info = json.loads(os.read(r, 4096)); time.sleep(0.5)
    t = time.time(); os.kill(info['child-pid'], signal.SIGTERM); rc = p.wait(); dt = time.time() - t
    print(f'== {extra}: info {info}; bwrap pid {p.pid}; TERM to child-pid -> bwrap rc={rc} after {dt:.1f}s; log {open(D+"/root1/slow.log").read().strip()!r}')
    left = subprocess.run(['pgrep', '-x', '-f', 'sleep 31.4159'], capture_output=True, text=True).stdout.split()
    for x in left: os.kill(int(x), signal.SIGKILL)
    print('   stray:', left)
