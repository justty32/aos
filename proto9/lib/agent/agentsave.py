# agentsave.py: what a running agent keeps across a restart, PROC/agent/save.json: written after each change, read at start.
# A mixin of agent.Agent ("Carry on from the instance" and "Stopped rounds and answers are saved too" in aos-spec/agent).
# What the source gives is read first (apply_source); what is kept here wins over it on a start.
import json
import os
import re

import agentround
from agentbase import log, no_lone_surrogate, write_file


class SaveMixin:
    """save, restore, and how a stopped round is written into save.json and read back."""

    # ----- kept across a restart (kernel start / wake, "Carry on from the instance" in aos-spec/agent): PROC/agent/save.json -----
    SAVED = ('n', 'llm', 'llm_timeout', 'system', 'history', 'tools', 'descs', 'hooks', 'goal', 'cwd_set', 'usage', 'mail')

    def group_out(self, g, where):
        """A stopped round for save.json: its history entries by their place in the history (they are the same objects)."""
        at = {id(e): i for i, e in enumerate(self.history)}
        return {'ids': list(g['ids']), 'added': [at[id(e)] for e in g['added'] if id(e) in at],
                'entries': {i: at[id(e)] for i, e in g['entries'].items() if id(e) in at},
                'reason': g.get('reason', ''), 'seq': g.get('seq', 0), 'where': where,
                **({'cut': g['cut']} if g.get('cut') else {})}      # it was cut off by the time limit (aos-spec/agent/timeout)

    def group_in(self, d):
        h = self.history
        ok = lambda i: isinstance(i, int) and 0 <= i < len(h)
        return {'ids': list(d.get('ids') or []), 'added': [h[i] for i in d.get('added') or [] if ok(i)],
                'entries': {k: h[i] for k, i in (d.get('entries') or {}).items() if ok(i)},
                'reason': d.get('reason', ''), 'seq': d.get('seq', 0),
                **({'cut': d['cut']} if isinstance(d.get('cut'), (int, float)) and d['cut'] > 0 else {})}

    def save(self):
        if not self.proc:
            return
        with self.cv:
            self.media_gc()      # "Copied images live in the instance" in aos-spec/agent/image: a picture no message points to goes (under the lock the snapshot is taken in)
            d = {k: getattr(self, k) for k in self.SAVED}
            # "Stopped rounds and answers are saved too" in aos-spec/agent: the stopped rounds go with the ids; ones put back by ctl retry but not run yet go back
            # where they came from; who was answered what (so listen <id> still works after a restart)
            gs = ([self.group_out(self.stalled, 'stalled')] if self.stalled else []) + \
                 [self.group_out(g, 'parked') for g in self.parked] + \
                 [self.group_out(g, g.get('kind', 'stalled')) for g in self.retryq]
            if self.round is not None:      # the round running now too (kill -9 gives finish() no chance)
                r = self.round
                gs.append({**self.group_out(r, 'running'), 'kind': 'parked' if r.get('kind') == 'parked' else 'stalled'})
            d.update(groups=gs, known=sorted(self.known), answers={k: list(v) for k, v in self.answers.items()})
            d = re.sub(r'[\ud800-\udfff]', '\ufffd', json.dumps(d, ensure_ascii=False))      # a lone surrogate as U+FFFD, so it is written
        with self.save_lock:
            write_file(os.path.join(self.proc, 'agent', 'save.json'), d)

    def restore(self):
        """After apply_source: what the agent had when it stopped wins over the source's defaults. False = nothing
        readable kept (then it starts from its source: started's "init" is true, "started" in aos-spec/agent/hook)."""
        try:
            with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                d = no_lone_surrogate(json.load(fh), fh.name)      # one kept from before: U+FFFD, so the agent starts
            if not isinstance(d, dict):
                return False
        except (OSError, ValueError):
            return False
        with self.cv:
            for k in self.SAVED:
                if k in d:
                    setattr(self, k, d[k])
            self.known = set(d.get('known') or [])
            self.answers = {k: tuple(v) for k, v in (d.get('answers') or {}).items()}
            for gd in d.get('groups') or []:
                g = self.group_in(gd)
                if not g['ids']:
                    continue
                self.seq = max(self.seq, g['seq'])
                if gd.get('where') == 'running':
                    # "Cut off" in aos-spec/agent: the round running when it was cut off (kill -9): as if it had stopped normally
                    # at its last save -- it waits for the next message (a parked one run again is parked again)
                    g['reason'] = agentround.CUT_OFF
                    self.keep_group(g, 'parked' if gd.get('kind') == 'parked' else 'stalled')
                    log(f'the round {" ".join(g["ids"])} was running when the agent was cut off: it waits '
                        f'({"parked" if gd.get("kind") == "parked" else "for the next message"})')
                elif gd.get('where') == 'parked':
                    self.parked.append(g)
                else:
                    self.merge_stalled(g)
        return True
