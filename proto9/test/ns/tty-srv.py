"""tty-srv.py: for ns-tty: a server that sends the wire bytes a case gives it, piece by piece, and a runner of aos with stdout and stderr on ptys or pipes."""
import os, select, signal, socket, subprocess, sys, termios, threading, time

PAUSE = 0.03      # between two pieces, so they arrive as two reads
LIMIT = 20        # s for one aos run
WAIT = object()   # a piece: hold the rest until the runner says it saw the first part


class Server:
    """script: the pieces the next request is answered with; seen: the first lines got; go: set by the runner; waited: whether go came in time."""
    def __init__(self, home):
        sys.path.insert(0, home + '/lib/base')
        import aos_path  # noqa: F401
        from aos_sock import unix_addr
        self.addr = unix_addr
        self.script, self.seen, self.go, self.waited = [], [], threading.Event(), None

    def reply(self, send):
        for piece in self.script:
            if piece is WAIT:
                self.waited = self.go.wait(8)
                continue
            send(piece)
            time.sleep(PAUSE)

    def sock(self, path):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.addr(path, s.bind)
        s.listen(16)

        def one(c):
            with c:
                try:
                    c.settimeout(LIMIT)
                    line = c.makefile('rb').readline()
                    if not line:      # only looking whether it answers
                        return
                    self.seen.append(line.decode().rstrip('\n'))
                    self.reply(c.sendall)
                    c.shutdown(socket.SHUT_WR)
                    while c.recv(65536):
                        pass
                except OSError:
                    pass

        def loop():
            while True:
                threading.Thread(target=one, args=(s.accept()[0],), daemon=True).start()
        threading.Thread(target=loop, daemon=True).start()

    def pipes(self, d):
        def loop():
            while True:
                with open(d + '/.in', 'rb') as fh:
                    self.seen.append(fh.read().split(b'\n')[0].decode())
                try:
                    with open(d + '/.out', 'wb', buffering=0) as fh:
                        self.reply(fh.write)
                except OSError:
                    pass
                time.sleep(PAUSE)      # the caller closes .out before the next round
        threading.Thread(target=loop, daemon=True).start()


def pair(kind):
    """-> (read end, write end): a pty with output processing off (a newline stays a newline), or a pipe."""
    if kind == 'pipe':
        return os.pipe()
    m, s = os.openpty()
    a = termios.tcgetattr(s)
    a[1] &= ~termios.OPOST
    termios.tcsetattr(s, termios.TCSANOW, a)
    return m, s


def run(argv, out='pty', err='pty', seen=None):
    """argv run, stdin /dev/null; out, err: 'pty' | 'pipe'; err 'same': the very stream of out. seen(stdout so far, stderr so far) is called as
    bytes come. -> (exit code or 'timeout', stdout bytes, stderr bytes)."""
    ro, wo = pair(out)
    re_, we = (None, wo) if err == 'same' else pair(err)
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=wo, stderr=we, start_new_session=True)
    os.close(wo)
    if we != wo:
        os.close(we)
    got = {ro: b''} if re_ is None else {ro: b'', re_: b''}
    left, end = set(got), time.time() + LIMIT
    while left and time.time() < end:
        for fd in select.select(list(left), [], [], 0.05)[0]:
            try:
                b = os.read(fd, 65536)
            except OSError:      # a pty whose other end is closed: EIO
                b = b''
            if b:
                got[fd] += b
                if seen:
                    seen(got[ro], got.get(re_, b''))
            else:
                left.discard(fd)
    try:
        rc = p.wait(max(end - time.time(), 0.1))
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)      # only the group this run started
        p.wait()
        rc = 'timeout'
    for fd in got:
        os.close(fd)
    return rc, got[ro], got.get(re_, b'')
