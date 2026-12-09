#!/usr/bin/env python3
# sbx.py: run an aos proc's target inside bwrap, the way a namespace kernel might: sbx.py MODE TARGET [--rw P]... [--ro P]... [--pid] [--net]; MODE ro = whole fs read-only, hide = only the listed paths exist; AOS_PROC_SELF is always writable; SIGTERM is passed to the sandboxed proc and its exit code passed back (p9-ns-probe-1209).
import json, os, signal, subprocess, sys
SYS_RO = os.environ.get('SBX_SYS', '/usr:/etc').split(':')
SYS_LINKS = [('usr/bin', '/bin'), ('usr/lib', '/lib'), ('usr/lib64', '/lib64'), ('usr/sbin', '/sbin')]
def main():
    a = sys.argv[1:]
    mode, target, rest = a[0], a[1], a[2:]
    rw, ro, pidns, net = [], [], False, True
    i = 0
    while i < len(rest):
        if rest[i] == '--rw': rw.append(rest[i + 1]); i += 2
        elif rest[i] == '--ro': ro.append(rest[i + 1]); i += 2
        elif rest[i] == '--pid': pidns = True; i += 1
        elif rest[i] == '--nonet': net = False; i += 1
        else: sys.exit(f'sbx: unknown {rest[i]}')
    me = os.environ.get('AOS_PROC_SELF')
    if me: rw.append(me)
    cmd = ['bwrap', '--die-with-parent']
    if mode == 'ro':
        cmd += ['--ro-bind', '/', '/']
    else:
        for p in SYS_RO: cmd += ['--ro-bind', p, p]
        for t, l in SYS_LINKS: cmd += ['--symlink', t, l]
        cmd += ['--dir', '/tmp']   # bwrap inside needs /tmp as a mount point (nested sandboxes)
        for p in ro: cmd += ['--ro-bind', p, p]
    cmd += ['--dev', '/dev', '--proc', '/proc']
    for p in rw:
        os.makedirs(p, exist_ok=True); cmd += ['--bind', p, p]
    if pidns: cmd += ['--unshare-pid', '--as-pid-1']
    if not net: cmd += ['--unshare-net']
    if mode == 'hide': cmd += ['--unshare-ipc', '--unshare-uts', '--remount-ro', '/']
    cmd += ['--chdir', os.getcwd()]
    r, w = os.pipe()
    cmd[1:1] = ['--info-fd', str(w)]
    p = subprocess.Popen(cmd + [target], pass_fds=(w,), process_group=0)
    os.close(w)
    try:
        child = json.loads(os.read(r, 4096) or b'{}').get('child-pid')
    except ValueError:
        child = None
    def fwd(sig, _f):
        try: os.kill(child or p.pid, sig)
        except OSError: pass
    signal.signal(signal.SIGTERM, fwd); signal.signal(signal.SIGINT, fwd)
    rc = p.wait()
    sys.exit(rc if rc >= 0 else 128 - rc)
main()
