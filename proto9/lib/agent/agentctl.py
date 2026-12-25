# agentctl.py: stopping and steering a running agent: stop, "agent ctl pause|resume|cancel|retry", dropping stopped rounds; a mixin of agent.Agent.
# "ctl stop" in aos-spec/proc, "agent ctl" in aos-spec/agent.
import time

import aos_lib as L
import agent_plug
from agentbase import TAKEN


class CtlMixin:
    """stop and "agent ctl ...": a mixin of agent.Agent."""

    # ----- ctl ("ctl stop" in aos-spec/proc, "agent ctl" in aos-spec/agent) -----
    def stop(self):
        with self.cv:
            if self.stopping:
                return
            self.stopping = True
            if self.round:
                self.round['cancel'].set()
            for ev in self.ext.values():      # "Separate from rounds" in aos-spec/agent/tools-call: the calls from outside still running are ended (exit 4)
                ev.set()
            agent_plug.call(self, self.PLUGS, 'stopping_locked')      # the plugs at stopping_locked (compact: one half done gives up)
            self.cv.notify_all()
        # "Remove socks first when stopping" in aos-spec/agent/mail: X/.sock and X/agent/.sock go the moment it starts to stop (the calls in hand are still answered);
        # a put after this finds X/agent/mail/.exec ("Delivery" in aos-spec/agent/mail)
        L.stop_listening(self.srvs)
        agent_plug.call(self, self.PLUGS, 'stopping')      # the plugs at stopping, in their order: eca's screen closes, then the timer stops
        self.update_state()

    def stopped_groups(self):
        """(with self.cv held) every stopped round: along-with-the-next (stalled), parked, put back by retry."""
        return ([self.stalled] if self.stalled else []) + list(self.parked) + list(self.retryq)

    def drop_group(self, g):
        """(with self.cv held) drop a stopped round: what it put in the history goes (its sentences too), their listen (and
        ask -k) get "cancelled"."""
        ids = {id(e) for e in g['added']}
        self.history[:] = [e for e in self.history if id(e) not in ids]
        for i in g['ids']:
            self.answers[i] = (1, 'cancelled')
            self.stall_notes.pop(i, None)
        if g is self.stalled:
            self.stalled = None
        self.parked = [x for x in self.parked if x is not g]
        self.retryq = [x for x in self.retryq if x is not g]
        return list(g['ids'])

    def drop_one(self, g, mid):
        """(with self.cv held) drop just that sentence of a stopped round ("ctl cancel <id>" in aos-spec/agent) -- its line
        in the history goes, its listen (and ask -k) get "cancelled"; the others keep waiting. When it was the last one, the rest of that round
        (the model's calls and their results) goes too."""
        e = g['entries'].pop(mid, None)
        if e is not None:
            self.history[:] = [x for x in self.history if x is not e]
            g['added'] = [x for x in g['added'] if x is not e]
        g['ids'].remove(mid)
        self.answers[mid] = (1, 'cancelled')
        self.stall_notes.pop(mid, None)
        if not g['ids']:
            self.drop_group(g)

    def kill_children(self):
        """End the hooks, tools, llm calls still running (run_capture's procs=self.children), with what they started in a
        session of their own (killtree). A copy of the set (one step under the GIL; run_capture adds and discards from
        its own threads); one whose run_capture reaped it meanwhile is skipped by killtree (its pid may be another's)."""
        for p in self.children.copy():
            L.killtree(p)

    def ctl(self, what, timeout=None, mid=None):
        """X agent ctl pause|resume|cancel|retry ("agent ctl" in aos-spec/agent; no stop: that is the proc's X ctl stop).
        pause -t S: wait at most S s for it to stop; then exit 3 (the request stays, it stops later). cancel [<id>] ("ctl
        cancel" in aos-spec/agent, "Parked rounds count as stopped" in aos-spec/agent/park): no id = the round running and
        every stopped round (along-with-the-next, parked, put back by retry); an id = just that sentence, of a stopped round or
        still waiting in the inbox (one handed to an eca's CLI turn cannot be taken back).
        Fires cancelled {"ids"} for what it dropped (a running round's ids go out when the round has ended). retry [<id>]
        ("ctl retry" in aos-spec/agent): put the stopped rounds (or the one with that id) back, in the order they stopped; they run after the round running now, before the messages not taken in.
        While a plug holds the loop (self.held), the rounds that gave way (retryq, kind "yielded") and, with no id, the messages it keeps waiting
        count too: the plugs at hold_go are asked to end the hold (they may say why not: 1 when nothing else was put back)."""
        dropped, go, void = None, False, False
        with self.cv:
            if what == 'pause':
                self.paused = True
                void = bool(self.stalled and self.stalled.pop('wake', None))      # a pause: it no longer goes on by itself
            elif what == 'resume':
                self.paused = False
            elif what == 'retry':
                gs = [g for g in ([self.stalled] if self.stalled else []) + list(self.parked)]
                held = [g for g in self.retryq if g.get('kind') == 'yielded'] if self.held else []
                if mid is not None:
                    gs = [g for g in gs if mid in g['ids']]
                    held = [g for g in held if mid in g['ids']]
                    if not gs and not held:
                        why = ('no such id' if mid not in self.known else 'already answered or dropped'
                               if mid in self.answers else 'it is queued, running, or put back by retry already')
                        return 1, (f'nothing to retry: {mid} is not in a stopped round ({why}); only rounds that stopped '
                                   '(the model call failed or was blocked) or were parked can be retried')
                elif not gs and not held and not (self.held and self.inbox):
                    return 1, 'nothing to retry: no round has stopped or been parked'
                go = bool(held) or mid is None and bool(self.held and self.inbox)
                for g in sorted(gs, key=lambda g: g.get('seq', 0)):
                    g['kind'] = 'stalled' if g is self.stalled else 'parked'
                    if g is self.stalled:
                        self.stalled = None
                    else:
                        self.parked = [x for x in self.parked if x is not g]
                    self.retryq.append(g)
            elif what == 'cancel' and mid is not None:
                g = next((g for g in self.stopped_groups() if mid in g['ids']), None)
                if g is not None:
                    self.drop_one(g, mid)
                    dropped = [mid]
                elif mid not in self.known:
                    return 1, f'unknown id "{mid}"'
                elif self.round is not None and mid in self.round['ids']:
                    return 1, (f'{mid} is in the round running now, not waiting: "agent ctl cancel" (no id) drops that whole '
                               'round')
                elif mid in self.interject_offered:
                    return 1, (f'{mid} was already handed to the CLI turn running now and cannot be taken back; try again when '
                               'that turn has ended: if the CLI did not take it in, it can be cancelled then')
                elif any(m['id'] == mid for m in self.inbox):      # it never reaches the history; the others keep their order
                    self.inbox[:] = [m for m in self.inbox if m['id'] != mid]
                    self.answers[mid] = (1, 'cancelled')
                    dropped = [mid]
                else:
                    return 1, f'{mid} is not waiting (already answered or dropped)'
            elif what == 'cancel':
                gs = self.stopped_groups()
                if self.round is None and not gs:
                    return 1, 'nothing to cancel: the agent is not in a round, and no stopped round has messages waiting'
                if self.round is not None:
                    self.round['cancel'].set()
                dropped = [i for g in gs for i in self.drop_group(g)]
            self.cv.notify_all()
        if go:      # outside cv: the plug takes the locks it needs
            why = next((w for w in agent_plug.call(self, self.PLUGS, 'hold_go') if w), None)
            if why and not gs:
                return 1, why
        self.update_state()
        if void:
            self.save()
        if dropped:
            agent_plug.call(self, self.PLUGS, 'dropped', dropped)
            self.fire('cancelled', {'ids': dropped})
        if what != 'pause':
            return 0, ''
        end = None if timeout is None else time.time() + timeout
        with self.cv:      # pause answers once it really stopped between two steps (status: paused)
            while self.state != 'paused':
                if self.stopping:
                    return 1, 'the agent is stopping'
                if not self.paused:
                    return 1, 'resumed (by someone else) before it came to a stop'
                if end is not None and time.time() >= end:     # "ctl pause" in aos-spec/agent: -t gives 3, the request stays
                    return TAKEN, (f'pause timed out after {timeout:g}s: the agent is still inside a step (a tool or the '
                                   'model call is running). The pause request stays: it stops at the next point between '
                                   f'two steps (watch "{self.root()} agent status" for paused). "{self.root()} agent ctl '
                                   'resume" takes the request back.')
                self.cv.wait(0.2 if end is None else max(min(0.2, end - time.time()), 0.01))
        return 0, ''
