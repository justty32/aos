# ecaa2aevents.py: eca-a2a's events file: the hook's lines into X/eca/a2a/events.jsonl, the lock around it, and Tail that follows it.
# The screen's hooks (./eca-a2a-hook) write only lines someone reads, and the file starts anew at its size limit, so it never
# only grows (put_event says which lines and when; Tail reads across that).
import contextlib
import json
import os
import time

EVENTS = 'events.jsonl'
EVENTS_MAX = 1024 * 1024       # bytes of X/eca/a2a/events.jsonl: a line that would pass it starts the file anew (put_event)
LOCK = '.lock'                 # X/eca/a2a/.lock: held (flock) while the hook writes events.jsonl or starts it anew, or puts
# the busy mark or takes off one turn's (ecaa2a.mark_busy); never written
LOCK_S = 2.0                   # how long the hook waits for it; then it writes all the same
WAITING = 'waiting'            # X/eca/a2a/waiting: an eca-llm round waits for the screen's answer (run); only then a stop line is kept


def a2a_dir(root):
    d = os.path.join(root, 'eca', 'a2a')
    os.makedirs(d, exist_ok=True)
    return d



def wanted(root, row):
    """Is this line of the hook read by anyone ("Hooks write only what is read" in aos-spec/agent/eca/events): a start always (the inbox), a
    prompt when it is the receipt of one of our envelopes, a stop or an interrupt while an eca-llm round waits for it (WAITING). Whether
    a turn runs is not read from here (is_busy)."""
    ev = row.get('ev')
    if ev == 'prompt':
        return row.get('ack') is not None
    if ev in ('stop', 'interrupt'):
        return os.path.lexists(os.path.join(root, 'eca', 'a2a', WAITING))
    return ev == 'start'



def last_start(f):
    """The last start line of the events file f, marked carried: true (bytes, with its newline); b'' when none."""
    found = b''
    try:
        with open(f, 'rb') as fh:
            for line in fh:
                if b'"start"' in line:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(d, dict) and d.get('ev') == 'start':
                        d['carried'] = True
                        found = (json.dumps(d, ensure_ascii=False) + '\n').encode('utf-8')
    except OSError:
        pass
    return found



def put_event(root, row):
    """The hook's one line into X/eca/a2a/events.jsonl, under X/eca/a2a/.lock. The file never only grows: a start line
    starts it anew (nothing before the last start is read by anyone), and so does a line that would take it past
    EVENTS_MAX -- then the last start line goes first, marked carried: true (the inbox is still told; who follows the
    file skips it). Anew = written whole beside it and renamed in, so a reader has either file whole (Tail)."""
    f = os.path.join(a2a_dir(root), EVENTS)
    line = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
    with locked(root):
        anew, head = row.get('ev') == 'start', b''
        if not anew:
            try:
                anew = os.stat(f).st_size + len(line) > EVENTS_MAX
            except OSError:
                pass
            if anew:
                head = last_start(f)
        if anew:
            tmp = f + '.tmp'
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        else:
            fd = os.open(f, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, head + line)
        finally:
            os.close(fd)
        if anew:
            os.replace(tmp, f)



@contextlib.contextmanager
def locked(root):
    """X/eca/a2a/.lock held (flock) for the body; after LOCK_S without it the body runs all the same."""
    import fcntl
    lk = os.open(os.path.join(a2a_dir(root), LOCK), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        end = time.time() + LOCK_S
        while True:
            try:
                fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > end:
                    break
                time.sleep(0.002)
        yield
    finally:
        os.close(lk)



class Tail:
    """X/eca/a2a/events.jsonl followed: read() -> the events written since the last read. The file is kept open, so
    when the hook starts it anew (put_event: renamed in) the old one is read to its end first and the new one from its
    start: no line is lost and none comes twice (two files started between two reads would lose the one in the middle:
    the file starts anew at a SessionStart or at EVENTS_MAX, and run reads every POLL_S). A line not ended yet waits
    for the next read."""

    def __init__(self, root):
        self.path = os.path.join(root, 'eca', 'a2a', EVENTS)
        self.fh, self.buf = None, b''

    def close(self):
        if self.fh is not None:
            self.fh.close()
        self.fh, self.buf = None, b''

    def lines(self):
        self.buf += self.fh.read()
        end = self.buf.rfind(b'\n') + 1
        whole, self.buf = self.buf[:end], self.buf[end:]
        evs = []
        for line in whole.splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                evs.append(d)
        return evs

    def read(self):
        evs = []
        for _ in range(64):      # each turn of the loop is one file; more than a few in one read is no real case
            if self.fh is None:
                try:
                    self.fh = open(self.path, 'rb')
                except OSError:
                    return evs
            evs += self.lines()
            try:
                st, mine = os.stat(self.path), os.fstat(self.fh.fileno())
                if (st.st_ino, st.st_dev) == (mine.st_ino, mine.st_dev):
                    return evs
            except OSError:      # taken away (eca open's reset): what comes next is a new file
                pass
            evs += self.lines()      # ours is no longer the one written to: nothing more comes into it
            self.close()
        return evs

