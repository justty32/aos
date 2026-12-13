# agentcompact.py: the extension compact 0.1.0 on a running agent: "agent compact [-k K] [instructions]" (pause, ask its llm for a summary, history summarize, resume; an eca on eca-llm --fresh or an agent on llm/litellm --fresh: exit 0, nothing to compact); a mixin of agent.Agent.
import copy, json, os, threading, time

import aoslib as L
from agentbase import COMPACT_ASK, LLM_PARKED, log


def fresh_litellm(argv):
    """llm/litellm with --fresh (an fsm hired with --fresh-each): it sends the model only the round it answers."""
    return bool(argv) and os.path.basename(argv[0]) == 'litellm' and '--fresh' in argv[1:]


class CompactMixin:
    """the extension compact 0.1.0: a mixin of agent.Agent."""

    # ----- compact (extension compact 0.1.0) -----
    def compact(self, keep, note):
        """X agent compact [-k K] [instructions]: ctl pause (unless paused already), ask its own llm once for a summary of
        the entries before the last K (and before the first sentence not answered yet), history summarize them into one,
        ctl resume (unless it was paused already); waits until done. -> (exit code, text)."""
        with self.cv:
            if self.compacting:
                return 1, 'compact: one is running already (one at a time); call it again when that one is done'
            if self.stopping:
                return 1, 'agent stopped'
            self.compacting = True
            self.compact_ev = threading.Event()
            was_paused = self.paused
        self.update_state()
        try:
            if not was_paused:      # compact rule 1: pause first (it stops between two steps)
                rc, msg = self.ctl('pause')
                if rc:
                    return 1, ('agent stopped' if self.stopping else
                               f'compact: the agent did not stop between two steps ({msg}); nothing changed')
            rc, text = self.compact1(keep, note)
            if rc and text != 'agent stopped':
                self.emit('compact_failed', json.dumps({'agent': self.proc, 'reason': text}, ensure_ascii=False).encode())
                text = 'compact failed: ' + text + ' (the history is as it was)'
            return rc, text
        finally:
            with self.cv:
                self.compacting = False
                self.compact_ev = None
                if not was_paused and not self.stopping:     # compact rule 5: go on (one paused before stays paused)
                    self.paused = False
                self.cv.notify_all()
            self.update_state()
            self.save()

    def compact1(self, keep, note):
        import ecalib as E
        o = E.a2a_of(self.llm_argv())
        if o and o.get('fresh'):     # eca-llm --fresh: every round is a new conversation, there is none to shorten
            return 0, ('nothing to compact: its llm is eca-llm --fresh (a new conversation every round; notes.md is its '
                       'memory), so the history is left as it is')
        if fresh_litellm(self.llm_argv()):     # llm/litellm --fresh (12-13): the model sees each round alone
            return 0, ('nothing to compact: its llm is litellm --fresh (the model sees each round alone; notes.md is '
                       'its memory), so the history is left as it is')
        with self.cv:
            h = self.history
            open_ = {id(e) for g in self.stopped_groups() + ([self.round] if self.round else []) for e in g['entries'].values()}
            end = max(len(h) - keep, 0)
            first = next((i for i, e in enumerate(h) if id(e) in open_), None)
            if first is not None:      # compact rule 2: what is not answered yet stays, and all after it
                end = min(end, first)
            while 0 < end < len(h) and h[end].get('role') == 'tool':     # not between a call and its results
                end -= 1
            if end < 2:
                return 0, 'nothing to compact'      # compact rule 2: no event; it goes on (rule 5)
            snap = list(h[:end])
            seg = copy.deepcopy(snap)
            system, llm = self.system, self.llm_argv()
            ev = self.compact_ev
        if not llm:
            self.fire('llm_failed', {'exit': None, 'reason': 'no llm set', 'compact': True})
            return 1, 'no llm set'
        ask = COMPACT_ASK + ('\n' + note.strip() if note and note.strip() else '')
        req = {'system': system, 'history': seg + [{'role': 'user', 'text': ask}], 'tools': []}    # no "round" (rule 3)
        blocked = self.gate('before_llm', {'history_len': len(req['history']), 'compact': True})
        if blocked is not None:
            return 1, f'a before_llm hook "{blocked[0]}" blocked the call for the summary: {blocked[1]}'
        ns = {}
        limit = self.llm_limit()      # agent rule 67: the same limit as a round's call
        self.llm_begin('compact')     # eca rule 1: eca-llm runs the CLI for the summary too; no screen opened meanwhile
        t0 = time.time()
        try:
            rc, out = L.run_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=limit,
                                     cancel=ev, procs=self.children, cwd=self.cwd, nostart=ns,
                                     env=self.llm_env())
        finally:
            self.llm_end()
        sec = round(time.time() - t0, 3)
        if self.stopping:      # compact rule 6: a ctl stop half way: given up, the history stays
            return 1, 'agent stopped'
        if self.timed_out(rc, sec, limit, ns):      # agent rule 67 (nothing goes again: compact is not a round)
            log(f'llm timed out after {limit:g} s (compact): killed')
            self.fire('llm_failed', {'exit': rc, 'reason': out.strip(), 'sec': sec, 'timeout': limit, 'compact': True})
            return 1, f'llm failed: {out.strip()} (killed, with all it started)'
        if rc == LLM_PARKED and 'why' not in ns:      # rule 6: not parked, no parked event (it is not a round)
            return 1, f'the llm exited 3 (taken, no answer yet), so there is no summary: {L.one_line(out, 300)}'
        reply_ = None
        if rc == 0:
            try:
                reply_ = json.loads(out)
            except ValueError:
                pass
            if not isinstance(reply_, dict) or not isinstance(reply_.get('text', ''), str) \
                    or not isinstance(reply_.get('calls') or [], list):
                reply_, out = None, f'llm reply is not {{"text", "calls"}} JSON: {out.strip()[:200]}'
        if reply_ is None:
            reason = ns.get('why') or out.strip() or f'exit {rc}'
            self.fire('llm_failed', {'exit': None, 'reason': reason, 'compact': True} if 'why' in ns else
                      {'exit': rc, 'reason': reason, 'sec': sec, 'compact': True})
            return 1, f'llm failed: {L.one_line(reason, 300)}'
        self.llm_done(reply_, sec, compact=True)
        if reply_.get('calls'):
            return 1, 'the reply for the summary has calls (it is asked with no tools)'
        summary = reply_.get('text', '').strip()
        if not summary:
            return 1, 'the summary is empty'
        with self.cv:      # compact rule 4: compare, then change (same objects and the same content as when asked)
            h = self.history
            if len(h) < end or any(a is not b for a, b in zip(h[:end], snap)) or h[:end] != seg:
                return 1, 'the history changed while the summary was being written (history rm, set, a cancel ...)'
            h[:end] = [{'role': 'user', 'text': f'(summary of {end} earlier entries, compacted {L.now_ts()})\n{summary}'}]
            kept = len(h) - 1
            self.usage['last'] = None      # compact rule 11: not known again until the next model call
        self.emit('compacted', json.dumps({'agent': self.proc, 'replaced': end, 'kept': kept}, ensure_ascii=False).encode())
        return 0, f'compacted {end} entries into 1, kept {kept}'
