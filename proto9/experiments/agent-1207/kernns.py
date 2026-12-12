# kernns.py: a proc shut in by a namespace (user 12-12 paragraphs 300, 301, 476, 477; line alt-ns-1212, step 1: files only) -- when the source folder S of a kernel exec has the list S/kernel/ns ("ro <abs path>", "rw <abs path>", "mail <the root of another agent>", one a line; blank lines and "#" lines allowed), the kernel runs the target in bwrap through ./ns-run (what is given goes to bwrap as fds opened without following a link inside a proc's root: kernfd.py), where only what the list says and what the kernel always adds is there: nothing else can be seen, and writing anywhere else fails (read-only). plan() reads and checks the list and gives the command; no list = None (run as before).
import os, shutil, stat, subprocess, sys

import aospath
import kernfd      # nothing inside a proc's root is followed (line alt-ns-1212b)

HERE = os.path.dirname(os.path.realpath(__file__))
SHIM = os.path.join(HERE, 'ns-run')        # the one between the kernel and bwrap: passes SIGTERM/SIGINT in, the exit code out
LIST = os.path.join('kernel', 'ns')        # S/kernel/ns
TMP = os.path.join('ns', 'tmp')            # PROC/ns/tmp: the proc's own /tmp, emptied at each start
KINDS = ('ro', 'rw', 'mail')
SYS_RO = ('/usr', '/etc')                  # read-only for everyone
SYS_LINKS = ('/bin', '/lib', '/lib64')     # links into /usr on this machine (a folder there is bound read-only instead)
_bwrap_ok = {}                             # bwrap path -> '' (usable) or why not (the last time it was tried)


class NsError(Exception):
    """The list or the start is refused: the English says which line and why."""


def list_of(m):
    """m = exec_target's (file, obj): the list S/kernel/ns when the target is a source folder S that has one, else None."""
    if not m or m[1] is None:
        return None
    p = os.path.join(m[1], LIST)
    return p if os.path.lexists(p) else None


def read_list(path):
    """-> [(line number, the line, kind, normalized path)]; raises NsError on the first bad line."""
    if not os.path.isfile(path):
        raise NsError(f'{path} is not a file (the list of a namespace: "ro|rw|mail <absolute path>", one a line)')
    try:
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as e:
        raise NsError(f'{path} cannot be read ({e})')
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        where = f'{path} line {n} ("{s}")'
        w = s.split()
        if w[0] not in KINDS:
            raise NsError(f'{where}: "{w[0]}" is not one of ro, rw, mail (a line is "<ro|rw|mail> <absolute path>")')
        if len(w) != 2:
            raise NsError(f'{where}: a line is "<ro|rw|mail> <absolute path>": one kind and one path, no blanks in the path')
        p = w[1]
        if not p.startswith('/'):
            raise NsError(f'{where}: the path is not absolute (~ and $NAMES are not expanded here: write the whole path)')
        if '..' in p.split('/'):
            raise NsError(f'{where}: the path has ".." in it (write it without)')
        if '$' in p:
            raise NsError(f'{where}: the path has "$" in it ($NAMES are not expanded here: write the whole path)')
        out.append((n, s, w[0], os.path.normpath(p)))
    return out


def under(p, root):
    return p == root or root == '/' or p.startswith(root + '/')


def give_away(rp, K, proc):
    """Why the real path rp may not be given to the proc on K/kernel/procs/<id> = proc (it reaches the kernel's own
    call entries, or another proc's root), or None."""
    if under(K, rp):
        return f'{rp} holds this kernel\'s root {K} (and its .sock): from inside, the proc could ask the kernel to start one that is not shut in'
    if under(rp, K) and not under(rp, proc):
        rel = os.path.relpath(rp, K).split('/')
        if rel[:2] != ['kernel', 'procs'] or len(rel) < 4:
            return (f'{rp} is in this kernel\'s root {K} (its own files and .sock, or the whole root of one of its procs): '
                    'only the proc\'s own root, or a folder inside another proc\'s root, can be given')
    return None


def bwrap_why(bw):
    """'' when bwrap can be used here, else why not (a sandbox with a pid namespace, running nothing; once it worked, this
    kernel does not ask again)."""
    if _bwrap_ok.get(bw) != '':
        fd = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)     # --ro-bind-fd: the kernel binds by fd
        try:
            r = subprocess.run([bw, '--ro-bind-fd', str(fd), '/', '--unshare-pid', '--dev', '/dev', '--proc', '/proc',
                                sys.executable, '-c', ''], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=10, pass_fds=(fd,))
            said = r.stdout.decode('utf-8', 'replace').strip().splitlines()
            _bwrap_ok[bw] = '' if r.returncode == 0 else (f'"{bw} --ro-bind-fd <fd of /> / --unshare-pid ..." exited '
                                                          f'{r.returncode}' + (f' ({said[0]})' if said else ''))
        except (OSError, subprocess.TimeoutExpired) as e:
            _bwrap_ok[bw] = f'"{bw}" could not be run ({e})'
        finally:
            os.close(fd)
    return _bwrap_ok[bw]


def plan(K, proc, cwd, m):
    """The command for the target m = (file, S) of the proc on root proc (cwd: where it starts), or None when S has no
    list: (command, the list, the fds the command needs: the kernel passes them and closes them). Raises NsError
    (English: the line of the list and why) when it must not start. What is given from a list, the cwd, the proc's own
    root and its /tmp go to bwrap as fds opened here (--bind-fd): what was checked is what is bound; inside the root of
    one of this kernel's procs no link is followed on the way (kernfd.py: line alt-ns-1212b)."""
    lp = list_of(m)
    if lp is None:
        return None
    S = m[1]
    rows = read_list(lp)
    K = os.path.realpath(K)
    procs = os.path.join(K, 'kernel', 'procs')
    binds = {}          # real path -> [kind 'ro' | 'rw' (rw wins when a path is given twice), the fd to bind or None]
    named = {}          # real path -> the path as given (also bound there when it differs)
    fds = []            # every fd opened here (closed by the kernel after the start; here when refused)

    def keep(fd):
        fds.append(fd)
        return fd

    def opened(p, where, last_dir=False, missing=None):
        try:
            return keep(kernfd.open_path(p, procs, last_dir))
        except (FileNotFoundError, NotADirectoryError):
            raise NsError(f'{where}: {p}: ' + (missing or 'no such file or folder'))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {p}: {x.strerror or x}')

    def below(fd, parts, where, create=False):
        try:
            return keep(kernfd.walk(fd, parts, create))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')

    def add(kind, fd, p, where):
        rp = kernfd.real(fd)
        why = give_away(rp, K, rproc)
        if why:
            raise NsError(f'{where}: {why}')
        b = binds.setdefault(rp, [kind, fd])
        if kind == 'rw':
            b[0] = 'rw'
        if b[1] is None:
            b[1] = fd
        if p != rp:
            named.setdefault(rp, set()).add(p)

    try:
        try:
            pfd = keep(kernfd.walk(os.path.dirname(proc), [os.path.basename(proc)]))
        except (kernfd.LinkError, OSError) as x:
            raise NsError(f'the proc\'s root: {x}')
        rproc = kernfd.real(pfd)
        for n, s, kind, p in rows:
            where = f'{lp} line {n} ("{s}")'
            if kind == 'mail':
                rfd = opened(p, where, True, 'no such folder (mail takes the root of an agent)')
                try:
                    os.stat('.exec', dir_fd=below(rfd, ['agent', 'mail'], where), follow_symlinks=False)
                except (FileNotFoundError, NotADirectoryError):
                    raise NsError(f'{where}: {p} does not look like the root of an agent: it has no agent/mail/.exec (an '
                                  'agent puts it there when it first starts)')
                add('ro', below(rfd, ['agent'], where), os.path.join(p, 'agent'), where)   # its agent/.sock (the folder: a new .sock after a restart is there too)
                add('rw', below(rfd, ['agent', 'mail', 'spool'], where, True), os.path.join(p, 'agent', 'mail', 'spool'),
                    where)      # a letter while it is not running (mail-exec makes the spool too)
            else:
                add(kind, opened(p, where), p, where)
        cwd = os.path.normpath(cwd)
        if not os.path.isdir(cwd):
            raise NsError(f'the cwd {cwd} is not a folder')
        add('rw', opened(cwd, f'the cwd {cwd}', True, 'not a folder'), cwd,
            f'the cwd {cwd} (it is always given, writable)')
        binds[rproc] = ['rw', pfd]
        if os.path.normpath(proc) != rproc:
            named.setdefault(rproc, set()).add(os.path.normpath(proc))
        own = [HERE, aospath.AOS_DIR]       # the kernel's own programs (the target is mostly one of them); $AOS_HOME/lib, bin, tool
        home = os.environ.get('AOS_HOME', '')
        if home.startswith('/'):
            own += [os.path.join(home, d) for d in ('lib', 'bin', 'tool') if os.path.isdir(os.path.join(home, d))]
        own += [S, os.path.realpath(m[0])]
        for p in own:
            rp = os.path.realpath(p)
            binds.setdefault(rp, ['ro', None])
            if os.path.normpath(p) != rp:
                named.setdefault(rp, set()).add(os.path.normpath(p))
        seen = [r for r in binds] + [os.path.realpath(p) for p in SYS_RO]
        shown = lambda q: any(under(q, r) for r in seen)
        hop, n = m[0], 0        # every link on the way from S/.exec to the program must be there too
        while os.path.islink(hop) and n < 40:
            nxt = os.path.normpath(os.path.join(os.path.dirname(hop), os.readlink(hop)))
            at = os.path.join(os.path.realpath(os.path.dirname(nxt)), os.path.basename(nxt))
            if not shown(at):
                raise NsError(f'{hop} leads to {nxt}, which would not be there (a link on the way to the program {os.path.realpath(m[0])}; '
                              f'add "ro {nxt}" to {lp}, or link straight to the program)')
            hop, n = nxt, n + 1
        bw = shutil.which('bwrap')
        if not bw:
            raise NsError(f'{lp} asks for a namespace, but there is no bwrap on this kernel\'s PATH (bubblewrap is needed)')
        why = bwrap_why(bw)
        if why:
            raise NsError(f'{lp} asks for a namespace, but bwrap cannot be used here: {why}')
        tfd = keep(fresh_tmp(below(pfd, ['ns'], 'the proc\'s /tmp', True), os.path.join(proc, 'ns')))
        a = [bw, '--die-with-parent', '--unshare-pid', '--share-net']
        for p in SYS_RO:
            a += ['--ro-bind', p, p]
        for p in SYS_LINKS:
            if os.path.islink(p):
                a += ['--symlink', os.readlink(p), p]
            elif os.path.isdir(p):
                a += ['--ro-bind', p, p]
        a += ['--dev', '/dev', '--proc', '/proc']
        order = sorted(binds, key=lambda r: (r.count('/'), r))     # a folder before what is inside it
        for rp in order:
            kind, fd = binds[rp]
            for i, dst in enumerate([rp] + sorted(named.get(rp, ()))):
                if fd is None:
                    a += ['--bind' if kind == 'rw' else '--ro-bind', rp, dst]
                else:      # bwrap closes an fd it bound: one of its own for each place
                    a += ['--bind-fd' if kind == 'rw' else '--ro-bind-fd', str(keep(os.dup(fd)) if i else fd), dst]
        a += ['--bind-fd', str(tfd), '/tmp', '--chdir', cwd, '--remount-ro', '/', '--', m[0]]
        return [SHIM] + a, lp, fds
    except BaseException:
        for fd in fds:
            os.close(fd)
        raise


def fresh_tmp(nfd, ns):
    """The proc's own /tmp, ns/tmp (ns: its root's ns folder, open as nfd), emptied: what is in it is deleted without
    following a link (shutil.rmtree on fds); ns/tmp itself a link or not a folder -> NsError. -> an O_PATH fd of it."""
    path = os.path.join(ns, 'tmp')
    try:
        st = os.stat('tmp', dir_fd=nfd, follow_symlinks=False)
    except FileNotFoundError:
        st = None
    if st is not None and not stat.S_ISDIR(st.st_mode):
        to = os.readlink('tmp', dir_fd=nfd) if stat.S_ISLNK(st.st_mode) else None
        raise NsError(f'the proc\'s /tmp: {kernfd.refusal(path, st, "a folder", to)}')
    try:
        if st is not None:
            shutil.rmtree('tmp', dir_fd=nfd)
        os.mkdir('tmp', 0o700, dir_fd=nfd)
        return kernfd.walk(nfd, ['tmp'])
    except kernfd.LinkError as x:
        raise NsError(f'the proc\'s /tmp: {x}')
    except OSError as x:
        raise NsError(f'the proc\'s /tmp {path} cannot be emptied and made again: {x}')
