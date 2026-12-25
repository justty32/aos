# llmkbody.py: the stdin of one llm call read whole, at most BODY_MAX bytes and within BODY_WAIT s, and what L holds of all calls
# together, at most HELD_MAX ("stdin" and "All calls together" in aos-spec/llm/kernel/impl/call); too large or too slow: Bad (2).
import io, threading, time

from aos_serve import TooSlow
from llmkbase import Bad

BODY_MAX = 32 << 20     # ours: far over what any model takes in; as much as a mailbox holds unread (aos-spec/agent/mail/main/detail)
BODY_WAIT = 60          # ours: s for all of it, as the first line has (aos_serve.LINE_WAIT)
HELD_MAX = 256 << 20    # ours: what L holds of all calls together: the bytes of stdin that came and of the picture files L sends
                        # itself, from their arrival until the call ends
PIECE = 64 << 10        # ours: stdin is read and counted so much at a time at most


class NoRoom(Exception):
    """No room in HELD_MAX for a call. how: 'full' (its time is over), or what Share.take's gone() said ('stopping', 'hup')."""
    def __init__(self, how='full'):
        super().__init__(how)
        self.how = how


class Held:
    """What all calls hold together: a count n of bytes, at most most; cv is told when some are given back. line: the shares
    not freed yet, in the order they came. The first is never made to wait, so n can be over most by what one call may bring:
    without that, many large calls coming at once would each hold a part and none would ever be whole."""
    def __init__(self, most=HELD_MAX):
        self.most, self.n, self.cv, self.line = most, 0, threading.Condition(), []

    def share(self, gone):
        s = Share(self, gone)
        with self.cv:
            self.line.append(s)
        return s


class Share:
    """One call's part of a Held: n bytes of it, came of them by stdin; waited: it had to wait. gone() -> '' or why
    the call waits no more."""
    def __init__(self, held, gone):
        self.held, self.gone, self.n, self.came, self.waited = held, gone, 0, 0, False
        self.start()

    def start(self, end=None):
        """Waiting for room ends at end (a time.monotonic()), else BODY_WAIT s from now."""
        self.end = time.monotonic() + BODY_WAIT if end is None else end

    def take(self, n):
        """Count n more bytes, waiting while they do not fit; NoRoom when the caller or L goes, or the time is over."""
        h = self.held
        with h.cv:
            while h.n + n > h.most and h.line[0] is not self:
                self.waited = True
                how = self.gone()
                left = self.end - time.monotonic()
                if how or left <= 0:
                    raise NoRoom(how or 'full')
                h.cv.wait(min(left, 0.1))
            h.n += n
            self.n += n

    def back(self, n):
        """Give n of the bytes taken back."""
        with self.held.cv:
            self.held.n -= n
            self.n -= n
            self.held.cv.notify_all()

    def free(self):
        with self.held.cv:
            if self in self.held.line:
                self.held.line.remove(self)
            self.back(self.n)


def read(stdin, most=BODY_MAX, wait=BODY_WAIT, share=None):
    """stdin (a call's: aos_serve's _Raw in a BufferedReader; another file is only held to its size) -> its bytes. The time
    limit is taken off again at the end: the connection goes on as the reply's. share: every piece is counted as it comes, and
    a caller past the total is not read further until there is room (NoRoom when there is none in time)."""
    raw = getattr(stdin, 'raw', None)
    timed = hasattr(raw, 'end') and hasattr(raw, '_sock')
    end = time.monotonic() + wait
    if timed:
        raw.end = end
    if share:
        share.start(end)
    piece_of = getattr(stdin, 'read1', stdin.read)      # what there is, not waiting for a whole piece
    got, size = None, 0
    try:
        while size <= most:
            piece = piece_of(min(PIECE, most + 1 - size))
            if not piece:
                break
            if got is None:
                got = io.StringIO() if isinstance(piece, str) else io.BytesIO()
            got.write(piece)
            size += len(piece)
            if share:
                share.came = size
                share.take(len(piece))
    except TooSlow:
        if share and share.waited:      # its time went in waiting here: not the caller's fault
            raise NoRoom from None
        raise Bad(f'stdin did not come whole within {wait:g} s: nothing was sent (collect it first, then call)') from None
    finally:
        if timed:
            raw.end = None
            raw._sock.settimeout(None)
    if size > most:
        raise Bad(f'stdin is larger than {most} bytes: nothing was sent')
    return got.getvalue() if got else b''
