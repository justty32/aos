# kernsrv.py: services post themselves -- a proc with a role has the link <top>/kernel/srv/<role> while it runs (aos-spec/proc/kernel/srv).
# <top> is the top root above the kernel (aos_srv.top_of). Lock order: the kernel's own lock, then a flock on the folder
# <top>/kernel (never nested; under it only link, pid and registry reads). The top kernel also sweeps: a link to a proc
# that is gone, under a kernel that is not running, is removed. Nothing here makes a start or an end fail.
import contextlib, fcntl, os, shlex, threading, time

import aos_lib as L
import aos_srv
import kernold
import kernreg

USAGE = 'usage: kernel srv <id> <role> | srv --rm <id>'
LOCK_WAIT = 1.0      # the flock is waited for at most this long, then why "busy"
EVERY = 2.0          # how often the top kernel sweeps


def _folder(k):
    """-> (top, the folder of the links). ValueError (why) when $AOS_SRV is bad, or a relative text in that folder would be
    read from another place than it is written for (bent in wf/tools/aos-srv)."""
    top = aos_srv.top_of(k.K)
    place = aos_srv.place()
    folder = os.path.join(top, place)
    if os.path.realpath(folder) != os.path.join(os.path.realpath(top), place):
        raise ValueError(f'{folder} is, or lies behind, a symbolic link')
    return top, folder


@contextlib.contextmanager
def _locked(top):
    fd = os.open(os.path.join(top, 'kernel'), os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        end = time.monotonic() + LOCK_WAIT
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise OSError(f'busy: another kernel holds the lock on {top}/kernel')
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


def _up(e):
    p = e.get('popen')
    return e['status'] == 'running' and p is not None and p.poll() is None


def _id(k, e):
    """The id of the entry e, None when it is not listed. Under k.lock: other threads add and remove entries."""
    with k.lock:
        return next((i for i, x in k.procs.items() if x is e), None)


def _sync(k, e, ended=False):
    """Bring the link of e's role in line with e: up while it runs, else gone when it leads to e. ended: its run is over,
    though e still says running (kernlib.mark_ended). -> '' or why there is no link; OSError, ValueError when it failed."""
    with k.lock:
        role = e.get('srv')
        i = _id(k, e) if role else None
        if i is None:
            return ''
        if os.path.basename(role) != role or role in ('', '.', '..'):      # a registry edited by hand
            return f'"{role}" is not a role name: no link'
        proc = os.path.join(k.pdir, i)
        top, folder = _folder(k)
        with _locked(top):
            if not ended and _up(e):
                if role not in aos_srv.ROLES:      # a name no longer taken: not posted, still taken away below
                    return f'"{role}" is not a role name this kernel takes: no link'
                why = _post(folder, role, proc)
                return f'no link for its role {role}: {why}' if why else ''
            _drop(folder, role, proc)
            return ''


def tell(k, e, ended=False):
    """_sync for a start or an end: never raises; what is wrong goes to the kernel's log, and a failure is tried again."""
    try:
        why = _sync(k, e, ended)
    except (OSError, ValueError) as x:
        why = f'the link of its role {e.get("srv")} could not be changed: {x}'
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
                for e in k.procs.values():
                    try:
                        _sync(k, e)
                    except OSError:
                        left = True
                        break      # the same folder and lock for all: not a wait for each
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


def sweep(k, base):
    """Remove the links into base (or below) whose kernel is not running, whose kernel's registry gives that proc this role,
    and whose recorded process is gone. One log line a link removed. -> '' or why something could not be done."""
    try:
        top, folder = _folder(k)
        names = sorted(os.listdir(folder))
    except FileNotFoundError:
        return ''
    except (OSError, ValueError) as x:
        return str(x)
    why = ''
    for role in names:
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
            with _locked(top):
                if _leads(folder, link) != proc or kernold.holder(kdir)[0]:
                    continue      # a running kernel keeps its own links
                e = _registry(kdir).get(os.path.basename(proc))
                if not e or e.get('srv') != role or not _gone(e, proc):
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
    sweep(k, path)
    try:
        _sync(k, e, ended=True)
    except OSError as x:
        return f'its link kernel/srv/{e.get("srv")} cannot be taken away: {x}'
    except ValueError:      # a bad $AOS_SRV: this kernel has made none
        pass
    return ''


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
    first = sweep(k, top)
    if first:
        k.log(f'srv sweep: {first}')

    def rounds(last):
        while not stop.wait(EVERY) and not k.closed:
            why = sweep(k, top)
            if why and why != last:      # the same failure every round is said once
                k.log(f'srv sweep: {why}')
            last = why

    threading.Thread(target=rounds, args=(first,), daemon=True).start()


def stop_sweeper(k):
    if getattr(k, 'sweep_stop', None) is not None:
        k.sweep_stop.set()


def started(k):
    """A kernel that begins to serve: the links of its procs with a role put right; the top one starts sweeping."""
    for e in list(k.procs.values()):
        tell(k, e)
    start_sweeper(k)


def _holder(k, root, role, me):
    """-> (kernel root, id, entry) of a proc other than me that has role, at the kernel root or below it; None: none."""
    procs = k.procs if root == k.K else _registry(os.path.join(root, 'kernel'))
    for i, e in list(procs.items()):
        if e.get('srv') == role and (root, i) != me:
            return root, i, e
        below = os.path.join(root, 'kernel', 'procs', i)
        if e.get('kind') == 'exec' and not os.path.islink(below):
            found = _holder(k, below, role, me)
            if found:
                return found
    return None


def _why_not(k, top, folder, i, e, role):
    """'' when the proc i may be given role (under the flock), else why not."""
    if not e.get('staging'):      # one being written may repeat a role: the old one still has it (aos-mv)
        found = _holder(k, top, role, (k.K, i)) or _holder(k, k.K, role, (k.K, i))
        if found:
            root, other, x = found
            return (f'the role {role} is held by {os.path.join(root, "kernel", "procs", other)} ({x.get("status")}); '
                    f'take it away first: aos req {shlex.quote(root)} kernel srv --rm {other}')
        why = _taken(folder, os.path.join(folder, role), os.path.join(k.pdir, i))
        if why:
            return f'{why}: take it away first'
    there = folder
    while not os.path.lexists(there):
        there = os.path.dirname(there)
    if not os.path.isdir(there) or not os.access(there, os.W_OK | os.X_OK):
        return f'{folder} cannot be written'
    return ''


def _set(e, role):
    if role:
        e['srv'] = role
    else:
        e.pop('srv', None)


def call(k, rest, out):
    """`srv <id> <role>` and `srv --rm <id>` on kernel k. Success prints nothing."""
    remove = len(rest) == 2 and rest[0] == '--rm'
    if len(rest) != 2 or (not remove and rest[0].startswith('-')):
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
        if not remove and role not in aos_srv.ROLES:
            return no(f'"{role}" is not a role name; the names are {", ".join(aos_srv.ROLES)}')
        old, proc = e.get('srv'), os.path.join(k.pdir, i)
        if remove and not old:
            return no(f'{i} has no role')
        if old == role:
            try:
                why = _sync(k, e)
            except (OSError, ValueError) as x:
                why = str(x)
            return no(f'{i} has this role already, but: {why}') if why else 0
        try:
            top, folder = _folder(k)
            with _locked(top):
                if remove:
                    _drop(folder, old, proc)
                else:
                    why = _why_not(k, top, folder, i, e, role)
                    if why:
                        return no(why)
                try:      # recorded and saved first, then the links
                    _set(e, role)
                    k.save()
                    if old and role:
                        _drop(folder, old, proc)
                    why = ''
                    if role and _up(e):
                        why = _post(folder, role, proc)
                    elif role:      # not running: a link made by hand goes, the next start makes it
                        _drop(folder, role, proc)
                    if why:
                        raise OSError(why)
                except OSError:
                    _set(e, old)
                    with contextlib.suppress(OSError):
                        k.save()
                    if old and _up(e):
                        with contextlib.suppress(OSError):
                            _post(folder, old, proc)
                    raise
        except (OSError, ValueError) as x:
            return no(str(x))
    return 0
