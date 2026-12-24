# nsinner.py: the box inside the box -- the bwrap argv that runs one command (the shell tool's) of an agent that is itself shut in.
# "shell: the shell tool" in aos-spec/proc/ns (main-detail; how: impl). Not a proc: no list file, no kernel, no record. Built for
# code a model writes: it sees the cwd, the ro and rw folders the agent's own list names, a fresh /tmp, $AOS_HOME and sys (ro).
# Never the agent's instance; what is found in those folders of other procs' folders (a kernel folder) and of socks is covered
# unless the list names it; no network unless the list says so under "shell". Its own pid, ipc, uts and cgroup namespaces, no new user
# namespaces. All is read as the agent sees it, so the outer box bounds it: what is read only or hidden there stays so here.
# Never reuses kernnsneed.needed (it adds the source folder). Failure: a reason, never a guess.
import collections, os, shutil, stat, time

import kernnsneed
import nsbwrap
import nslist

NPROC = 256             # RLIMIT_NPROC of the command, set inside the box by `ulimit -u` (before that, bwrap's own clone would count the whole account)
FSIZE = 1 << 30         # RLIMIT_FSIZE: the biggest file the command can write (1 GiB)
OOM_ADJ = 1000          # oom_score_adj: the command and what it starts are the first the system kills
FLAGS = ['--unshare-all', '--unshare-user', '--disable-userns', '--unshare-pid', '--unshare-ipc', '--unshare-uts',
         '--unshare-cgroup', '--new-session', '--die-with-parent']
LOOK = 6.0              # seconds one call may look through the folders for socks and kernel folders; the cwd first, at most half of it
COVERS = 500            # how many of them one folder may hold; more counts as not looked through
under = nslist.under
depth = nsbwrap.depth


def limit_self():
    """For Popen's preexec_fn: the file size limit and oom_score_adj, set before bwrap runs (they stay on everything inside)."""
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (FSIZE, FSIZE))
    with open('/proc/self/oom_score_adj', 'w') as fh:
        fh.write(str(OOM_ADJ))


def _same(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def within(p, me):
    """p is the instance me or below it, also by another name of it."""
    while me:
        if p == me or _same(p, me):
            return True
        up = os.path.dirname(p)
        if up == p:
            break
        p = up
    return False


def _door(p):
    """p is where requests are taken: a unix socket, or one of the pipes .in and .out ("Two ways to send a request" in aos-spec/base/req)."""
    try:
        m = os.lstat(p).st_mode
    except OSError:
        return False
    return stat.S_ISSOCK(m) or (stat.S_ISFIFO(m) and p.endswith(('.in', '.out')))


def _shut(d):
    """The folder d is there but cannot be looked into: a command that owns it could open it again with chmod."""
    return os.path.isdir(d) and not os.access(d, os.R_OK | os.X_OK)


def links_of(q):
    """[(link, its content)] of every link on the way to q; none when that cannot be told."""
    try:
        return kernnsneed.link_chain(q)[0]
    except (nslist.NsError, OSError):
        return []


def moved_by(q, writable):
    """A link on the way to q that lies where the command may write (it may have made it, to be given what it leads to), or ''."""
    return next((lp for lp, _ in links_of(q) if any(under(lp, w) for w in writable)), '')


def look(top, me, places, named, skip, until):
    """Look through the folder top, what is near first, following no link. -> (the paths in it to cover, whether all was looked at
    by until; None: top itself cannot be listed). Covered: kernel folders (X/kernel holding procs) and doors (_door) that neither a
    path of the list (places) nor one of "shell"."sock" (named: with all below it) names, folders that cannot be looked into, and
    always the instance me. skip: looked at elsewhere, or known."""
    is_named = lambda p: any(under(p, n) for n in named)
    if _shut(top):
        return [], None

    def cover(p):      # what is named deeper is given all the same, so it is looked through
        found.append(p)
        todo.extend((q, is_named(q)) for q in {*places, *named} if q != p and under(q, p) and os.path.isdir(q))

    found, todo = [], collections.deque([(top, is_named(top))])
    while todo:
        d, free = todo.popleft()      # free: at or below a named path, so only me is covered
        if time.monotonic() > until or len(found) > COVERS:
            return found, False
        if _shut(d):
            if free:
                continue
            cover(d)
            continue
        try:
            it = os.scandir(d)
        except OSError:      # gone since
            continue
        with it:
            for n, e in enumerate(it):
                if n % 512 == 511 and time.monotonic() > until:
                    return found, False
                p = e.path
                try:
                    if e.is_symlink() or p in skip:
                        continue
                    f = free or p in named
                    if not e.is_dir(follow_symlinks=False):
                        if not f and not e.is_file(follow_symlinks=False) and _door(p):
                            found.append(p)
                    elif me and e.name == os.path.basename(me) and _same(p, me):
                        found.append(p)
                    elif not f and p not in places and e.name == 'kernel' and os.path.isdir(os.path.join(p, 'procs')):
                        cover(p)
                    else:
                        todo.append((p, f))
                except OSError:
                    continue
    return found, len(found) <= COVERS


def _strs(v):
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


def _paths(v):
    """Paths as written in a list -> [(absolute path, its real path)]."""
    return [(q, os.path.realpath(q)) for p in _strs(v) for q in nslist.place_paths(p)]


def _never(r):
    """Why the listed real path r is not given to a command, or ''."""
    if r in ('/', '/dev') or any(under(r, d) for d in ('/proc', '/sys', '/dev/pts', '/dev/ptmx')):
        return 'the box of a command has its own /dev and /proc and no /sys; name the folders below / that it needs'
    if r in ('/tmp', os.path.realpath('/tmp')):
        return '/tmp is the command\'s own'
    return ''


class Box:
    """What the box of one command gets of the outside. rec: the agent's record as an object (its merged list; {}: nothing listed);
    me: its instance (real, '' for none); cwd: real; home: $AOS_HOME or ''. notes: what of the list is not given, and why."""

    def __init__(self, rec, me, cwd, home):
        fs = rec.get('fs') if isinstance(rec.get('fs'), dict) else {}
        shell = rec.get('shell') if isinstance(rec.get('shell'), dict) else {}
        self.net = shell.get('net') == 'on' and rec.get('net') != 'off'
        self.me, self.cwd, self.notes = me, cwd, []
        self.sys = nslist.place_paths('sys')
        rw = _paths(fs.get('rw'))
        self.writable = [cwd] + [r for _, r in rw]
        home = '' if home and self._moved(home, '$AOS_HOME is') else home
        self.home = os.path.realpath(home) if home else ''
        self.base = {os.path.realpath(d) for d in self.sys} | ({self.home} if home else set())      # given read only, not looked through
        self.places, self.covers, written = {}, set(), [home] if home else []      # places: {real path: ro, rw or dev}
        self.why = ''      # why nothing may run
        for kind, es in (('ro', _paths(fs.get('ro'))), ('rw', rw)):      # rw last: of a path in both it wins
            for q, r in es:
                if self._listed(kind, q, r):
                    written.append(q)
        self.cwd_kind = 'ro' if any(r == cwd for _, r in _paths(fs.get('ro'))) and not any(r == cwd for _, r in rw) else 'rw'
        socks = [(q, r) for q, r in _paths(shell.get('sock')) if not self._moved(q)]
        self._look([r for _, r in socks])
        written += [q for q, r in socks if self._named(q, r)]
        for c in list(self.covers):      # one inside another says nothing more
            if c not in self.places and self.holder(os.path.dirname(c))[1] == 'cover':
                self.covers.discard(c)
        self.pins = self._pins()
        self.links = self._links(written)

    def _pins(self):
        """The folders on the way to what is covered or placed, from the writable place that holds them: bound onto themselves, so
        that a command cannot move one (and with it a covered folder to a path the list names, or the cwd from under its name)."""
        out, fixed = set(), {self.cwd, *self.base, *self.places, *self.covers}
        for p in (self.cwd, *self.places, *self.covers):
            a = os.path.dirname(p)
            while a not in fixed and a not in out and self.holder(a)[1] == 'rw':
                out.add(a)
                a = os.path.dirname(a)
        return out

    def _moved(self, q, names='the list names'):
        lp = moved_by(q, self.writable)
        if lp:
            self.notes.append(f'{names} {q}, but the command does not get it: {lp} on the way is a link in a folder a command may '
                              'write, so it may lead anywhere; whoever wrote the list can name the real path')
        return bool(lp)

    def _listed(self, kind, q, r):
        """Take in the path q (real r) of the list's ro or rw. -> whether its name q is wanted inside."""
        if r in self.base or r == self.cwd:
            return True
        if self._moved(q):
            return False
        why = _never(r)
        if not why and within(r, self.me):
            why = 'it is in this agent\'s own instance'
        if not why and not os.path.exists(r):
            why = 'it is not there'
        if why:
            self.notes.append(f'the list names {q}, but the command does not get it: {why}')
        elif not _door(r):      # a sock: only by "shell"."sock"
            dev = kind == 'rw' and under(r, '/dev') and nslist.is_device(r)
            self.places[r] = 'dev' if dev else kind
            return True
        return False

    def holder(self, p):
        """The deepest of what is placed that holds p -> (its path, its kind), ('', '') for none; a cover: kind 'cover'."""
        every = {**{b: 'ro' for b in self.base}, self.cwd: self.cwd_kind, **self.places, **{c: 'cover' for c in self.covers}}
        return max(((d, k) for d, k in every.items() if under(p, d)), key=lambda e: depth(e[0]), default=('', ''))

    def _look(self, named):
        """Look through the cwd and the listed folders that lie in no other; put what is to be covered in covers."""
        end, half = time.monotonic() + LOOK, time.monotonic() + LOOK / 2
        tops = [r for r in self.places if os.path.isdir(r) and not any(o != r and under(r, o) for o in (*self.places, self.cwd))]
        for n, top in enumerate([self.cwd] + sorted(tops, key=depth)):
            now = time.monotonic()
            until = half if n == 0 else now + max(0.0, end - now) / (len(tops) - n + 1)      # each an equal share of what is left
            skip = (self.base | {self.cwd}) - {top}
            found, whole = look(top, self.me, self.places, named, skip, until)
            if whole or any(under(top, n) for n in named):
                self.covers.update(found)
            elif top == self.cwd and (whole is None or len(found) > COVERS):
                self.why = (f'the cwd {top} cannot be listed' if whole is None else
                            f'the cwd {top} holds more than {COVERS} socks, request pipes and kernel folders') + ', so they cannot be hidden'
            elif top == self.cwd:
                self.covers.update(found)
                self.notes.append(f'the cwd {top} is too big to look through at each command: socks and folders of other procs '
                                  'deep in it, if there are any, are not hidden')
            else:
                for r in [r for r in self.places if under(r, top)]:
                    del self.places[r]
                    self.notes.append(f'the list names {r}, but the command does not get it: {top} cannot be listed, or is too big to '
                                      'look through for socks at each command; whoever wrote the list can name a smaller folder, or name '
                                      'it in "shell"."sock" too (then all in it is given)')
        if self.me and self.holder(self.me)[0]:      # whether it was come across or not
            self.covers.add(self.me)

    def _named(self, q, r):
        """Give the path q (real r) of "shell"."sock": a sock by itself; a folder only where the list gives it, also inside a
        cover. -> whether its name q is wanted inside."""
        if within(r, self.me):
            pass
        elif _door(r) or os.path.isfile(r):
            self.covers.discard(r)
            self.places.setdefault(r, 'ro')
            return True
        elif self.holder(r)[1] != 'cover' and any(under(d, r) for d in (self.cwd, *self.places)):      # above what it has
            return True
        elif os.path.isdir(r) and not _never(r):
            if self.holder(r)[1] != 'cover':
                if self.holder(r)[0]:
                    return True
            else:
                kinds = [(depth(d), k) for d, k in [(self.cwd, self.cwd_kind), *self.places.items()] if under(r, d)]
                if kinds:
                    self.places[r] = max(kinds)[1]
                    return True
        self.notes.append(f'the list names {q} for the shell, but the command does not get it: this agent does not see it, or it is '
                          'its own instance')
        return False

    def _links(self, written):
        """The links on the way to each written path, to be made inside as the same links: {the link: its content}, without
        those that are there already."""
        out = {}
        for q in written:
            for lp, to in links_of(q):
                if self.holder(lp)[1] in ('', 'cover') and lp not in self.places:
                    out[lp] = to
        return out

    def argv(self, tmp, proc):
        """-> the bwrap words up to and including `--`; the command follows. tmp: the folder bound at /tmp; proc: also a fresh /proc
        (of the inner pid namespace; the outer /proc is never bound). The env inside is the one bwrap is started with."""
        a = [nsbwrap.bwrap_path()] + FLAGS + (['--share-net'] if self.net else [])
        a += ['--dev', '/dev'] + (['--proc', '/proc'] if proc else [])
        links = dict(self.links)
        binds = [('/tmp', 'rw', tmp), (self.cwd, self.cwd_kind, self.cwd)] + [(r, k, r) for r, k in self.places.items()]
        binds += [(a, 'rw', a) for a in self.pins]
        for d in self.sys:
            if os.path.islink(d):      # /bin -> usr/bin and the like: made as the same link
                links[d] = os.readlink(d)
            elif d != self.cwd:
                binds.append((d, 'ro', d))
        binds += [(self.home, 'ro', self.home)] if self.home and self.home != self.cwd else []
        binds += [(c, 'cover', c) for c in self.covers if os.path.lexists(c)]      # a sock may be gone since
        shut = []
        for dst, kind, src in sorted(binds, key=lambda b: depth(b[0])):      # deeper last, so what is deeper wins
            if kind != 'cover':
                a += [{'ro': '--ro-bind', 'rw': '--bind', 'dev': '--dev-bind'}[kind], src, dst]
            elif os.path.isdir(dst):
                way = any(p != dst and under(p, dst) for p in [b[0] for b in binds if b[1] != 'cover'] + list(links))
                a += ['--perms', '0111' if way else '0000', '--tmpfs', dst]      # nothing to list; only the way through
                shut.append(dst)
            else:
                a += ['--ro-bind', '/dev/null', dst]
        for lp, to in links.items():
            a += ['--symlink', to, lp]
        for dst in shut:
            a += ['--remount-ro', dst]
        return a + ['--chdir', self.cwd, '--']


def make(cwd, tmp, home, env, program, rec=None, me=''):
    """program: [shell, '-c', command]; env: the whole environment inside (start what is returned with it); rec, me: the agent's
    record and its instance (see Box). -> (the full argv that runs it inside the inner box, '', notes), or (None, why it cannot be
    made, notes). Each way is tried first with a harmless command: with a fresh /proc, and when this machine refuses that (a
    nested user namespace may), without any /proc. Never the outer /proc, never without the pid namespace."""
    if not nsbwrap.bwrap_path():
        return None, 'there is no bwrap (bubblewrap) on the PATH', []
    if cwd == '/':
        return None, 'the cwd is /: only a folder below it can be given writable', []
    box = Box(rec or {}, os.path.realpath(me) if me else '', cwd, home)
    if box.why:
        return None, box.why, box.notes
    why = ''
    for proc in (True, False):
        a = box.argv(tmp, proc)
        why = nsbwrap.run_probe(a + program[:1] + ['-c', ':'], env)
        if not why:
            return a + [program[0], '-c', f'ulimit -u {NPROC} && exec "$@"', 'ulimit'] + program, '', box.notes
    return None, f'bwrap cannot make the box here ({why}; unprivileged user namespaces off?)', box.notes


def encloses(cwd, other):
    """True when other is cwd or below it (then the box would give the command a writable way to it)."""
    return other == cwd or other.startswith(cwd.rstrip('/') + '/')


def drop(tmp):
    """Remove the folder tmp and all in it, also what the command made read only."""
    for d, ds, _fs in os.walk(tmp):
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    shutil.rmtree(tmp, ignore_errors=True)
