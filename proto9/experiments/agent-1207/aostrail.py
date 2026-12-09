# aostrail.py: call rule 6's trailer "\0exit N\n" on the caller's side (from aoslib.py, 12-09) -- making and stripping it (Untrail streams), the English line when it is missing, and one call over .in/.out (inout_call).
import os, re, select, threading, time

from aosargs import argv_line, err_text


NO_TRAILER = 125     # call format v0.0.9 rule 6: the reply ended without its trailer -> the caller's own exit code
HOLD = 16            # a streaming caller holds back the last 16 bytes until the reply ends (the trailer is at most 10)
TRAILER_RE = re.compile(rb'\0exit (0|[1-9][0-9]{0,2})\n')


# ----- rule 6 (v0.0.9): the trailer "\0exit N\n" at the very end of a reply handed over -----

def trailer(rc):
    """What a server sends last: NUL, "exit", a blank, N (decimal 0-255), a newline."""
    return b'\0exit %d\n' % (rc if isinstance(rc, int) and 0 <= rc <= 255 else 1)


def split_trailer(b):
    """(content, N) when b ends with a well-formed trailer, else (b, None). Only the last trailer counts: the last NUL in
    the last HOLD bytes; N over 255, a leading 0 or anything after it = no trailer. The same bytes inside the content
    stay content."""
    i = b.rfind(b'\0', max(0, len(b) - HOLD))
    if i < 0:
        return b, None
    m = TRAILER_RE.fullmatch(b, i)
    if not m or int(m.group(1)) > 255:
        return b, None
    return b[:i], int(m.group(1))


class Untrail:
    """A streaming caller's side of rule 6: pass the reply on as it comes, holding back what may still turn out to be the
    trailer until the end: only from the last NUL among the last HOLD bytes on (a trailer starts with a NUL and is at most
    10 bytes), so a short answer line with no NUL near it goes out at once (chat over .sock stays live).
    end() -> the exit code: N, or NO_TRAILER after writing the English note."""
    def __init__(self, write, target, root=None):
        self.write, self.target, self.root, self.buf, self.last = write, target, root, b'', b''

    def feed(self, b):
        self.buf += b
        i = self.buf.rfind(b'\0', max(0, len(self.buf) - HOLD))
        out, self.buf = (self.buf, b'') if i < 0 else (self.buf[:i], self.buf[i:])
        if out:
            self.last = out[-1:]
            self.write(out)

    def end(self):
        body, n = split_trailer(self.buf)
        if body:
            self.write(body)
            self.last = body[-1:]
        if n is not None:
            return n
        self.write(no_trailer_text(self.target, self.last not in (b'', b'\n'), self.root).encode())
        return NO_TRAILER


def root_of(target):
    """The root a .sock / .in-.out target belongs to (N/.sock, N.sock, N/., N. -> N): where its X/log would be."""
    for suf in ('/.sock', '.sock', '/.', '.'):
        if target.endswith(suf):
            return target[:-len(suf)]
    return target


def no_trailer_text(target, newline_first=False, root=None):
    """The English line a caller adds when a reply ended without its trailer (on a line of its own). root: the root the
    caller was given; when that root is itself the socket file (call format rule 3a), there is no root folder to find a
    log in, so no log path is made up (user-advice 12-07, AI-decided)."""
    head = (('\n' if newline_first else '') +
            f'error: the reply from {target} ended without its closing "exit N" (base spec, call rule 6), so this call '
            f'counts as failed (exit {NO_TRAILER}). The other side may have crashed or cut the reply short; ')
    if root is not None and os.path.abspath(root) == target:
        return head + 'the root is itself a socket file, so there is no <root>/log to point at; ask whoever runs it.\n'
    r = root_of(target)
    return head + f'see its log ("{r} log", the readable file {r}/log, proc rule 9, if it keeps one).\n'


def untrail_text(target, b, root=None):
    """A whole reply (bytes) -> (exit code, text): N and the content, or NO_TRAILER and the content plus the note."""
    body, n = split_trailer(b)
    text = body.decode('utf-8', 'replace')
    if n is not None:
        return n, text
    return NO_TRAILER, text + no_trailer_text(target, bool(text) and not text.endswith('\n'), root)


def _read1(f):
    return f.read1(65536) if hasattr(f, 'read1') else f.read(65536)


def inout_call(base, argv, data, end=None, cancel=None):
    """Rule 3b: write the argv line + stdin to BASE+"in" and close it (closing = the end of the input; our own, rule 7),
    then read the reply from BASE+"out" until the server closes it (v0.0.9: after its trailer). BASE is "N/." or "N."
    (both FIFOs). Gives up at end (time.time()) or on cancel -> TimeoutError; no reader on .in within 5 s -> OSError.
    Returns the raw reply (trailer and all)."""
    def expired():
        return (end is not None and time.time() > end) or (cancel is not None and cancel.is_set())
    t5 = time.time() + 5
    while True:
        try:
            wfd = os.open(base + 'in', os.O_WRONLY | os.O_NONBLOCK)    # ENXIO until the server has .in open
            break
        except OSError as e:
            if e.errno != 6 or time.time() > t5:
                raise
            if expired():
                raise TimeoutError(base + 'in')
            time.sleep(0.02)
    try:
        os.set_blocking(wfd, True)
        os.write(wfd, argv_line(argv) + data)      # rule 3a: blanks quoted back
    finally:
        os.close(wfd)
    box = {}

    def opener():
        try:
            box['fd'] = os.open(base + 'out', os.O_RDONLY)     # blocks until the server opens .out to reply
        except OSError as e:
            box['err'] = e
    th = threading.Thread(target=opener, daemon=True)
    th.start()
    while th.is_alive():
        th.join(0.05)
        if th.is_alive() and expired():
            try:      # unstick our own blocked open: be its writer for a moment
                os.close(os.open(base + 'out', os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
            th.join(1)
            if 'fd' in box:
                os.close(box['fd'])
            raise TimeoutError(base + 'out')
    if 'err' in box:
        raise box['err']
    fd, chunks = box['fd'], []
    try:
        while True:
            if expired():
                raise TimeoutError(base + 'out')
            r, _, _ = select.select([fd], [], [], 0.05)
            if not r:
                continue
            b = os.read(fd, 65536)
            if not b:
                break
            chunks.append(b)
    finally:
        os.close(fd)
    return b''.join(chunks)


def _read_file(target):
    """Rule 4, a plain file: its content, or (126, English) when it cannot be read."""
    try:
        with open(target, 'rb') as fh:
            return fh.read()
    except OSError as e:
        return 126, err_text(f'cannot read {target}: {e}')
