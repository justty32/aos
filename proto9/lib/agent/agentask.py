# agentask.py: asking a running agent and waiting for the answer ("Conversation" in aos-spec/agent): ask (-t, -k), chat; a mixin of agent.Agent.
import math
import threading, time

import aos_lib as L
from agentbase import ASK_TIMEOUT, TAKEN, TIMED_OUT, ask_parked_text, ask_stalled_text, ask_timeout_text, ask_yielded_text, lost_text, stopped_text


def ask_offered_text(t, mid, root):
    """"Joining a running turn" in aos-spec/agent/eca: an ask that timed out on a message still in the inbox but already handed
    to the CLI turn running now (agentinterject.py): it cannot be taken back, so exit 3 (taken), the last line is its id."""
    return (f'ask timed out after {t:g}s. The message (id {mid}) had already been handed to the CLI turn that is running now, '
            'so it could not be withdrawn: the CLI may still take it into that turn, and then it shares that turn\'s answer; '
            'if the turn ends without taking it in, it goes with the next round. Either way it will still be answered: do '
            f'not send it again. Use "aos req {root} agent listen {mid}" to get the answer later.\n{mid}')


class AskMixin:
    """ask, chat: a mixin of agent.Agent (through agenttalk.TalkMixin)."""

    def stopped_answer(self, mid):
        """(rc, text) for a caller still waiting when the agent stopped: kept (3), or maybe lost when save.json cannot be written (1)."""
        u = self.unsaved
        if u is None:
            return TAKEN, stopped_text(mid, self.root())
        return 1, lost_text(mid, self.root(), u[0])

    def ask(self, text, queue=False, timeout=ASK_TIMEOUT, keep=False, frm=None, media=None):
        """ask ("ask" in aos-spec/agent): say, wait for the answer at most timeout s; on timeout withdraw it if it was not taken in yet
        (exit 124), else exit 3 (taken: do not send it again; the last line is its id); one still in the inbox but handed to an eca's
        CLI turn ("Joining a running turn" in aos-spec/agent/eca) is taken too. "ask on a failed llm call": when the round it is in
        stops (llm failed / before_llm blocked) it ends at once with exit 3 ("llm failed|blocked: ...", the message stays);
        "ask when parked" in aos-spec/agent/park: so when the round is parked (the llm exited 3); so when the round gave way to a person at the
        screen; keep (-k, --keep-waiting) waits on for the answer or the -t
        instead. "ask at stop": when the agent is stopped, exit 3 at once (kept; -k too),
        or 1 when save.json cannot be written then (it may be lost)."""
        if not (0 < timeout < math.inf):      # nan, inf, 0, negative: a usage error before the message is taken in (agentcalls: -t more than 0)
            return 2, 'agent ask: -t must be a number of seconds, more than 0 and not infinite'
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
                self.heard = self.heard | {mid}
                return self.answers[mid]
            if self.down and not self.oneshot:
                return self.stopped_answer(mid)
            if not keep and mid in self.stall_notes:
                note = self.stall_notes[mid]
                if note.startswith('parked: '):
                    return TAKEN, ask_parked_text(note[len('parked: '):], mid, self.root())
                if note.startswith('yielded: '):
                    return TAKEN, ask_yielded_text(note[len('yielded: '):], mid, self.root())
                return TAKEN, ask_stalled_text(note, mid, self.root(), self.media_left(), self.ext_here('eca'))
            for i, m in enumerate(self.inbox):
                if m['id'] == mid:
                    if mid in self.interject_offered:      # handed to the CLI turn running now: it cannot be taken back
                        return TAKEN, ask_offered_text(timeout, mid, self.root())
                    del self.inbox[i]
                    msg = ask_timeout_text(timeout, mid, 'queue' if m['queue'] else 'next', self.root())
                    self.answers[mid] = (1, 'withdrawn: ' + msg)     # listen on it: exit 1, "withdrawn: ..."
                    self.cv.notify_all()
                    return TIMED_OUT, msg
            if self.stalled and mid in self.stalled['ids']:
                return TAKEN, ask_timeout_text(timeout, mid, 'stalled:' + self.stalled['reason'], self.root())
            gave = any(g.get('kind') == 'yielded' and mid in g['ids'] for g in self.retryq)      # waiting for the screen to be left
            return TAKEN, ask_timeout_text(timeout, mid, 'yielded' if gave else 'round', self.root())

    def chat(self, stdin, out, keep=False, frm=None):
        """chat ("chat" in aos-spec/agent): read a line, say it, print its answer, the next line... until stdin ends. "chat on a failed llm call": when the round of
        a line stops (llm failed / blocked), print "(llm failed: <reason>)" (or "(llm blocked: ...)") and read the next
        line; that one takes the stopped ones along and their one answer is printed once. "chat when parked" in aos-spec/agent/park: a parked round prints
        "(parked: <reason>)" and the next line starts a round of its own. keep (-k): wait as before. "chat at stop": when the agent
        is stopped while a line waits for its answer, end at once with exit 3 (the line is kept; 1 when it may be lost, as ask). Exit ("Exit code when chat ends", "Exit code of chat ended at stop"):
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
            with self.cv:
                self.heard = self.heard | {mid}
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
                rc, text = self.stopped_answer(mid)
                out.write(text + '\n')
                return rc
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
