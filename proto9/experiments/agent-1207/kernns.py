# kernns.py: how a kernel shuts in the procs it starts (aos-spec/proc/ns, the branch kernel.md) -- which lists, what is always given, the kernel kept away, the record.
# The lists: X/kernel/ns.json (the shared list, first) and the files of `exec --ns`, read again before every start
# ("Shutting in again on a start after a stop"); a list carried in the target's source folder is not read. They are
# merged (nslist.py) and done on Linux (nsbwrap.py). "The kernel itself is never given away": X is covered, only the
# instance P is placed again inside, and a path listed under X outside P is refused unless it is inside another proc's
# instance. Paths inside a proc's instance are opened without following a link (kernfd.py) and bound by that fd, so what
# was checked is what is bound. The record P/ns/list.json is written and P/ns/tmp emptied only once every check passed.
import os, shutil, stat

import aospath
import kernfd
import kernmailguard
import nsbwrap
import nslist
from nslist import NsError

HERE = os.path.dirname(os.path.realpath(__file__))
SHIM = os.path.join(HERE, 'ns-run')        # between the kernel and bwrap: SIGTERM in, the exit code out
SHARED = 'ns.json'                         # X/kernel/ns.json
NS_DIR, RECORD, TMP = 'ns', 'list.json', 'tmp'     # P/ns/list.json, P/ns/tmp ("The record is at X/ns/list.json")
under = nslist.under


def ns_file_why(p):
    """`exec --ns <list file>`: '' when p can be one, else why ("exec --ns" in the details of the branch kernel)."""
    if not p.startswith('/'):
        return f'kernel exec --ns: "{p}" is not an absolute path; nothing was started'
    if not os.path.isfile(p):
        return f'kernel exec --ns: {p} is not a regular file (missing, or a folder); nothing was started'
    return ''


def lists_of(kdir, nsopt):
    """The list files a start uses: X/kernel/ns.json when it is there, then the --ns files (each once)."""
    shared = os.path.join(kdir, SHARED)
    return list(dict.fromkeys(([shared] if os.path.lexists(shared) else []) + list(nsopt or ())))


def target_env(m, env):
    """The env of a proc shut in: with "env" written, only the names listed of the kernel's own env (what the kernel
    gives it in addition is put over this by the caller); without, env as it is."""
    if 'env' not in m:
        return dict(env)
    return {n: env[n] for n in m['env'] if n in env}


class _Plan:
    """The places of one start (see nsbwrap.command) and the fds opened for them (closed by close())."""

    def __init__(self, K, procs):
        self.K, self.procs = K, procs
        self.fds, self.places = [], []

    def keep(self, fd):
        self.fds.append(fd)
        return fd

    def open(self, p, where, last_dir=False):
        try:
            return self.keep(kernfd.open_path(p, self.procs, last_dir))
        except (FileNotFoundError, NotADirectoryError):
            raise NsError(f'{where}: {p}: no such file or folder' + (' (or not a folder)' if last_dir else ''))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {p}: {x.strerror or x}')

    def walk(self, fd, parts, where, create=False):
        try:
            return self.keep(kernfd.walk(fd, parts, create))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {os.path.join(kernfd.real(fd), *parts)}: {x.strerror or x}')

    def put(self, kind, fd, *dsts):
        for d in dict.fromkeys(os.path.normpath(x) for x in dsts):
            self.places.append((d, kind, fd))

    def close(self):
        for fd in self.fds:
            os.close(fd)
        self.fds = []


def _kept_away(rp, K, P):
    """'' when the real path rp may be given to the proc on instance P, else why: under X outside P only what is inside
    another proc's instance may be listed ("The kernel itself is never given away")."""
    if not under(rp, K) or under(rp, P):
        return ''
    rel = os.path.relpath(rp, K).split('/')
    if rel[:2] == ['kernel', 'procs'] and len(rel) >= 4:
        return ''
    return f'{rp} is in the endpoint of the kernel that starts it ({K}); only a folder or file inside the instance of a proc may be listed'


def plan(k, proc_id, e, cwd, m_target, make_env):
    """The start of the proc proc_id of kernel k (entry e: e['nsopt'] its --ns files), cwd where it starts, m_target =
    (program, source folder or None), make_env(base env) -> the target's env with what the kernel gives it in addition.
    -> None when it is not shut in (no list: the old record is removed), else (argv, env, fds to pass and close, the list
    files used). NsError (English: the key, the list, why) when
    it must not start; nothing has changed then."""
    P = os.path.join(k.pdir, proc_id)
    files = lists_of(k.dir, e.get('nsopt'))
    if not files:
        _drop_record(P)
        return None
    lists = [(lp, nslist.read(lp)) for lp in files]
    m, origin = nslist.merge(lists)
    why = nslist.own_dirs_why(m, origin) or nsbwrap.what_cannot(m, origin)
    if why:
        raise NsError(why)
    K = os.path.realpath(k.K)
    pl = _Plan(K, os.path.join(K, 'kernel', 'procs'))
    try:
        argv, env = _build(pl, m, origin, k, P, cwd, m_target, make_env(target_env(m, os.environ)))
        return argv, env, pl.fds, files
    except BaseException:
        pl.close()
        raise


def _build(pl, m, origin, k, P, cwd, m_target, env):
    K = pl.K
    fs = m.get('fs')
    rest = fs.get('rest', 'hidden') if fs is not None else 'open'
    pfd = pl.walk(os.path.dirname(P), [os.path.basename(P)], 'the instance of the proc')
    rP = kernfd.real(pfd)
    hidden = [q for h in (fs or {}).get('hide', []) for q in nslist.place_paths(h)]
    listed = []      # (kind, the path as written, its real path, fd)
    for kind in ('ro', 'rw'):
        for p in (fs or {}).get(kind, []):
            where = f'{origin.get(("fs." + kind, p), "?")}: "fs"."{kind}"'
            for q in nslist.place_paths(p):
                if any(under(q, h) for h in hidden):      # "hide is strongest"
                    continue
                fd = pl.open(q, where)
                rq = kernfd.real(fd)
                why = _kept_away(rq, K, rP)
                if why:
                    raise NsError(f'{where}: {why}')
                if kind == 'rw' and not os.access(rq, os.W_OK):      # "Only narrower": read only here stays so
                    raise NsError(f'{where}: {q} can only be read here; it cannot be given as writable')
                listed.append((kind, q, rq, fd))
    cwd = os.path.normpath(cwd)
    cfd = pl.open(cwd, f'the cwd {cwd}', True)
    if _kept_away(kernfd.real(cfd), K, rP):
        raise NsError(f'the cwd {cwd} is in the endpoint of the kernel that starts it ({K}), outside the proc\'s instance')
    given_ro = _needed(m_target)
    shown = [rq for _, _, rq, _ in listed] + ([cwd, rP] + given_ro if fs is not None else [])
    covers = [h for h in hidden if os.path.lexists(h) and (rest != 'hidden' or any(under(h, s) for s in shown))]
    if rest != 'hidden' or any(under(K, s) for s in shown):
        covers.append(K)
    for h in covers:
        pl.put('cover', None, h, os.path.realpath(h))
    for kind, q, rq, fd in listed:
        pl.put(kind, fd, rq, q)
    covered = lambda p: any(under(p, c) for c in covers)
    seen = lambda p: any(under(p, rq) for _, _, rq, _ in listed)
    if fs is not None:      # "What fs always gives": the cwd writable; what it needs to run, read only
        if rest != 'open' or covered(cwd):
            pl.put('rw', cfd, kernfd.real(cfd), cwd)
        for p in given_ro:      # not over what the list gives already (it may give it writable)
            if covered(p) or (rest == 'hidden' and not seen(p)):
                pl.put('ro', None, p)
    alias = lambda q: (q, P + q[len(rP):])      # what is in P, at its real path and at the path the kernel knows
    pl.put('rw', pfd, *alias(rP))      # its own instance, writable, whatever covers it
    nfd = pl.walk(pfd, [NS_DIR], 'the record of the proc', True)
    pl.put('ro', nfd, *alias(os.path.join(rP, NS_DIR)))      # "P/ns/list.json and the name P/ns cannot be changed"
    for g, kind, fd in kernmailguard.mail_guard(pfd, P, lambda f, parts, w, c=False: pl.walk(f, parts, w, c), pl.keep):
        pl.put(kind, fd, *alias(g))
    tfd = None
    if fs is not None and rest != 'open':
        tfd = pl.keep(_fresh_tmp(nfd, os.path.join(P, NS_DIR)))
        pl.put('rw', tfd, *alias(os.path.join(rP, NS_DIR, TMP)))
    _write_record(nfd, P, m)
    argv, extra, env = nsbwrap.command(m, pl.places, cwd, m_target[0], tfd, env)
    pl.fds += extra
    return [SHIM] + argv, env


def _needed(m_target):
    """What it needs to run, read only: the target, its source folder, the program and every link on the way to it, the
    folder of this kernel's programs and of the aos command they import (a source folder's .exec leads there), $AOS_HOME,
    sys. Not the folder a plain program sits in: only the target itself."""
    prog, src = m_target
    out = [os.path.realpath(prog), HERE, aospath.AOS_DIR]
    out += [src] if src else []
    hop, n = prog, 0
    while os.path.islink(hop) and n < 40:
        out.append(os.path.normpath(hop))
        hop, n = os.path.normpath(os.path.join(os.path.dirname(hop), os.readlink(hop))), n + 1
    home = os.environ.get('AOS_HOME', '')
    out += [home] if home.startswith('/') and os.path.isdir(home) else []
    out += nslist.place_paths('sys')
    return list(dict.fromkeys(os.path.normpath(p) for p in out))


def _fresh_tmp(nfd, ns):
    """P/ns/tmp emptied (what is in it deleted without following a link) and made again. -> an O_PATH fd of it."""
    path = os.path.join(ns, TMP)
    try:
        st = os.stat(TMP, dir_fd=nfd, follow_symlinks=False)
    except FileNotFoundError:
        st = None
    try:
        if st is not None and stat.S_ISDIR(st.st_mode):
            shutil.rmtree(TMP, dir_fd=nfd)
        elif st is not None:
            os.unlink(TMP, dir_fd=nfd)
        os.mkdir(TMP, 0o700, dir_fd=nfd)
        return kernfd.walk(nfd, [TMP])
    except (kernfd.LinkError, OSError) as x:
        raise NsError(f'its temp folder {path} cannot be emptied and made again ({x})')


def _write_record(nfd, P, m):
    """P/ns/list.json: the merged list, through a temp file in P/ns, never through a link."""
    tmp = f'.{RECORD}.{os.getpid()}.tmp'
    try:
        dfd = os.open(f'/proc/self/fd/{nfd}', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            try:
                os.unlink(tmp, dir_fd=dfd)
            except FileNotFoundError:
                pass
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644, dir_fd=dfd)
            with os.fdopen(fd, 'w', encoding='utf-8') as fh:
                fh.write(nslist.record_text(m))
            os.rename(tmp, RECORD, src_dir_fd=dfd, dst_dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError as x:
        raise NsError(f'its record {os.path.join(P, NS_DIR, RECORD)} cannot be written ({x.strerror or x})')


def _drop_record(P):
    """A start not shut in: the old P/ns/list.json goes ("For a start that is not shut in ... removed")."""
    try:
        nfd = kernfd.walk(P, [NS_DIR])
    except (kernfd.LinkError, OSError):
        return
    try:
        dfd = os.open(f'/proc/self/fd/{nfd}', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            if not stat.S_ISDIR(os.stat(RECORD, dir_fd=dfd, follow_symlinks=False).st_mode):
                os.unlink(RECORD, dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass
    finally:
        os.close(nfd)
