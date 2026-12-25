# kernns.py: how a kernel shuts in the procs it starts (aos-spec/proc/ns, branch kernel.md): which lists, what is always given.
# Lists: X/kernel/ns.json (shared, first) and the files of `exec --ns`, read again before every start; a list in the target's
# source folder is not read. Merged (nslist.py), done on Linux (nsbwrap.py). The endpoint X of the
# kernel is a path like any other: seen when the lists give it ("The kernel is a path like any other").
# Paths in an instance are opened without following a link (kernfd.py) and bound by that fd. The record is written last.
import os
import select
import time
import traceback

import aos_box
import aos_path
import kernfd
import kernmailguard
import kernnscwd
import kernnsneed
import kernnsplace
import kernnsrec
import nsbwrap
import nslist
from nslist import NsError

SHIM = aos_path.prog('ns-run')       # between the kernel and bwrap: SIGTERM in, the exit code out
WORD_WAIT = 10                             # seconds systemd-run may take to start the program under mem and cpu
SHARED = 'ns.json'                         # X/kernel/ns.json
under = nslist.under
NS_DIR, TMP = kernnsrec.NS_DIR, kernnsrec.TMP


def ns_file_why(p, what='kernel exec', none='nothing was started'):
    """`exec --ns <list file>`, `set --ns`: '' when p can be one, else why ("exec --ns" in the details of the branch kernel)."""
    if not p.startswith('/'):
        return f'{what} --ns: "{p}" is not an absolute path; {none}'
    if not os.path.isfile(p):
        return f'{what} --ns: {p} is not a regular file (missing, or a folder); {none}'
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
    """The start of the proc proc_id of kernel k (entry e: e['nsopt'] its --ns files, e['args'] what its program gets), cwd where it starts, m_target =
    (program, source folder or None), make_env(base env) -> the target's env with what the kernel gives it in addition.
    -> None without a list, else (argv, env, fds to pass and close, the list files used, whether it is shut in: False for a
    list of mem and cpu only, which only gets the cgroup, and then also (the merged list, the pipe the start says a word on) for record_unboxed). A start that shuts nothing in does
    not touch the record here: record_unboxed() does, once the program runs. NsError (English: the key, the list, why) when
    it must not start; nothing has changed then."""
    files = lists_of(k.dir, e.get('nsopt'))
    if not files:
        return None
    try:
        return _plan(k, os.path.join(k.pdir, proc_id), e, cwd, m_target, make_env, files)
    except NsError:
        raise
    except Exception as x:      # nothing in one proc's lists may keep the kernel or another proc from starting
        at = traceback.extract_tb(x.__traceback__)[-1]
        raise NsError(f'{", ".join(files)}: an error nobody foresaw ({type(x).__name__} at {os.path.basename(at.filename)}:{at.lineno})')


def _plan(k, P, e, cwd, m_target, make_env, files):
    lists = [(lp, nslist.read(lp)) for lp in files]
    m, origin = nslist.merge(lists)
    if aos_box.limits_only(m):      # no box: the cgroup and the record; the env and the links of a proc not shut in
        why = nsbwrap.limits_cannot(m, origin)
        if why:
            raise NsError(why)
        r, w = os.pipe()
        said = os.fdopen(r, 'rb', buffering=0)      # an object: closed with it when the start is refused after this
        try:
            argv, env = nsbwrap.limits_command(m, [m_target[0], *(e.get('args') or ())], make_env(os.environ), w)
        except BaseException:
            said.close()
            os.close(w)
            raise
        return argv, env, [w], files, False, (m, said)
    why = nslist.own_dirs_why(m, origin) or nsbwrap.what_cannot(m, origin)
    if why:
        raise NsError(why)
    pl = kernnsplace.Plan(os.path.join(os.path.realpath(k.K), 'kernel', 'procs'))
    try:
        argv, env = _build(pl, m, origin, k, P, cwd, m_target, e.get('args') or (), make_env(target_env(m, os.environ)), files)
        return argv, env, pl.fds, files, True
    except BaseException:
        pl.close()
        raise


def record_unboxed(K, P, limits):
    """A start that shut nothing in was made: the record of the proc at P goes (limits None: no list, the program runs), or
    becomes the merged list of limits = (list, pipe) once the pipe says that the program runs: systemd-run may fail before it.
    A start that did not get there leaves the old record. -> '', or why it was not written."""
    if limits is None:
        kernnsrec.drop_record(P)
        return ''
    m, said = limits
    got, end = b'', time.monotonic() + WORD_WAIT
    with said:
        while select.select([said], [], [], max(0, end - time.monotonic()))[0]:
            c = said.read(8)
            if not c:
                break
            got += c
        else:
            got = b''
    if got != b'x':
        return 'systemd-run did not start the program'
    pl = kernnsplace.Plan(os.path.join(os.path.realpath(K), 'kernel', 'procs'))
    try:
        pfd = pl.walk(os.path.dirname(P), [os.path.basename(P)], 'the instance of the proc')
        kernnsrec.write_record(pl.walk(pfd, [NS_DIR], 'the record of the proc', True), P, m)
    except NsError as x:
        return str(x)
    finally:
        pl.close()
    return ''


def shared_of(k):
    return os.path.join(k.dir, SHARED)


def _build(pl, m, origin, k, P, cwd, m_target, args, env, files):
    fs = m.get('fs')
    rest = fs.get('rest', 'hidden') if fs is not None else 'open'
    private = fs is not None and rest != 'open'      # a temp folder of its own at /tmp
    see = kernnsplace.Sight(rest, private)
    pfd = pl.walk(os.path.dirname(P), [os.path.basename(P)], 'the instance of the proc')
    rP = kernfd.real(pfd)
    hidden = [q for h in (fs or {}).get('hide', []) for q in nslist.place_paths(h) if os.path.exists(q)]      # what is not there: nothing to hide
    hidden_real = [os.path.realpath(h) for h in hidden]
    listed = []      # (kind, the path as written, its real path, fd)
    for kind in ('ro', 'rw'):
        for p in (fs or {}).get(kind, []):
            where = f'{origin.get(("fs." + kind, p), "?")}: "fs"."{kind}"'
            for q in nslist.place_paths(p):
                if q in hidden:      # hide wins a tie; what else a hide beats, merge left out
                    continue
                fd = pl.open(q, where)
                rq = kernfd.real(fd)
                if rq in hidden_real:      # hidden by another name of it
                    continue
                if hidden and origin['judged'].get(q, rq) != rq:
                    raise NsError(f'{where}: {q} changed while starting (it led to {origin["judged"][q]}, now to {rq}); start it again')
                if kind == 'rw' and not os.access(rq, os.W_OK):      # "Only narrower": read only here stays so
                    raise NsError(f'{where}: {q} can only be read here; it cannot be given as writable')
                listed.append((kind, q, rq, fd))
    cwd = os.path.normpath(cwd)
    cfd = pl.open(cwd, f'the cwd {cwd}', True)
    rcwd = kernfd.real(cfd)
    names = lambda kind, es: any(e[0] == kind and (e[1] == cwd or e[2] == rcwd) for e in es)
    # the cwd is writable unless a list names just it in "ro" (also one a hide beat) and none in "rw"
    ro_cwd = fs is not None and names('ro', listed + origin['beaten']) and not names('rw', listed)
    # "hide" naming just the cwd wins over it: an empty folder there (not the proc's own instance or /tmp, always given)
    no_cwd = rcwd in hidden_real and rcwd != rP and not see.is_tmp(rcwd)
    got = kernnscwd.Given(ro_cwd)
    if fs is not None and not no_cwd:      # the folder of this kernel, or of one above it, in the cwd: only by the list
        got = kernnscwd.judge(see, os.path.realpath(k.K), rP, rcwd, ro_cwd, hidden_real, listed)
        ro_cwd = got.ro
    if private:      # "A proc shut in cannot change its own namespace"
        wr = [rq for k_, _, rq, _ in listed if k_ == 'rw'] + ([] if ro_cwd or no_cwd else [rcwd]) + [rP]
        ways = [lp for f in files if f != shared_of(k) for lp, _ in kernnsneed.link_chain(f)[0]]      # a link to a list file is followed anew at each start
        why = kernnsplace.widen_why(pl.links + ways, wr, [os.path.realpath(f) for f in files if f != shared_of(k)])
        if why:
            raise NsError(why)
    given_ro, links = kernnsneed.needed(m_target)
    given = [rq for _, _, rq, _ in listed]
    needs = [(p, os.path.realpath(p)) for p in given_ro] if fs is not None else []      # placed at the real path, like all else
    shown = [s for s in given + (([] if no_cwd else [cwd, rcwd]) + [rP] + [rp for _, rp in needs] if fs is not None else []) if not see.is_tmp(s)]
    hide_covers = [h for h in hidden_real      # never on the private /tmp itself
                   if os.path.lexists(h) and not os.path.islink(h) and not see.is_tmp(h) and
                   (not (see.gone(h) or see.own(h)) or any(see.above(s, h) and not (s == '/' and see.own(h)) for s in shown))]
    if no_cwd and rcwd not in hide_covers and rcwd != '/':      # it has to be there to start in
        hide_covers.append(rcwd)
    made = {lp for lp, _ in links}      # there inside whatever covers them: as outside, or made again below
    real_shown = [s for s in shown if s != cwd or cwd == rcwd]      # the cwd as written may be a link nobody gives
    if got.top:      # first: a hide, a list's entry or a need at one of these paths goes over it
        pl.put('cover' if got.base == 'frame' else 'ro', 'list' if got.base == 'frame' else None, got.top)
        for p, kind, src in got.entries:
            pl.put(kind, src, p)
    for h in got.covers:
        pl.put('cover', None, h)
    for h in hide_covers:
        pl.put('cover', 'pass' if no_cwd and h == rcwd else None, h)
    for kind, q, rq, fd in listed:
        dev = kind == 'rw' and under(rq, '/dev') and nslist.is_device(rq)
        pl.put('dev' if dev else kind, rq if dev else fd, rq)
    covered = lambda p: any(kernnsplace.under_cover(x, hide_covers, given) for x in (kernnsplace.real_name(p), os.path.realpath(p)))
    seen = lambda p: any(see.above(rq, p) for rq in given)
    ran = []      # the real paths of the needs given read only
    if fs is not None:      # "What fs always gives": the cwd; what it needs to run, read only
        # rest "open": the cwd is there by itself, unless the deepest entry above it says "ro"
        above = [(len(rq), kind == 'rw') for kind, _, rq, _ in listed if rq != rcwd and under(rcwd, rq)]
        lifted = bool(above) and not max(above)[1] and rest == 'open' and not ro_cwd and not under(rcwd, rP)
        if not no_cwd and got.top != rcwd and (rest != 'open' or lifted or covered(cwd)):
            pl.put('ro' if ro_cwd else 'rw', cfd, rcwd)
        # what it needs in a cwd made writable over an "ro" stays read only, unless an entry in the cwd gives it writable
        relit = lambda p: lifted and under(p, rcwd) and not any(k_ == 'rw' and under(p, q) and under(q, rcwd) for k_, _, q, _ in listed)
        for _, rp in needs:      # not over what the list gives already (it may give it writable)
            if covered(rp) or (see.gone(rp) and not seen(rp)) or relit(rp):
                pl.put('ro', None, rp)
                ran.append(rp)
        for lp, content in links:      # the links on the way to the program, as the same links inside
            by = [s for s in real_shown if s != rcwd] if got.masks(lp) else real_shown
            if covered(lp) or (see.gone_link(lp) and not any(see.above(s, lp) for s in by)):
                pl.put('link', content, lp)
    pl.put('rw', pfd, rP)      # its own instance, writable, whatever covers it
    nfd = pl.walk(pfd, [NS_DIR], 'the record of the proc', True)
    pl.put('ro', nfd, os.path.join(rP, NS_DIR))      # "P/ns/list.json and the name P/ns cannot be changed"
    for g, kind, fd in kernmailguard.mail_guard(pfd, P, lambda f, parts, w, c=False: pl.walk(f, parts, w, c), pl.keep):
        pl.put(kind, fd, g)
    if private:
        tfd = pl.keep(kernnsrec.fresh_tmp(nfd, os.path.join(P, NS_DIR)))
        pl.put('rw', tfd, os.path.join(rP, NS_DIR, TMP))
        pl.put('tmp', tfd, '/tmp')      # the last place at /tmp; what is deeper goes over it
    held = []      # not refused then, but no --ns list file of this proc is writable inside: it would decide the next start by it
    if not private:
        seen_anyway = given + ([] if no_cwd else [rcwd]) + [rP]
        for f in files:
            rf = os.path.realpath(f)      # a link on the way is not held
            if f == shared_of(k) or got.masks(rf) or kernnsplace.under_cover(rf, hide_covers + got.covers, seen_anyway):
                continue      # not seen there: placing it would show it
            pl.put('ro', pl.open(rf, f'the list file {f}'), rf)
            held.append(rf)
    # "hide" and what is read only cannot be moved out from under their names; nor P (not pinned when rest "open" holds nothing back:
    # pins would split its file systems)
    read_only = [rq for k_, _, rq, _ in listed if k_ == 'ro'] + ([rcwd] if ro_cwd and not no_cwd else []) + ran + held
    kernnsplace.pin_ways(pl, hide_covers + got.covers + read_only + ([rP] if rest != 'open' or got.top else []), rest)
    # all is placed at its real path; now the same under each name written: a listed path, the cwd, P as the kernel knows it, a need
    named = [(q, rq) for _, q, rq, _ in listed] + ([(cwd, rcwd)] if fs is not None else []) + [(P, rP)] + needs
    kernnsplace.place_names(pl, named, lambda q: kernnsplace.inside_name(q, see, hide_covers, real_shown, made))
    kernnsrec.write_record(nfd, P, m)
    argv, extra, env = nsbwrap.command(m, pl.places, cwd, [m_target[0], *args], env)
    pl.fds += extra
    return [SHIM] + argv, env
