# agentreset.py: an eca whose CLI is at a used-up usage limit: tells who sent the waiting messages, and goes on by itself once at the reset ("At a usage limit" in aos-spec/agent/eca/usage-limit).
# A plug of its own beside agenteca.py. The time to go on is the stopped round's own 'wake' (agent_state): whatever takes the
# round (ctl retry, a new message, a cancel) or ctl pause takes it too. self.limit (kept in save.json) is what must
# outlive the round: {"at": the reset time, "tried": the one it last went on for, "told": {sender: [reset time, go-on time or none]}}.
import hashlib
import io
import os
import threading
import time

import ecareset as R
from agent_state import wake_text
from agentbase import log, short_reason

MARGIN = 60       # seconds after the reset time
SPREAD = 60       # and up to this many more, each agent its own part: many on one account do not start at one time
POLL = 30.0       # the clock is looked at again this often: a computer that slept, a clock that was set
SCREEN_POLL = 5.0      # while a screen is open at that time
IN_SCREEN = 'ended the turn at a usage limit'      # ecaa2aevents.fail_why: the turn ran in the open screen
clock = time.time


class ResetMixin:
    """What a stopped round does at a usage limit."""

    limit = None
    reset_watching = False

    def reset_spread(self):
        return int(hashlib.sha256(self.root().encode('utf-8', 'surrogateescape')).hexdigest()[:8], 16) / 2 ** 32 * SPREAD

    def reset_stop(self, text):
        """(PLUG 'at' round_end, and agentscreen.screen_failed; self.cv not held) A round stopped, text says why. At a usage
        limit of the CLI: set when it goes on by itself, and tell the senders."""
        if not self.proc or not text.startswith('llm failed: ') or not self.ext_here('eca') or not R.limited(text):
            return
        cli = self.eca_cli()
        if cli is None:
            return
        got = R.when(text, clock())
        at, daily = got or (None, False)
        on, bad = R.by_itself(self.proc)
        if bad:
            log(f'eca: warning: {bad}')
        screen = IN_SCREEN in text or self.screen_up()
        with self.cv:
            st, lim = self.stalled, dict(self.limit or {})
            if not st:      # a ctl retry came in between
                return
            why = ('its turn ran in the open screen, where the CLI may go on with the work by itself' if screen else
                   'that is switched off (resume_at_reset in eca/conf.json)' if not on else
                   'no reset time could be read from that' if at is None else
                   'it already went on once after that time and was stopped again' if R.same(at, daily, lim.get('tried')) else
                   'it is paused' if self.paused else '')
            st.pop('wake', None)
            if not why:
                st['wake'] = at + MARGIN + self.reset_spread()
            told = dict(lim.get('told') or {})
            new = self.reset_senders(st, told, at, daily, st.get('wake'))
            told.update({f: [at, st.get('wake')] for f in new})
            self.limit = dict(lim, at=at, told=told)
            ids, wake = list(st['ids']), st.get('wake')
        log(f'eca: at a usage limit: {" ".join(ids)} ' + (f'go on by themselves at {wake_text(wake)}' if wake else f'wait: {why}'))
        self.update_state()
        self.save()
        self.reset_watch()
        if new:      # not in the loop: a receiver may take a while
            threading.Thread(target=self.reset_tell, args=(new, cli[0], text, at, wake, why), daemon=True).start()

    def reset_senders(self, st, told, at, daily, wake):
        """(self.cv held) -> {sender: [the ids of its messages]} of the stopped round st, without this agent and who was told of this
        reset time already (two ecas on one account would else write to each other without end). No file is looked at here."""
        got = {}
        for i in st['ids']:
            f = (st['entries'].get(i) or {}).get('from')
            if isinstance(f, str) and f.startswith('/'):
                got.setdefault(f, []).append(i)

        def knows(f):
            t = told.get(f)
            return t is not None and R.same(at, daily, t[0]) and bool(wake) == bool(t[1])
        return {f: ids for f, ids in got.items() if f not in (self.proc, self.root()) and not knows(f)}

    def reset_user(self, f):
        """Is f this agent by another path, or a user node (the one its tools reach, or one that carries attention)?"""
        return os.path.realpath(f) in {os.path.realpath(p) for p in (self.proc, self.user_node()[0]) if p} \
            or os.path.isdir(os.path.join(f, 'attention'))

    def reset_tell(self, new, cli, text, at, wake, why):
        """(a thread of its own: a sender's path may be on a mount that does not answer) One letter to each sender in new, not
        to the user node."""
        x = self.root()
        for f, ids in new.items():
            if self.reset_user(f):
                continue
            ms = ' '.join(ids)
            goes = f'goes on by itself at {wake_text(wake)}' if wake else 'does not go on by itself'
            body = (f'{x} stopped in the middle of a round: its CLI ({cli}) is at a usage limit.\n'
                    f'It said: {short_reason(text)}\n'
                    + (f'The limit resets at {wake_text(at)}.\n' if at else '')
                    + f'Your messages {ms} are kept; do not send them again. '
                    + (f'It goes on with them by itself, once, at {wake_text(wake)}.\n' if wake else f'It does not go on by itself: {why}.\n')
                    + f'If the limit is reset earlier (by hand), this makes it go on at once:\n  aos req {x} agent ctl retry\n'
                    'A new message to it is tried at once too, with the kept ones, and stops the same way until then. No answer to this letter is needed.\n')
            out = io.StringIO()
            rc = self.mail_send(['--to', f, f'stopped at a usage limit, your messages {ms} are kept; it {goes}'],
                                io.BytesIO(body.encode('utf-8', 'replace')), out)
            log(f'eca: at a usage limit: told {f}' if rc == 0 else
                f'eca: at a usage limit: could not tell {f}: {short_reason(out.getvalue())}')

    def reset_answered(self, _reply):
        """(PLUG 'at' reply) The CLI answers again: the limit is over."""
        with self.cv:
            self.limit = None

    def reset_up(self):
        """(PLUG 'at' up) Started again: a time that passed meanwhile is made up for now, spread too."""
        with self.cv:
            st = self.stalled
            if st and st.get('wake') and st['wake'] < clock():
                st['wake'] = clock() + self.reset_spread()
        self.update_state()
        self.reset_watch()

    def reset_watch(self):
        """(self.cv not held) One thread waits, only while a stopped round has a time to go on at."""
        with self.cv:
            if self.reset_watching or not (self.stalled or {}).get('wake'):
                return
            self.reset_watching = True
        threading.Thread(target=self.reset_wait, daemon=True).start()

    def reset_wait(self):
        said = False
        while True:
            with self.cv:
                st = self.stalled
                wake = None if self.stopping or not st else st.get('wake')
                if not wake:
                    self.reset_watching = False
                    return
                left = wake - clock()
                if left > 0:
                    self.cv.wait(min(left, POLL))
                    continue
                mid = st['ids'][0]
            on = R.by_itself(self.proc)[0]      # read again: it may have been switched off meanwhile
            if on and self.screen_up():      # never beside a person, or a CLI that may go on there by itself
                if not said:
                    said = True
                    log('eca: the usage limit has reset, but the screen is open: the stopped round goes on once it is closed')
                with self.cv:
                    self.cv.wait(SCREEN_POLL)
                continue
            with self.cv:
                if self.stalled is not st or st.get('wake') != wake:
                    continue
                st.pop('wake')
                if on:
                    self.limit = dict(self.limit or {}, tried=(self.limit or {}).get('at'))
            if on and self.ctl('retry', mid=mid)[0] == 0:
                log(f'eca: the usage limit has reset: {" ".join(st["ids"])} go on by themselves')
            else:
                self.update_state()
                self.save()


PLUG = {'name': 'eca-reset', 'mixins': (ResetMixin,),     # this extension's plug (agent_plug.py)
        'saved': {'limit': 'usage'},
        'at': {'round_end': 'reset_stop', 'reply': 'reset_answered', 'up': 'reset_up'}}
