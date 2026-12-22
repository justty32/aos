# agenttalk.py: talking to a running agent ("Conversation" in aos-spec/agent): say, listen; with ask and chat (agentask.py) a mixin of agent.Agent.
import time

from agentask import AskMixin
from agentmedia import to_marks
from aos_time import utc_iso


class TalkMixin(AskMixin):
    """say, listen (and ask, chat from AskMixin): a mixin of agent.Agent."""

    heard = frozenset()

    # ----- talking ("Conversation" in aos-spec/agent) -----
    def say(self, text, queue=False, box=None, frm=None, media=None):
        """media: the pictures given with it ("Giving images" in aos-spec/agent/image), already copied and held (agentmedia): the hold is let go when
        it is in the inbox, turned away or withdrawn."""
        try:
            return self.say1(text, queue, box, frm, media)
        finally:
            self.media_release(media)

    def say1(self, text, queue, box, frm, media):
        """box (from ask -t): box['abort'] set = the ask gave up while the before_received hooks ran, so do not take it in;
        box['mid'] is set the moment it is taken in. frm: --from ("--from" in aos-spec/agent/from), kept with the message."""
        if self.stopping:
            return 1, 'agent is stopping'
        fd = {'from': frm} if frm else {}
        if media:      # "Where images are recorded" in aos-spec/agent/image: the events and the inbox carry the pictures too
            fd['media'] = media
        blocked = self.gate('before_received', {'text': text, 'queue': queue, **fd})
        if blocked is not None:     # say "taken" = past the blockable before_received hooks
            return 1, f'not taken: the before_received hook "{blocked[0]}" blocked it: {blocked[1]}'
        with self.cv:
            if box is not None and box.get('abort'):
                return 1, 'withdrawn (the ask timed out while the before_received hooks ran)'
            if self.stopping:
                return 1, 'agent is stopping'
            self.n += 1
            mid = f'm{self.n}'
            m = {'id': mid, 'text': text, 'queue': queue, **fd}
            if m.get('media') and not self.has_ext('image'):     # "ext rm image" came while this one was being taken in:
                to_marks(m)                                      # its marks only
            ev = dict(m)        # received tells what was taken in (marks, not pictures, after an ext rm image)
            m['at'] = utc_iso()
            self.inbox.append(m)
            self.known.add(mid)
            if box is not None:
                box['mid'] = mid
            self.cv.notify_all()
        self.fire('received', ev)
        return 0, mid

    def listen(self, mid, end=None):
        """Wait for the answer; with end (a time.time()), give up then and return None. "listen at stop" in aos-spec/agent: when the
        agent is stopped, a listen still waiting ends now, exit 1 "agent stopped" (the message is kept: listen again after a restart)."""
        with self.cv:
            if mid not in self.known:
                return 1, f'unknown id "{mid}"'
            while mid not in self.answers:
                if self.down:
                    return 1, 'agent stopped'
                if end is None:
                    self.cv.wait()
                    continue
                left = end - time.time()
                if left <= 0:
                    return None
                self.cv.wait(left)
            self.heard = self.heard | {mid}
            return self.answers[mid]

    def listen_next(self):
        """"listen" in aos-spec/agent: give the earliest unheard answer or wait for the earliest unanswered message."""
        with self.cv:
            unheard = sorted((mid for mid in self.answers if mid not in self.heard), key=lambda mid: int(mid[1:]))
            if unheard:
                mid = unheard[0]
                self.heard = self.heard | {mid}
                return self.answers[mid]
            waiting = sorted((mid for mid in self.known if mid not in self.answers), key=lambda mid: int(mid[1:]))
        if waiting:
            return self.listen(waiting[0])
        return 2, 'usage: agent listen [<id>]: nothing to listen for (no reply unheard, no message waiting)'

    def root(self):
        return self.proc or 'X'
