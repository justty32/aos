# kernsrv.py: services post themselves -- a proc with a role has the link S/kernel/srv/<role> while it runs (aos-spec/proc/kernel/srv).
# S is the kernel whose tree it serves (aos_srv.serves): the top root, or with --under one below it, which also holds the
# mark .<role>. Lock order: the kernel's own lock, then a flock on the folder S/kernel (never nested; under it only link,
# pid and registry reads). The top kernel also sweeps its own links: one to a proc that is gone, under a kernel that is
# not running, is removed. Nothing here makes a start or an end fail.
import contextlib, fcntl, os, shlex, threading, time

import aos_lib as L
import aos_srv
import kernold
import kernreg

USAGE = 'usage: kernel srv [--under <kernel>] <id> <role> | srv --rm <id>'
LOCK_WAIT = 1.0      # the flock is waited for at most this long, then why "busy"
EVERY = 2.0          # how often the top kernel sweeps


def _folder(root):
    """-> the folder of the links of the kernel at root. ValueError (why) when $AOS_SRV is bad, or a relative text in that
    folder would be read from another place than it is written for (bent in wf/tools/aos-srv)."""
    place = aos_srv.place()
    folder = os.path.join(root, place)
    if os.path.realpath(folder) != os.path.join(os.path.realpath(root), place):
        raise ValueError(f'{folder} is, or lies behind, a symbolic link')
    return folder


@contextlib.contextmanager
def _locked(root):
    fd = os.open(os.path.join(root, 'kernel'), os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        end = time.monotonic() + LOCK_WAIT
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise OSError(f'busy: another kernel holds the lock on {root}/kernel')
                time.sleep(0.02)
        yield
    finally:
        os.close(fd)


def _leads(folder, link):
    """Where the text of the link leads, as a path (textual: nothing more is followed)."""
    return os.path.normpath(os.path.join(folder, os.readlink(link)))


def _taken(folder, link, proc):
    """'' when the link to proc can be made at link (nothing there, a link to proc, or one that leads to no folder)."""
    if not os.path.lexists(link):
        return ''
    if not os.path.islink(link):
        return f'{link} is there and is not a link'
    if _leads(folder, link) == proc or not os.path.isdir(link):
        return ''
    return f'{link} leads to {os.path.realpath(link)}'


def _post(folder, role, proc):
    """Make folder/role lead to proc, under the flock. -> '' or why it is left as it is."""
    link = os.path.join(folder, role)
    why = _taken(folder, link, proc)
    if why:
        return why
    os.makedirs(folder, exist_ok=True)
    text = os.path.relpath(proc, folder)      # the text `aos-srv set` writes
    if os.path.islink(link):
        if os.readlink(link) == text:
            return ''
        os.unlink(link)
    os.symlink(text, link)
    return ''


def _drop(folder, role, proc):
    """Remove folder/role, only when it leads to proc."""
    link = os.path.join(folder, role)
    if os.path.islink(link) and _leads(folder, link) == proc:
        os.unlink(link)


def _swap_mark(path, text):
    """The link at path gets this text in one step: a lookup takes no lock and must not find a gap."""
    folder, name = os.path.split(path)
    tmp = os.path.join(folder, '.' + name)      # "..<role>": no role starts with ".", so nobody takes it for a mark
    with contextlib.suppress(FileNotFoundError):
        os.unlink(tmp)
    os.symlink(text, tmp)
    os.replace(tmp, path)


def _put_mark(folder, role, proc, spare=False):
    """Make folder/.<role> lead to proc, under the flock. spare: one that leads to a folder stays (two hold the role while one
    of them is written, "staging"). -> '' or why there is no mark."""
    path = os.path.join(folder, '.' + role)
    text = os.path.relpath(proc, folder)
    if os.path.lexists(path):
        if not os.path.islink(path):
            return f'{path} is there and is not a link'
        if os.readlink(path) == text or (spare and os.path.isdir(path)):
            return ''
    os.makedirs(folder, exist_ok=True)
    _swap_mark(path, text)
    return ''


def _drop_mark(folder, role, proc):
    """Remove folder/.<role>, only when it leads to proc."""
    _drop(folder, '.' + role, proc)


def _role(e):
    local = e.get('srv_local')
    return local['role'] if local else e.get('srv')


def _holds(kernel, e, role, root):
    """The proc with the registry entry e of the kernel at kernel holds role for the tree of root."""
    try:
        return aos_srv.serves(kernel, e) == (role, root)
    except ValueError:
        return False


def _up(e):
    p = e.get('popen')
    return e['status'] == 'running' and p is not None and p.poll() is None


def _id(k, e):
    """The id of the entry e, None when it is not listed. Under k.lock: other threads add and remove entries."""
    with k.lock:
        return next((i for i, x in k.procs.items() if x is e), None)


def _sync(k, e, ended=False):
    """Bring the link of e's role in line with e: up while it runs, else gone when it leads to e; a role below the top also
    has its mark, running or not. ended: its run is over, though e still says running (kernlib.mark_ended). -> '' or why
    there is no link; OSError, ValueError when it failed."""
    with k.lock:
        role = _role(e)
        i = _id(k, e) if role else None
        if i is None:
            return ''
        if os.path.basename(role) != role or role in ('', '.', '..'):      # a registry edited by hand
            return f'"{role}" is not a role name: no link'
        proc = os.path.join(k.pdir, i)
        root = aos_srv.serves(k.K, e)[1]
        folder = _folder(root)
        with _locked(root):
            up = not ended and _up(e)
            if not up:
                _drop(folder, role, proc)
            bad = aos_srv.role_why(role)      # a name not taken: not posted, still taken away above
            why = ''
            if e.get('srv_local') and not bad:
                try:
                    why = _put_mark(folder, role, proc, spare=True)
                except OSError:
                    if not ended:      # an end is not held up by a mark
                        raise
            if up:
                if bad:
                    return f'"{role}" is not a role name this kernel takes: no link'
                why = _post(folder, role, proc) or why
            return f'no link for its role {role}: {why}' if why and up else f'no mark for its role {role}: {why}' if why else ''


def tell(k, e, ended=False):
    """_sync for a start or an end: never raises; what is wrong goes to the kernel's log, and a failure is tried again."""
    try:
        why = _sync(k, e, ended)
    except (OSError, ValueError) as x:
        why = f'the link of its role {_role(e)} could not be changed: {x}'
        if isinstance(x, OSError):      # a bad $AOS_SRV does not mend itself
            _again(k)
    if why:
        k.log(f'{_id(k, e) or "?"}: {why}')


def _again(k):
    """Every EVERY s until it works or k stops: the links of k's procs once more (a running kernel's are not swept)."""
    with k.lock:
        if k.closed or getattr(k, 'srv_again', False):
            return
        k.srv_again = True

    def rounds():
        left = True
        while left:
            time.sleep(EVERY)
            with k.lock:
                left = False
                if k.closed:      # taken on again: started() looks at every link
                    k.srv_again = False
                    return
                failed = set()      # the kernels served whose folder or lock failed this round: not a wait for each proc
                for e in k.procs.values():
                    root = None
                    try:
                        served = aos_srv.serves(k.K, e)
                        root = served and served[1]
                        if root and root not in failed:
                            _sync(k, e)
                    except OSError:
                        left = True
                        failed.add(root)
                    except ValueError:
                        pass
                k.srv_again = left

    threading.Thread(target=rounds, daemon=True).start()


def _registry(kdir):
    """The registry of the kernel at kdir as kept on disk; {} when there is none, it is off, or it cannot be read."""
    for name in ('registry.json', kernreg.CONF):
        p = os.path.join(kdir, name)
        if os.path.lexists(p) and not os.path.isfile(p):      # a FIFO would hold the reader, and the flock with it
            return {}
    if not kernreg.registry_on(kdir)[0]:
        return {}
    try:
        return kernreg.read(kdir)
    except kernreg.Unreadable:
        return {}


def _gone(e, proc):
    """The process the registry entry e records for the root proc is not there any more."""
    boot = kernold.boot_id()
    if not e.get('pid') or (boot and isinstance(e.get('boot_id'), str) and e['boot_id'] != boot):
        return True
    # An env that may not be read (a process that made itself non-dumpable) cannot tell: the link stays. Not without a start
    # time: then any process that got the number, every other user's too, would keep the link of a dead service.
    start = e.get('pid_start')
    return not kernold.pid_on(e['pid'], proc, 'AOS_PROC_SELF', start, unreadable=start is not None)


def sweep(k, root, base):
    """In the links of the kernel at root, remove those into base (or below) whose kernel is not running, whose kernel's
    registry gives that proc this role for root, and whose recorded process is gone. One log line a link removed. -> '' or
    why something could not be done."""
    try:
        folder = _folder(root)
        names = sorted(os.listdir(folder))
    except FileNotFoundError:
        return ''
    except (OSError, ValueError) as x:
        return str(x)
    why = ''
    for role in names:
        if role.startswith('.'):      # a mark
            continue
        link = os.path.join(folder, role)
        try:
            if not os.path.islink(link):
                continue
            proc = _leads(folder, link)
            procs = os.path.dirname(proc)
            kdir = os.path.dirname(procs)
            if not (proc == base or proc.startswith(base + os.sep)):
                continue
            if os.path.basename(procs) != 'procs' or os.path.basename(kdir) != 'kernel':
                continue
            with _locked(root):
                if _leads(folder, link) != proc or kernold.holder(kdir)[0]:
                    continue      # a running kernel keeps its own links
                e = _registry(kdir).get(os.path.basename(proc))
                if not e or not _holds(os.path.dirname(kdir), e, role, root) or not _gone(e, proc):
                    continue
                os.unlink(link)
            k.log(f'srv: removed {link}: {proc} is gone and no kernel runs over it')
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as x:
            why = f'{link}: {x}'
    return why


def leave(k, e, path):
    """Before the instance path of the ended proc e is renamed or deleted: no link may lead there any more, neither its own
    nor one of a dead kernel's procs below it. -> '' or why its own is still there."""
    for root in aos_srv.chain(k.K):
        sweep(k, root, path)
    try:
        _sync(k, e, ended=True)
    except OSError as x:
        return f'its link kernel/srv/{_role(e)} cannot be taken away: {x}'
    except ValueError:      # a bad $AOS_SRV: this kernel has made none
        pass
    return ''


def _remark(k, path, to):
    """The marks in the folders of this kernel and those above that lead to path or below it: removed (to None), else led to
    the same place under to. A failure is one log line."""
    try:
        aos_srv.place()
    except ValueError:      # a bad $AOS_SRV: this kernel has made none
        return
    for root in aos_srv.chain(k.K):
        try:
            folder = _folder(root)
            names = [n for n in os.listdir(folder) if n.startswith('.')]
            if not names:
                continue
            with _locked(root):
                for name in names:
                    mark = os.path.join(folder, name)
                    if not os.path.islink(mark):
                        continue
                    proc = _leads(folder, mark)
                    if proc != path and not proc.startswith(path + os.sep):
                        continue
                    if to:
                        _swap_mark(mark, os.path.relpath(to + proc[len(path):], folder))
                    else:
                        os.unlink(mark)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as x:
            k.log(f'srv: the marks in {root} could not be changed for {path}: {x}')


def forget(k, path):
    """The instance at path was deleted: the marks that lead there go, and another holder of the role gets its own."""
    _remark(k, path, None)
    _marks_again(k)


def _marks_again(k):
    with k.lock:
        for e in list(k.procs.values()):
            if e.get('srv_local'):
                tell(k, e)


def _tidy_marks(k):
    """A kernel that starts: a mark that leads to one of its own procs that does not hold that role there goes (a call was cut
    half-way, or an older kernel forgot the role). It would keep callers from the holder above for good."""
    if not k.registry_on:
        return
    for root in aos_srv.chain(k.K):
        try:
            folder = _folder(root)
            names = [n for n in os.listdir(folder) if n.startswith('.')]
            if not names:
                continue
            with k.lock, _locked(root):
                for name in names:
                    mark = os.path.join(folder, name)
                    if not os.path.islink(mark):
                        continue
                    proc = _leads(folder, mark)
                    if os.path.dirname(proc) != k.pdir:
                        continue
                    e = k.procs.get(os.path.basename(proc))
                    if not e or not _holds(k.K, e, name[1:], root):
                        os.unlink(mark)
                        k.log(f'srv: removed {mark}: {proc} does not hold that role')
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as x:
            k.log(f'srv: the marks in {root} could not be looked at: {x}')


def moved(k, old, new):
    """The instance at old was renamed new: the marks that led there follow."""
    _remark(k, old, new)


def start_sweeper(k):
    """The top kernel only: one sweep now, then one every EVERY s until stop_sweeper. Started again, nothing happens."""
    old = getattr(k, 'sweep_stop', None)
    if old is not None and not old.is_set():
        return
    try:
        top = aos_srv.top_of(k.K)
    except ValueError as x:
        k.log(f'srv sweep: {x}')
        return
    if top != k.K:
        return
    stop = k.sweep_stop = threading.Event()
    first = sweep(k, top, top)
    if first:
        k.log(f'srv sweep: {first}')

    def rounds(last):
        while not stop.wait(EVERY) and not k.closed:
            why = sweep(k, top, top)
            if why and why != last:      # the same failure every round is said once
                k.log(f'srv sweep: {why}')
            last = why

    threading.Thread(target=rounds, args=(first,), daemon=True).start()


def stop_sweeper(k):
    if getattr(k, 'sweep_stop', None) is not None:
        k.sweep_stop.set()


def started(k):
    """A kernel that begins to serve: the links of its procs with a role put right; the top one starts sweeping."""
    _tidy_marks(k)
    for e in list(k.procs.values()):
        tell(k, e)
    start_sweeper(k)


def _holder(k, root, role, tree, me):
    """-> (kernel root, id, entry) of a proc other than me that holds role for the tree of tree, at the kernel root or below
    it; None: none."""
    procs = k.procs if root == k.K else _registry(os.path.join(root, 'kernel'))
    for i, e in list(procs.items()):
        if (root, i) != me and _holds(root, e, role, tree):
            return root, i, e
        below = os.path.join(root, 'kernel', 'procs', i)
        if e.get('kind') == 'exec' and not os.path.islink(below):
            found = _holder(k, below, role, tree, me)
            if found:
                return found
    return None


def _why_not(k, root, folder, i, e, role):
    """'' when the proc i may be given role for the tree of root (under the flock), else why not."""
    if not e.get('staging'):      # one being written may repeat a role: the old one still has it (aos-mv)
        found = _holder(k, root, role, root, (k.K, i)) or _holder(k, k.K, role, root, (k.K, i))
        if found:
            at, other, x = found
            return (f'the role {role} is held by {os.path.join(at, "kernel", "procs", other)} ({x.get("status")}); '
                    f'take it away first: aos req {shlex.quote(at)} kernel srv --rm {other}')
        why = _taken(folder, os.path.join(folder, role), os.path.join(k.pdir, i))
        if why:
            return f'{why}: take it away first'
    there = folder
    while not os.path.lexists(there):
        there = os.path.dirname(there)
    if not os.path.isdir(there) or not os.access(there, os.W_OK | os.X_OK):
        why = f'{folder} cannot be written'
        if root != k.K and root == aos_srv.chain(k.K)[-1]:
            words = ['aos', 'req', k.K, 'kernel', 'srv', '--under', k.K, i, role]
            why += f'; to serve only the tree of {k.K}: {shlex.join(words)}'
        return why
    return ''


def _set(e, srv, local):
    for key, value in (('srv', srv), ('srv_local', local)):
        if value:
            e[key] = value
        else:
            e.pop(key, None)


def _under(found, path):
    """The one of the kernel roots found that the absolute path names, as written, else by real path; None: none."""
    if not os.path.isabs(path) or '\0' in path:
        return None
    same = [r for r in found if r == os.path.normpath(path)] or [r for r in found if os.path.realpath(r) == os.path.realpath(path)]
    return same[0] if same else None


def call(k, rest, out):
    """`srv [--under <kernel>] <id> <role>` and `srv --rm <id>` on kernel k. Success prints nothing."""
    remove, under = len(rest) == 2 and rest[0] == '--rm', None
    if len(rest) > 1 and rest[0] == '--under':
        under, rest = rest[1], rest[2:]
    elif rest and rest[0].startswith('--under='):
        under, rest = rest[0][len('--under='):], rest[1:]
    if len(rest) != 2 or (not remove and rest[0].startswith('-')) or (under is not None and rest[0] == '--rm'):
        raise L.UsageError(USAGE)
    i, role = (rest[1], None) if remove else rest

    def no(why):
        return k.fail(out, f'kernel srv: {why}; nothing changed')

    with k.lock:
        e = k.procs.get(i)
        if not e:
            return no(f'no proc "{i}"')
        if e['kind'] != 'exec':
            return no(f'{i} was added, not started by this kernel: it can hold no role here')
        if not k.registry_on:
            return no('the registry of this kernel is off: it would forget the role')
        if not remove and aos_srv.role_why(role):
            return no(aos_srv.role_why(role))
        found = aos_srv.chain(k.K)
        root = found[-1] if under is None else _under(found, under)
        if not remove and root is None:
            return no(f'--under {under}: give this kernel or one above it, as an absolute path: {", ".join(found)}')
        old, proc = (e.get('srv'), e.get('srv_local')), os.path.join(k.pdir, i)
        if remove and not _role(e):
            return no(f'{i} has no role')
        local = None if remove or root == found[-1] else {'role': role, 'up': found.index(root)}
        new = (None if remove or local else role, local)
        if not remove and old == new:
            try:
                why = _sync(k, e)
            except (OSError, ValueError) as x:
                why = str(x)
            return no(f'{i} has this role already, but: {why}') if why else 0
        try:
            old_role, old_root = _role(e), None
            with contextlib.suppress(ValueError):      # nothing at that distance: no link or mark of it to take away
                served = aos_srv.serves(k.K, e)
                old_root = served and served[1]
            changed = False
            # The old link goes before the list says so: cut in between, the next start puts it back; the other way round nobody
            # would know whose it is. Never two flocks at once.
            try:
                if role:
                    folder = _folder(root)
                    with _locked(root):
                        why = _why_not(k, root, folder, i, e, role)
                    if why:
                        return no(why)
                if old_root:
                    old_folder = _folder(old_root)
                    with _locked(old_root):
                        changed = True
                        _drop(old_folder, old_role, proc)
                if role:
                    with _locked(root):
                        why = _why_not(k, root, folder, i, e, role)      # somebody may have taken it just now
                        if why:
                            raise OSError(why)
                        changed = True
                        why = _put_mark(folder, role, proc, e.get('staging')) if local else ''
                        if why:
                            raise OSError(why)
                        _set(e, *new)
                        k.save()
                if remove:
                    changed = True
                    _set(e, *new)
                    k.save()
                if old_root and old[1] and not (local and (old_role, old_root) == (role, root)):
                    with _locked(old_root):
                        _drop_mark(old_folder, old_role, proc)
                if role:
                    with _locked(root):
                        why = ''
                        if _up(e):
                            why = _post(folder, role, proc)
                        else:      # not running: a link made by hand goes, the next start makes it
                            _drop(folder, role, proc)
                        if why:
                            raise OSError(why)
            except OSError:
                if changed:      # put back: the new mark, the entry and the list, then the old mark and link
                    if local:
                        with contextlib.suppress(OSError), _locked(root):
                            _drop_mark(folder, role, proc)
                    _set(e, *old)
                    with contextlib.suppress(OSError):
                        k.save()
                    with contextlib.suppress(OSError, ValueError):
                        _sync(k, e)
                raise
        except (OSError, ValueError) as x:
            return no(str(x))
        if old[1]:
            _marks_again(k)      # a staging entry may hold the same role: its mark now
    return 0
