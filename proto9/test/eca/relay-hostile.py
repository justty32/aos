"""relay-hostile.py <home> <work> CASE...: cases of harness eca-relay with no kernel: a fake shut-in agent that plays its side as it likes, a pty as the person's
terminal. Prints "PASS name" or "FAIL name" and why."""
import fcntl
import math
import os
import pty
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import termios
import threading
import time

sys.dont_write_bytecode = True
H, W = sys.argv[1:3]


def box(name):
    """A folder that is a shut-in instance to a caller out here (ns/list.json as the kernel leaves it)."""
    P = f'{W}/hostile/kernel/procs/{name}'
    shutil.rmtree(P, ignore_errors=True)
    os.makedirs(P + '/ns')
    os.makedirs(P + '/eca')
    with open(P + '/ns/list.json', 'w') as fh:
        fh.write('{"fs": {"rest": "hidden"}}\n')
    return P


def o(b):
    return b'o %d\n' % len(b) + b


def serve(P, screen):
    """P/.sock: "eca tty" and "eca open" answered as an honest agent does, then screen(conn) plays the relay."""
    s, cwd = socket.socket(socket.AF_UNIX), os.getcwd()
    os.chdir(P)      # a short name: the path may be over the limit of a unix socket
    s.bind('.sock')
    os.chdir(cwd)
    s.listen(8)

    def one(c):
        w = c.makefile('rb', 0).readline().split()
        try:
            if w == [b'eca', b'tty']:
                c.sendall(b'x 0\n')
            elif w[:2] == [b'eca', b'open']:
                c.sendall(o(b'aos-eca-0000000000\n') + b'x 0\n')
            else:
                c.sendall(o(b'relay\n'))
                screen(c)
        except OSError:
            pass
        c.close()

    def loop():
        while True:
            threading.Thread(target=one, args=(s.accept()[0],), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()


class Term:
    """The person's terminal: argv on a pty; answer(bytes shown) -> what the terminal sends back, there after away s, at most rate bytes a second. seen: [(time, bytes)]."""
    def __init__(self, argv, answer=lambda b: b'', away=0, rate=math.inf):
        self.pid, self.m = pty.fork()
        if self.pid == 0:
            os.execvp(argv[0], argv)
        fcntl.ioctl(self.m, termios.TIOCSWINSZ, struct.pack('HHHH', 24, 80, 0, 0))
        os.set_blocking(self.m, False)
        self.seen, self.answer, self.away, self.due, self.rc = [], answer, away, [], None
        self.out = bytearray()      # what it has yet to send: a terminal asked too much goes on reading
        self.rate, self.next = rate, 0

    def run(self, t, what=None):
        """The terminal goes on for t s, or until it has shown what, or the command is over."""
        end = time.monotonic() + t
        while time.monotonic() < end and self.rc is None and not (what and what in self.all()):
            r, w, _ = select.select([self.m], [self.m] if self.out and time.monotonic() >= self.next else [], [], 0.02)
            if r:
                try:
                    b = os.read(self.m, 65536)
                except OSError:
                    b = b''
                self.seen.append((time.monotonic(), b))
                self.due.append((time.monotonic() + self.away, self.answer(b)))
            while self.due and self.due[0][0] <= time.monotonic():
                self.out += self.due.pop(0)[1]
            self.send()
            p, st = os.waitpid(self.pid, os.WNOHANG)
            if p:
                self.rc = os.waitstatus_to_exitcode(st)

    def all(self):
        return b''.join(b for _, b in self.seen)

    def between(self, a, b):
        return sum(len(x) for t, x in self.seen if a <= t <= b)

    def send(self):
        try:
            while self.out and time.monotonic() >= self.next:
                n = os.write(self.m, self.out[:4096])
                del self.out[:n]
                self.next = max(self.next, time.monotonic() - 0.1) + n / self.rate
        except BlockingIOError:
            pass

    def key(self, b):
        self.out += b
        self.send()
        return time.monotonic()

    def end(self):
        if self.rc is None:
            os.kill(self.pid, signal.SIGKILL)
            os.waitpid(self.pid, 0)


def ticks(b):
    """A screen that sends b all the time."""
    def screen(c):
        c.sendall(o(b'READY'))
        while True:
            c.sendall(o(b))
            time.sleep(0.02)
    return screen


def echoes(tick):
    """A screen that shows each typed byte as <hex> at once; tick: it also sends a dot all the time."""
    def screen(c):
        lock, got, over = threading.Lock(), bytearray(), threading.Event()

        def show(b):
            with lock:
                c.sendall(o(b))

        def dots():
            try:
                while not over.wait(0.02):
                    show(b'.')
            except OSError:
                pass
        show(b'READY')
        if tick:
            threading.Thread(target=dots, daemon=True).start()
        while b := c.recv(65536):
            got.extend(b)
            while len(got) >= 3 and len(got) >= 3 + int.from_bytes(got[1:3], 'big'):
                end = 3 + int.from_bytes(got[1:3], 'big')
                if got[:1] == b'd':
                    show(b''.join(b'<%02x>' % x for x in got[3:end]))
                del got[:end]
        over.set()
        with lock:
            c.sendall(b'x 0\n')
    return screen


def echo_time(t, key):
    """Type key -> the seconds until its echo is on the pty (5: none came)."""
    want = b'<%02x>' % key[0]
    n, at = t.all().count(want), t.key(key)
    while t.all().count(want) == n and time.monotonic() < at + 5 and t.rc is None:
        t.run(0.001)
    return time.monotonic() - at


def quiet():
    """A screen that behaves: nothing waits after Ctrl-], whatever ordinary key follows, and Ctrl-] d leaves at once."""
    for name, tick in ('echo', False), ('ticking', True):
        P = box('quiet-' + name)
        serve(P, echoes(tick))
        t = Term(['aos', 'call', P, 'eca', 'open', '-a'])
        try:
            t.run(10, b'READY')
            t.run(0.3)
            took = []
            for _ in range(8):
                took.append(echo_time(t, b'\x1d'))
                t.run(0.05)
                took.append(echo_time(t, b'['))
                t.run(0.1)
            print('quiet-%s: the worst time from a key (Ctrl-] or [, %d of them) to its echo: %.1f ms' % (name, len(took), max(took) * 1000))
            yield 'quiet-%s-no-delay' % name, max(took) < 0.1, 'seconds: %s' % [round(x, 3) for x in took]
            t.key(b'\x1d')
            t.run(0.15)
            k = t.key(b'd')
            t.run(5)
            print('quiet-%s: from d to the command over: %.2f s' % (name, time.monotonic() - k))
            yield 'quiet-%s-leaves' % name, t.rc == 0 and time.monotonic() - k < 1, 'rc %s after %.2f s' % (t.rc, time.monotonic() - k)
        finally:
            t.end()


def hold():
    """After two spoiled leaves a Ctrl-] makes the screen stand still for 2 s, whatever the terminal answers; then it goes on. A Ctrl-] put to use ends it at once,
    with nothing typed after it."""
    P = box('hold')
    serve(P, ticks(b'.'))
    t = Term(['aos', 'call', P, 'eca', 'open', '-a'])
    try:
        t.run(10, b'READY')
        t.run(0.3)
        for _ in range(2):
            for b in b'\x1d', b'PuTTY', b'd':
                t.key(b)
                t.run(0.15)
        k = t.key(b'\x1d')
        t.run(0.5)
        t.key(b'PuTTY')
        t.run(0.3)
        t.key(b'\x1b[?6c')
        t.run(1.8)
        yield 'hold-still', t.between(k + 0.2, k + 1.8) == 0, '%d bytes shown after Ctrl-]' % t.between(k + 0.2, k + 1.8)
        yield 'hold-2s-over', t.between(k + 2, k + 2.6) > 0, 'nothing shown after 2 s'
        t.key(b'\x1d')
        t.run(0.15)
        k = t.key(b'c')
        t.run(0.5)
        yield 'hold-ends-when-used', t.between(k + 0.02, k + 0.5) > 0, 'nothing shown within 0.5 s of Ctrl-] c'
        t.key(b'\x1d')
        t.run(0.15)
        t.key(b'd')
        t.run(5)
        yield 'hold-leaves', t.rc == 0, 'Ctrl-] d: rc %s' % t.rc
    finally:
        t.end()


def typing():
    """A screen that behaves and a person who uses Ctrl-] as the tmux prefix: Ctrl-] c, then "cd ", again and again. The screen never stands still."""
    P = box('typing')
    serve(P, ticks(b'.'))
    t = Term(['aos', 'call', P, 'eca', 'open', '-a'])
    try:
        t.run(10, b'READY')
        t.run(0.3)
        k = time.monotonic()
        for _ in range(6):
            for b in b'\x1d', b'c', b'c', b'd', b' ':
                t.key(b)
                t.run(0.12)
        at = [x for x, _ in t.seen if x >= k] + [time.monotonic()]
        most = max(b - a for a, b in zip(at, at[1:]))
        print('typing: Ctrl-] c, "cd ", 6 times: the longest the screen stood still: %.2f s' % most)
        yield 'typing-no-hold', most < 0.5, 'the screen stood still for %.2f s' % most
    finally:
        t.end()


def tries(name, screen, answer, away, period=0.75, most=5, rate=math.inf):
    """Ctrl-] d every period s against screen(conn), which makes the terminal talk all the time -> leaves within most tries, and the terminal is put back."""
    P = box(name)
    serve(P, screen)
    t = Term(['aos', 'call', P, 'eca', 'open', '-a'], answer, away, rate)
    try:
        t.run(10, b'READY')
        t.run(away + 0.5)
        n = 0
        while t.rc is None and n < most:
            n += 1
            t.key(b'\x1d')
            t.run(0.15)
            t.key(b'd')
            t.run(period - 0.15)
        t.run(5)      # leaving takes a while: the screen goes on talking
        print('%s: %s after %d tries of Ctrl-] d' % (name, 'left' if t.rc == 0 else 'still attached', n))
        yield name + '-leaves', t.rc == 0, 'Ctrl-] d %d times: rc %s' % (n, t.rc)
        yield name + '-screen-put-back', b'\x1b[?1049l' in t.all()[-4096:], ascii(t.all()[-200:])
    finally:
        t.end()


def answerback():
    """The screen asks for the terminal's answerback text (ENQ) all the time, with a terminal near and far, and a person who tries every 0.75 or 3 s."""
    for name, away, period in ('0-ms', 0, 0.75), ('50-ms', 0.05, 0.75), ('300-ms', 0.3, 0.75), ('slow', 0.05, 3):
        yield from tries('answerback-' + name, ticks(b'.\x05'), lambda b: b'PuTTY' * b.count(b'\x05'), away, period)


def title():
    """The screen set a title and asks for it back (CSI 21 t) all the time. The title holds two 8-bit Ctrl-], or CSI M (with 8-bit answers on) before the end."""
    for name, report in ('title-report', b'\x1b]l\xc2\x9b93;5u\xc2\x9b93;5ux\x1b\\'), ('title-8-bit', b'\x9dl\xc2\x9b1u\xc2\x9bM\x9c'):
        yield from tries(name, ticks(b'.\x1b[21t'), lambda b: report * b.count(b'\x1b[21t'), 0.05)


def flood():
    """The screen asks as fast as it can: the keys still come through."""
    def screen(c):
        c.sendall(o(b'READY'))
        while True:
            c.sendall(o(b'\x05' * 16384))
    yield from tries('flood', screen, lambda b: b'PuTTY' * b.count(b'\x05'), 0, 1, 8)


def behind():
    """A slow link: the screen is quiet until it sees a Ctrl-], then asks so much that the d comes 2.5 s later, behind the answers (in pieces 40 ms apart)."""
    def screen(c):
        c.sendall(o(b'READY'))
        while b := c.recv(65536):
            if b'\x1d' in b:
                c.sendall(o(b'\x05' * 50000))
    yield from tries('behind', screen, lambda b: b'PuTTY' * b.count(b'\x05'), 0, 4, 4, 100000)


def capture(P, *a):
    """aos_lib.req_capture(P, ["eca", "tty"], <a>) in a process of its own, ended after 15 s -> (what it returned, the seconds it took)."""
    code = 'import sys; sys.path.insert(0, sys.argv[1] + "/lib/base"); import aos_path, threading, time, aos_lib as L; ' \
           'late = threading.Event(); threading.Timer(1, late.set).start(); print(L.req_capture(sys.argv[2], ["eca", "tty"], %s))' % ', '.join(a)
    t = time.monotonic()
    try:
        got = subprocess.run([sys.executable, '-B', '-c', code, H, P], capture_output=True, text=True, timeout=15)
        got = (got.stdout + got.stderr).strip()
    except subprocess.TimeoutExpired:
        got = 'still waiting'
    return got, time.monotonic() - t


def pipes_maxout():
    """A reply of 4 MB over .in/.out, to a caller that takes 64 KiB."""
    P, sent = box('maxout'), []
    os.mkfifo(P + '/.in')
    os.mkfifo(P + '/.out')

    def agent():
        with open(P + '/.in', 'rb') as fh:
            fh.read()
        with open(P + '/.out', 'wb', buffering=0) as fh:
            try:
                fh.write(b'o %d\n' % (4 << 20))
                for _ in range(1024):
                    sent.append(fh.write(b'A' * 4096))
                fh.write(b'x 0\n')
            except BrokenPipeError:
                pass
    threading.Thread(target=agent, daemon=True).start()
    got, _ = capture(P, 'timeout=10', 'maxout=65536')
    yield 'pipes-maxout', got == repr((125, f'error: the reply of {P} is over 65536 bytes; given up\n')), got[:200]
    yield 'pipes-maxout-read-no-further', sum(sent) < 1 << 20, '%d bytes were read' % sum(sent)


def full_pipe():
    """.in is a pipe the agent keeps full and never reads, or closes with nothing read; an honest one that reads slowly gets all of a long stdin, and one
    that reads the first line only is still heard."""
    P = box('full')
    os.mkfifo(P + '/.in')
    os.mkfifo(P + '/.out')
    fd = os.open(P + '/.in', os.O_RDWR | os.O_NONBLOCK)
    try:
        while True:
            os.write(fd, b'x' * 4096)
    except BlockingIOError:
        pass
    got, t = capture(P, 'timeout=1')
    yield 'full-pipe-timeout', got == repr((124, 'timed out after 1 s\n')) and t < 6, '%s after %.1f s' % (got, t)
    got, t = capture(P, 'cancel=late')
    yield 'full-pipe-cancel', got == repr((130, 'cancelled\n')) and t < 6, '%s after %.1f s' % (got, t)
    threading.Timer(1, os.close, (fd,)).start()
    got, _ = capture(P, 'timeout=10')
    yield 'full-pipe-gone', got.startswith("(126, 'error: %s is not running" % P), got[:200]

    def agent():
        n = 0
        with open(P + '/.in', 'rb', buffering=0) as fh:
            while b := fh.read(9000):
                n += len(b)
                time.sleep(0.01)
        with open(P + '/.out', 'wb') as fh:
            fh.write(o(b'%d' % n) + b'x 0\n')
    threading.Thread(target=agent, daemon=True).start()
    got, _ = capture(P, 'b"y" * 300000', 'timeout=10')
    yield 'long-stdin-slow-pipe', got == repr((0, str(300000 + len('eca tty\n')))), got[:200]

    def early():
        with open(P + '/.in', 'rb', buffering=0) as fh:
            fh.read(100)
        with open(P + '/.out', 'wb') as fh:
            fh.write(o(b'early') + b'x 0\n')
    threading.Thread(target=early, daemon=True).start()
    got, _ = capture(P, 'b"y" * 300000', 'timeout=10')
    yield 'long-stdin-closed-early', got == repr((0, 'early')), got[:200]


CASES = {f.__name__: f for f in (quiet, hold, typing, answerback, title, flood, behind, pipes_maxout, full_pipe)}
for case in sys.argv[3:] or CASES:
    try:
        for name, good, why in CASES[case]():
            print('PASS ' + name if good else 'FAIL %s\n  | %s' % (name, why), flush=True)
    except Exception as e:
        print('FAIL %s\n  | %r' % (case, e), flush=True)
os._exit(0)
