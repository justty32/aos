# agenttalk.py: talking to a running agent ("Conversation" in aos-spec/agent): say, listen, ask (-t, -k), chat; a mixin of agent.Agent.
import threading, time

import aoslib as L
from agentbase import ASK_TIMEOUT, TAKEN, TIMED_OUT, ask_parked_text, ask_stalled_text, ask_timeout_text, stopped_text
from agentmedia import to_marks


class TalkMixin:
    """say, listen, ask, chat: a mixin of agent.Agent."""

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
            return self.answers[mid]

    def ask(self, text, queue=False, timeout=ASK_TIMEOUT, keep=False, frm=None, media=None):
        """ask ("ask" in aos-spec/agent): say, wait for the answer at most timeout s; on timeout withdraw it if it was not taken in yet
        (exit 124), else exit 3 (taken: do not send it again; the last line is its id). "ask on a failed llm call": when the round it is in
        stops (llm failed / before_llm blocked) it ends at once with exit 3 ("llm failed|blocked: ...", the message stays);
        "ask when parked" in aos-spec/agent/park: so when the round is parked (the llm exited 3); keep (-k, --keep-waiting) waits on for the answer or the -t
        instead. "ask at stop": when the agent is stopped, exit 3 at once (kept; -k too)."""
        end = time.time() + timeout
        box = {}
        th = threading.Thread(target=lambda: box.__setitem__('said', self.say(text, queue, box, frm, media)), daemon=True)
        th.start()
        th.join(max(end - time.time(), 0))
        with self.cv:
            if 'mid' not in box and 'said' not in box:      # still in the before_received hooks: never let it in
                box['abort'] = True
                return TIMED_OUT, ask_timeout_text(timeout, None, 'gate', self.root())
        th.join()
        rc, mid = box['said']
        if rc:
            return rc, mid
        with self.cv:
            while mid not in self.answers and (keep or mid not in self.stall_notes) and not self.down:
                left = end - time.time()
                if left <= 0:
                    break
                self.cv.wait(left)
            if mid in self.answers:
                return self.answers[mid]
            if self.down and not self.oneshot:
                return TAKEN, stopped_text(mid, self.root())
            if not keep and mid in self.stall_notes:
                note = self.stall_notes[mid]
                if note.startswith('parked: '):
                    return TAKEN, ask_parked_text(note[len('parked: '):], mid, self.root())
                return TAKEN, ask_stalled_text(note, mid, self.root(), self.media_left(), self.ext_here('eca'))
            for i, m in enumerate(self.inbox):
                if m['id'] == mid:
                    del self.inbox[i]
                    msg = ask_timeout_text(timeout, mid, 'queue' if m['queue'] else 'next', self.root())
                    self.answers[mid] = (1, 'withdrawn: ' + msg)     # listen on it: exit 1, "withdrawn: ..."
                    self.cv.notify_all()
                    return TIMED_OUT, msg
            if self.stalled and mid in self.stalled['ids']:
                return TAKEN, ask_timeout_text(timeout, mid, 'stalled:' + self.stalled['reason'], self.root())
            return TAKEN, ask_timeout_text(timeout, mid, 'round', self.root())

    def chat(self, stdin, out, keep=False, frm=None):
        """chat ("chat" in aos-spec/agent): read a line, say it, print its answer, the next line... until stdin ends. "chat on a failed llm call": when the round of
        a line stops (llm failed / blocked), print "(llm failed: <reason>)" (or "(llm blocked: ...)") and read the next
        line; that one takes the stopped ones along and their one answer is printed once. "chat when parked" in aos-spec/agent/park: a parked round prints
        "(parked: <reason>)" and the next line starts a round of its own. keep (-k): wait as before. "chat at stop": when the agent
        is stopped while a line waits for its answer, end at once with exit 3 (the line is kept). Exit ("Exit code when chat ends", "Exit code of chat ended at stop"):
        0 all answered; 1 a line was refused or failed; 3 a line still waits in a stopped or parked round (the last line
        printed is its id; 3 wins over 1)."""
        bad, pending = False, []      # pending: the ids of our lines whose rounds stopped or were parked (not answered yet)

        def shown(mid):
            """Print the answer of mid if it has one now; True when printed."""
            nonlocal bad
            with self.cv:
                res = self.answers.get(mid)
            if res is None:
                return False
            rc, ans = res
            if rc:
                out.write(f'({L.one_line(ans)})\n')
                bad = True
            else:
                out.write(ans + '\n')
            return True
        for line in stdin:
            text = line.decode('utf-8', 'replace').strip()
            if not text:
                continue
            pending = [p for p in pending if not shown(p)]     # answered meanwhile (a retry, or someone else's round)
            rc, mid = self.say(text, frm=frm)
            if rc:
                out.write(f'(refused: {L.one_line(mid)})\n')
                bad = True
                continue
            with self.cv:
                while mid not in self.answers and (keep or mid not in self.stall_notes) and not self.down:
                    self.cv.wait()
                answered = mid in self.answers
                note = None if answered or self.down else self.stall_notes[mid]
            if not answered and self.down:
                out.write(stopped_text(mid, self.root()) + '\n')
                return TAKEN
            if note is not None:
                out.write(f'({L.one_line(note)})\n')
                pending.append(mid)
                continue
            shown(mid)
            with self.cv:      # the stopped ones that rode along share this answer (printed once): no longer pending
                pending = [p for p in pending if p not in self.answers]
        pending = [p for p in pending if not shown(p)]
        if pending:
            out.write(pending[-1] + '\n')
            return TAKEN
        return 1 if bad else 0

    def root(self):
        return self.proc or 'X'
