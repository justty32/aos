# ecaa2a.py: what eca-a2a's two sides share: the screen's settings and hooks, the events file, the busy mark, the receipt id.
# eca-a2a: while an eca's screen is open, eca-llm puts the round's words into the inbox of the CLI in it (Claude Code's
# cross-session socket; only Claude Code has an inbox here) and answers with the turn the CLI finished; putting in and
# waiting is ecaa2arun.py. The screen's hooks (./eca-a2a-hook) write X/eca/a2a/events.jsonl: only lines someone reads,
# and the file starts anew at its size limit, so it never only grows (put_event says which lines and when; Tail reads
# across that).
import json
import os
import shlex
import time

import ecalib as E

HERE = os.path.dirname(os.path.realpath(__file__))
HOOK = os.path.join(HERE, 'eca-a2a-hook')
STEPS_HOOK = os.path.join(HERE, 'eca-steps-hook')     # 12-13 (line alt-steps-1213): one line a step into X/eca/steps/
STEPS_EVENTS = ('PreToolUse', 'PostToolUse', 'PostToolUseFailure')   # in both settings files, with eca-a2a or without; a tool
# that fails comes as PostToolUseFailure, not PostToolUse (real Claude Code 2.1.346, 12-13): without it a failed step looks unfinished
GUARD_HOOK = os.path.join(HERE, 'eca-guard-hook')     # 12-13 (line alt-guard-1213): PreToolUse of Bash, off unless X/eca/guard/mode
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
ENVELOPE_FROM = '<cross-session-message from="aos-'     # how our envelope starts (ecaa2arun.envelope, ack_id)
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
    steps (steps_hooks) and the guard (guard_hooks); claude's (ecaclaude.screen_merge) when the eca carries it, which
    raises ecaclaude.Blocked (eca open fails, nothing started) when S/eca/claude/hooks.json cannot be read. -> the file's path."""
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root)
    hooks = {ev: [{'hooks': [{'type': 'command', 'command': cmd}]}] for ev in HOOK_EVENTS}
    add_hooks(hooks, root)
    import ecaclaude as C     # here: the hooks that import this module need none of it
    doc = C.screen_merge(root, {'crossSessionInbound': 'accept', 'hooks': hooks}, True)     # claude's when carried
    f = os.path.join(a2a_dir(root), SETTINGS)
    tmp = f + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump(doc, fh, indent=1)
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
    import ecaclaude as C
    doc = C.screen_merge(root, {'hooks': hooks}, False)     # claude's when carried (its inbox refused)
    tmp = f + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump(doc, fh, indent=1)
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


def ack_id(prompt):
    """The receipt id in a prompt the UserPromptSubmit hook saw, when it is one of our envelopes."""
    if not isinstance(prompt, str):
        return None
    head = prompt.lstrip()[:80]
    pre = ENVELOPE_FROM
    if head.startswith(pre) and head[len(pre) + 12:len(pre) + 13] == '"':
        return head[len(pre):len(pre) + 12]
    return None
