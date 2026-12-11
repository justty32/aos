# aosserve.py: the server side of a .sock (from aoslib.py, 12-09) -- read the first line (rule 3a), run the handler, send the trailer (rule 6); stop listening, end the calls in flight and wait for them.
import os, socket, threading, time

import aospath
from aosargs import UsageError
from aoswire import BAD_LINE_RC, LineError, bad_line_text, err_text, read_argv_line, trailer
from aosreq import unix_addr
from aoslog import logline


# ---------- server side of .sock ----------

class Out:
    """What a handler writes to: str or bytes, straight down the connection (stdout and stderr are one stream, rule 7)."""
    def __init__(self, c):
        self.c = c

    def write(self, s):
        if isinstance(s, str):
            s = s.encode()
        try:
            self.c.sendall(s)
        except OSError:
            pass


class Server:
    """A served unix socket: the listening socket and the connections still being answered (stop_serving waits a bit
    for them, so a reply such as the one to "ctl stop" gets its trailer out before the process ends)."""
    def __init__(self, path, sock):
        self.path, self.sock = path, sock
        self.cv = threading.Condition()
        self.busy = 0
        self.conns = set()      # the connections being answered


def serve(path, handler, name=''):
    """Serve path as a unix socket: first line = argv (read_argv_line: split on white space, a piece starting with " is a
    JSON string, base spec 0.4.0 call rule 3a), the rest = stdin; handler(argv, stdin, out) -> exit code, sent back as
    the trailer "\0exit N\n" after the reply (call format v0.0.9 rule 6). A first line that is not well formed is not
    run: exit 2 (BAD_LINE_RC). A usage error is exit 2, a bug of ours exit 1 (all with an English "error: " text)."""
    if os.path.lexists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    unix_addr(path, s.bind)
    s.listen(64)
    srv = Server(path, s)

    def one(c):
        try:
            f = c.makefile('rb')
            out = Out(c)
            argv = []
            try:
                argv = read_argv_line(f.readline().decode('utf-8', 'replace'))     # rule 3a
                rc = handler(argv, f, out)
            except LineError as e:      # rule 3a: not well formed -> not run, not 0, English on stdout
                out.write(bad_line_text(str(e)))
                rc = BAD_LINE_RC
            except UsageError as e:
                out.write(err_text(str(e)))
                rc = 2
            except Exception as e:      # a bug must not kill the server
                out.write(err_text(f'internal error: {e!r}'))
                # proc rule 15: no conversation in the log -- only the command words, never the text that came with them
                logline(name or 'proc', f'BUG in {" ".join(argv[:2])!r}: {type(e).__name__}')
                rc = 1
            out.write(trailer(rc))
        finally:
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            c.close()
            with srv.cv:
                srv.busy -= 1
                srv.conns.discard(c)
                srv.cv.notify_all()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            with srv.cv:
                srv.busy += 1
                srv.conns.add(c)
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return srv


def stop_listening(srvs):
    """Take no new connections and take the socket files away now (agent rule 60: the moment it starts to stop); the
    calls in flight go on (stop_serving_all later ends them and waits)."""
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


def stop_serving(srv, path=None, wait=0):
    stop_serving_all([srv], wait)


def stop_serving_all(srvs, wait=0):
    """Stop taking connections on all of them; end the input of the calls still being answered (a chat waiting for its
    next line sees the end of its stdin and finishes, user-advice 12-07: a stopping proc finishes its calls in flight);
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
            for c in list(srv.conns):
                try:
                    c.shutdown(socket.SHUT_RD)
                except OSError:
                    pass
    end = time.time() + wait
    for srv in srvs:
        with srv.cv:
            while srv.busy > 0 and time.time() < end:
                srv.cv.wait(max(min(end - time.time(), 0.05), 0.01))
