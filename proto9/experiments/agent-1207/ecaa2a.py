# ecaa2a.py: the extension eca-a2a 0.2.0 (round 16): while the eca's screen is open, eca-llm puts this round's sentences into the inbox of the CLI in the screen (Claude Code's cross-session socket), one sentence a message with its sender, waits for the receipts (the screen's hooks, ./eca-a2a-hook, write X/eca/a2a/events.jsonl) and answers with the turn the CLI finished; what cannot be put in is blocked as eca rule 6 says. Only Claude Code has an inbox here. events.jsonl is written as little as it can be and has a size limit (12-16, user: no write that is not needed, no file that only grows): put_event below says which lines are kept and when the file starts anew; Tail reads it across that.
import json
import os
import shlex
import socket
import stat
import time
import uuid

import ecalib as E

HERE = os.path.dirname(os.path.realpath(__file__))
HOOK = os.path.join(HERE, 'eca-a2a-hook')
STEPS_HOOK = os.path.join(HERE, 'eca-steps-hook')     # 12-13 (line alt-steps-1213): one line a step into X/eca/steps/
STEPS_EVENTS = ('PreToolUse', 'PostToolUse', 'PostToolUseFailure')   # in both settings files, with eca-a2a or without; a tool
# that fails comes as PostToolUseFailure, not PostToolUse (real Claude Code 2.1.346, 12-13): without it a failed step looks unfinished
GUARD_HOOK = os.path.join(HERE, 'eca-guard-hook')     # 12-13 (line alt-guard-1213): PreToolUse of Bash, off unless X/eca/guard/mode
NOTIFY = 'aos-notify'          # eca-a2a rule 2: the sender when a sentence has no "from" (user 12-09 paragraph 256)
EVENTS = 'events.jsonl'
EVENTS_MAX = 1024 * 1024       # bytes of X/eca/a2a/events.jsonl: a line that would pass it starts the file anew (put_event)
LOCK = '.lock'                 # X/eca/a2a/.lock: held (flock) while the hook writes events.jsonl or starts it anew; never written
LOCK_S = 2.0                   # how long the hook waits for it; then it writes all the same
WAITING = 'waiting'            # X/eca/a2a/waiting: an eca-llm round waits for the screen's answer (run); only then a stop line is kept
SETTINGS = 'settings.json'
SESSION_SETTINGS = 'screen-settings.json'     # X/eca/: the settings of a screen without eca-a2a (the session hook only)
SESSION_ONLY = 'session'                      # eca-a2a-hook's second word then: keep the session id, write no events
# StopFailure (a turn ended by an API error; Claude Code runs no Stop then): only the busy mark below is taken off for it
HOOK_EVENTS = ('SessionStart', 'UserPromptSubmit', 'Stop', 'StopFailure')
BUSY = 'busy'                 # X/eca/busy: a turn of the screen's CLI is running ({"at": <s since the epoch>}; task 004)
STOP_EVENT = 'eca_stop'       # emitted on the agent (agent emit) when the screen's CLI ends a turn (Stop, StopFailure)
CONNECT_S = 3
POLL_S = 0.1
SCREEN_EVERY_S = 1.0           # how often the wait asks tmux whether the screen is still there
NAME_MAX = 1024       # the whole root (64 until 12-12 cut a mail sender's root short, user paragraph 451); a longer one keeps its tail
# said inside every message: it is not a Claude session that wrote it, so no SendMessage back (proto8 cli_a2a.NOTE)
NOTE = ('(put into this screen by aos for its agent, not sent by a Claude session: answer in your normal reply; do not '
        'use SendMessage for it)')
HAS_INBOX = E.A2A_CLIS          # eca-a2a: which CLIs have an inbox is the implementation's (codex and pi: none here)


def a2a_dir(root):
    d = os.path.join(root, 'eca', 'a2a')
    os.makedirs(d, exist_ok=True)
    return d


def reset(root):
    """eca open: what an earlier screen left (its socket, its receipts, its busy mark) does not count."""
    d = a2a_dir(root)
    for f in (os.path.join(d, EVENTS), os.path.join(d, WAITING), os.path.join(root, 'eca', BUSY)):
        try:
            os.remove(f)
        except OSError:
            pass


def mark_busy(root, on):
    """Task 004 (builtin/mail_gate): X/eca/busy while a turn of the screen's CLI runs -- put at its UserPromptSubmit
    ({"at": now}), taken off at its Stop, StopFailure and SessionStart. A turn ended by an Esc runs no hook: the mark
    stays until the next turn; mail_gate reads that from the conversation, and an older mark than 3 h counts for none."""
    f = os.path.join(root, 'eca', BUSY)
    if not on:
        try:
            os.remove(f)
        except OSError:
            pass
        return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    tmp = f + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump({'at': round(time.time(), 3)}, fh)
        fh.write('\n')
    os.replace(tmp, f)


def is_busy(root):
    """Is a turn of the screen's CLI running: the mark X/eca/busy (mark_busy) is there. What events.jsonl was read for
    until 12-16; a prompt that is not ours is no longer written there."""
    return os.path.lexists(os.path.join(root, 'eca', BUSY))


def steps_hooks(root):
    """The hooks of ./eca-steps-hook X (every tool, before and after it runs), for the settings of either kind."""
    cmd = shlex.quote(STEPS_HOOK) + ' ' + shlex.quote(root)
    return {ev: [{'matcher': '*', 'hooks': [{'type': 'command', 'command': cmd}]}] for ev in STEPS_EVENTS}


def guard_hooks(root):
    """The hook of ./eca-guard-hook X (12-13, line alt-guard-1213): PreToolUse, matcher Bash (it judges Bash only, so no
    other tool starts it), next to the steps' hook. Behind `test -e X/eca/guard/mode`: with no mode file (the default,
    off) only that test runs, no Python. -> {'PreToolUse': [group]}, to be added after steps_hooks' group."""
    q = shlex.quote(os.path.join(root, 'eca', 'guard', 'mode'))
    cmd = 'test -e %s && exec %s %s || :' % (q, shlex.quote(GUARD_HOOK), shlex.quote(root))
    return {'PreToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': cmd}]}]}


def add_hooks(hooks, root):
    """The steps' hooks and then the guard's into hooks (a dict of event -> groups)."""
    hooks.update(steps_hooks(root))
    for ev, groups in guard_hooks(root).items():
        hooks.setdefault(ev, []).extend(groups)


def write_settings(root):
    """The settings the screen's Claude Code is started with (--settings <this file>; nothing of the user's own settings
    is written): crossSessionInbound accept (a message from outside is taken in, not held for a person to approve) and
    the hooks that tell us its inbox, the receipts and the answers, and (task 004) when a turn runs; and (12-13) the
    steps (steps_hooks) and the guard (guard_hooks). -> the file's path."""
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root)
    hooks = {ev: [{'hooks': [{'type': 'command', 'command': cmd}]}] for ev in HOOK_EVENTS}
    add_hooks(hooks, root)
    f = os.path.join(a2a_dir(root), SETTINGS)
    tmp = f + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump({'crossSessionInbound': 'accept', 'hooks': hooks}, fh, indent=1)
        fh.write('\n')
    os.replace(tmp, f)
    return f


def write_session_settings(root):
    """The settings of a Claude Code screen opened without eca-a2a (user 12-12: after /clear in the screen the next open
    went back to the conversation before it): one SessionStart hook, eca-a2a-hook X session, that keeps the CLI's session
    id in X/eca/session.json; no inbox, no events; and (12-13) the steps (steps_hooks) and the guard (guard_hooks).
    Nothing of the user's own settings is written. -> the file's path."""
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root) + ' ' + SESSION_ONLY
    f = os.path.join(E.eca_dir(root), SESSION_SETTINGS)
    hooks = {'SessionStart': [{'hooks': [{'type': 'command', 'command': cmd}]}]}
    add_hooks(hooks, root)
    tmp = f + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump({'hooks': hooks}, fh, indent=1)
        fh.write('\n')
    os.replace(tmp, f)
    return f


def wanted(root, row):
    """Is this line of the hook read by anyone (user 12-16: no write that is not needed): a start always (the inbox), a
    prompt when it is the receipt of one of our envelopes, a stop while an eca-llm round waits for it (WAITING). Whether
    a turn runs is not read from here (is_busy)."""
    ev = row.get('ev')
    if ev == 'prompt':
        return row.get('ack') is not None
    if ev == 'stop':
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
    import fcntl
    d = a2a_dir(root)
    f = os.path.join(d, EVENTS)
    line = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
    lk = os.open(os.path.join(d, LOCK), os.O_RDWR | os.O_CREAT, 0o600)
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


def inbox_of(evs):
    """The inbox socket the screen's CLI said at its last SessionStart, if it is a socket now; else ''."""
    path = ''
    for e in evs:
        if e.get('ev') == 'start':
            path = e.get('socket') or ''
    try:
        return path if path and stat.S_ISSOCK(os.stat(path).st_mode) else ''
    except OSError:
        return ''


def sender(frm):
    """eca-a2a rule 2: the name shown: the sentence's "from", else aos-notify. What cannot go between the quotes of the
    envelope (" < > & and control characters) is dropped; a root is shown whole: past NAME_MAX characters only its tail
    is kept (the end of a root tells which agent), after "..."."""
    name = ''.join(c for c in str(frm or '') if c not in '"<>&' and ord(c) >= 32 and ord(c) != 127).strip()
    if len(name) > NAME_MAX:
        name = '...' + name[len(name) - NAME_MAX + 3:]
    return name or NOTIFY


def envelope(name, text, ident):
    """One message as Claude Code shows a cross-session one ("Message from @name"); not in its documentation (proto8
    02-a2a, 12-09 again with 2.1.340). The closing tag inside the text is broken up so it cannot end the message early."""
    body = text.replace('</cross-session-message', '< /cross-session-message')
    return f'<cross-session-message from="aos-{ident}" from-name="{name}">\n{body}\n{NOTE}\n</cross-session-message>'


def ack_id(prompt):
    """The receipt id in a prompt the UserPromptSubmit hook saw, when it is one of our envelopes."""
    if not isinstance(prompt, str):
        return None
    head = prompt.lstrip()[:80]
    pre = '<cross-session-message from="aos-'
    if head.startswith(pre) and head[len(pre) + 12:len(pre) + 13] == '"':
        return head[len(pre):len(pre) + 12]
    return None


def wire(items):
    """items = [{"text", "from"?}] -> ([ids], the bytes for the socket: one JSON line a message)."""
    ids, lines = [], []
    for it in items:
        ident = uuid.uuid4().hex[:12]
        ids.append(ident)
        msg = {'type': 'user', 'message': {'role': 'user',
                                           'content': envelope(sender(it.get('from')), str(it.get('text', '')), ident)}}
        lines.append(json.dumps(msg, ensure_ascii=False) + '\n')
    return ids, ''.join(lines).encode('utf-8')


def deliver(path, data):
    """Connect, write all, close (the socket answers nothing: proto8 and 12-09). OSError when it cannot."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.settimeout(CONNECT_S)
        s.connect(path)
        s.sendall(data)
        s.shutdown(socket.SHUT_WR)
        try:
            s.settimeout(1)
            s.recv(4096)
        except OSError:
            pass
    finally:
        s.close()


def slashed(items):
    """eca-a2a rule 8: a sentence starting with "/" (after blanks)."""
    return [str(it.get('text', '')) for it in items if str(it.get('text', '')).lstrip().startswith('/')]


def run(root, items, wait, screen_alive):
    """eca-a2a rules 1, 3-7 for the sentences items (each {"text", "from"?}). -> (0, the answer) or (1, why in English:
    blocked, or the screen went). screen_alive() says whether the screen of eca rule 1 is still there."""
    tail = Tail(root)
    mark = os.path.join(a2a_dir(root), WAITING)
    try:
        path = inbox_of(tail.read())
        if not path:
            return 1, ('blocked: the CLI in the screen has told no inbox yet (no SessionStart seen: the screen was '
                       'opened without eca-a2a, or the CLI waits on a question such as trusting the folder; attach to '
                       'look)')
        ids, data = wire(items)
        with open(mark, 'w'):      # before the words go in: from here on the hook keeps the stop lines (wanted)
            pass
        try:
            deliver(path, data)
        except OSError as e:
            return 1, f'blocked: cannot write to the CLI\'s inbox {path}: {e.strerror or e}'
        return answer(root, tail, ids, wait, screen_alive)
    finally:
        tail.close()
        try:
            os.remove(mark)
        except OSError:
            pass


def answer(root, tail, ids, wait, screen_alive):
    """run()'s wait, after the words were put into the inbox: the receipts and then the turn's end, from the events."""
    want, acked, turns, started = set(ids), set(), [], False
    idle_since = None if is_busy(root) else time.time()
    next_screen = time.time() + SCREEN_EVERY_S
    late = []                             # read when the screen was found gone: gone through first
    while True:
        new, late = late + tail.read(), []
        for e in new:
            ev = e.get('ev')
            if e.get('carried'):          # a start line copied over when the file started anew: seen already
                continue
            if ev == 'prompt':
                a = e.get('ack')
                if a in want:
                    acked.add(a)
                    started = True
            elif ev == 'stop':
                if started:
                    turns.append(str(e.get('text') or ''))
                    if acked == want:     # rule 5: the turn finished after all were taken in (earlier ones joined)
                        return 0, '\n\n'.join(t for t in turns if t)
        now = time.time()
        if acked != want:
            if is_busy(root):
                idle_since = None
            else:
                idle_since = idle_since or now
                if now - idle_since >= wait:     # rule 3: idle and not taken in for T s -> rule 7
                    return 1, (f'blocked: put into the CLI\'s inbox, but it did not take {len(want - acked)} of '
                               f'{len(want)} in within {wait:g} s while idle (eca-a2a rule 3: no receipt from its '
                               'UserPromptSubmit hook; it may still answer later)')
        if now >= next_screen:
            next_screen = now + SCREEN_EVERY_S
            if not screen_alive():
                late = tail.read()
                if late:
                    continue
                if started:      # rule 6: taken in, not finished, the screen is gone
                    return 1, ('the eca screen closed before the CLI finished the turn it took the words into '
                               '(eca-a2a rule 6); the words wait for the next round (the CLI may see them twice)')
                return 1, 'blocked: the eca screen closed before the CLI took the words in'
        time.sleep(POLL_S)
