# tgstate.py: the state folder: where it is (by the user's root), its files written tmp-then-rename at mode 0600, the log.
import json
import os

import tgbot as T

LOG_MAX = 256 * 1024    # bytes of log before its older half is cut away
SENT_MAX = 512 * 1024   # bytes of sent.jsonl, the same
ECHO = None             # in a proc (tgproc): each log line also goes here (to stderr, so to X/log)


def proc_root(user):
    """The tg proc under the user's node: <user>/kernel/procs/tg."""
    return os.path.join(user, 'kernel', 'procs', 'tg')


def default_dir(user):
    """The state folder of the user's tg: <proc>/tg (the proc's own folder); before the proc is there and while the
    folder of the out-of-tree serve (<user>/tg, before 12-19) still is, that one."""
    old = os.path.join(user, 'tg')
    if not os.path.isdir(proc_root(user)) and os.path.isdir(old):
        return old
    return os.path.join(proc_root(user), 'tg')


def user_of(state_dir):
    """The user's root from a state folder named tg: <user>/kernel/procs/tg/tg or <user>/tg; else None."""
    sd = os.path.abspath(state_dir).rstrip('/')
    if os.path.basename(sd) != 'tg':
        return None
    up = os.path.dirname(sd)
    if os.path.basename(up) == 'tg' and up.endswith('/kernel/procs/tg'):
        return up[:-len('/kernel/procs/tg')]
    return up


class State:
    """The state folder: files written tmp-then-rename, mode 0600; the log and sent.jsonl cut at a limit."""

    def __init__(self, folder):
        self.dir = folder

    def path(self, name):
        os.makedirs(self.dir, mode=0o700, exist_ok=True)
        return os.path.join(self.dir, name)

    def write(self, name, text):
        p = self.path(name)
        tmp = '%s.tmp%d' % (p, os.getpid())
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(tmp, p)

    def read(self, name):
        try:
            with open(os.path.join(self.dir, name), encoding='utf-8') as f:
                return f.read()
        except (OSError, UnicodeDecodeError):      # not there, a folder, not readable: as if not there
            return None

    def get(self, name, default):
        s = self.read(name)
        try:
            v = json.loads(s) if s is not None else default
        except (ValueError, RecursionError):
            return default
        return v if isinstance(v, type(default)) else default

    def put(self, name, obj):
        self.write(name, json.dumps(obj, ensure_ascii=False) + '\n')

    def remove(self, name):
        try:
            os.remove(os.path.join(self.dir, name))
        except FileNotFoundError:
            pass

    def append(self, name, line, limit):
        p = self.path(name)
        with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'a', encoding='utf-8') as f:
            f.write(line + '\n')
        if os.path.getsize(p) > limit:      # keep the newer half, whole lines
            s = self.read(name) or ''
            s = s[len(s) // 2:]
            self.write(name, s[s.find('\n') + 1:])

    def log(self, line):
        try:
            line = line.replace('\n', ' ')[:300]
            if ECHO:
                ECHO(line)
            self.append('log', T.now_ts() + ' ' + line, LOG_MAX)
        except OSError:             # the log is where errors go: it never adds one of its own
            pass

    def lines(self, name):
        out = []
        for line in (self.read(name) or '').splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                out.append(d)
        return out
