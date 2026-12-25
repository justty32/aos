# llmkwatch.py: the watcher of the line's notices: fed with what happens on the line, it keeps each condition normal or bad and makes the notification, the letters and the log lines.
# Pure: no threads, no files, no clock of its own (every call is given "now"), so it can be tested with a fake clock.
# A condition turns bad at a threshold and good again only a notch below it (#26). The worker is told only at the
# moment something turns bad (take(): several merged into one; nothing while it stays bad; "recovered" is a log line and
# one sentence in the next notification). Letters to the window: a hold pressed, held hold_first then every hold_every,
# started while held, a condition bad for bad_first then every bad_every, a --content hook added. llmknote carries it.
from collections import deque

import llmkwords as W
from llmknconf import NOTIFY, WINDOW

ONESHOT = ('skipped',)          # told once, never "still bad", no letters
OWN_LETTERS = ('held_long',)    # the hold letters stand for it: not in the "not better" letters
REACHED = ('ok', 'failed', 'timeout')     # a call that reached its upstream: the model is not unreachable
SLIDE = {'failed': ('failed_window', 'failed_ok'), 'timeout': ('timeout_window', 'timeout_ok'),
         'hook_blocks': ('blocks_window', 'blocks_ok')}     # the count-in-a-window kinds: their window, "good again at"


class Watcher:
    def __init__(self, x=None):
        self.x = x                  # X's root, to tell "X itself" from outside in letters
        self.worker = True          # X has an agent to tell (else the notifications go to the log only)
        self.th, self.win = dict(NOTIFY), dict(WINDOW)
        self.conds = {}             # key -> the record of a bad condition
        self.untold = set()         # keys turned bad, not told yet
        self.rec = []               # recovered since the last notification: {kind, what, since, ended}
        self.ev = {}                # key -> deque of (t, class, call) for the count-in-a-window kinds
        self.q = {'waiting': 0, 'head': 0, 'running': 0, 'limit': '-'}
        self.hold, self.hold_last = None, None
        self.letters, self.logs = [], []

    # ----- conditions -----
    def bad(self, key, kind, what, now, since=None, n=1, facts=None, cls=None, call=None, seed=()):
        """key turns bad now (or counts one more while bad). seed: the (t, class, call) events that made it bad."""
        c = self.conds.get(key)
        if c is not None:
            self._add(c, facts, cls, call)
            return c
        c = self.conds[key] = {'key': key, 'kind': kind, 'what': what, 'since': now if since is None else since,
                               'count': 0, 'facts': {}, 'classes': {}, 'calls': [], 'told': False, 'last_letter': None}
        self.untold.add(key)
        for _, k, nr in seed:
            self._add(c, None, k, nr)
        if not seed:
            c['count'] = n - 1
            self._add(c, facts, cls, call)
        self.logs.append('bad: ' + W.item(c, now, log=True)[2:])
        return c

    def _add(self, c, facts, cls, call):
        c['count'] += 1
        c['facts'].update(facts or {})
        if cls:
            c['classes'][cls] = c['classes'].get(cls, 0) + 1
        if call is not None:
            c['calls'] = (c['calls'] + [call])[-5:]

    def good(self, key, now, quiet=False):
        c = self.conds.pop(key, None)
        if c is None:
            return
        self.untold.discard(key)
        if quiet:
            self.logs.append(f'{c["kind"]} not counted while the line is held')
            return
        r = {'kind': c['kind'], 'what': c['what'], 'since': c['since'], 'ended': now}
        self.rec.append(r)
        del self.rec[:-20]
        self.logs.append('recovered: ' + W.recovered(r, now))

    def _count(self, key, kind, what, now, cls, call, bad_at, win):
        """One event of a count-in-a-window kind (failed, timeout, hook_blocks)."""
        d = self.ev.setdefault(key, deque())
        d.append((now, cls, call))
        self._prune(key, now, win)
        if key in self.conds:
            self.bad(key, kind, what, now, cls=cls, call=call)
        elif len(d) >= bad_at:
            self.bad(key, kind, what, now, since=d[0][0], seed=list(d))

    def _prune(self, key, now, win):
        d = self.ev.get(key)
        while d and d[0][0] <= now - win:
            d.popleft()

    # ----- what happens on the line -----
    def settings(self, now, th, win, notify_why=None, window_why=None):
        self.th, self.win = th, win
        for key, why in (('notify_conf', notify_why), ('window_conf', window_why)):
            if why:
                if key not in self.conds:
                    self.bad(key, key, None, now)
            else:
                self.good(key, now)

    def queue(self, now, waiting, head, running, limit):
        """A snapshot of the queue: how many wait, how long the first has waited (s), how many are sent, the limit."""
        self.q = {'waiting': waiting, 'head': head, 'running': running, 'limit': limit}
        if self.hold is not None:       # a held line is not a backlog (#27): its letters say it
            self.good('backlog', now, quiet=True)
            if 'held_long' in self.conds:
                self.conds['held_long']['facts']['waiting'] = waiting
            return
        th = self.th
        if 'backlog' in self.conds:
            self.conds['backlog']['facts'].update(self.q)
            if waiting <= th['backlog_ok_count'] and head <= th['backlog_ok_wait']:
                self.good('backlog', now)
        elif waiting >= th['backlog_count'] or head >= th['backlog_wait']:
            self.bad('backlog', 'backlog', None, now, facts=self.q)

    def call_ended(self, now, model, outcome, cls=None, call=None):
        """outcome: ok | unreachable | failed (cls: 'too fast', 'HTTP 503', 'other') | timeout | cut (dropped, the
        caller left, stopping: not counted)."""
        th = self.th
        if outcome == 'unreachable':
            self.bad('unreachable:' + model, 'unreachable', model, now, call=call)
        elif outcome in REACHED:
            self.good('unreachable:' + model, now)
        if outcome == 'failed':
            self._count('failed:' + model, 'failed', model, now, cls or 'other', call,
                        th['failed_count'], th['failed_window'])
        elif outcome == 'timeout':
            self._count('timeout:' + model, 'timeout', model, now, None, call,
                        th['timeout_count'], th['timeout_window'])

    def hook(self, now, name, outcome, call=None, blockable=None):
        """outcome: passed | blocked | crashed | timeout | missing | removed. blockable: the hook may block (then a
        crash or a timeout blocks the call), False (notify-only: its non-0 exit blocks nothing and is not counted), or
        None (not known)."""
        if outcome in ('crashed', 'timeout'):
            self.good('hook_missing:' + name, now)
            self.bad('hook_broken:' + name, 'hook_broken', name, now, cls=outcome, call=call,
                     facts={'blockable': blockable})
        elif outcome == 'missing':
            self.good('hook_broken:' + name, now)
            self.bad('hook_missing:' + name, 'hook_missing', name, now, call=call)
        elif outcome in ('passed', 'blocked', 'removed'):
            self.good('hook_broken:' + name, now)
            self.good('hook_missing:' + name, now)
        if outcome == 'blocked' and blockable is not False:
            th = self.th
            self._count('hook_blocks:' + name, 'hook_blocks', name, now, None, call,
                        th['blocks_count'], th['blocks_window'])
        elif outcome == 'removed':
            self.ev.pop('hook_blocks:' + name, None)
            self.good('hook_blocks:' + name, now)

    def limits(self, now, ok):
        self.good('limits', now) if ok else self.bad('limits', 'limits', None, now)

    def ledger(self, now, ok):
        self.good('ledger', now) if ok else self.bad('ledger', 'ledger', None, now)

    def started(self, now, skipped=(), hold=None):
        """L started: the model list entries it skipped (names), the hold it found in hold.json (or None)."""
        if skipped:
            self.bad('skipped', 'skipped', None, now, n=len(skipped), facts={'names': list(skipped)})
        if hold is not None:
            self.hold = dict(hold)
            self.logs.append(f'started while held by {W.who_log(hold.get("who"), self.x)} since {W.at(hold.get("since"), now)}')
            self._letter('hold', *W.letter_hold('started', self.hold, self.q, self.x, now))
            # the "started" letter stands for a due "still held" one
            self.hold_last = now if now - (hold.get('since') or now) >= self.win['hold_first'] else None

    def hold_pressed(self, now, h, replaced=False):
        """h: {who, since, until (or None), reason}. replaced: held already (since kept, and when its letters are due)."""
        self.hold, self.hold_last = dict(h), (self.hold_last if replaced else None)
        self.good('backlog', now, quiet=True)
        until = W.at(h['until'], now) if h.get('until') else 'go'
        self.logs.append(f'held{" again" if replaced else ""} by {W.who_log(h.get("who"), self.x)} until {until}: '
                         f'{W.one_line(h.get("reason")) or "-"}')
        self._letter('hold', *W.letter_hold('pressed', self.hold, self.q, self.x, now))
        if 'held_long' in self.conds:
            self.conds['held_long']['facts'].update(who=W.who(h.get('who'), self.x), who_log=W.who_log(h.get('who'), self.x),
                                                   until=h.get('until'))

    def hold_released(self, now, by, how='go'):
        """how: 'go' (someone pressed it) or 'expired' (its time ran out)."""
        if self.hold is None:
            return
        self.logs.append(f'hold released ({how}{" by " + W.who_log(by, self.x) if how == "go" else ""}); '
                         f'it was held since {W.at(self.hold.get("since"), now)}')
        self.hold, self.hold_last = None, None
        self.good('held_long', now)

    def content_hook(self, now, by, name, event, target):
        self.logs.append(f'a {W.clean(event)} hook given the content was added: {W.clean(name)} by {W.who_log(by, self.x)}')
        self._letter('content', *W.letter_content(by, name, event, target, self.x, now))

    def _letter(self, what, title, text):
        self.letters.append({'what': what, 'title': title, 'text': text})

    # ----- time -----
    def tick(self, now):
        """Once a second or so: the windows slide, holds and bad conditions grow old."""
        th, win = self.th, self.win
        for key in list(self.ev):
            w, ok = SLIDE[key.split(':')[0]]
            self._prune(key, now, th[w])
            if key in self.conds and len(self.ev[key]) <= th[ok]:
                self.good(key, now)
        h = self.hold
        if h is not None:
            since = h.get('since') or now
            if now - since >= win['hold_first'] and 'held_long' not in self.conds:
                self.bad('held_long', 'held_long', None, now, since=since,
                         facts={'who': W.who(h.get('who'), self.x), 'who_log': W.who_log(h.get('who'), self.x),
                                'until': h.get('until'), 'waiting': self.q['waiting']})
            if (self.hold_last is None and now - since >= win['hold_first']) or \
                    (self.hold_last is not None and now - self.hold_last >= win['hold_every']):
                self.hold_last = now
                self._letter('hold', *W.letter_hold('still', h, self.q, self.x, now))
        due, others = [], []
        for c in self.conds.values():
            if c['kind'] in ONESHOT or c['kind'] in OWN_LETTERS:
                continue
            last = c['last_letter']
            if (last is None and now - c['since'] >= win['bad_first']) or (last is not None and now - last >= win['bad_every']):
                due.append(c)
            else:
                others.append(c)
        if due:
            for c in due:
                c['last_letter'] = now
            self._letter('bad', *W.letter_bad(due, others, now, all(c['told'] for c in due) if self.worker else None,
                                                     self.x))

    def take(self, now, window=True):
        """The notification for the worker now, or None: the conditions that turned bad and are still bad. ->
        (text, token); give the token to put_back() when the worker did not take it."""
        new = sorted((self.conds[k] for k in self.untold if k in self.conds), key=lambda c: (c['since'], c['key']))
        if not new:
            return None
        still = [c for c in self.conds.values() if c['told'] and c['kind'] not in ONESHOT]
        text = W.notification(new, still, self.rec, now, self.win['bad_first'], window, self.x)
        token = ([c['key'] for c in new], list(self.rec), [c for c in new if c['kind'] in ONESHOT])
        for c in new:
            c['told'] = True
            if c['kind'] in ONESHOT:
                del self.conds[c['key']]
        self.untold.clear()
        self.rec = []
        return text, token

    def put_back(self, token):
        keys, rec, gone = token
        for c in gone:
            self.conds.setdefault(c['key'], c)
        for k in keys:
            if k in self.conds:
                self.conds[k]['told'] = False
                self.untold.add(k)
        self.rec = rec + self.rec

    def drain(self):
        """-> (letters, log lines) made since the last drain."""
        out, self.letters, self.logs = (self.letters, self.logs), [], []
        return out
