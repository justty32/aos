# agentround.py: the loop of a running agent and one round in it; a mixin of agent.Agent.
# A round takes the messages in, asks the llm, runs the tool calls, and finishes: answered, stopped and waiting for the
# next one, parked, cancelled, or the agent stopping. ctl pause and compact's hold (self.compacting) stop the loop and each step alike.
# The llm's time limit is in agenttimeout.py. Around the model call the plugs have their say (PLUG 'at': llm_begin, llm_end, llm_after, reply, reply_failed, round_end).
import copy, json, threading, time

import aos_json
import aos_lib as L
import agent_plug
from agentbase import LLM_PARKED, TOOL_TIMEOUT, effective_system, log, short_reason
from agent_state import RoundProcs, yield_note

# "Cut off" in aos-spec/agent: the reason of a round that was running when the agent was cut off (kill -9) and restored as stopped
CUT_OFF = 'the agent was cut off'
# the reason of a round that gave way (kept in the yielded group, said to an ask without -k)
GAVE_WAY = 'a person opened the screen'


class RoundMixin:
    """the loop and one round: a mixin of agent.Agent."""

    # ----- the loop -----
    def loop(self):
        while True:
            with self.cv:
                # "compact pauses first" in aos-spec/agent/compact: compact holds the agent like ctl pause (self.compacting). This check and the claim
                # of the round (self.round = r, below) are one cv hold, and compact reads "round is None" under cv too: a round is never claimed after compact took the hold
                # self.held: a plug holds the loop (a person has an eca's screen): neither a kept round nor a message starts
                while not self.stopping and (self.paused or self.compacting or self.held or (not self.inbox and not self.retryq)):
                    self.cv.wait()
                if self.stopping:
                    break
                if self.retryq:     # "ctl retry" in aos-spec/agent: a round put back by ctl retry goes before the messages not taken in
                    g = self.retryq.pop(0)
                    r = {'ids': list(g['ids']), 'cancel': threading.Event(), 'tools_used': 0, 'added': list(g['added']),
                         'entries': dict(g['entries']), 'retry': True, 'kind': g.get('kind', 'stalled'),
                         'cut': g.get('cut'), 'yielded': g.get('yielded')}
                else:
                    m = self.inbox.pop(0)
                    r = {'ids': [m['id']], 'cancel': threading.Event(), 'tools_used': 0, 'added': [], 'entries': {}}
                    if self.stalled:    # "Failed llm call" in aos-spec/agent: the sentences of a stopped round ride along, share this round's answer
                        r['ids'][:0] = self.stalled['ids']
                        r['added'] = list(self.stalled['added'])
                        r['entries'].update(self.stalled['entries'])
                        r['cut'] = self.stalled.get('cut')     # it was cut off by the time limit
                        r['yielded'] = self.stalled.get('yielded')     # it gave way to a person at the screen
                        self.stalled = None
                    self.take(r, m)
                self.round = r
            self.update_state()
            self.save()     # "Stopped rounds and answers are saved too" in aos-spec/agent: on disk from its start (a kill -9 now keeps it: restore makes it a stopped round)
            try:
                self.run_round(r)
            except Exception as e:
                log(f'round failed: {type(e).__name__}')
                self.warn(f'a round failed inside the agent: {e!r}')
                self.finish(r, 1, f'internal error: {e!r}')
        # "Messages unanswered at stop" in aos-spec/agent: what was not answered when it stopped stays in the history, as a round that did not go through
        # (it goes with the next message after a restart); the messages not taken in yet too
        with self.cv:
            if self.inbox:
                g = {'ids': [], 'added': [], 'entries': {}, 'reason': 'the agent stopped'}
                for m in self.inbox:
                    self.take(g, m)
                    g['ids'].append(m['id'])
                self.inbox.clear()
                if self.held:      # they waited only for a person to leave the screen: they too run by themselves after a start, behind the round that gave way
                    self.retryq.append(dict(g, kind='yielded'))
                else:
                    self.merge_stalled(g)
            for g in [g for g in self.retryq if g.get('kind') != 'yielded']:     # the yielded ones stay: saved as such, run first after a start
                self.keep_group(g, g.get('kind', 'stalled'))
            self.retryq[:] = [g for g in self.retryq if g.get('kind') == 'yielded']
        self.save()     # before down: the callers still waiting are told "kept" only once it is known whether that is on disk
        with self.cv:
            self.down = True
            self.cv.notify_all()

    def keep_group(self, g, kind):
        """(with self.cv held) a stopped round goes back where it waits: parked (aos-spec/agent/park), yielded (gave way: the front of
        retryq, so it runs first and alone) or along with the next one."""
        if kind == 'yielded':
            self.seq += 1
            g['seq'], g['kind'] = self.seq, 'yielded'
            self.retryq.insert(0, g)
        elif kind == 'parked':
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
        goes into that history entry ("Where from is recorded" in aos-spec/agent/from)."""
        e = {'role': 'user', 'text': m['text']}
        if m.get('from'):
            e['from'] = m['from']
        if m.get('media'):      # "Where images are recorded" in aos-spec/agent/image
            e['media'] = copy.deepcopy(m['media'])
        self.add(r, e)
        r['entries'][m['id']] = e

    def halted(self):
        """Why a round ended without its answer: a cancel, or the agent stopping."""
        return 'agent stopped' if self.stopping else 'cancelled'

    def step(self, r, absorb):
        """Between two steps: wait while paused; before asking the model, take in the new non-queued messages (not in a
        round put back by ctl retry). False = drop this round."""
        with self.cv:
            # ctl pause and compact's hold (self.compacting) stop it here; leaving this wait and gate_waiting = False are one cv hold, which
            # compact reads (round is None or gate_waiting) to know the round stopped between two steps ("compact pauses first" in aos-spec/agent/compact)
            while (self.paused or self.compacting) and not r['cancel'].is_set() and not self.stopping:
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
            self.save()     # "Stopped rounds and answers are saved too" in aos-spec/agent: the sentences taken into the running round are on disk too
        return not (r['cancel'].is_set() or self.stopping)

    def run_round(self, r):
        while True:
            if not self.step(r, True):
                return self.finish(r, 1, self.halted())
            with self.cv:
                n = len(self.history)
            blocked = self.gate('before_llm', {'history_len': n}, rnd=True)
            if blocked is not None:
                return self.finish(r, 1, f'llm blocked: the before_llm hook "{blocked[0]}" blocked it: {blocked[1]}', stall=True)
            llm, why = self.llm_run_argv()     # eca-llm gets its own flags: --a2a-unlisted, --claude-carried (agentext)
            env = self.llm_env()
            why = why or self.llm_selfless(llm, env)      # eca-llm without AOS_AGENT_SELF: the eca guard's mode (agenttools)
            if why:      # "llm_failed" in aos-spec/agent/hook: never called out (no llm set, or it cannot be called): "exit" is null
                self.fire('llm_failed', {'exit': None, 'reason': why})
                return self.finish(r, 1, f'llm failed: {why}', stall=True)
            tools = self.tooldefs()
            with self.cv:
                # "round in the llm call" in aos-spec/agent/park: the sentences this round answers (with their --from)
                rnd = []
                for i in r['ids']:
                    e = r['entries'].get(i) or {}
                    rnd.append({'id': i, 'text': e.get('text', ''), **({'from': e['from']} if e.get('from') else {}),
                                **({'media': e['media']} if e.get('media') else {})})
                req = {'system': effective_system(self), 'history': aos_json.copy(self.history), 'tools': tools, 'round': rnd}
                if self.proc:
                    req['agent'] = self.proc      # "Calling the llm" in aos-spec/agent/main/llm: who calls (as "agent" in the event JSON)
                if r.get('cut') or r.get('yielded'):
                    self.cut_note(r, req)
            ns = {}
            limit = self.llm_limit()
            self.set_phase('llm', limit)
            agent_plug.call(self, self.PLUGS, 'llm_begin', 'round')      # "No open while running outside the screen" in aos-spec/agent/eca: eca open is refused (or waits) during an off-screen call
            with self.cv:      # llm_begin may have waited (the screen was opening): a round told to give way meanwhile sends no call
                gone = r.get('yield')
            if gone:
                agent_plug.call(self, self.PLUGS, 'llm_end')
                return self.finish(r, 1, GAVE_WAY, gave_way=True)
            t0 = time.time()
            try:
                rc, out = L.run_capture(llm[0], llm[1:], json.dumps(req, ensure_ascii=False).encode(), timeout=limit,
                                         cancel=r['cancel'], procs=RoundProcs(self, 'the model call'), cwd=self.cwd, nostart=ns,
                                         env=env)
            finally:
                agent_plug.call(self, self.PLUGS, 'llm_end')
            sec = round(time.time() - t0, 3)
            # the plugs at llm_after (an eca's screen, agentscreen.screen_after): its turn stopped when cancelled or timed out; a person's Escape on it drops the round
            if any(agent_plug.call(self, self.PLUGS, 'llm_after', r, t0, self.timed_out(rc, sec, limit, ns))):
                r['cancel'].set()
            if r['cancel'].is_set() or self.stopping:
                return self.finish(r, 1, self.halted())
            with self.cv:
                gone = r.get('yield')
            if gone and rc != 0:      # the call was stopped to give way: not a failure (no llm_failed); an answer that came anyway counts
                return self.finish(r, 1, GAVE_WAY, gave_way=True)
            if self.timed_out(rc, sec, limit, ns):
                # "When the limit is hit" in aos-spec/agent/timeout: killed at the limit (with all it started): said in X/log, llm_failed says "timeout", the
                # round stops as a failed llm call does and its words go again with the reminder (CUT_NOTE)
                log(f'llm timed out after {limit:g} s (round {" ".join(r["ids"])}): killed')
                self.fire('llm_failed', {'exit': rc, 'reason': out.strip(), 'sec': sec, 'timeout': limit})
                return self.finish(r, 1, f'llm failed: {out.strip()} (killed, with all it started){r.pop("why_more", "")}', stall=True, cut=limit)
            if rc == LLM_PARKED and 'why' not in ns and not self.oneshot:
                # "Park when the llm returns 3" in aos-spec/agent/park: taken, no answer yet -> parked; no llm_failed, the event parked (reason = its stdout)
                self.fire('parked', {'ids': list(r['ids']), 'reason': out})
                return self.finish(r, 1, out, park=True)
            reply = None
            if rc == 0:
                bad = 'is not {"text", "calls"} JSON'
                try:
                    reply = aos_json.loads(out, around=3)      # a call's "args" are 3 levels down
                except aos_json.TooDeep as e:
                    bad = f'is {e}'
                except ValueError:
                    pass
                # "Extra keys in the llm reply" in aos-spec/agent: keys the agent does not know are left alone (not an error)
                if not isinstance(reply, dict) or not any(k in reply for k in ('text', 'calls', 'media')) or not isinstance(reply.get('text', ''), str) \
                        or not isinstance(reply.get('calls') or [], list):
                    reply, out = None, f'llm reply {bad}: {out.strip()[:200]}'
            if reply is None:
                reason = ns.get('why') or out.strip() or f'exit {rc}'
                with self.cv:
                    gone = r.get('yield')
                # an unreadable reply of a round told to give way; or a plug says the screen kept it out (llm_blocked): it waits, not failed
                if gone or any(agent_plug.call(self, self.PLUGS, 'llm_blocked', r, reason)):
                    return self.finish(r, 1, GAVE_WAY if gone else reason, gave_way=True)
                # "llm_failed" in aos-spec/agent/hook: "exit" = the llm's exit code (0 when its reply was not readable; 125 no trailer);
                # null when it could not be called at all (no path, not executable, nobody on its socket); "The llm event" in aos-spec/agent/tokens: "sec"
                # too, but not with a null exit (it never went out)
                self.fire('llm_failed', {'exit': None, 'reason': reason} if 'why' in ns else
                          {'exit': rc, 'reason': reason, 'sec': sec})
                done = self.finish(r, 1, f'llm failed: {reason}', stall=True)
                if 'why' not in ns:
                    agent_plug.call(self, self.PLUGS, 'reply_failed', rc, r['ids'])     # "Forced compacting" in aos-spec/agent/wca/long: webchat-llm's 6 -> compact, then ctl retry (agentwca)
                return done
            self.llm_done(reply, sec)
            agent_plug.call(self, self.PLUGS, 'reply', reply)      # "Tell people about compacting and cutting" in aos-spec/agent/wca/long: webchat-llm's warnings into status and X/log (agentwca)
            items, notes, why = self.media_reply(reply)      # "Taking in images returned by the model" in aos-spec/agent/image: checked, copied, held (agentmedia)
            if why:      # one image does not pass: the whole reply does not count (its usage is recorded above); "exit" is 0 as for a reply not readable
                self.fire('llm_failed', {'exit': 0, 'reason': why, 'sec': sec})
                return self.finish(r, 1, f'llm failed: {why}', stall=True)
            calls = reply.get('calls') or []
            entry = {'role': 'assistant', 'text': reply.get('text', '')}
            if calls:
                entry['calls'] = calls
            else:      # "ids when answered" in aos-spec/agent/park: the round's last assistant entry carries the ids it answers
                entry['ids'] = list(r['ids'])
            if items:
                entry['media'] = items
            with self.cv:
                self.add(r, entry)
            self.media_release(items)      # the entry is in the history: the hold on its copies is let go
            if notes:
                self.media_note(entry, notes)
            if not calls:
                return self.finish(r, 0, entry['text'])
            self.save()     # "Stopped rounds and answers are saved too" in aos-spec/agent: on disk after each step of the round (the reply with its calls, each result)
            for c in calls:
                if not self.step(r, False):
                    return self.finish(r, 1, self.halted())
                name = c.get('name') if isinstance(c, dict) else None
                self.set_phase(f'tool {name or "?"}', TOOL_TIMEOUT)
                text, ok = self.run_tool(r, c if isinstance(c, dict) else {})
                if r['cancel'].is_set() or self.stopping:
                    return self.finish(r, 1, self.halted())
                with self.cv:
                    self.add(r, {'role': 'tool', 'id': c.get('id', '') if isinstance(c, dict) else '',
                                         'name': name, 'ok': ok, 'text': text})
                self.save()

    def finish(self, r, rc, text, stall=False, park=False, cut=None, gave_way=False):
        """stall ("Failed llm call" in aos-spec/agent: the llm call failed, or before_llm blocked it): the round stops and goes back to idle; its
        sentences stay in the history unanswered and go with the next one (listen keeps waiting). park (the llm
        exited 3): the same, but the round waits on its own until ctl retry. The agent stopping ("Messages unanswered at stop"): the round is
        kept as one that did not go through (it goes with the next message after a restart). cut ("When the limit is hit" in aos-spec/agent/timeout): the
        llm was killed at that many seconds; a round kept keeps the mark (also one carried from before) until answered. gave_way: it
        stopped for a person at the screen: kept at the front of retryq (kind "yielded"), runs again by itself; an ask without -k ends (3)."""
        cancelled = None
        media = []
        if rc == 0:      # "Images printed after the answer" in aos-spec/agent/image: a line a picture after the answer (what listen gives too), "media" in done
            media, lines = self.media_round(r)
            text = '\n'.join(([text] if text else []) + lines)
        with self.cv:
            g = {'ids': list(r['ids']), 'added': list(r['added']), 'entries': dict(r['entries'])}
            if cut or r.get('cut'):
                g['cut'] = cut or r['cut']
            if yield_note(r):
                g['yielded'] = yield_note(r)
            if gave_way and r.get('escaped') or rc and self.stopping and r.get('escaped'):     # held with no quiet release, also after a start
                g['escaped'] = True
            if rc and self.stopping and not self.oneshot:
                g['reason'] = 'the agent stopped'
                self.keep_group(g, 'yielded' if r.get('yield') or r.get('kind') == 'yielded' else 'parked' if r.get('kind') == 'parked' else 'stalled')
            elif rc and r['cancel'].is_set():   # ctl cancel: all this round put in the history goes, the sentences too
                ids = {id(e) for e in r['added']}
                self.history[:] = [e for e in self.history if id(e) not in ids]
                cancelled = list(r['ids'])
                for i in r['ids']:
                    self.answers[i] = (1, 'cancelled')
                    self.stall_notes.pop(i, None)
            elif (stall or park or gave_way) and self.oneshot:     # a one-shot has no next round: it fails (1), the reason on one line
                for i in r['ids']:
                    self.answers[i] = (1, L.one_line('llm parked the round: ' + text if park else text))
            elif gave_way:      # no "cancelled", no round_end: it was neither dropped nor failed
                g['reason'] = short_reason(text)
                self.keep_group(g, 'yielded')
                for i in r['ids']:      # an ask (no -k) ends at once (taken); ask -k and listen wait on
                    self.stall_notes[i] = 'yielded: ' + text
            elif park:
                g['reason'] = text
                self.keep_group(g, 'parked')
                for i in r['ids']:
                    self.stall_notes[i] = 'parked: ' + text
            elif stall:
                g['reason'] = short_reason(text)     # for the status "waiting:" line (and an ask -k timeout)
                self.merge_stalled(g)
                for i in r['ids']:      # an ask (no -k) waiting on one of them ends at once, the reason as it is
                    self.stall_notes[i] = text
            else:
                for i in r['ids']:
                    self.answers[i] = (rc, text)
                    self.stall_notes.pop(i, None)
            if self.round is r:
                self.round = None
                self.phase = None
            pending = len(self.inbox)
            self.cv.notify_all()
        self.update_state()
        if cancelled:
            self.fire('cancelled', {'ids': cancelled})
        if rc == 0:     # "tools" = how many tool calls ran in this round
            self.fire('done', {'ids': r['ids'], 'answer': text, 'tools': r['tools_used'], 'pending': pending, **({'media': media} if media else {})})
        self.save()
        if stall and not self.oneshot and not self.stopping:
            agent_plug.call(self, self.PLUGS, 'round_end', text)     # "When the screen is gone" in aos-spec/agent/eca (agenteca.py): a round an eca's open screen stopped runs when it goes
