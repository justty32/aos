# agentinterject.py: an eca's round takes in sentences said while its CLI turn runs off screen, through X/eca/interject/; a mixin of agent.Agent.
# "Joining a running turn" in aos-spec/agent/eca: while a round's model call is in flight, the agent offers eca-llm
# (ecainterject.py) each sentence said without --queue, with no pictures and not starting with "/" (eca-a2a does not
# put those in either), never in a round put back by ctl retry, nor while a ctl pause is pending (step() takes none in
# then either). When eca-llm marks one taken (the CLI took it in), it moves from the inbox into the running round as
# step() takes one in between two model calls, and shares the round's one answer; a cancel or a failed call then
# treats it as the round's own. One offered and never marked stays in the inbox and goes with the next round. No new
# model call: before_llm is not asked again. One offered cannot be taken back: an ask that times out on it answers
# taken (agentask.py, interject_offered).
# The same watcher reads the keeper's "background" file there: once only background work is left of the call, status says so.
import os
import threading

import aos_time
import ecainterject as I
from ecaa2arun import slashed

BACKGROUND_TEXT = 'only background work left'       # status's words for it
BACKGROUND_ENV = 'AOS_ECA_BACKGROUND_TEXT'          # of the agent process: other words
NAMED = 3           # background tasks named in the status line


def offerable(m):
    return not m['queue'] and not m.get('media') and not slashed([m])


class InterjectMixin:
    """The watcher of one round's model call (llm_begin .. llm_end in agentecacall.py)."""

    interject_offered = frozenset()     # (self.cv) the ids offered in the call in flight; empty between calls
    interject_background = None         # (self.cv) ecainterject.background's last answer in the call in flight

    def interject_begin(self, what):
        """(self.cv not held) A round's call on an eca: the folder swept (one left by a call that was killed), this process
        said for the keeper to watch, the watcher started; the agent offers only once the keeper has made the folder,
        which only eca-llm's stream-json turn does.
        A round put back by ctl retry is watched too (for "background:"), but nothing is offered in its whole call.
        Compact's call (never beside a round's: compact waits for the pause) changes nothing here."""
        if not self.proc or what != 'round' or not self.ext_here('eca'):
            return
        I.sweep(self.proc)
        with self.cv:
            r = self.round
            if r is None:
                return
            I.set_agent(self.proc)
            offering = not r.get('retry')
            if offering:
                self.interject_offered = set()
        stop = threading.Event()
        th = threading.Thread(target=self.interject_watch, args=(r, stop, offering), daemon=True)
        th.start()
        self.interject_run = (stop, th, threading.get_ident())

    def interject_end(self):
        """The call is over (the CLI has ended or was killed): the watcher's last look, then the folder swept. Only
        the thread that began it ends it (llm_end of compact's call beside it does not)."""
        run = getattr(self, 'interject_run', None)
        if run is None or run[2] != threading.get_ident():
            return
        self.interject_run = None
        run[0].set()
        run[1].join()
        I.unset_agent(self.proc)
        I.sweep(self.proc)
        with self.cv:      # the CLI has ended: what it did not take in can no longer reach it
            self.interject_offered = frozenset()
            self.interject_background = None
        self.update_state()

    def interject_lines(self):
        """(with self.cv held; PLUG 'at' status_lines) The "background:" line while only background work is left, else none."""
        b = self.interject_background
        if b is None:
            return []
        words = ' '.join(os.environ.get(BACKGROUND_ENV, '').split()) or BACKGROUND_TEXT
        tasks = b['tasks']
        named = [f'{x["type"]} {x["what"]}' for x in tasks[:NAMED]]
        if len(tasks) > NAMED:
            named.append(f'and {len(tasks) - NAMED} more')
        return [f'background: {words} since {aos_time.utc_iso(b["since"])}: {len(tasks)} ({"; ".join(named)})']

    def interject_watch(self, r, stop, offering):
        while not stop.wait(I.POLL):
            self.interject_look(r, offering)
        self.interject_look(r, False)      # the marks eca-llm wrote last; nothing more is offered

    def interject_look(self, r, offering):
        """Move each marked sentence into round r, then offer the ones said since the last look."""
        marked, background = I.taken(self.proc), I.background(self.proc)
        took, fresh = False, []
        with self.cv:
            changed, self.interject_background = background != self.interject_background, background
            offered = self.interject_offered
            marks = marked & offered
            keep = []
            for m in self.inbox:
                if m['id'] in marks:      # taken by the CLI: the round's own now, also when it is being cancelled
                    r['ids'].append(m['id'])
                    self.take(r, m)
                    took = True
                else:
                    keep.append(m)
            self.inbox[:] = keep
            if offering and not r['cancel'].is_set() and not self.stopping and not (self.paused or self.compacting):      # held (ctl pause, compact): no more joins
                fresh = [(m['id'], {'text': m['text'], **({'from': m['from']} if m.get('from') else {})})
                         for m in self.inbox if m['id'] not in offered and offerable(m)]
        if took or changed:
            self.update_state()
        if took:
            self.save()     # "Stopped rounds and answers are saved too" in aos-spec/agent: as step() does
        if fresh and I.listening(self.proc):
            for mid, item in fresh:
                with self.cv:      # counted as offered before it is written: an ask timing out now leaves it (exit 3)
                    if not any(m['id'] == mid for m in self.inbox):
                        continue      # withdrawn by an ask meanwhile: not offered
                    offered.add(mid)
                if not I.offer(self.proc, mid, item):
                    with self.cv:
                        offered.discard(mid)
