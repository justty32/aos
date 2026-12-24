# kernns.py: how a kernel shuts in the procs it starts (aos-spec/proc/ns, branch kernel.md): which lists, what is always given.
# Lists: X/kernel/ns.json (shared, first) and the files of `exec --ns`, read again before every start; a list in the target's
# source folder is not read. Merged (nslist.py), done on Linux (nsbwrap.py). The endpoint X of the
# kernel is a path like any other: seen when the lists give it ("The kernel is a path like any other").
# Paths in an instance are opened without following a link (kernfd.py) and bound by that fd. The record is written last.
import os

import aos_path
import kernfd
import kernmailguard
import kernnsneed
import kernnsplace
import kernnsrec
import nsbwrap
import nslist
from nslist import NsError

SHIM = aos_path.prog('ns-run')       # between the kernel and bwrap: SIGTERM in, the exit code out
SHARED = 'ns.json'                         # X/kernel/ns.json
under = nslist.under
NS_DIR, TMP = kernnsrec.NS_DIR, kernnsrec.TMP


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


# No "env" in any list: what main-detail.md "env" passes by default (the usual login variables and aos's own), never the whole env.
DEFAULT_ENV = ('PATH', 'HOME', 'USER', 'LOGNAME', 'SHELL', 'LANG', 'LANGUAGE', 'TERM', 'TZ')
DEFAULT_ENV_WIN = ('SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP', 'USERPROFILE')
DEFAULT_PREFIXES = ('LC_', 'AOS_')


def target_env(m, env):
    """The env of a proc shut in: with "env" written, only the names listed of the kernel's own env; without, only the
    default names (DEFAULT_ENV, names starting with LC_ or AOS_). What the kernel gives it in addition is put over this
    by the caller."""
    if 'env' in m:
        return {n: env[n] for n in m['env'] if n in env}
    win = os.name == 'nt'
    names = DEFAULT_ENV + (DEFAULT_ENV_WIN if win else ())
    out = {}
    for n, v in env.items():
        key = n.upper() if win else n
        if key in names or key.startswith(DEFAULT_PREFIXES):
            out[n] = v
    return out


def plan(k, proc_id, e, cwd, m_target, make_env):
    """The start of the proc proc_id of kernel k (entry e: e['nsopt'] its --ns files), cwd where it starts, m_target =
    (program, source folder or None), make_env(base env) -> the target's env with what the kernel gives it in addition.
    -> None when it is not shut in (no list: the old record is removed), else (argv, env, fds to pass and close, the list
    files used). NsError (English: the key, the list, why) when
    it must not start; nothing has changed then."""
    P = os.path.join(k.pdir, proc_id)
    files = lists_of(k.dir, e.get('nsopt'))
    if not files:
        kernnsrec.drop_record(P)
        return None
    lists = [(lp, nslist.read(lp)) for lp in files]
    m, origin = nslist.merge(lists)
    why = nslist.own_dirs_why(m, origin) or nsbwrap.what_cannot(m, origin)
    if why:
        raise NsError(why)
    pl = kernnsplace.Plan(os.path.join(os.path.realpath(k.K), 'kernel', 'procs'))
    try:
        argv, env = _build(pl, m, origin, k, P, cwd, m_target, make_env(target_env(m, os.environ)), files)
        return argv, env, pl.fds, files
    except BaseException:
        pl.close()
        raise


def shared_of(k):
    return os.path.join(k.dir, SHARED)


def _build(pl, m, origin, k, P, cwd, m_target, env, files):
    fs = m.get('fs')
    rest = fs.get('rest', 'hidden') if fs is not None else 'open'
    pfd = pl.walk(os.path.dirname(P), [os.path.basename(P)], 'the instance of the proc')
    rP = kernfd.real(pfd)
    hidden = [q for h in (fs or {}).get('hide', []) for q in nslist.place_paths(h)]
    hidden_real = [os.path.realpath(h) for h in hidden]
    listed = []      # (kind, the path as written, its real path, fd)
    for kind in ('ro', 'rw'):
        for p in (fs or {}).get(kind, []):
            where = f'{origin.get(("fs." + kind, p), "?")}: "fs"."{kind}"'
            for q in nslist.place_paths(p):
                if any(under(q, h) for h in hidden):      # "hide is strongest"
                    continue
                fd = pl.open(q, where)
                rq = kernfd.real(fd)
                if any(under(rq, h) for h in hidden_real):      # hidden by another name of it
                    continue
                if kind == 'rw' and not os.access(rq, os.W_OK):      # "Only narrower": read only here stays so
                    raise NsError(f'{where}: {q} can only be read here; it cannot be given as writable')
                listed.append((kind, q, rq, fd))
    cwd = os.path.normpath(cwd)
    cfd = pl.open(cwd, f'the cwd {cwd}', True)
    rcwd = kernfd.real(cfd)
    if rest != 'open' and fs is not None:      # "A proc shut in cannot change its own namespace"
        wr = [rq for k_, _, rq, _ in listed if k_ == 'rw'] + [rcwd, rP]
        why = kernnsplace.widen_why(pl.links, wr, [os.path.realpath(f) for f in files if f != shared_of(k)])
        if why:
            raise NsError(why)
    given_ro, links = kernnsneed.needed(m_target)
    shown = [rq for _, _, rq, _ in listed] + ([cwd, rcwd, rP] + given_ro if fs is not None else [])
    hide_covers = [h for h in hidden_real if os.path.lexists(h) and (rest != 'hidden' or any(under(h, s) for s in shown))]
    twice = [(q, rq) for _, q, rq, _ in listed] + ([(cwd, rcwd)] if fs is not None else [])      # placed at both names: covered under both
    for h in hide_covers:
        pl.put('cover', None, h, *(q + h[len(rq):] for q, rq in twice if q != rq and h != rq and under(h, rq)))
    for kind, q, rq, fd in listed:
        pl.put(kind, fd, rq, q)
    covered = lambda p: any(under(x, c) for c in hide_covers for x in (kernnsplace.real_name(p), os.path.realpath(p)))
    seen = lambda p: any(under(p, rq) for _, _, rq, _ in listed)
    if fs is not None:      # "What fs always gives": the cwd writable; what it needs to run, read only
        if rest != 'open' or covered(cwd):
            pl.put('rw', cfd, rcwd, cwd)
        for p in given_ro:      # not over what the list gives already (it may give it writable)
            if covered(p) or (rest == 'hidden' and not seen(p)):
                pl.put('ro', None, p)
        for lp, content in links:      # the links on the way to the program, as the same links inside
            if not any(under(lp, s) for s in shown) and (rest == 'hidden' or covered(lp)):
                pl.put('link', content, lp)
    alias = lambda q: (q, P + q[len(rP):])      # what is in P, at its real path and at the path the kernel knows
    pl.put('rw', pfd, *alias(rP))      # its own instance, writable, whatever covers it
    nfd = pl.walk(pfd, [NS_DIR], 'the record of the proc', True)
    pl.put('ro', nfd, *alias(os.path.join(rP, NS_DIR)))      # "P/ns/list.json and the name P/ns cannot be changed"
    for g, kind, fd in kernmailguard.mail_guard(pfd, P, lambda f, parts, w, c=False: pl.walk(f, parts, w, c), pl.keep):
        pl.put(kind, fd, *alias(g))
    tfd = None
    if fs is not None and rest != 'open':
        tfd = pl.keep(kernnsrec.fresh_tmp(nfd, os.path.join(P, NS_DIR)))
        pl.put('rw', tfd, *alias(os.path.join(rP, NS_DIR, TMP)))
    # "hide" cannot be moved out from under its name; nor P (rest "open" holds nothing back, and pins would split its file systems)
    kernnsplace.pin_ways(pl, hide_covers + ([rP] if rest != 'open' else []), rest)
    kernnsrec.write_record(nfd, P, m)
    argv, extra, env = nsbwrap.command(m, pl.places, cwd, m_target[0], tfd, env)
    pl.fds += extra
    return [SHIM] + argv, env
