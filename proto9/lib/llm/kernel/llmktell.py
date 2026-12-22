# llmktell.py: the sender of the line's notices: says a notification to X's agent and mails letters to the window, in X's own name, keeping what was not taken.
# The way of tool/peer/peernode.py, in-process: whoever carries L gives a host with say(text) and mail(to,
# title, text); a letter not sent is kept (at most KEEP, the oldest dropped) in X/llm/outbox.json, so a restart does not
# lose it, and tried again every RETRY seconds. No say (a stand-alone L, no agent) or no window: the log only.
import json
import os
import threading

import aos_file
from prochook import Unreadable

KEEP = 50       # the most letters kept for later; the oldest go first
RETRY = 60      # seconds between two tries of a kept letter


def flat(text):
    """A notice or a letter as one log line, without its buttons (from '"llm queue" shows the line now' on)."""
    text = text.split('\n"llm queue" shows the line now.')[0]
    return ' | '.join(x for x in text.strip().split('\n') if x.strip())


def read(path):
    """The letters kept in outbox.json ([] when there is none). There and not readable: prochook.Unreadable, the file left
    as it is ("Carrying on after a new install" in aos-spec/proc/updatable: no start, never taken as empty and written over)."""
    try:
        with open(path, encoding='utf-8') as fh:
            d = json.load(fh)
        if not isinstance(d, dict) or not isinstance(d.get('letters', []), list):
            raise ValueError('not {"letters": [...]}')
    except FileNotFoundError:
        return []
    except (OSError, ValueError, RecursionError) as e:
        raise Unreadable(f'{path} cannot be read ({getattr(e, "strerror", None) or e}); left as it is') from None
    return [x for x in d.get('letters', []) if isinstance(x, dict) and all(isinstance(x.get(k), str)
            for k in ('to', 'title', 'text'))]


class Sender:
    """host: None, or an llmkhost.Host; only one with has_agent says and mails: say(text) -> bool, mail(to,
    title, text) -> True (sent) | False (try again later) | None (refused for good: dropped). path: the outbox file. log(msg): one line."""

    def __init__(self, host, path, log):
        self.host, self.path, self.log = host, path, log
        self.kept, self.next_try = [], 0
        self.lock = threading.RLock()       # letter and flush: two ticks (the thread's and stop()'s) never mail one twice
        self.load()

    def can_say(self):
        return bool(getattr(self.host, 'has_agent', False)) and callable(getattr(self.host, 'say', None))

    def can_mail(self):
        return bool(getattr(self.host, 'has_agent', False)) and callable(getattr(self.host, 'mail', None))

    def load(self):
        kept = read(self.path)
        self.kept = kept[-KEEP:]
        if self.kept:
            self.log(f'{len(self.kept)} letters kept from before are sent again')

    def save(self):
        if not self.kept and not os.path.exists(self.path):
            return
        try:
            if not self.kept:
                os.unlink(self.path)
                return
            aos_file.write_json(self.path, {'letters': self.kept}, ensure_ascii=False)
        except OSError as e:
            self.log(f'outbox.json cannot be written ({e.strerror}); kept letters are lost at a restart')

    def say(self, text):
        """Tell the worker. -> True when taken (or logged: no agent); False: not taken, try again later."""
        if not self.can_say():
            self.log('notice (no agent to tell): ' + flat(text))
            return True
        try:
            ok = self.host.say(text)
        except Exception as e:      # the agent's side failing must not stop the line
            self.log(f'notice not taken ({type(e).__name__}); tried again later')
            return False
        if not ok:
            self.log('notice not taken by the agent now; tried again later')
        return bool(ok)

    def letter(self, to, title, text, now):
        """A letter to the window: sent now or kept. With no window or no mailbox: the log only."""
        if not to or not self.can_mail():
            self.log(f'letter not sent ({"no window set" if not to else "no agent mailbox"}): ' + flat(text))
            return
        with self.lock:
            self.kept.append({'to': to, 'title': title, 'text': text, 'tries': 0})
            if len(self.kept) > KEEP:
                gone = self.kept[:-KEEP]
                self.kept = self.kept[-KEEP:]
                self.log(f'{len(gone)} kept letters dropped (more than {KEEP}): ' + '; '.join(g['title'] for g in gone))
            self.flush(now, force=True)

    def flush(self, now, force=False):
        """Try the kept letters, oldest first (at most every RETRY s unless force); what still cannot go stays kept."""
        with self.lock:
            self._flush(now, force)

    def _flush(self, now, force):
        if not self.kept or not self.can_mail() or (not force and now < self.next_try):
            return
        left = []
        for i, x in enumerate(self.kept):
            try:
                got = self.host.mail(x['to'], x['title'], x['text'])
            except Exception as e:
                got, why = False, type(e).__name__
            else:
                why = 'not taken now'
            if got is True:
                self.log(f'letter sent to {x["to"]}: {x["title"]}')
            elif got is None:
                self.log(f'letter to {x["to"]} refused, dropped: {x["title"]}')
            else:
                x['tries'] += 1
                if x['tries'] == 1:
                    self.log(f'letter to {x["to"]} {why}; kept, tried again every {RETRY} s: {x["title"]}')
                left = self.kept[i:]
                break
        self.kept = left
        self.next_try = now + RETRY if left else 0
        self.save()
