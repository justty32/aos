# agentround.py: the loop of a running agent and one round in it -- take the messages in, ask the llm, run the tool calls, finish (answered, stopped and waiting for the next one, parked, cancelled, the agent stopping); a mixin of agent.Agent.
import copy, json, threading, time

import aoslib as L
from agentbase import ECA_LLM_TIMEOUT, LLM_PARKED, LLM_TIMEOUT, log

# agent rule 67: put in front of the words of a round cut off by the time limit when they go to the model again
CUT_NOTE = '(the last try at this was cut off after {:g} s; check what is already done before doing it again)'
# agent rules 26, 34: the reason of a round that was running when the agent was cut off (kill -9) and restored as stopped
CUT_OFF = 'the agent was cut off'


class RoundMixin:
    """the loop and one round (agent rules 14-16, 26, 29-31, 33): a mixin of agent.Agent."""

    # ----- the loop -----
    def loop(self):
        while True:
            with self.cv:
                while not self.stopping and (self.paused or (not self.inbox and not self.retryq)):
                    self.cv.wait()
                if self.stopping:
                    break
                if self.retryq:     # agent rule 31: a round put back by ctl retry goes before the messages not taken in
                    g = self.retryq.pop(0)
                    r = {'ids': list(g['ids']), 'cancel': threading.Event(), 'tools_used': 0, 'added': list(g['added']),
                         'entries': dict(g['entries']), 'retry': True, 'kind': g.get('kind', 'stalled'),
                         'cut': g.get('cut')}
                else:
                    m = self.inbox.pop(0)
                    r = {'ids': [m['id']], 'cancel': threading.Event(), 'tools_used': 0, 'added': [], 'entries': {}}
                    if self.stalled:    # agent rule 14: the sentences of a stopped round ride along, share this round's answer
                        r['ids'][:0] = self.stalled['ids']
                        r['added'] = list(self.stalled['added'])
                        r['entries'].update(self.stalled['entries'])
                        r['cut'] = self.stalled.get('cut')     # agent rule 67: it was cut off by the time limit
                        self.stalled = None
                    self.take(r, m)
                self.round = r
            self.update_state()
            self.save()     # agent rule 34: on disk from its start (a kill -9 now keeps it: restore makes it a stopped round)
            try:
                self.run_round(r)
            except Exception as e:
                log(f'round failed: {type(e).__name__}')
                self.warn(f'a round failed inside the agent: {e!r}')
                self.finish(r, 1, f'internal error: {e!r}')
        # agent rule 26: what was not answered when it stopped stays in the history, as a round that did not go through
        # (it goes with the next message after a restart); the messages not taken in yet too (rule 44 keeps them)
        with self.cv:
            if self.inbox:
                g = {'ids': [], 'added': [], 'entries': {}, 'reason': 'the agent stopped'}
                for m in self.inbox:
                    self.take(g, m)
                    g['ids'].append(m['id'])
                self.inbox.clear()
                self.merge_stalled(g)
            for g in self.retryq:
                self.keep_group(g, g.get('kind', 'stalled'))
            self.retryq.clear()
            self.down = True
            self.cv.notify_all()

    def keep_group(self, g, kind):
        """(with self.cv held) a stopped round goes back where it waits: parked (rule 30) or along with the next one."""
        if kind == 'parked':
            self.seq += 1
            g['seq'] = self.seq
            self.parked.append(g)
        else:
            self.merge_stalled(g)

    def add(self, r, e):
        self.history.append(e)
        r['added'].append(e)

    def take(self, r, m):
        """A sentence into the round's history; its entry is kept by id (ctl cancel <id> drops just that one). Its --from
        goes into that history entry (agent rule 37)."""
        e = {'role': 'user', 'text': m['text']}
        if m.get('from'):
            e['from'] = m['from']
        if m.get('media'):      # agent rule 63
            e['media'] = copy.deepcopy(m['media'])
        self.add(r, e)
        r['entries'][m['id']] = e

    def halted(self):
        """Why a round ended without its answer: a cancel, or the agent stopping."""
        return 'agent stopped' if self.stopping else 'cancelled'

    def step(self, r, absorb):
        """Between two steps: wait while paused; before asking the model, take in the new non-queued messages (not in a
        round put back by ctl retry: agent rule 31). False = drop this round."""
        with self.cv:
            while self.paused and not r['cancel'].is_set() and not self.stopping:
                self.gate_waiting = True
                self.update_state()
                self.cv.wait()
            self.gate_waiting = False
            took = False
            if absorb and not r.get('retry') and not r['cancel'].is_set():
                keep = []
                for m in self.inbox:
                    if m['queue']:
                        keep.append(m)
                    else:
                        r['ids'].append(m['id'])
                        self.take(r, m)
                        took = True
                self.inbox[:] = keep
        self.update_state()
        if took:
            self.save()     # agent rule 34: the sentences taken into the running round are on disk too
        return not (r['cancel'].is_set() or self.stopping)

    def run_round(self, r):
        while True:
            if not self.step(r, True):
                return self.finish(r, 1, self.halted())
            with self.cv:
                n = len(self.history)
            blocked = self.gate('before_llm', {'history_len': n})
            if blocked is not None:
                return self.finish(r, 1, f'llm blocked: the before_llm hook "{blocked[0]}" blocked it: {blocked[1]}', stall=True)
            with self.cv:
                llm = self.llm_argv()     # eca-a2a unlisted: eca-llm gets --a2a-unlisted (agentext)
            if not llm:      # agent rule 16: never called out: "exit" is null
                self.fire('llm_failed', {'exit': None, 'reason': 'no llm set'})
                return self.finish(r, 1, 'llm failed: no llm set', stall=True)
            tools = self.tooldefs()
            with self.cv:
                # agent rule 29: "round" = the sentences this round answers (with their --from, rule 37)
                rnd = []
                for i in r['ids']:
                    e = r['entries'].get(i) or {}
                    rnd.append({'id': i, 'text': e.get('text', ''), **({'from': e['from']} if e.get('from') else {}),
                                **({'media': e['media']} if e.get('media') else {})})
                req = {'system': self.system, 'history': copy.deepcopy(self.history), 'tools': tools, 'round': rnd}
                if r.get('cut'):
                    self.cut_note(r, req)
            ns = {}
            limit = self.llm_limit()
            self.llm_begin('round')      # eca rule 1: eca open is refused (or waits) while this runs without the screen
            t0 = time.time()
            try:
                rc, out = L.run_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=limit,
                                         cancel=r['cancel'], procs=self.children, cwd=self.cwd, nostart=ns,
                                         env=self.llm_env())
            finally:
                self.llm_end()
            sec = round(time.time() - t0, 3)
            if r['cancel'].is_set() or self.stopping:
                return self.finish(r, 1, self.halted())
            if self.timed_out(rc, sec, limit, ns):
                # agent rule 67: killed at the limit (with all it started): said in X/log, llm_failed says "timeout", the
                # round stops as rule 14 says and its words go again with the reminder (CUT_NOTE)
                log(f'llm timed out after {limit:g} s (round {" ".join(r["ids"])}): killed')
                self.fire('llm_failed', {'exit': rc, 'reason': out.strip(), 'sec': sec, 'timeout': limit})
                return self.finish(r, 1, f'llm failed: {out.strip()} (killed, with all it started)', stall=True, cut=limit)
            if rc == LLM_PARKED and 'why' not in ns and not self.oneshot:
                # agent rule 30: taken, no answer yet -> parked; no llm_failed, the event parked (reason = its stdout)
                self.fire('parked', {'ids': list(r['ids']), 'reason': out})
                return self.finish(r, 1, out, park=True)
            reply = None
            if rc == 0:
                try:
                    reply = json.loads(out)
                except ValueError:
                    pass
                # agent rule 15: keys the agent does not know are left alone (not an error)
                if not isinstance(reply, dict) or not isinstance(reply.get('text', ''), str) \
                        or not isinstance(reply.get('calls') or [], list):
                    reply, out = None, f'llm reply is not {{"text", "calls"}} JSON: {out.strip()[:200]}'
            if reply is None:
                reason = ns.get('why') or out.strip() or f'exit {rc}'
                # agent rule 16: "exit" = the llm's exit code (0 when its reply was not readable; 125 no trailer);
                # null when it could not be called at all (no path, not executable, nobody on its socket); rule 41: "sec"
                # too, but not with a null exit (it never went out)
                self.fire('llm_failed', {'exit': None, 'reason': reason} if 'why' in ns else
                          {'exit': rc, 'reason': reason, 'sec': sec})
                done = self.finish(r, 1, f'llm failed: {reason}', stall=True)
                if 'why' not in ns:
                    self.wca_over(rc, r['ids'])     # wca rule 10: webchat-llm's 6 -> compact, then ctl retry (agentwca)
                return done
            self.llm_done(reply, sec)
            self.wca_warnings(reply)      # wca rules 8, 11: webchat-llm's warnings into status and X/log (agentwca)
            calls = reply.get('calls') or []
            entry = {'role': 'assistant', 'text': reply.get('text', '')}
            if calls:
                entry['calls'] = calls
            else:      # agent rule 33: the round's last assistant entry carries the ids it answers
                entry['ids'] = list(r['ids'])
            with self.cv:
                self.add(r, entry)
            if not calls:
                return self.finish(r, 0, entry['text'])
            self.save()     # agent rule 34: on disk after each step of the round (the reply with its calls, each result)
            for c in calls:
                if not self.step(r, False):
                    return self.finish(r, 1, self.halted())
                name = c.get('name') if isinstance(c, dict) else None
                text, ok = self.run_tool(r, c if isinstance(c, dict) else {})
                if r['cancel'].is_set() or self.stopping:
                    return self.finish(r, 1, self.halted())
                with self.cv:
                    self.add(r, {'role': 'tool', 'id': c.get('id', '') if isinstance(c, dict) else '',
                                         'name': name, 'ok': ok, 'text': text})
                self.save()

    def llm_limit(self):
        """agent rule 67: the seconds one llm call may take -- the one set (agent llm timeout, S/agent/llm-timeout), else
        an eca's 10800 (eca rule 12: its llm is a CLI adapter, eca rule 9 -- eca_cli), else 300."""
        with self.cv:
            t = self.llm_timeout
        if isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0:
            return t
        return ECA_LLM_TIMEOUT if self.eca_cli() is not None else LLM_TIMEOUT

    def h_llm_timeout(self, rest, out):
        """agent rule 67: X agent llm timeout [<seconds> | default] -- print the limit (and where it comes from), set one
        (kept across a restart: save.json), or go back to the default."""
        from agentbase import reply
        if not rest:
            with self.cv:
                t = self.llm_timeout
            eca = self.eca_cli() is not None
            dflt = ECA_LLM_TIMEOUT if eca else LLM_TIMEOUT
            if isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0:
                out.write(f'{t:g} s (set; "agent llm timeout default" goes back to {dflt:g} s)\n')
            else:
                out.write(f'{dflt:g} s (the default{" of an eca" if eca else ""})\n')
            return 0
        if len(rest) == 1 and rest[0] == 'default':
            with self.cv:
                self.llm_timeout = None
            return 0
        try:
            v = float(rest[0]) if len(rest) == 1 else 0.0
        except ValueError:
            v = 0.0
        if not 0 < v < float('inf'):
            return reply(out, 2, 'usage: agent llm timeout [<seconds> | default]   (seconds: a number more than 0)')
        with self.cv:
            self.llm_timeout = int(v) if v == int(v) else v
        return 0

    @staticmethod
    def timed_out(rc, sec, limit, ns):
        """run_capture killed the llm at the limit (124 after the limit; an llm that exits 124 by itself earlier is not)."""
        return rc == 124 and 'why' not in ns and sec >= limit

    def cut_note(self, r, req):
        """(with self.cv held) agent rule 67: the words of a round cut off by the time limit go to the model again with
        CUT_NOTE as a line in front of the round's first sentence (the cut one's go first), both in "round" and in its
        entry of the history sent -- only in what is sent, not in the history kept (it is not something anyone said)."""
        first = next((i for i in r['ids'] if i in r['entries']), None)
        if first is None:
            return
        note = CUT_NOTE.format(r['cut']) + '\n'
        e = r['entries'][first]
        for k, h in enumerate(self.history):
            if h is e:
                req['history'][k]['text'] = note + str(req['history'][k].get('text', ''))
                break
        for item in req['round']:
            if item['id'] == first:
                item['text'] = note + item['text']
                break

    def finish(self, r, rc, text, stall=False, park=False, cut=None):
        """stall (agent rule 14: the llm call failed, or before_llm blocked it): the round stops and goes back to idle; its
        sentences stay in the history unanswered and go with the next one (listen keeps waiting). park (rule 30: the llm
        exited 3): the same, but the round waits on its own until ctl retry. The agent stopping (rule 26): the round is
        kept as one that did not go through (it goes with the next message after a restart). cut (agent rule 67): the
        llm was killed at that many seconds; a round kept keeps the mark (also one carried from before) until answered."""
        cancelled = None
        with self.cv:
            g = {'ids': list(r['ids']), 'added': list(r['added']), 'entries': dict(r['entries'])}
            if cut or r.get('cut'):
                g['cut'] = cut or r['cut']
            if rc and self.stopping and not self.oneshot:
                g['reason'] = 'the agent stopped'
                self.keep_group(g, 'parked' if r.get('kind') == 'parked' else 'stalled')
            elif rc and r['cancel'].is_set():   # ctl cancel: all this round put in the history goes, the sentences too
                ids = {id(e) for e in r['added']}
                self.history[:] = [e for e in self.history if id(e) not in ids]
                cancelled = list(r['ids'])
                for i in r['ids']:
                    self.answers[i] = (1, 'cancelled')
                    self.stall_notes.pop(i, None)
            elif (stall or park) and self.oneshot:     # a one-shot has no next round: it fails (1), the reason on one line
                for i in r['ids']:
                    self.answers[i] = (1, L.one_line(text if stall else 'llm parked the round: ' + text))
            elif park:
                g['reason'] = text
                self.keep_group(g, 'parked')
                for i in r['ids']:
                    self.stall_notes[i] = 'parked: ' + text
            elif stall:
                g['reason'] = L.one_line(text, 300)     # for the status "waiting:" line (and an ask -k timeout)
                self.merge_stalled(g)
                for i in r['ids']:      # an ask (no -k) waiting on one of them ends at once, the reason as it is
                    self.stall_notes[i] = text
            else:
                for i in r['ids']:
                    self.answers[i] = (rc, text)
                    self.stall_notes.pop(i, None)
            if self.round is r:
                self.round = None
            pending = len(self.inbox)
            self.cv.notify_all()
        self.update_state()
        if cancelled:
            self.fire('cancelled', {'ids': cancelled})
        if rc == 0:     # "tools" = how many tool calls ran in this round
            self.fire('done', {'ids': r['ids'], 'answer': text, 'tools': r['tools_used'], 'pending': pending})
        self.save()
        if stall and not self.oneshot and not self.stopping:
            self.screen_watch(text)     # hole 180 (agenteca.py): a round an eca's open screen stopped runs when it goes
