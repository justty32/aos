# hostlib.py: one proc ("the host", DOMAIN host) holding many small objects, each a proclib.Proc with its own root, .sock, state and domain word.
#
# Two assumptions the user has not confirmed:
# (1) What must last is a file on disk, written by the object before it answers; the host keeps nothing but the list of its objects.
# (2) A value an object keeps is changed by asking the object, and a change based on an old version is refused by the object
#     (the counter has only "inc", so there is nothing to refuse there).
import itertools, json, os, re, resource, select, socket, stat, struct, sys, threading, time, types

import aos_lib as L
import proclib
from aos_file import write_file

# The host's limits, set once at start (they are inherited by whatever an object runs).
NOFILE_WANT = 65536                                             # RLIMIT_NOFILE soft: min(hard, this)
DATA_MB = int(os.environ.get('AOS_HOST_DATA_MB') or 1024)       # RLIMIT_DATA of the whole process in MB; 0 = none
STACK = 256 * 1024                                              # the stack of every thread started from then on

LOAD_WAIT = 10       # a load or hold request waits this long for the object
STOP_WAIT = 2        # calls of a stopping object get this long to finish
HOST_WAIT = 3        # the host, stopping, waits this long for all of its objects
GRANT_WAIT = 5       # a granted hold nobody connects to is undone; also how long a new hold waits for the old object
NAME = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}')
WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')
RESERVED = ('ctl', 'state', 'status', 'log', 'help', 'ext', 'src')


class Refused(Exception):
    """A request the host says no to (exit 1, the text says why)."""


def why_of(e):
    return L.one_line(f'{type(e).__name__}: {e}', 300)


def quietly(say, step):
    """A step that runs the object's code: whatever it raises, SystemExit too, is one line in the log."""
    try:
        step()
    except BaseException as e:
        say(f'while stopping: {why_of(e)}')


def bounded(say, step, secs):
    t = threading.Thread(target=quietly, args=(say, step), daemon=True)
    t.start()
    t.join(secs)
    return not t.is_alive()


# ---------- loading object files ----------

_mods, _mods_lock, _serial = {}, threading.Lock(), itertools.count(1)


def load_file(path):
    """The module of the file, under a private name; one version of it (realpath, mtime_ns, size) is executed once and shared."""
    path = os.path.realpath(path)
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size)
    with _mods_lock:
        slot = _mods.setdefault(key, {'lock': threading.Lock(), 'mod': None})
    with slot['lock']:
        if slot['mod'] is None:
            mod = types.ModuleType(f'_aoshost_{next(_serial)}')
            mod.__file__ = path
            sys.modules[mod.__name__] = mod
            try:
                with open(path, 'rb') as fh:
                    exec(compile(fh.read(), path, 'exec'), mod.__dict__)
            except BaseException:
                del sys.modules[mod.__name__]
                raise
            slot['mod'] = mod
        return slot['mod']


class _End(threading.Event):
    """A Proc's end event which also tells the host."""
    def __init__(self, told):
        super().__init__()
        self.told = told

    def set(self):
        super().set()
        self.told()


class Obj:
    """One hosted object. state: starting, running, stopping, stopped, failed."""
    def __init__(self, host, root, file, args, name=None):
        self.host, self.root, self.file, self.args, self.name = host, root, file, list(args), name
        self.kind = 'held' if name is None else 'inside'
        self.state, self.reason = 'starting', ''
        self.proc, self.srvs, self.calls = None, [], 0
        self.lock = threading.RLock()
        self.local = threading.local()
        self.stopreq = False
        self.ready, self.done = threading.Event(), threading.Event()
        self.pid, self.conn, self.lines = None, None, []       # held only: the holder's pid, its connection, lines before it came
        self.send_lock = threading.Lock()

    def start(self):
        threading.Thread(target=self._load, daemon=True).start()

    # -- the object's log: inside -> the host's log, held -> down the holder's connection

    def log(self, domain, msg):
        if self.kind == 'inside':
            return L.logline(domain, f'{self.name}: {msg}')
        line = f'{L.now_ts()} {domain}: {msg}\n'.encode('utf-8', 'replace')
        with self.send_lock:
            if self.conn is None:
                if len(self.lines) < 100:
                    self.lines.append(line)
                return
            self._send(line)

    def _send(self, data):
        try:
            self.conn.sendall(data)        # the socket has a short timeout; on any error the line is dropped
        except OSError:
            pass

    def attach(self, conn):
        conn.settimeout(0.2)
        with self.send_lock:
            if self.done.is_set():
                conn.close()
                return
            self.conn = conn
            for line in self.lines:
                self._send(line)
            self.lines = []
        threading.Thread(target=self._watch, args=(conn,), daemon=True).start()

    def _watch(self, conn):
        """Until the whole connection is gone (the holder ended, or we closed it)."""
        try:
            po = select.poll()
            po.register(conn.fileno(), select.POLLHUP | select.POLLERR)
            po.poll()
        except (OSError, ValueError):
            pass
        self.stop('hold')

    # -- loading

    def _load(self):
        self.enter()       # loading counts as a call of the object: a hung new() must not be loaded over
        try:
            self._load_it()
        except BaseException as e:
            self.state, self.reason = 'failed', why_of(e)
            L.logline('host', f'{self.name or self.root}: cannot start: {self.reason}')
            self.stop('failed')
        finally:
            self.leave()
            self.ready.set()

    def _make(self):
        mod = load_file(self.file)
        if hasattr(mod, 'proc'):
            p = mod.proc(self.root, *self.args)
            if not isinstance(p, proclib.Proc) or p.root != self.root or not WORD.fullmatch(p.DOMAIN) or p.DOMAIN in RESERVED:
                raise TypeError('proc(root, ...) did not give a proclib.Proc of that root with a domain word')
            return p
        if not hasattr(mod, 'new'):
            raise TypeError('the file has neither new(dir, ...) nor proc(root, ...)')
        stem = os.path.splitext(os.path.basename(self.file))[0]
        if not WORD.fullmatch(stem) or stem in RESERVED:
            raise ValueError(f'{stem!r} cannot be the domain word: rename the file')
        args = self.args

        class Made(proclib.Proc):
            DOMAIN = stem

            def __init__(self, root):
                super().__init__(root)
                self.call = mod.new(self.dir, *args)

            def dom(self, argv, stdin, out):
                return self.call(argv, stdin, out)

        return Made(self.root)

    def _load_it(self):
        os.makedirs(self.root, exist_ok=True)
        p = self._make()
        with self.lock:
            if self.stopreq:
                return
            p.log = lambda msg: self.log(p.DOMAIN, msg)
            p.stop = lambda kill=False: self.stop('ctl')     # ctl stop, or the object stopping itself
            p.end = _End(lambda: self.stop('ctl'))
            handle, dom = self._guard(p.handle), self._guard(p.dom)
            p.dom = dom
            self.proc = p
            sock, dsock = os.path.join(self.root, '.sock'), os.path.join(p.dir, '.sock')
            if getattr(p, 'SERVES', False):      # it opens its sockets itself in up() (agentobj.py); its calls are not guarded here
                pass
            elif p.ext:
                self.srvs.append(L.serve(dsock, dom, p.DOMAIN))
                p.register()
                self.srvs.append(p.ext.serve(self.root, p.DOMAIN))
                self.srvs.append(L.serve(sock, self._top(handle), p.DOMAIN))
            else:
                self.srvs.append(L.serve(sock, self._top(handle), p.DOMAIN))
                self.srvs.append(L.serve(dsock, dom, p.DOMAIN))
        p.up()
        with self.lock:
            if not self.stopreq:
                if p.state_text is None:
                    p.set_state('running')
                self.state = 'running'

    # -- calls

    def enter(self):
        depth = getattr(self.local, 'depth', 0)
        self.local.depth = depth + 1
        if depth == 0:
            with self.lock:
                self.calls += 1

    def leave(self):
        self.local.depth -= 1
        if self.local.depth == 0:
            with self.lock:
                self.calls -= 1

    def _guard(self, fn):
        """Whatever a handler of the object does wrong costs that call only."""
        def handler(argv, stdin, out):
            bad = None
            self.enter()
            try:
                rc = fn(argv, stdin, out)
            except SystemExit:
                bad = 'the object tried to end the process (sys.exit); only this call failed'
            except MemoryError:
                bad = 'out of memory: this call failed, the host goes on'      # said below, once the traceback is let go
            finally:
                self.leave()
            if bad is None and (type(rc) is not int or not 0 <= rc <= 255):
                bad = f'the object returned {L.one_line(repr(rc), 80)}, not an exit code 0..255'
            return proclib.reply(out, 1, bad) if bad else rc
        return handler

    def _top(self, handle):
        """X/.sock: the two words the host answers itself, so they never wait for the object's code."""
        def top(argv, stdin, out):
            if argv == ['ctl', 'stop']:
                try:
                    self.stop('ctl')
                except OSError as e:
                    return proclib.reply(out, 1, f'cannot write the host\'s list ({e}); nothing done')
                return 0
            if argv == ['log'] and self.kind == 'inside':
                return proclib.reply(out, 1, f'{self.root} keeps no log of its own; its lines are in the host\'s log '
                                             f'({os.path.join(self.host.root, "log")})')
            return handle(argv, stdin, out)
        return top

    # -- stopping

    def stop(self, why):
        """why: ctl (stays off), unload, hold (the holder is gone), host, failed. Returns at once; done is set at the end."""
        if why == 'ctl' and self.kind == 'inside' and not self.stopreq:
            self.host.set_on(self.name, False)      # written before the answer
        with self.lock:
            if self.stopreq:
                return
            self.stopreq = True
            if self.state != 'failed':
                self.state = 'stopping'
        threading.Thread(target=self._shut, args=(why,), daemon=True).start()

    def _shut(self, why):
        p = self.proc
        wait = getattr(p, 'STOP_WAIT', STOP_WAIT)
        end = time.monotonic() + wait
        if p is not None:
            say = lambda m: self.log(p.DOMAIN, m)
            if why != 'failed':
                threading.Thread(target=quietly, args=(say, lambda: type(p).stop(p, why in ('host', 'hold'))), daemon=True).start()
                p.end.wait(wait)
            L.each_step(say, lambda: L.stop_serving_all(self.srvs, max(end - time.monotonic(), 0)))
            for srv in self.srvs:       # calls still running: their callers get a cut reply, not silence
                with srv.cv:
                    for c in list(srv.conns):
                        try:
                            c.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
            p.set_state = lambda s: None
            if why != 'failed':
                bounded(say, p.down, 0.5)
        try:
            os.unlink(os.path.join(self.root, 'state'))
        except OSError:
            pass
        if p is not None:
            say('stopped')
        with self.send_lock:
            self.done.set()
            if self.conn is not None:
                try:
                    self.conn.shutdown(socket.SHUT_RDWR)       # the holder (socat) sees the end and ends
                except OSError:
                    pass
                self.conn.close()
        with self.lock:
            if self.state != 'failed':
                self.state = 'stopped'


class Host(proclib.Proc):
    DOMAIN = 'host'
    ROWS = [('load <name> [<file> <arg>...]', 'take on an object, or start a listed one that is stopped'),
            ('unload <name>', 'stop an object and take it out of the list; its folder stays'),
            ('ls [-j]', 'the objects: name, inside|held, state, root, why it failed'),
            ('hold <pid> <root> <file> <arg>...', 'what held/.exec asks: serve this root while that process is connected')]

    def __init__(self, root):
        super().__init__(root)
        threading.stack_size(STACK)
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = NOFILE_WANT if hard == resource.RLIM_INFINITY else min(hard, NOFILE_WANT)
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want, hard))
        if DATA_MB > 0:
            _, hard = resource.getrlimit(resource.RLIMIT_DATA)
            want = DATA_MB << 20 if hard == resource.RLIM_INFINITY else min(hard, DATA_MB << 20)
            resource.setrlimit(resource.RLIMIT_DATA, (want, hard))
        self.lock = threading.RLock()
        self.objs = {}          # root -> the latest Obj of it
        self.grants = {}        # holder pid -> Obj waiting for the connection
        self.list_path = os.path.join(self.dir, 'list.json')
        self.objs_dir = os.path.join(self.dir, 'objs')
        try:
            with open(self.list_path, encoding='utf-8') as fh:
                self.list = json.load(fh)
        except FileNotFoundError:
            self.list = {}
        self.hold_sock = None

    def root_of(self, name):
        return os.path.join(self.objs_dir, name)

    def save(self):
        write_file(self.list_path, json.dumps(self.list, indent=1) + '\n')

    def set_on(self, name, on):
        with self.lock:
            e = self.list.get(name)
            if e is None or e['on'] == on:
                return
            e['on'] = on
            try:
                self.save()
            except OSError:
                e['on'] = not on
                raise

    # -- start and stop

    def up(self):
        path = os.path.join(self.dir, 'hold.sock')
        if os.path.lexists(path):
            os.unlink(path)
        self.hold_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        L.unix_addr(path, self.hold_sock.bind)
        self.hold_sock.listen(64)
        threading.Thread(target=self._accept, daemon=True).start()
        with self.lock:
            for name, e in self.list.items():
                self._clear_left(self.root_of(name))
                if e['on']:
                    self._new(self.root_of(name), e['file'], e['args'], name)

    def _clear_left(self, root):
        """The .sock and state files a host that was killed left behind."""
        try:
            subs = [d for d in os.listdir(root)]
        except OSError:
            return
        for p in [os.path.join(root, 'state'), os.path.join(root, '.sock')] + [os.path.join(root, d, '.sock') for d in subs]:
            try:
                if not stat.S_ISDIR(os.lstat(p).st_mode):
                    os.unlink(p)
            except OSError:
                pass

    def stopping_now(self):
        with self.lock:
            if self.hold_sock is not None:
                try:
                    self.hold_sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                self.hold_sock.close()
            for o in list(self.objs.values()):
                o.stop('host')

    def wait_done(self):
        with self.lock:
            objs = list(self.objs.values())
        end = time.monotonic() + max([HOST_WAIT] + [getattr(o.proc, 'STOP_WAIT', 0) + 0.5 for o in objs])
        for o in objs:
            o.done.wait(max(end - time.monotonic(), 0))

    def down(self):
        try:
            os.unlink(os.path.join(self.dir, 'hold.sock'))
        except OSError:
            pass

    # -- objects

    def _free(self, root):
        """(under self.lock) May a new object be made at root? Raises Refused."""
        old = self.objs.get(root)
        if old is None:
            return
        if old.done.is_set():
            n = old.calls + getattr(old.proc, 'busy', int)()
            if n:
                raise Refused(f'{n} calls of the old one still run and may still write; only a restart of the host ends them')
        else:
            raise Refused(f'{root} has an object that is {old.state}')

    def _new(self, root, file, args, name=None):
        """(under self.lock)"""
        if self.stopping:
            raise Refused('the host is stopping')
        self._free(root)
        o = self.objs[root] = Obj(self, root, file, args, name)
        o.start()
        return o

    def _wait_stopping(self, root):
        o = self.objs.get(root)
        if o is not None and o.stopreq:
            o.done.wait(GRANT_WAIT)

    def _awaited(self, o):
        if not o.ready.wait(LOAD_WAIT):
            raise Refused(f'still starting after {LOAD_WAIT} s')
        if o.state == 'failed':
            raise Refused(o.reason)

    @staticmethod
    def _check_file(file):
        if not file.startswith('/') or not os.path.isfile(file):
            raise Refused(f'{file}: not an absolute path of a plain file')

    def load(self, name, file, args):
        if not NAME.fullmatch(name):
            raise Refused(f'{name!r} is not a name ([A-Za-z0-9_][A-Za-z0-9_.-], at most 64)')
        if file is not None:
            self._check_file(file)
        root = self.root_of(name)
        self._wait_stopping(root)
        with self.lock:
            e = self.list.get(name)
            if file is not None and e is not None:
                raise Refused(f'{name} is in the list already (nothing done)')
            if file is None and e is None:
                raise Refused(f'{name} is not in the list; give the file')
            o = self.objs.get(root)
            if o is not None and not o.done.is_set() and o.state != 'failed':
                raise Refused(f'{name} is {o.state} (nothing done)')
            self._free(root)
            new = {'file': file, 'args': args, 'on': True} if e is None else dict(e, on=True)
            self.list[name] = new
            try:
                self.save()
            except OSError:
                self.list.pop(name) if e is None else self.list.update({name: e})
                raise
            o = self._new(root, new['file'], new['args'], name)
        self._awaited(o)

    def unload(self, name):
        with self.lock:
            if name not in self.list:
                raise Refused(f'{name} is not in the list (nothing done)')
            o = self.objs.get(self.root_of(name))
        if o is not None:
            o.stop('unload')
            o.done.wait(STOP_WAIT + 2)
        with self.lock:
            e = self.list.pop(name, None)
            try:
                self.save()
            except OSError:
                self.list[name] = e
                raise
        return f'unloaded {name}; its folder is left: {self.root_of(name)}\n'

    def rows(self):
        with self.lock:
            for root, o in list(self.objs.items()):       # ended held ones are the kernel's business
                if o.kind == 'held' and o.done.is_set() and not o.calls + getattr(o.proc, 'busy', int)():
                    del self.objs[root]
            for name, e in sorted(self.list.items()):
                o = self.objs.get(self.root_of(name))
                yield name, 'inside', o.state if o else 'stopped', self.root_of(name), o.reason if o else ''
            for root, o in sorted(self.objs.items()):
                if o.kind == 'held' and not o.done.is_set():
                    yield os.path.basename(root), 'held', o.state, root, o.reason

    # -- held objects

    def hold(self, pid, root, file, args):
        self._check_file(file)
        if not pid.isdigit() or not root.startswith('/'):
            raise L.UsageError('hold <pid> <root> <file> <arg>...: the pid and an absolute root')
        pid, root = int(pid), os.path.normpath(root)
        if os.path.commonpath((root, self.root)) == root or os.path.commonpath((root, self.dir)) == self.dir:
            raise Refused(f'{root} is the host\'s own')
        with self.lock:
            old = self.objs.get(root)
            if old is not None and (old.pid == pid or (old.pid and not os.path.exists(f'/proc/{old.pid}'))):
                self.grants.pop(old.pid, None)
                old.stop('hold')
        if old is not None and not old.done.wait(GRANT_WAIT):
            raise Refused(f'{root} is held already ({old.state})')
        with self.lock:
            o = self._new(root, file, args)
            o.pid = pid
        try:
            self._awaited(o)
        except Refused:
            o.stop('hold')
            raise
        with self.lock:
            self.grants[pid] = o
        t = threading.Timer(GRANT_WAIT, self._ungrant, (pid, o))
        t.daemon = True
        t.start()

    def _ungrant(self, pid, o):
        with self.lock:
            if self.grants.get(pid) is not o:
                return
            del self.grants[pid]
        o.stop('hold')

    def _accept(self):
        while True:
            try:
                c, _ = self.hold_sock.accept()
            except OSError:
                if self.stopping or self.hold_sock.fileno() < 0:
                    return
                time.sleep(0.1)      # out of fds or memory: not for good
                continue
            pid = struct.unpack('3i', c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[0]
            with self.lock:
                o = self.grants.pop(pid, None)
            try:
                if o is None:
                    c.close()
                else:
                    o.attach(c)
            except (OSError, RuntimeError) as e:
                self.log(f'a holder\'s connection: {why_of(e)}')

    # -- words

    def dom(self, argv, stdin, out):
        rc = L.help_at(argv, self.ROWS, out, 'host')
        if rc is not None:
            return rc
        word, rest = (argv[0], argv[1:]) if argv else ('', [])
        try:
            if word == 'load' and rest:
                self.load(rest[0], rest[1] if rest[1:] else None, rest[2:])
            elif word == 'unload' and len(rest) == 1:
                out.write(self.unload(rest[0]))
            elif word == 'ls' and rest in ([], ['-j']):
                for name, kind, state, root, reason in list(self.rows()):
                    d = dict(name=name, kind=kind, state=state, root=root, **({'reason': reason} if reason else {}))
                    out.write((json.dumps(d) if rest else '\t'.join(d.values())) + '\n')
            elif word == 'hold' and len(rest) >= 3:
                self.hold(rest[0], rest[1], rest[2], rest[3:])
            else:
                raise L.unknown_word(word, self.ROWS, 'host')
        except Refused as e:
            return proclib.reply(out, 1, str(e))
        except OSError as e:
            return proclib.reply(out, 1, f'host {word}: {why_of(e)}')
        return 0
