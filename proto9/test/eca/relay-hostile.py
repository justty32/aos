"""relay-hostile.py <home> <work> CASE...: cases of harness eca-relay with no kernel: a fake shut-in agent that plays its side as it likes, a pty as the person's
terminal. Prints "PASS name" or "FAIL name" and why."""
import fcntl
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
    """The person's terminal: argv on a pty; answer(bytes shown) -> what the terminal sends back, there after away s. seen: [(time, bytes)]."""
    def __init__(self, argv, answer=lambda b: b'', away=0):
        self.pid, self.m = pty.fork()
        if self.pid == 0:
            os.execvp(argv[0], argv)
        fcntl.ioctl(self.m, termios.TIOCSWINSZ, struct.pack('HHHH', 24, 80, 0, 0))
        self.seen, self.answer, self.away, self.due, self.rc = [], answer, away, [], None

    def run(self, t, what=None):
        """The terminal goes on for t s, or until it has shown what, or the command is over."""
        end = time.monotonic() + t
        while time.monotonic() < end and self.rc is None and not (what and what in self.all()):
            if select.select([self.m], [], [], 0.02)[0]:
                try:
                    b = os.read(self.m, 65536)
                except OSError:
                    b = b''
                self.seen.append((time.monotonic(), b))
                self.due.append((time.monotonic() + self.away, self.answer(b)))
            while self.due and self.due[0][0] <= time.monotonic():
                os.write(self.m, self.due.pop(0)[1])
            p, st = os.waitpid(self.pid, os.WNOHANG)
            if p:
                self.rc = os.waitstatus_to_exitcode(st)

    def all(self):
        return b''.join(b for _, b in self.seen)

    def between(self, a, b):
        return sum(len(x) for t, x in self.seen if a <= t <= b)

    def key(self, b):
        os.write(self.m, b)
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
    """After two spoiled leaves a Ctrl-] makes the screen stand still for 2 s, whatever key follows; then it goes on, and Ctrl-] d leaves."""
    P = box('hold')
    serve(P, ticks(b'.'))
    t = Term(['aos', 'call', P, 'eca', 'open', '-a'])
    try:
        t.run(10, b'READY')
        t.run(0.3)
        for _ in range(2):
            for key in b'\x1d', b'x', b'd':
                t.key(key)
                t.run(0.15)
        k = t.key(b'\x1d')
        t.run(0.5)
        t.key(b'x')
        t.run(0.3)
        t.key(b'\x1b[B')
        t.run(1.8)
        yield 'hold-still', t.between(k + 0.2, k + 1.8) == 0, '%d bytes shown after Ctrl-]' % t.between(k + 0.2, k + 1.8)
        yield 'hold-2s-over', t.between(k + 2, k + 2.6) > 0, 'nothing shown after 2 s'
        t.key(b'\x1d')
        t.run(0.15)
        t.key(b'd')
        t.run(5)
        yield 'hold-leaves', t.rc == 0, 'Ctrl-] d: rc %s' % t.rc
    finally:
        t.end()


def tries(name, screen, answer, away):
    """Ctrl-] d again and again against a screen that makes the terminal talk all the time -> leaves within 5 tries, and the terminal is put back."""
    P = box(name)
    serve(P, ticks(screen))
    t = Term(['aos', 'call', P, 'eca', 'open', '-a'], answer, away)
    try:
        t.run(10, b'READY')
        t.run(away + 0.5)
        n = 0
        while t.rc is None and n < 5:
            n += 1
            t.key(b'\x1d')
            t.run(0.15)
            t.key(b'd')
            t.run(0.6)
        t.run(5)      # leaving takes a while: the screen goes on talking
        print('%s: %s after %d tries of Ctrl-] d' % (name, 'left' if t.rc == 0 else 'still attached', n))
        yield name + '-leaves', t.rc == 0, 'Ctrl-] d %d times: rc %s' % (n, t.rc)
        yield name + '-screen-put-back', t.all().rfind(b'\x1b[?1049l') > t.all().rfind(screen), ascii(t.all()[-200:])
    finally:
        t.end()


def answerback():
    """The screen asks for the terminal's answerback text (ENQ) all the time, with a terminal near and far."""
    for away in (0, 0.05, 0.3):
        yield from tries('answerback-%d-ms' % (away * 1000), b'.\x05', lambda b: b'PuTTY' * b.count(b'\x05'), away)


def title():
    """The screen set a title holding two 8-bit Ctrl-] and asks for it back (CSI 21 t) all the time."""
    report = b'\x1b]l\xc2\x9b93;5u\xc2\x9b93;5ux\x1b\\'
    yield from tries('title-report', b'.\x1b[21t', lambda b: report * b.count(b'\x1b[21t'), 0.05)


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


CASES = {f.__name__: f for f in (quiet, hold, answerback, title, pipes_maxout, full_pipe)}
for case in sys.argv[3:] or CASES:
    try:
        for name, good, why in CASES[case]():
            print('PASS ' + name if good else 'FAIL %s\n  | %s' % (name, why), flush=True)
    except Exception as e:
        print('FAIL %s\n  | %r' % (case, e), flush=True)
os._exit(0)
