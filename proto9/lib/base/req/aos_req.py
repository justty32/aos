# aos_req.py: sending one request (aos-spec/base/req): find where X takes requests (a sock: aos_sock; .in/.out), then send it.
# stream: output to write; print_reply: to this process's own streams; capture: all at once, with a timeout and a cancel.
import os, select, socket, stat, sys, threading, time

import aos_box
import aos_mt
from aos_plain import Plain, plain
from aos_sock import NotOk, addr_once, connect, is_sock, unix_addr  # noqa: F401 (addr_once, unix_addr: for the servers that import them here)

from aos_wire import NO_TRAILER, Unframe, argv_line, no_trailer_text, root_of


def is_fifo(p):
    try:
        return stat.S_ISFIFO(os.stat(p).st_mode)
    except OSError:
        return False


def find(x):
    """Where X takes requests ("Find where requests are accepted" in aos-spec/base/cmd/req): ('sock', path) | ('inout', base) | None.
    Order: X itself a sock; the ".sock" X's meta "mapping" points at; X/.sock, X.sock; X/.in with X/.out, X.in with
    X.out (both FIFOs). A sock is a unix socket or a pointer file ("sock" in aos-spec/base/req).
    Shut in a namespace, X is looked at where it really is, and a "mapping" leading out of the instance counts for nothing;
    an X leading out of it stays as typed, so that connecting refuses it."""
    hit = aos_box.place(x)
    if hit is None:
        x = os.path.abspath(x)
    else:
        x = (x.rstrip('/') or '/') if hit[2] else hit[0]
    if is_sock(x):
        return ('sock', x)
    p = None if hit and hit[2] else aos_mt.meta_map(x)[0].get('.sock')
    if p and hit:      # the path that was checked is the one returned
        m = aos_box.place(p)
        p = m[0] if m and not m[2] and aos_box.under(m[0], hit[1]) else None
    if p and is_sock(p):
        return ('sock', os.path.abspath(p))
    for p in (os.path.join(x, '.sock'), x + '.sock'):
        if is_sock(p):
            return ('sock', p)
    for base in (os.path.join(x, '.'), x + '.'):
        if is_fifo(base + 'in') and is_fifo(base + 'out'):
            return ('inout', base)
    return None


def _roots(x, t):
    """The folders that may be the root of what answers at t = find(x): X, and where the sock (or .in/.out) lies, by its name and by its real path
    (X can be a sock, or a link to one)."""
    out = [x]
    if t is not None:
        at = t[1] if t[0] == 'sock' else t[1] + 'in'
        cut = 0 if t[0] == 'sock' else 2      # 'N/.in' -> 'N/.'
        out += [root_of(p[:len(p) - cut]) for p in (at, os.path.realpath(at))]
    return list(dict.fromkeys(out))


def _passed_on(argv):
    """argv sent to a kernel (X, or its aspect folder X/kernel) -> (the proc's folder below the endpoint, the words that proc gets) when the kernel
    passes the request on ("procs" in aos-spec/proc/kernel), else None. An instance lies where the words say: X/kernel/procs/<id>."""
    n = 2 if argv[:2] == ['kernel', 'procs'] else 1 if argv[:1] == ['procs'] else 0
    if not n or len(argv) <= n or '/' in argv[n] or argv[n] in ('', '.', '..'):      # no proc id: the kernel passes nothing on
        return None
    return os.path.join(*argv[:n + 1]), argv[n + 1:]


def shut_in(x, t, argv=()):
    """Is the reply to the request argv to X the word of an agent shut in a namespace ("Send and receive" in aos-spec/base/cmd/req)?
    t: find(x). True when X, or the place t that will answer (a link or a meta "mapping" can lead from an X outside to one
    inside), is in a shut-in instance as seen by this caller (aos_box.place), or when that cannot be told. When argv has a
    kernel pass the request on to a proc of its own, also when that proc is, and so on down."""
    at = [] if t is None else [t[1]] if t[0] == 'sock' else [t[1] + 'in', t[1] + 'out']
    if any(aos_box.place(p) is not None for p in [x] + at):
        return True
    to = _passed_on(list(argv))
    if to is None:
        return False
    procs = {os.path.realpath(p): p for p in (os.path.join(r, to[0]) for r in _roots(x, t)) if os.path.lexists(p)}      # one of each
    return not procs or any(shut_in(p, find(p), to[1]) for p in procs.values())      # none: not to be seen from here, so it cannot be told


def _no_target(x):
    return f'{x} takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests'


def _not_running(x, e):
    return f'{x} is not running (cannot connect: {e.strerror or e})'


def _read1(f):
    return f.read1(65536) if hasattr(f, 'read1') else f.read(65536)


def fifo_only(fd, path):
    """.in and .out are opened without following a link (O_NOFOLLOW: ELOOP) and must be FIFOs (whoever can write that folder
    could have put a link or a file there since find() looked: a request is never written into a file)."""
    if not stat.S_ISFIFO(os.fstat(fd).st_mode):
        raise OSError(f'{path} is not a FIFO (nothing written to it, nothing read from it)')


def fifo_open(path, flags):
    """os.open of .in or .out, no link followed. In a shut-in instance the file is held (O_PATH) and checked before it is
    opened: opening a pipe already reaches its other end."""
    if not hasattr(os, 'O_PATH') or not aos_box.place(path):
        return os.open(path, flags | os.O_NOFOLLOW)
    held = os.open(path, os.O_PATH | os.O_NOFOLLOW)
    try:
        fifo_only(held, path)
        aos_box.check_fd(held, path)
        return os.open('/proc/self/fd/%d' % held, flags)
    finally:
        os.close(held)


class Cut(OSError):
    """inout_call failed after the server had taken bytes of the request: the reply is not whole (125), not 126. got: what was read."""
    got = b''


def inout_call(base, argv, data, end=None, cancel=None, maxout=None):
    """Write the argv line + stdin to BASE+"in" and close it (closing = the end of the input), then read the reply from
    BASE+"out" until the server closes it (after its trailer). BASE is "N/." or "N." (both FIFOs). Gives up at end
    (time.time()) or on cancel -> TimeoutError; no reader on .in within 5 s, or any other failure with nothing of the request
    written -> OSError; a failure after that -> Cut. Returns the raw reply; over maxout bytes it is read no further, and what is
    returned is longer than maxout."""
    def expired():
        return (end is not None and time.time() > end) or (cancel is not None and cancel.is_set())
    t5 = time.time() + 5
    while True:
        try:
            wfd = fifo_open(base + 'in', os.O_WRONLY | os.O_NONBLOCK)    # ENXIO until the server has .in open
            break
        except OSError as e:
            if e.errno != 6 or time.time() > t5:
                raise
            if expired():
                raise TimeoutError(base + 'in')
            time.sleep(0.02)
    try:
        fifo_only(wfd, base + 'in')
        out = memoryview(argv_line(argv) + data)      # the first line: blanks quoted back
        whole = len(out)
        while out:      # wfd does not block: a pipe that is full and not read must not hold us past end or cancel
            if expired():
                raise TimeoutError(base + 'in')
            if select.select([], [wfd], [], 0.05)[1]:
                try:
                    out = out[os.write(wfd, out):]
                except BlockingIOError:
                    pass
                except BrokenPipeError:      # it closed .in before the end of the input: it may answer all the same, as over a sock
                    if len(out) == whole:
                        raise
                    break
    finally:
        os.close(wfd)
    chunks = []      # the request is written and the server has taken bytes of it: from here a failure is an incomplete reply
    try:
        _reply(base, expired, maxout, chunks)
    except TimeoutError:
        raise
    except OSError as e:
        cut = Cut(*e.args)
        cut.got = b''.join(chunks)
        raise cut
    return b''.join(chunks)


def _reply(base, expired, maxout, chunks):
    """inout_call's second half: open BASE+"out" and add what the server writes there to chunks."""
    box = {}

    def opener():
        try:
            box['fd'] = fifo_open(base + 'out', os.O_RDONLY)     # blocks until the server opens .out to reply
        except OSError as e:
            box['err'] = e
    th = threading.Thread(target=opener, daemon=True)
    th.start()
    while th.is_alive():
        th.join(0.05)
        if th.is_alive() and expired():
            try:      # unstick our own blocked open: be its writer for a moment
                os.close(fifo_open(base + 'out', os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
            th.join(1)
            if 'fd' in box:
                os.close(box['fd'])
            raise TimeoutError(base + 'out')
    if 'err' in box:
        raise box['err']
    fd, size = box['fd'], 0
    try:
        fifo_only(fd, base + 'out')
        while not (maxout and size > maxout):
            if expired():
                raise TimeoutError(base + 'out')
            r, _, _ = select.select([fd], [], [], 0.05)
            if not r:
                continue
            b = os.read(fd, 65536)
            if not b:
                break
            chunks.append(b)
            size += len(b)
    finally:
        os.close(fd)


def _tell(s, last, write, note):
    """A failure of the request itself (127, 126, 125): the English s, no prefix, on a line of its own ("Exit codes and frames"
    in aos-spec/base/req): when the output so far did not end with a newline, a newline goes first. To note(s, first) when given (aos:
    stderr), else written to write as an "error: " line."""
    first = '\n' if last not in (b'', b'\n') else ''
    if note is not None:
        note(s, first)
    else:
        write((first + 'error: ' + s + '\n').encode())


def stream(x, argv, in_file, write, note=None, write_err=None):
    """One request, streaming both ways (stdin from in_file; the data of the reply's o frames to write, of its e frames
    to write_err, or to write too when there is none). Returns the exit code: the N of the closing frame; 127 = X takes
    no requests, 126 = cannot connect, 125 = the reply is not whole (no closing frame, not in frames, "Exit codes and
    frames" in aos-spec/base/req). For 127, 126, 125 see _tell: the one-line English goes to note, or to write when there is no note."""
    return _stream(find(x), x, argv, in_file, write, note, write_err)


def _stream(t, x, argv, in_file, write, note, write_err):
    """stream, with t = find(x) done by the caller."""
    if t is None:
        _tell(_no_target(x), b'', write, note)
        return 127
    kind, target = t
    u = Unframe(write, write_err)
    if kind == 'inout':
        data = in_file.read() if in_file is not None else b''
        try:
            u.feed(inout_call(target, argv, data))
        except Cut as e:
            u.feed(e.got)      # no closing frame in it: 125 below
        except (OSError, TimeoutError) as e:
            _tell(_not_running(x, e), b'', write, note)
            return 126
    else:
        try:
            c = connect(target)      # a unix socket, or a pointer file (its token line sent, "ok" read)
        except OSError as e:
            _tell(_not_running(x, e), b'', write, note)
            return 126
        except NotOk as e:
            _tell(no_trailer_text(target, False, x, str(e)).rstrip('\n'), b'', write, note)
            return NO_TRAILER
        try:
            c.sendall(argv_line(argv))      # an argument with a blank goes as a JSON string
        except OSError:
            pass      # it closed on us: what it sent (or nothing: not whole, 125) is read below

        def pump():      # "The end of the input" in aos-spec/base/req, "whoever forwards a request"
            how = socket.SHUT_WR
            try:
                while in_file is not None:
                    try:
                        b = _read1(in_file)
                    except ConnectionResetError:      # whoever we pass this on for is gone (aos_serve): the next one is to see that too, not an end
                        how = socket.SHUT_RDWR
                        break
                    if not b:
                        if getattr(getattr(in_file, 'raw', None), 'stopping', False):      # we stop: no end of the caller's input, so none is
                            return      # passed on; the next one sees us gone, or stops itself and says so
                        break
                    c.sendall(b)
            except (OSError, ValueError):
                pass
            try:
                c.shutdown(how)
            except OSError:
                pass
        threading.Thread(target=pump, daemon=True).start()
        while True:
            try:
                b = c.recv(65536)
            except OSError:
                b = b''
            if not b:
                break
            u.feed(b)
        c.close()
    n, why = u.end()
    if n is not None:
        return n
    _tell(no_trailer_text(target + 'out' if kind == 'inout' else target, False, x, why).rstrip('\n'), u.last, write, note)
    return NO_TRAILER


def print_reply(x, argv, note=None):
    """The one way a reply is streamed to this process's own stdin, stdout and stderr: stream's request and exit code, the
    data of o frames to stdout, of e frames to stderr, each flushed at once; a stream whose reader is gone
    (BrokenPipeError) gets no more. note: as for stream.
    "Send and receive" in aos-spec/base/cmd/req: the bytes of a shut-in X (or proc a kernel X passes argv on to, shut_in) are chosen by
    an agent that is not trusted and a terminal obeys them, so on a stream that is a terminal they are shown through a Plain of its own, and note's s (it can
    hold a path name chosen inside) through plain. Otherwise nothing is changed. X is found once: what is looked at is what
    is connected to."""
    t = find(x)
    box = shut_in(x, t, argv)
    closed, ends = {None}, []      # None: a stream this process was started without (2>&-; <&- is an empty stdin)

    def put(f, b):
        if f in closed:
            return
        try:
            f.write(b)
            f.flush()
        except BrokenPipeError:
            closed.add(f)

    def shower(std):
        f = std and std.buffer
        if not (f and box and std.isatty()):
            return lambda b: put(f, b)
        p = Plain()
        ends.append(lambda: put(f, p.feed(b'', end=True)))
        return lambda b: put(f, p.feed(b))

    def end():
        for e in ends:
            e()

    def said(s, first):
        end()
        note(plain(s) if box and sys.stderr and sys.stderr.isatty() else s, first)
    if sys.stdout:
        sys.stdout.flush()
    rc = _stream(t, x, argv, sys.stdin and sys.stdin.buffer, shower(sys.stdout), None if note is None else said, shower(sys.stderr))
    end()
    return rc


def capture(x, argv, data=b'', timeout=None, cancel=None, partial=False, answered=None, maxout=None):
    """One request with all of stdin given and all output collected: (exit code, text). The text is the data of the
    reply's o and e frames in the order they came; the code is the N of its closing frame, 125 with an English "error: "
    line when the reply is not whole, 127 / 126 likewise (X takes no requests / cannot connect). 124 = timed out, 130 =
    cancelled. partial: on a timeout or a cancel, give what had come so far. answered: a list, True appended when the
    code is X's own (its closing frame), so an X that itself answers 126 or 127 is told from one not reached. maxout: over this many bytes the
    reply is given up, 125 (for an X that is not trusted)."""
    t = find(x)
    if t is None:
        return 127, 'error: ' + _no_target(x) + '\n'
    kind, target = t
    end = time.time() + timeout if timeout else None
    got = []
    u = Unframe(got.append)

    def text():
        return b''.join(got).decode('utf-8', 'replace')

    def expired():
        return (cancel is not None and cancel.is_set()) or (end is not None and time.time() > end)

    def why():
        if cancel is not None and cancel.is_set():
            return 130, 'cancelled\n'
        return 124, f'timed out after {timeout:g} s\n'

    def too_long():
        return NO_TRAILER, f'error: the reply of {x} is over {maxout} bytes; given up\n'
    if kind == 'inout':
        try:
            try:
                b = inout_call(target, argv, data, end, cancel, maxout)
            except Cut as e:
                b = e.got
            if maxout and len(b) > maxout:
                return too_long()
            u.feed(b)
        except TimeoutError:
            return why()
        except OSError as e:
            return 126, 'error: ' + _not_running(x, e) + '\n'
    else:
        try:
            c = connect(target)
        except OSError as e:
            return 126, 'error: ' + _not_running(x, e) + '\n'
        except NotOk as e:
            return NO_TRAILER, 'error: ' + no_trailer_text(target, False, x, str(e))
        try:
            c.sendall(argv_line(argv) + data)
            c.shutdown(socket.SHUT_WR)
        except OSError:
            pass      # it closed on us: what it sent (or nothing: not whole, 125) is read below
        c.settimeout(0.05)
        size = 0
        while True:
            if expired():
                c.close()
                if partial:
                    return why()[0], text()
                return why()
            try:
                b = c.recv(65536)
            except socket.timeout:
                continue
            except OSError:
                b = b''
            if not b:
                break
            u.feed(b)
            size += len(b)
            if maxout and size > maxout:
                c.close()
                return too_long()
        c.close()
    n, bad = u.end()
    t = text()
    if kind == 'inout':
        target += 'out'      # the file the reply is from
    if n is not None:
        if answered is not None:
            answered.append(True)
        return n, t
    return NO_TRAILER, t + ('\n' if t and not t.endswith('\n') else '') + 'error: ' + \
        no_trailer_text(target, False, x, bad)
