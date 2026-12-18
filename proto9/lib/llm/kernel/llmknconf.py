# llmknconf.py: the two settings files of the line's notices: X/llm/notify.json (thresholds, the worker's) and X/llm/window.json (the window and its four numbers).
# Both are read again at every judgement when they changed (size, mtime, inode, mode or ctime); a missing file or key means the default.
# notify.json that cannot be read or holds a wrong key or value: all defaults, and that is an incident (the watcher's
# "notify_conf"). window.json the same, its incident "window_conf"; then no window is known and nothing is mailed.
# Each change is said once in the log: which keys, from what to what.
import json
import os

NOTIFY = {      # "Conditions" in aos-spec/llm/kernel/impl/notify: the readings that make a condition bad, and good again
    'backlog_count': 5, 'backlog_ok_count': 3,        # calls waiting: bad at 5 or more, good again at 3 or fewer
    'backlog_wait': 180, 'backlog_ok_wait': 120,      # seconds the first waiting call has waited: bad at 180, good at 120
    'failed_count': 5, 'failed_ok': 2, 'failed_window': 600,      # one model failing: 5 in 10 minutes; good at 2 or fewer
    'timeout_count': 3, 'timeout_ok': 1, 'timeout_window': 600,   # one model timing out: 3 in 10 minutes; good at 1 or fewer
    'blocks_count': 10, 'blocks_ok': 5, 'blocks_window': 600,     # one hook blocking: 10 in 10 minutes; good at 5 or fewer
}
WINDOW = {'window': None, 'hold_first': 600, 'hold_every': 21600, 'bad_first': 1800, 'bad_every': 7200}
PAIRS = (('backlog_ok_count', 'backlog_count'), ('backlog_ok_wait', 'backlog_wait'), ('failed_ok', 'failed_count'),
         ('timeout_ok', 'timeout_count'), ('blocks_ok', 'blocks_count'))     # the "good again" value is below the "bad" one (#26)


def _num(v, zero_ok):
    """A finite number (json reads Infinity and NaN too; an int too big for a float is not one), above 0 or (zero_ok) 0
    or more."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e308 and (v >= 0 if zero_ok else v > 0)


def check_notify(d):
    """-> (settings, None) or (None, why it is wrong)."""
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    bad = sorted(k for k in d if k not in NOTIFY)
    if bad:
        return None, f'unknown key {json.dumps(bad[0])} (keys: {", ".join(NOTIFY)})'
    s = dict(NOTIFY, **d)
    for k, v in s.items():
        zero_ok = k.endswith('_ok') or k.startswith('backlog_ok')      # a "good again" value may be 0
        if not _num(v, zero_ok):
            return None, f'"{k}" is not a number {"of 0 or more" if zero_ok else "above 0"}'
    for ok, bad_at in PAIRS:
        if s[ok] >= s[bad_at]:
            return None, f'"{ok}" ({s[ok]:g}) is not below "{bad_at}" ({s[bad_at]:g})'
    return s, None


def check_window(d):
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    bad = sorted(k for k in d if k not in WINDOW)
    if bad:
        return None, f'unknown key {json.dumps(bad[0])} (keys: {", ".join(WINDOW)})'
    s = dict(WINDOW, **d)
    w = s['window']
    if w is not None and not (isinstance(w, str) and w.startswith('/') and '\n' not in w):
        return None, '"window" is not an absolute path'
    for k in ('hold_first', 'hold_every', 'bad_first', 'bad_every'):
        if not _num(s[k], False):
            return None, f'"{k}" is not a number of seconds above 0'
    return s, None


class ConfFile:
    """One settings file: its current settings, read again when it changed. log(msg) says each change once."""

    def __init__(self, path, defaults, check, name, log):
        self.path, self.defaults, self.check, self.name, self.log = path, defaults, check, name, log
        self.sig, self.now, self.why = 'unread', dict(defaults), None

    def _sig(self):
        try:
            st = os.stat(self.path)
            return (st.st_size, st.st_mtime_ns, st.st_ino, st.st_mode, st.st_ctime_ns)     # mode, ctime: a chmod alone
        except FileNotFoundError:
            return None
        except OSError as e:
            return ('err', e.strerror)

    def get(self):
        """-> (settings, why it is broken or None). Reads again only when the file changed."""
        sig = self._sig()
        if sig == self.sig:
            return self.now, self.why
        first, self.sig = self.sig == 'unread', sig
        if sig is None:
            new, why = dict(self.defaults), None
        else:
            try:
                with open(self.path, encoding='utf-8') as fh:
                    new, why = self.check(json.load(fh))
            except (OSError, ValueError, RecursionError) as e:      # RecursionError: JSON nested too deep
                new, why = None, f'cannot be read ({getattr(e, "strerror", None) or e})'
            if new is None:
                new = dict(self.defaults)
        changed = sorted(k for k in new if new[k] != self.now.get(k))
        if why and why != self.why:
            self.log(f'{self.name}: {why}; all defaults are used')
        elif not why and self.why:
            self.log(f'{self.name}: readable again')
        if changed and not first:
            self.log(f'{self.name} changed: ' + ', '.join(f'{k} {self.now.get(k)} -> {new[k]}' for k in changed))
        elif first and sig is not None and not why and changed:
            self.log(f'{self.name}: ' + ', '.join(f'{k} {new[k]}' for k in changed) + ' (the rest default)')
        self.now, self.why = new, why
        return self.now, self.why


def files(llm_dir, log):
    """-> (notify ConfFile, window ConfFile) for X/llm/."""
    return (ConfFile(os.path.join(llm_dir, 'notify.json'), NOTIFY, check_notify, 'notify.json', log),
            ConfFile(os.path.join(llm_dir, 'window.json'), WINDOW, check_window, 'window.json', log))
