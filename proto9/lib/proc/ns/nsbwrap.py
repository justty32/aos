# nsbwrap.py: how a merged namespace list is done on Linux -- bwrap for fs, net and ps, a systemd user scope (cgroup v2) for mem and cpu.
# aos-spec/proc/ns main-detail: fs "relies on a user namespace plus a mount namespace, for example bwrap"; net on a network
# namespace; ps on a pid namespace; mem and cpu "on cgroup v2 and needs a cgroup handed to this account (for example a
# systemd user session)". what_cannot() says, before the start, what this machine cannot do ("Not started when it cannot
# be done"); command() gives the argv. Paths, fds and what is always given come from the one that starts it (kernns.py).
import os, shutil, subprocess, sys

import nskeys
from aos_sdrun import no_expand

PROBE_WAIT = 10          # seconds a probe of bwrap or systemd-run may take
CPU_PERIOD_PCT = 100     # systemd CPUQuota: 100% is one CPU
CPU_PCT_PLACES = 2       # decimals of CPUQuota systemd takes: steps of 0.0001 CPU
_probed = set()          # probe keys that work here; a kernel asks each once. A failure is not kept: the next start asks again


def run_probe(argv, env=None):
    """-> '' when argv exits 0, else the first line it printed (or why it could not be run)."""
    try:
        r = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=PROBE_WAIT, env=env)
    except (OSError, subprocess.TimeoutExpired) as x:
        return f'{argv[0]} could not be run ({type(x).__name__})'
    said = r.stdout.decode('utf-8', 'replace').strip().splitlines()
    return '' if r.returncode == 0 else f'{os.path.basename(argv[0])} exited {r.returncode}' + (f': {said[0][:160]}' if said else '')


def bwrap_path():
    return shutil.which('bwrap')


def runtime_env():
    """systemd-run --user needs XDG_RUNTIME_DIR to find the user's bus; a kernel started with a clean env has none."""
    env = dict(os.environ)
    if not env.get('XDG_RUNTIME_DIR'):
        env['XDG_RUNTIME_DIR'] = f'/run/user/{os.getuid()}'
    return env


def scope_prefix(m):
    """The systemd-run words that put the tree in a cgroup of its own with m's mem and cpu; [] when neither is written."""
    if 'mem' not in m and 'cpu' not in m:
        return []
    import nslist
    sd = shutil.which('systemd-run') or 'systemd-run'
    a = [sd, '--user', '--scope', '--quiet', '--collect', *no_expand(sd)]
    if 'mem' in m:      # no swap either: past mem the system kills the biggest process; OOMPolicy=continue: the unit's others live on
        a += ['-p', f'MemoryMax={nslist.mem_bytes(m["mem"])}', '-p', 'MemorySwapMax=0', '-p', 'OOMPolicy=continue']
    if 'cpu' in m:
        pct = f'{float(m["cpu"]) * CPU_PERIOD_PCT:.{CPU_PCT_PLACES}f}'.rstrip('0').rstrip('.')      # older systemd: whole only
        a += ['-p', f'CPUQuota={pct}%']
    return a + ['--']


def _cgroup_why(m):
    """'' when a systemd user scope with m's limits can be made here and really has the controllers, else why."""
    key = ('scope', m.get('mem'), m.get('cpu'))      # the values too: systemd may refuse one
    if key in _probed:
        return ''
    if not shutil.which('systemd-run'):
        return 'there is no systemd-run on the PATH (a systemd user session hands out the cgroup)'
    files = [f for k, f in (('mem', 'memory.max'), ('cpu', 'cpu.max')) if k in m]
    code = ('import os,sys;c=open("/proc/self/cgroup").read().split("::",1)[1].strip();'
            f'sys.exit(0 if all(os.path.exists("/sys/fs/cgroup"+c+"/"+f) for f in {files!r}) else 3)')
    why = run_probe(scope_prefix(m) + [sys.executable, '-c', code], runtime_env())
    if not why:
        _probed.add(key)
        return ''
    return (f'a systemd user scope cannot be made with these limits ({why})' if 'exited 3' not in why
            else 'the cgroup given to this account does not have the memory or cpu controller')


def fixed_mounts(m):
    """The words before the program that keep what is mounted outside later away from it (rest "hidden"): one more mount namespace, private,
    made from inside the box. Not around bwrap: its outer process would then keep every mount of the machine in use. [] with another rest,
    None when there is no unshare in the system folders (the only ones sure to be there inside)."""
    if m.get('fs', {}).get('rest', 'open') != 'hidden':
        return []
    u = next((p for p in ('/usr/bin/unshare', '/bin/unshare') if os.access(p, os.X_OK)), None)
    return u and [u, '--user', '--map-current-user', '--mount', '--propagation', 'private', '--']


def _bwrap_why(net, ps, ipc=False, fixed=()):
    key = ('bwrap', net, ps, ipc, bool(fixed))
    if key in _probed:
        return ''
    bw = bwrap_path()
    if not bw:
        return 'there is no bwrap (bubblewrap) on the PATH'
    if fixed is None:
        return 'there is no /usr/bin/unshare (util-linux)'
    a = [bw, '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc']
    a += ['--unshare-net'] if net else []
    a += ['--unshare-pid'] if ps else []
    a += ['--unshare-ipc'] if ipc else []
    why = run_probe(a + [*fixed, sys.executable, '-c', ''])
    if not why:
        _probed.add(key)
        return ''
    return f'bwrap cannot make the namespaces here ({why}; unprivileged user namespaces off?)'


def limits_cannot(m, origin):
    """The "mem" and "cpu" part of what_cannot(): all there is to ask about a list of limits only (no bwrap is asked)."""
    for k in ('mem', 'cpu'):
        if k in m:
            why = _cgroup_why(m)
            if why:
                return f'{origin.get(k, "?")}: "{k}": this machine cannot do it: {why}'
    return ''


# run in the scope: "x" on the pipe (systemd-run got here), then the program in its place, which closes the pipe; "F" when it
# cannot be run. The program does not get an XDG_RUNTIME_DIR only systemd-run needed, and gets the signals as they were
WORD = """import os, signal, sys
w, keep, p = int(sys.argv[1]), sys.argv[2], sys.argv[3]
os.set_inheritable(w, False)
os.write(w, b"x")
if keep == "unset":
    os.environ.pop("XDG_RUNTIME_DIR", None)
for s in (signal.SIGPIPE, signal.SIGXFSZ):
    signal.signal(s, signal.SIG_DFL)
try:
    os.execv(p, sys.argv[3:])
except OSError as x:
    os.write(w, b"F")
    sys.exit(f"cannot run {p}: {x.strerror}")
"""


def limits_command(m, program, env, word_fd):
    """-> (the argv that runs program (its file, then its arguments) in the cgroup of m's mem and cpu and nothing else, the env to start it with). On
    word_fd: "x" and then its end when the program runs; anything else when it does not (WORD)."""
    keep = 'keep'
    if not env.get('XDG_RUNTIME_DIR'):      # systemd-run needs it; the program does not get it
        env, keep = dict(env, XDG_RUNTIME_DIR=runtime_env()['XDG_RUNTIME_DIR']), 'unset'
    return scope_prefix(m) + [sys.executable, '-I', '-S', '-c', WORD, str(word_fd), keep, *program], env


def what_cannot(m, origin):
    """'' when this machine can do every component written in the merged list m, else the English: which key, of which
    list, and why. A component not written is not checked ("Not started when it cannot be done", details)."""
    why = limits_cannot(m, origin)
    if why:
        return why
    if own_ipc(m) and nskeys.filter_why():
        return f'{origin.get("ipc") or origin.get("fs", "?")}: "ipc" "own": this machine cannot do it: {nskeys.filter_why()}'
    why = _bwrap_why('net' in m, own_pids(m), own_ipc(m), fixed_mounts(m))
    if why:
        k = next((k for k in ('fs', 'net', 'ps', 'ipc') if k in m), '')
        return (f'{origin.get(k, "?")}: "{k}": ' if k else 'a proc shut in (its record and mail door are made read only inside): ') + \
            f'this machine cannot do it: {why}'
    return ''


def own_pids(m):
    """True when the box gets a pid namespace: "ps" is written, or rest is "hidden" (whose /proc "is its own")."""
    return 'ps' in m or m.get('fs', {}).get('rest', 'open') == 'hidden'


def own_ipc(m):
    """True when the box gets an ipc namespace: "ipc" as written, else when rest is "hidden"."""
    return m.get('ipc', 'own' if m.get('fs', {}).get('rest', 'open') == 'hidden' else 'shared') == 'own'


def session_ways(places):
    """The session's way to ask systemd to run something outside (the user bus, the manager's private socket, a unix:path=
    in the kernel's own DBUS_SESSION_BUS_ADDRESS: the target's env may lack it) as [(path, is a folder)]: the ones that exist
    and that no place of the list names."""
    run = f'/run/user/{os.getuid()}'
    ways = [(run + '/bus', False), (run + '/systemd', True)]
    for part in os.environ.get('DBUS_SESSION_BUS_ADDRESS', '').split(';'):
        if part.startswith('unix:'):
            for kv in part[5:].split(','):
                if kv.startswith('path=') and kv[5:].startswith('/'):
                    ways.append((kv[5:], False))
    named = [d.rstrip('/') for d, _k, _s in places]
    return [(w, d) for w, d in dict(ways).items() if os.path.lexists(w) and not any(w == n or w.startswith(n + '/') or n.startswith(w + '/') for n in named)]


def depth(p):
    return 0 if p == '/' else p.count('/')


def command(m, places, cwd, program, env):
    """-> (the argv that runs program (its file, then its arguments) shut in by the merged list m, the fds it opened for it, the env to start it with);
    env: the target's env; the caller passes and closes the fds of places and the ones returned here.
    places: [(where inside, kind, src)] -- kind 'ro' or 'rw' (src: an O_PATH fd, bound at that place, a path, or ('try', a path that may be gone by then)), 'tmp'
    (the proc's own temp folder, bound like 'rw'), 'dev' (src: the path of a device, bound so it can be opened), 'link'
    (src: its content) or 'cover' (the place is not seen; what is placed deeper is still there; src None, or for a folder 'pass': the
    proc can start in it, 'list': also list what is placed in it). Places go deepest
    last, so what is deeper wins (of two at one path the later); covers are made read only after everything inside them is
    placed."""
    rest = m.get('fs', {}).get('rest', 'open')
    ps = own_pids(m)
    a = [bwrap_path(), '--die-with-parent']
    a += ['--unshare-net'] if 'net' in m else []
    a += ['--unshare-pid'] if ps else []
    a += ['--unshare-ipc'] if own_ipc(m) else []
    own = ['--dev-bind', '/dev', '/dev'] if rest == 'open' else ['--dev', '/dev']      # else "a copy made for it"
    if ps:      # "only its own"; rest hidden always
        own += ['--proc', '/proc']
    elif rest == 'ro':      # /proc "as outside", writable: a list inside needs it
        own += ['--bind', '/proc', '/proc']
    a += {'ro': ['--ro-bind', '/', '/'], 'open': ['--bind', '/', '/']}.get(rest, []) + own      # hidden: bwrap's empty root
    if rest == 'ro':      # a visible session bus runs commands outside (impl.md); an empty file or folder there, unless the list names it
        for w, isdir in session_ways(places):
            a += ['--tmpfs', w] if isdir else ['--ro-bind', '/dev/null', w]
    used, extra, covers = set(), [], []
    for n, (dst, kind, src) in sorted(enumerate(places), key=lambda e: (depth(e[1][0]), e[0])):
        if kind == 'cover' and not os.path.isdir(dst):      # a file: an empty one nobody can read
            r, w = os.pipe()
            os.close(w)
            extra.append(r)
            a += ['--perms', '0000', '--ro-bind-data', str(r), dst]
        elif kind == 'cover':
            below = any(d != dst and d.startswith(dst.rstrip('/') + '/') for d, k, s in places if k != 'cover' or s)
            a += ['--perms', '0555' if src == 'list' else '0111' if below or src else '0000', '--tmpfs', dst]      # 0111: nothing to list; only the way through
            covers.append(dst)
        elif kind == 'link':      # src: what the link says
            a += ['--symlink', src, dst]
        elif kind == 'dev':      # --bind mounts "nodev": the device could not be opened
            a += ['--dev-bind', src, dst]
        elif isinstance(src, int):      # bwrap closes an fd it bound: a copy of its own for each place
            fd = os.dup(src) if src in used else src
            if src in used:
                extra.append(fd)
            used.add(src)
            a += ['--ro-bind-fd' if kind == 'ro' else '--bind-fd', str(fd), dst]
        else:
            may = isinstance(src, tuple)      # ('try', path): left out when it is gone by then
            a += [('--ro-bind' if kind == 'ro' else '--bind') + ('-try' if may else ''), src[1] if may else src or dst, dst]
        if dst == '/' and kind != 'cover':      # "/" listed brought the machine's: the box's own go over it
            a += own
            a += ['--perms', '0000', '--tmpfs', '/sys', '--remount-ro', '/sys'] if rest == 'hidden' and os.path.isdir('/sys') else []
    for dst in covers:
        a += ['--remount-ro', dst]
    if rest == 'hidden':
        a += ['--remount-ro', '/']
    if own_ipc(m):      # the keyrings are memory outside files too
        r, w = os.pipe()
        extra.append(r)
        with os.fdopen(w, 'wb') as fh:
            fh.write(nskeys.refusing())
        a += ['--seccomp', str(r)]
    pre = scope_prefix(m)
    if pre and not env.get('XDG_RUNTIME_DIR'):      # systemd-run needs it; bwrap takes it away again
        a += ['--unsetenv', 'XDG_RUNTIME_DIR']
        env = dict(env, XDG_RUNTIME_DIR=runtime_env()['XDG_RUNTIME_DIR'])
    a += ['--chdir', cwd, '--', *fixed_mounts(m), *program]
    return pre + a, extra, env
