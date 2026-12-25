#!/usr/bin/env python3
# A live counter in Python behind X/.sock (X = env AOS_PROC_SELF), stdlib only; its values in X/state.json, written whole by rename.
# Modes (env OBJ_MODE): a cache never re-read; b re-read if stat changed; d b + version check + hash guard; e b + flock
import fcntl, hashlib, json, os, signal, socket, sys, time

HELP = """help: this list
get [key]: print one value, or all of them
set [--if-version N] key value: set a value
inc [--by N] [key]: add to a number (default key: count)
version: print the version number
state: print the proc state
status: same as state
log: the object keeps no log
ctl stop: stop
"""
class Obj:
    def __init__(self, root, mode='b'):
        self.root, self.mode = root, mode
        self.path = os.path.join(root, 'state.json')
        self.data, self.seen, self.hash, self.theirs = {'count': 0, '_v': 0}, None, None, 0
        self.pre_rename = None          # test hook: called between the check and the rename
        if os.path.exists(self.path):
            self.load()

    def sig(self):
        try:
            s = os.stat(self.path)
            return (s.st_mtime_ns, s.st_ino, s.st_size)
        except FileNotFoundError:
            return None

    def load(self):
        self.seen = self.sig()
        with open(self.path, 'rb') as f:
            raw = f.read()
        try:
            self.data = json.loads(raw)
            self.hash = hashlib.sha1(raw).digest()
        except ValueError:              # half-written by a person: keep the cache, try again next time
            self.seen = None

    def fresh(self):
        if self.mode != 'a' and self.sig() != self.seen:
            self.load()

    def save(self):
        """-> True, or False: the file was changed by someone else (mode d): kept beside, not written."""
        raw = json.dumps(self.data).encode()
        tmp = '%s.tmp%d' % (self.path, os.getpid())
        with open(tmp, 'wb') as f:
            f.write(raw)
        if self.mode == 'd' and self.hash is not None:
            with open(self.path, 'rb') as f:
                now = f.read()
            if hashlib.sha1(now).digest() != self.hash:
                self.theirs += 1
                with open('%s.theirs.%d' % (self.path, self.theirs), 'wb') as f:
                    f.write(now)
                os.unlink(tmp)
                return False
        if self.pre_rename:
            self.pre_rename()
        os.rename(tmp, self.path)
        self.hash, self.seen = hashlib.sha1(raw).digest(), self.sig()
        return True

    def change(self, key, fn, want=None):
        lock = None
        if self.mode == 'e':
            lock = os.open(self.path + '.lock', os.O_CREAT | os.O_RDWR, 0o600)
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            for _ in range(3):
                self.fresh()
                if want is not None and want != self.data.get('_v', 0):
                    return 1, 'error: stale: version is %d, not %d\n' % (self.data.get('_v', 0), want)
                old = dict(self.data)
                self.data[key] = fn(old.get(key))
                self.data['_v'] = self.data.get('_v', 0) + 1
                if self.save():
                    return 0, ''
                self.data = old
                self.load()             # mode d: take the person's file, apply the change again
            return 1, 'error: state.json keeps changing under me; see state.json.theirs.*\n'
        finally:
            if lock is not None:
                os.close(lock)

    def call(self, a, stdin):
        w, a = (a[0] if a else ''), a[1:]
        if w == 'help':
            return 0, HELP
        if w == 'get':
            self.fresh()
            return (0, json.dumps(self.data.get(a[0]) if a else self.data) + '\n')
        if w == 'version':
            self.fresh()
            return 0, '%d\n' % self.data.get('_v', 0)
        if w == 'set':
            want = None
            if a[:1] == ['--if-version']:
                want, a = int(a[1]), a[2:]
            if len(a) != 2:
                return 2, 'error: set [--if-version N] key value\n'
            return self.change(a[0], lambda _: a[1], want)
        if w == 'inc':
            by = 1
            if a[:1] == ['--by']:
                by, a = int(a[1]), a[2:]
            return self.change(a[0] if a else 'count', lambda v: int(v or 0) + by)
        if w == 'boom':
            raise RuntimeError('boom')
        if w == 'spin':
            t = time.time() + float(a[0])
            while time.time() < t:
                pass
            return 0, ''
        if w == 'exit':
            sys.exit(3)
        if w in ('state', 'status'):
            return 0, 'running\n'
        if w == 'log':
            return 0, ''
        return 2, 'error: unknown word; see help\n'

def argv_of(line):
    out, i, dec = [], 0, json.JSONDecoder()
    while True:
        while i < len(line) and line[i].isspace():
            i += 1
        if i >= len(line):
            return out
        if line[i] == '"':
            s, i = dec.raw_decode(line, i)
        else:
            j = i
            while j < len(line) and not line[j].isspace():
                j += 1
            s, i = line[i:j], j
        out.append(s)

def answer(c, obj):
    """One connection -> True when the object was told to stop."""
    stop = False
    with c:
        c.settimeout(10)
        try:
            buf = b''
            while b'\n' not in buf:      # no verb here takes stdin: the first line is enough
                b = c.recv(65536)
                if not b:
                    break
                buf += b
            if not buf:
                return False
            line, _, stdin = buf.partition(b'\n')
            argv = argv_of(line.decode())
            if argv == ['ctl', 'stop']:
                rc, out, stop = 0, '', True
            else:
                rc, out = obj.call(argv, stdin)
        except Exception as e:
            rc, out = 1, 'error: internal error: %r\n' % e
        out = out.encode()
        try:
            c.sendall((b'o %d\n' % len(out) + out if out else b'') + b'x %d\n' % rc)
        except OSError:
            pass
    return stop
def listen(path):
    if os.path.lexists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX)
    s.bind(path)
    s.listen(64)
    return s

def main():
    if sys.argv[1:] == ['help']:
        print(HELP, end='')
        return 0
    root = os.environ['AOS_PROC_SELF']
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    obj = Obj(root, os.environ.get('OBJ_MODE', 'b'))
    s = listen(os.path.join(root, '.sock'))
    with open(os.path.join(root, 'state'), 'w') as f:
        f.write('running\n')
    try:
        while not answer(s.accept()[0], obj):
            pass
    finally:
        for n in ('.sock', 'state'):
            try:
                os.unlink(os.path.join(root, n))
            except OSError:
                pass
    return 0
if __name__ == '__main__':
    sys.exit(main())
