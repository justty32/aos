#!/usr/bin/env python3
# A scripted person and a live object change `count` at once, 200 rounds a way: who loses what. usage: race.py DIR (uses DIR/race, deleted after)
import fcntl, hashlib, json, os, random, shutil, signal, socket, statistics, sys, threading, time
import counter
sys.dont_write_bytecode = True
E = sys.argv[1]; W = E + '/race'

class Report(counter.Obj):
    """c: the object is the only writer it respects: a file it did not write is kept as .theirs.N and overwritten"""
    reported = 0
    def fresh(self): pass
    def save(self):
        if self.hash is not None and hashlib.sha1(open(self.path, 'rb').read()).digest() != self.hash:
            self.reported += 1
            shutil.copy(self.path, '%s.theirs.%d' % (self.path, self.reported))
        return super().save()

class Versioned(counter.Obj):
    """d: version + hash. An outside file with an older _v than ours is refused (kept as .theirs.N, ours restored);
    one with our _v is accepted, the version bumped and written back at once."""
    def load(self):
        raw = open(self.path, 'rb').read()
        try:
            new = json.loads(raw)
        except ValueError:
            self.seen = None; return
        h = hashlib.sha1(raw).digest()
        if self.hash is None or h == self.hash:
            self.data, self.hash, self.seen = new, h, self.sig(); return
        mine = self.data.get('_v', 0)
        if new.get('_v', 0) < mine:
            self.theirs += 1
            open('%s.theirs.%d' % (self.path, self.theirs), 'wb').write(raw)
        else:
            self.data = new
            self.data['_v'] = mine + 1
        self.hash = h                   # what is on disk now; write ours over it
        self.save()                     # hash-guarded: a newer outside write goes to .theirs
        self.seen = self.sig() if self.seen else None

def serve(root, mode):
    pid = os.fork()
    if pid:
        while not os.path.exists(root + '/ready'): time.sleep(0.001)
        return pid
    cls = {'c': Report, 'd': Versioned}.get(mode, counter.Obj)
    o = cls(root, mode if mode != 'c' else 'b'); o.mode = 'd' if mode == 'd' else mode
    o.save(); s = counter.listen(root + '/.sock'); open(root + '/ready', 'w').close()
    while not counter.answer(s.accept()[0], o): pass
    os._exit(0)

def rq(root, *a):
    s = socket.socket(socket.AF_UNIX); s.settimeout(20); s.connect(root + '/.sock')
    s.sendall((' '.join(a) + '\n').encode()); out = b''
    while True:
        b = s.recv(65536)
        if not b: break
        out += b
    head, _, rest = out.partition(b'\n')
    rc = int(out.rstrip().rsplit(b'x ', 1)[1])
    return rc, (rest[:int(head[2:])].decode() if head.startswith(b'o ') else '')

def read(path, stats):
    for _ in range(100):
        try: return json.loads(open(path).read())
        except ValueError: stats['person_saw_partial'] += 1; time.sleep(0.001)

def person(root, style, i, stats, think):
    path = root + '/state.json'
    if style.startswith('ask'):
        if style == 'ask-inc':
            rq(root, 'inc'); rq(root, 'set', 'p%d' % i, '1'); return
        while True:                                   # read, think, set
            v = rq(root, 'version')[1].strip()
            n = int(json.loads(rq(root, 'get', 'count')[1]))
            time.sleep(think())
            flag = ['--if-version', v] if style == 'ask-ifver' else []
            rc, _ = rq(root, 'set', *flag, 'count', str(n + 1))
            if rc == 0: break
            stats['refused_retry'] += 1
        rq(root, 'set', 'p%d' % i, '1'); return
    lock = None
    if style.endswith('+lock'):
        lock = os.open(path + '.lock', os.O_CREAT | os.O_RDWR); fcntl.flock(lock, fcntl.LOCK_EX)
    d = read(path, stats)
    time.sleep(think())
    d['count'] = int(d['count']) + 1; d['p%d' % i] = 1
    if style.startswith('editor'):
        open(path + '.swp', 'w').write(json.dumps(d)); os.rename(path + '.swp', path)
    else:
        with open(path, 'w') as f:      # O_TRUNC then write, as `echo ... >`
            f.write(json.dumps(d))
    if lock: os.close(lock)

def trial(mode, style, rounds=200, gap=0.005, think_s=0.010, pad=0):
    random.seed(1)
    root = W; shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
    if pad: open(root + '/state.json', 'w').write(json.dumps({'count': 0, '_v': 0, 'pad': 'x' * pad}))
    pid = serve(root, mode)
    stats = {'person_saw_partial': 0, 'refused_retry': 0}
    acked = [0, 0]; done = threading.Event()
    def agent():
        r = random.Random(2)
        while not done.is_set():
            rc, _ = rq(root, 'inc'); acked[rc != 0] += 1
            time.sleep(r.uniform(0, 2 * gap))
    t = threading.Thread(target=agent); t.start()
    think = lambda: random.uniform(0, 2 * think_s)
    for i in range(rounds):
        person(root, style, i, stats, think)
        time.sleep(random.uniform(0, 0.005))
    done.set(); t.join()
    rq(root, 'inc'); acked[0] += 1
    final = json.loads(rq(root, 'get')[1])
    theirs = [n for n in os.listdir(root) if '.theirs.' in n]
    kept = set()
    for n in theirs:
        try: kept |= {k for k in json.load(open(root + '/' + n)) if k[:1] == 'p'}
        except ValueError: pass
    applied = {k for k in final if k[:1] == 'p' and k != 'pad'}
    lost_p = rounds - len(applied)
    lost_o = acked[0] + rounds - int(final['count']) - lost_p
    rq(root, 'ctl', 'stop'); os.waitpid(pid, 0)
    print('%-2s %-12s gap %3.0f | person: lost %3d/%d (kept beside %3d, gone %3d) '
          '| object: acked %4d lost %3d, errors %d | .theirs %3d | retries %d, person read partial %d'
          % (mode, style, gap * 1000, lost_p, rounds, len(kept - applied), lost_p - len(kept - applied), acked[0], lost_o,
             acked[1], len(theirs), stats['refused_retry'], stats['person_saw_partial']), flush=True)

if __name__ == '__main__':
    print('load', open('/proc/loadavg').read().split()[:3])
    for mode, styles in (('a', ['editor', 'echo']), ('b', ['editor', 'echo', 'ask-inc', 'ask-getset']), ('c', ['editor', 'echo', 'ask-inc']),
                         ('d', ['editor', 'echo', 'ask-ifver', 'ask-getset']), ('e', ['editor', 'echo', 'editor+lock', 'echo+lock'])):
        for s in styles:
            trial(mode, s)
    print('--- sparse: object writes every ~200 ms, person thinks ~20 ms')
    for mode in 'bde':
        trial(mode, 'editor', gap=0.2, think_s=0.02)
    shutil.rmtree(W)
