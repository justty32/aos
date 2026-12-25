# aos_serve.py: the server side of a .sock -- read the first line, run the handler, send its output back in frames.
# The first line ("The first line" in aos-spec/base/req; at most so long, within so long: SockLimits); o and e frames and
# the closing frame x ("Exit codes and frames" in aos-spec/base/req); accept goes on when fds or memory run out; stop
# listening, end the calls in flight and wait for them. A caller gone, or a stop, before the whole input came: not taken for an end of it.
import errno, io, os, select, socket, struct, threading, time

import aos_path
from aos_args import UsageError
from aos_wire import BAD_LINE_RC, CHUNK, LineError, bad_line_text, err_text, frame, read_argv_line, trailer
from aos_req import unix_addr
from aos_log import logline


# ---------- server side of .sock ----------

_peer = threading.local()      # the pid on the other end of the call this thread answers (one thread per call)


def peer_pid():
    """Called from a handler: the pid of the process on the other end of the connection it answers (SO_PEERCRED, as read when the call came in),
    or None (not known: not on a unix socket, or no such thing). The pid may be gone by now, or be a relay's: only a hint."""
    return getattr(_peer, 'pid', None)


class Out:
    """What a handler writes to: str or bytes, sent as o frames ("Exit codes and frames" in aos-spec/base/req); out.err takes what goes as e
    frames. One lock for both: a frame's head and its data go out together, whichever thread writes. Once a send fails
    (the caller gone, a timeout, only part of a frame out) the reply is dead: nothing more is sent, not even the closing
    frame, so the caller cannot take it for whole (it counts it 125). After finish (the closing frame) writes are dropped."""
    def __init__(self, c):
        self.c = c
        self.lock = threading.Lock()
        self.done = False      # the closing frame sent, or a send failed
        self.err = _Err(self)

    def send(self, kind, s):
        if isinstance(s, str):
            s = s.encode()
        if not s:
            return
        s = bytes(s)
        with self.lock:
            if self.done:
                return
            try:
                for i in range(0, len(s), CHUNK):
                    self.c.sendall(frame(kind, s[i:i + CHUNK]))
            except OSError:      # socket.timeout too: part of a frame may be out, so nothing more may follow
                self.done = True

    def write(self, s):
        self.send(b'o', s)

    def finish(self, rc):
        """The closing frame "x N", once; not when a send failed before."""
        with self.lock:
            if self.done:
                return
            self.done = True
            try:
                self.c.sendall(trailer(rc))
            except OSError:
                pass


class _Err:
    """out.err: what a handler writes to it goes as e frames (stderr), through the same Out."""
    def __init__(self, out):
        self.out = out

    def write(self, s):
        self.out.send(b'e', s)


LINE_MAX = 4 << 20     # ours: the first line of a request is at most 4 MiB (argv; the largest a
LINE_WAIT = 60         # program can be given is 2 MiB in all) and comes within 60 s of connecting; else the call is cut off
ACCEPT_PAUSE = 0.1     # accept failing for want of fds or memory: wait 0.1 s, try again (never stop serving)
ACCEPT_LATER = (errno.EMFILE, errno.ENFILE, errno.ENOBUFS, errno.ENOMEM, errno.ECONNABORTED)
OLD_CALL = 1.0         # with SockLimits.idle: a call still sending after 1 s may lose its place to a new one
NOTE_EVERY = 60        # a server's own trouble (no fds, too many callers) said in the log at most once in 60 s
STDIN_NOTE = 3         # a handler waiting for the whole input, and nothing of it after 3 s: said once on the caller's stderr
POLLRDHUP = getattr(select, 'POLLRDHUP', 0x2000)     # the other end shut its writing half (Linux; Python names it from 3.13 on)


class SockLimits:
    """What one served socket takes (ours): line_max bytes in the first line and wait s for it;
    for a socket open to callers nobody vouches for (the mail door) also at most conns calls at once and at most
    body_max bytes after the first line, all of the request within wait s.
    idle (with whole): a function -> the seconds a caller may send nothing before its whole request is there; asked for each
    call. With it, a new call at conns takes the place of the oldest one still sending after OLD_CALL s, if there is one."""
    def __init__(self, line_max=LINE_MAX, wait=LINE_WAIT, conns=None, body_max=None, whole=False, idle=None):
        self.line_max, self.wait, self.conns, self.body_max, self.whole = line_max, wait, conns, body_max, whole
        self.idle = idle


class TooSlow(Exception):
    """The caller did not send its request within the time it has (SockLimits.wait, SockLimits.idle), or lost its place: why."""


class CallerGone(ConnectionResetError):
    """The connection was closed whole before the end of the input was read: the caller is gone (a proper end is a shut writing half only). An OSError on
    purpose: handlers that stream already catch it."""


class CutOff(Exception):
    """The proc stops before the whole input came."""


def _polled(sock, events, ms=0):
    """What poll says of sock within ms (0 = nothing)."""
    p = select.poll()
    p.register(sock, events)
    return sum(e for _, e in p.poll(ms))


class _Raw(io.RawIOBase):
    """The connection as the handler's stdin, read as it comes (never more than asked for): until self.end (a
    time.monotonic(), None = no limit) and at most self.left bytes (None = no limit; then it reads as ended). idle: seconds
    it may send nothing (None = no limit). over: its end was read. cut: it lost its place (serve), so its end is no end.
    A connection closed whole is no end either: CallerGone. head: the length of the first line (None until it is read); out: the reply's Out.
    stopping: the proc stopping is what ends the input (stop_serving_all): readline and read1 see an end, a read of all of it raises CutOff."""
    def __init__(self, c):
        self._sock, self.end, self.left, self.got = c, None, None, 0
        self.idle, self.over, self.cut, self.since = None, False, False, time.monotonic()
        self.head, self.out, self.stopping = None, None, False

    def readable(self):
        return True

    def fileno(self):
        return self._sock.fileno()

    def readinto(self, b):
        if self.over:      # its end was read: it stays an end, also when the caller has closed since
            return 0
        if self.left is not None:
            if self.left <= 0:
                return 0
            b = memoryview(b)[:self.left]
        if self.end is not None:
            t = self.end - time.monotonic()
            if t <= 0:
                raise TooSlow
            self._sock.settimeout(t if self.idle is None else min(t, self.idle))
        try:
            n = self._sock.recv_into(b)
        except socket.timeout:
            if self.idle is not None and time.monotonic() < self.end:
                raise TooSlow(f'nothing came for {self.idle:g} s') from None
            raise TooSlow from None
        except ConnectionResetError:
            raise CallerGone from None
        if self.cut:
            raise TooSlow('other callers were waiting')
        if n == 0 and _polled(self._sock, select.POLLHUP | select.POLLERR) & select.POLLHUP:
            raise CallerGone      # both halves gone: closed, not "that was all"
        self.over = n == 0
        self.got += n
        if self.left is not None:
            self.left -= n
        return n

    def readall(self):
        """All of the input: a handler's read() with no size comes here, line and read1 readers do not. Says so when nothing of it comes."""
        if self.end is None and self.got == self.head and not self.over and not _polled(self._sock, select.POLLIN, STDIN_NOTE * 1000):
            self.out.err.write(f'note: this request takes stdin and waits for its end; nothing has come for {STDIN_NOTE} s (for no input: < /dev/null)\n')
        b = super().readall()
        if self.stopping:
            raise CutOff
        return b


class _Every:
    """Say a line at most once in NOTE_EVERY s; the ones left out are counted on the next."""
    def __init__(self):
        self.t, self.n, self.lock = None, 0, threading.Lock()

    def say(self, name, line):
        now = time.monotonic()
        with self.lock:
            if self.t is not None and now - self.t < NOTE_EVERY:
                self.n += 1
                return
            self.t, n, self.n = now, self.n, 0
        logline(name or 'proc', line + (f' ({n} more like it left out)' if n else ''))


class Server:
    """A served unix socket: the listening socket and the connections still being answered (stop_serving waits a bit
    for them, so a reply such as the one to "ctl stop" gets its trailer out before the process ends)."""
    def __init__(self, path, sock):
        self.path, self.sock = path, sock
        self.cv = threading.Condition()
        self.busy = 0
        self.conns = {}         # the connections being answered: connection -> its _Raw
        self.sending = {}       # with SockLimits.idle: connection -> its _Raw


class _TooLong(LineError):
    """A first line over the limit: said as it is, without the hint about quoting a not well formed line gets."""


def serve(path, handler, name='', limits=None):
    """Serve path as a unix socket: first line = argv (read_argv_line: split on white space, a piece starting with " is a
    JSON string, "The first line" in aos-spec/base/req), the rest = stdin; handler(argv, stdin, out) -> exit code, sent back as
    the closing frame "x N" after the reply's o and e frames (Out; "Exit codes and frames" in aos-spec/base/req). A first line that is not well formed is not
    run: exit 2 (BAD_LINE_RC). stdin ends where the caller shut its writing half; a caller gone instead, or a proc stopping before a read() of all of it is
    through, makes that read raise (CallerGone: exit 2, logged; CutOff: exit 1). A usage error is exit 2, a bug of ours exit 1 (all with an English "error: " text, in o
    frames).
    limits (SockLimits; default: the first line only): a first line too long or too slow is cut off, exit 2, not run;
    over limits.conns calls at once, a new one is closed at once (SockLimits.idle: or an old one still sending is). Accept failing for want of fds or memory (EMFILE,
    ...) does not stop the server: it says so in the log (at most once a minute) and tries again 0.1 s later."""
    lim = limits or SockLimits()
    if os.path.lexists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    unix_addr(path, s.bind)
    s.listen(64)
    srv = Server(path, s)

    trouble, crowd = _Every(), _Every()

    def make_room():
        """(under srv.cv) The oldest call still sending after OLD_CALL s is cut off. -> was there one?"""
        now = time.monotonic()
        old = [(r.since, r, c) for c, r in srv.sending.items() if not (r.over or r.cut) and now - r.since > OLD_CALL]
        if not old:
            return False
        _, r, c = min(old, key=lambda x: x[0])
        r.cut = True
        try:
            c.shutdown(socket.SHUT_RD)      # its thread wakes up, says why and ends
        except OSError:
            pass
        return True

    def one(c):
        try:
            try:      # as lib/agent/mail/maildoor.py caller_of: the pid of the caller, for a handler that asks peer_pid()
                _peer.pid = struct.unpack('3i', c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i')))[0] or None
            except (OSError, struct.error):
                _peer.pid = None
            raw = srv.conns[c]
            if lim.idle:
                raw.idle = lim.idle()
                with srv.cv:
                    srv.sending[c] = raw
            f = io.BufferedReader(raw, 65536)
            out = raw.out = Out(c)
            argv = []
            try:
                raw.end = time.monotonic() + lim.wait
                line = f.readline(lim.line_max + 1)      # read as it comes, counted: never more than line_max + 1
                if not line:      # closed without a word (one looking whether it answers): nothing to run, nobody to tell
                    return
                raw.head = len(line)
                if len(line) > lim.line_max and not line.endswith(b'\n'):      # not a quoting matter: no hint about it
                    raise _TooLong(f'the first line is longer than {lim.line_max} bytes (the call is cut off here). '
                                   'Nothing was done')
                if lim.body_max is not None:      # what may come after the line: what is in f's buffer already counts
                    raw.left = lim.body_max - (raw.got - len(line))
                if not lim.whole:
                    raw.end = None
                    c.settimeout(None)
                argv = read_argv_line(line.decode('utf-8', 'replace'))     # "The first line" in aos-spec/base/req
                rc = handler(argv, f, out)
            except TooSlow as e:      # too slow to send what it may: nothing more is read from it
                why = f'did not come whole: {e}' if e.args else f'did not come within {lim.wait:g} s'
                out.write(err_text(f'the request {why} (the call is cut off here)'))
                rc = 2
            except CallerGone:      # nobody left to tell; a first line that never came whole (argv empty): not worth a line in the log
                if argv:
                    logline(name or 'proc', f'the caller of "{" ".join(argv[:2])}" went away before the end of its input: dropped')
                rc = 2
            except CutOff:
                out.write(err_text('stopping before the whole input came: nothing done'))
                rc = 1
            except LineError as e:      # not well formed -> not run, not 0, English on stdout
                out.write(err_text(str(e)) if isinstance(e, _TooLong) else bad_line_text(str(e)))
                rc = BAD_LINE_RC
            except UsageError as e:
                out.write(err_text(str(e)))
                rc = 2
            except Exception as e:      # a bug must not kill the server
                out.write(err_text(f'internal error: {e!r}'))
                # "What stays out of the log" in aos-spec/proc/log: no conversation in the log -- only the command words, never the text that came with them
                logline(name or 'proc', f'BUG in {" ".join(argv[:2])!r}: {type(e).__name__}')
                rc = 1
            out.finish(rc)
        finally:
            _peer.pid = None
            with srv.cv:      # out of conns before it is closed: who holds cv sees only connections not closed yet
                srv.conns.pop(c, None)
                srv.sending.pop(c, None)
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            c.close()
            with srv.cv:
                srv.busy -= 1
                srv.cv.notify_all()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError as e:
                if e.errno not in ACCEPT_LATER or srv.sock.fileno() < 0:
                    return      # closed (stop_listening) or broken for good
                if e.errno != errno.ECONNABORTED:      # out of fds or memory: not for good (the caller holding them goes)
                    trouble.say(name, f'{path}: cannot take a call now ({e.strerror}); trying again')
                    time.sleep(ACCEPT_PAUSE)
                continue
            with srv.cv:
                if lim.conns is not None and srv.busy >= lim.conns and not (lim.idle and make_room()):
                    full = True
                else:
                    full = False
                    srv.busy += 1
                    srv.conns[c] = _Raw(c)
            if full:      # too many at once: this one is closed unread
                c.close()
                crowd.say(name, f'{path}: {lim.conns} calls at once already; closed a new one unread')
                continue
            try:
                threading.Thread(target=one, args=(c,), daemon=True).start()
            except RuntimeError:      # no thread to be had now: this call is closed, the server goes on
                with srv.cv:      # out of conns before it is closed, as in one()
                    srv.conns.pop(c, None)
                c.close()
                with srv.cv:
                    srv.busy -= 1
                    srv.cv.notify_all()
                trouble.say(name, f'{path}: cannot start a thread for a call now; closed it')
    threading.Thread(target=loop, daemon=True).start()
    return srv


def stop_listening(srvs):
    """Take no new connections and take the socket files away now, the moment it starts to stop ("Answer pending calls
    before stopping" in aos-spec/proc); the calls in flight go on (stop_serving_all later ends them and waits)."""
    for srv in srvs:
        try:
            srv.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        srv.sock.close()
        try:
            os.unlink(srv.path)
        except OSError:
            pass


def each_step(say, *steps):
    """Stopping, step by step: whatever goes wrong in one (say gets a line about it), the rest still run: a proc that ends in the middle would
    leave alive what it runs."""
    for step in steps:
        try:
            step()
        except Exception as e:
            say(f'stopping, but a file cannot be written ({e})' if isinstance(e, OSError) else f'BUG while stopping: {type(e).__name__}: {e}')


def stop_serving(srv, path=None, wait=0):
    stop_serving_all([srv], wait)


def stop_serving_all(srvs, wait=0):
    """Stop taking connections on all of them; end the input of the calls still being answered (a chat waiting for its
    next line sees the end of its stdin and finishes: a stopping proc finishes its calls in flight, "Answer pending calls before
    stopping" in aos-spec/proc), while a read of all of an input not through yet raises CutOff (_Raw.stopping);
    then wait at most `wait` s, for all of them together, for those replies (their trailers) to go out."""
    for srv in srvs:
        try:
            srv.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        srv.sock.close()
        try:
            os.unlink(srv.path)
        except OSError:
            pass
        with srv.cv:
            for c, raw in list(srv.conns.items()):
                try:      # one bad connection must not keep the rest from being stopped
                    if not raw.over and not _polled(c, POLLRDHUP):      # a caller that had shut its writing half already: its input is whole
                        raw.stopping = True
                except (OSError, ValueError):
                    pass
                try:
                    c.shutdown(socket.SHUT_RD)
                except OSError:
                    pass
    end = time.time() + wait
    for srv in srvs:
        with srv.cv:
            while srv.busy > 0 and time.time() < end:
                srv.cv.wait(max(min(end - time.time(), 0.05), 0.01))
