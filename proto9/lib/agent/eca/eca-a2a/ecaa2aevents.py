# ecaa2aevents.py: eca-a2a's events file: the hook's lines into X/eca/a2a/events.jsonl, the lock around it, and Tail that follows it.
# The screen's hooks (./eca-a2a-hook) write only lines someone reads, and the file starts anew at its size limit, so it never
# only grows (put_event says which lines and when; Tail reads across that).
import contextlib
import json
import os
import re
import time

from aos_file import write_json

EVENTS = 'events.jsonl'
EVENTS_MAX = 1024 * 1024       # bytes of X/eca/a2a/events.jsonl: a line that would pass it starts the file anew (put_event)
LOCK = '.lock'                 # X/eca/a2a/.lock: held (flock) while the hook writes events.jsonl or starts it anew, or puts
# the busy mark or takes off one turn's (ecaa2a.mark_busy); never written
LOCK_S = 2.0                   # how long the hook waits for it; then it writes all the same
WAITING = 'waiting'            # X/eca/a2a/waiting: an eca-llm round waits for the screen's answer (run); then a stop line is kept
FAIL_MAX = 300                 # characters of the CLI's own error text kept in a fail line
USAGE_LIMIT = re.compile(r"\bhit your\b|\bresets\b", re.I)      # the CLI's error text says a usage limit (its type rate_limit does not:
# "Server is temporarily limiting requests (not your usage limit)" has the same)
PUT = 'put'                    # X/eca/a2a/put: the messages in the CLI's inbox whose answer the agent has not got yet (put_list)


def a2a_dir(root):
    d = os.path.join(root, 'eca', 'a2a')
    os.makedirs(d, exist_ok=True)
    return d



def put_list(root):
    """X/eca/a2a/put: [{"id": the message's id, "sha": of its last line, "ack": its receipt id}], what was put into the CLI's inbox
    and not answered to the agent yet; [] when there is none. A round that starts again finds its messages here and does
    not put them in a second time (ecaa2arun)."""
    try:
        with open(os.path.join(root, 'eca', 'a2a', PUT)) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return []
    return [e for e in d if isinstance(e, dict) and e.get('ack')] if isinstance(d, list) else []



def put_change(root, add=(), drop=None):
    """X/eca/a2a/put: take out the entries drop(entry) says, then add these; written whole, under the lock. The file goes
    with its last entry. OSError when it cannot be written."""
    if not add and not put_list(root):
        return
    with locked(root):
        left = [e for e in put_list(root) if not (drop and drop(e))] + list(add)
        f = os.path.join(a2a_dir(root), PUT)
        if left:
            write_json(f, left, ensure_ascii=True)
        else:
            with contextlib.suppress(FileNotFoundError):
                os.remove(f)



def rows(f):
    """The JSON lines of the events file f that are objects; [] when it cannot be read."""
    out = []
    try:
        with open(f, 'rb') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
    except OSError:
        pass
    return out



def ours(evs, acks):
    """Of the events evs, the lines that tell what became of the messages acks: their receipts, and after a receipt the
    first end of a turn (a stop, or an interrupt or a fail that is not another turn's): that turn is the one that took them in."""
    out, turn = [], None      # turn: the prompt_ids of the turn taking them in now; None: none runs
    for e in evs:
        if e.get('carried') and any(dict(x, carried=True) == e for x in out):      # read before the file started anew too
            continue
        ev, pid = e.get('ev'), e.get('prompt_id')
        if ev == 'prompt' and e.get('ack') in acks:
            turn = (turn or set()) | {pid}
        elif turn is not None and (ev == 'stop' or ev in ('interrupt', 'fail') and (not pid or pid in turn or None in turn)):
            turn = None
        else:
            continue
        out.append(e)
    return out



def fates(evs, acks):
    """What became of the messages acks by the events evs -> ({ack: 'stop', 'interrupt' or 'fail'} for those whose turn ended, the set
    of those taken in whose turn has no end line yet, [the answers of the stop lines, in order]). One end line ends all
    that were taken in since the last one."""
    done, running, answers = {}, set(), []
    for e in ours(evs, acks):
        if e.get('ev') == 'prompt':
            running.add(e.get('ack'))
            continue
        done.update(dict.fromkeys(running, e.get('ev')))
        running = set()
        if e.get('ev') == 'stop':
            answers.append(str(e.get('text') or ''))
    return done, running, answers



def fail_why(p):
    """The one line that says how the CLI's own error ended the turn, from the StopFailure hook's JSON p: its "error" (the type),
    "last_assistant_message" (the error as the screen shows it), "error_details". Claude Code has no field for the time a
    usage limit resets: it is in that text ("You've hit your session limit · resets 3:45pm")."""
    kind, said, more = (' '.join(''.join(c if c.isprintable() else ' ' for c in v).split()) if isinstance(v, str) else ''
                        for v in (p.get('error'), p.get('last_assistant_message'), p.get('error_details')))
    if not said or 'reset' in more.lower() and 'reset' not in said.lower():
        said = f'{said} ({more})' if said and more else said or more
    if len(said) > FAIL_MAX:
        said = said[:FAIL_MAX] + '...'
    how = 'at a usage limit' if USAGE_LIMIT.search(said) else f'with an error ({kind or "unknown"})'
    return f'ended the turn {how}' + (f': {said}' if said else '')



def keep_answered(root):
    """eca open: of X/eca/a2a/put only the messages whose turn has ended stay, and of events.jsonl only the lines that say what
    became of them, marked carried (no start line: the old inbox is gone); with none, both files go. OSError when it
    cannot be written."""
    d = a2a_dir(root)
    f, p = os.path.join(d, EVENTS), os.path.join(d, PUT)
    with locked(root):
        put, evs = put_list(root), rows(f)
        done = fates(evs, {e['ack'] for e in put})[0]
        keep = [e for e in put if e['ack'] in done]
        if not keep:
            for x in (f, p):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(x)
            return
        with open(f + '.tmp', 'wb') as fh:
            for e in ours(evs, {e['ack'] for e in keep}):
                fh.write((json.dumps(dict(e, carried=True), ensure_ascii=False) + '\n').encode('utf-8'))
        os.replace(f + '.tmp', f)
        write_json(p, keep, ensure_ascii=True)



def wanted(root, row):
    """Is this line of the hook read by anyone ("Hooks write only what is read" in aos-spec/agent/eca/events): a start always (the inbox), a
    prompt when it is the receipt of one of our envelopes, a stop, an interrupt or a fail while an eca-llm round waits for it (WAITING)
    or when it ends the turn that took in a message of a round that stopped waiting (PUT). Whether a turn runs is not read
    from here (is_busy)."""
    ev = row.get('ev')
    if ev == 'prompt':
        return row.get('ack') is not None
    if ev in ('stop', 'interrupt', 'fail'):
        if os.path.lexists(os.path.join(root, 'eca', 'a2a', WAITING)):
            return True
        acks = {e['ack'] for e in put_list(root)}
        if not acks:
            return False
        last = ours(rows(os.path.join(root, 'eca', 'a2a', EVENTS)), acks)
        return bool(last) and last[-1].get('ev') == 'prompt'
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
    starts it anew, and so does a line that would take it past EVENTS_MAX -- then the last start line goes first (the
    inbox is still told). Before the new line also what became of the messages in PUT (ours): the round that comes back for
    them reads it. All of these marked carried: true (who follows the file has seen them and skips them). Anew = written whole beside it and renamed in, so a reader has either file whole (Tail)."""
    with locked(root):
        put_held(root, row)



def put_held(root, row):
    """put_event for a caller that holds the lock."""
    f = os.path.join(a2a_dir(root), EVENTS)
    line = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
    anew, head = row.get('ev') == 'start', b''
    if not anew:
        try:
            anew = os.stat(f).st_size + len(line) > EVENTS_MAX
        except OSError:
            pass
        if anew:
            head = last_start(f)
    if anew:
        acks = {e['ack'] for e in put_list(root)}
        for e in ours(rows(f), acks) if acks else []:
            head += (json.dumps(dict(e, carried=True), ensure_ascii=False) + '\n').encode('utf-8')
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

