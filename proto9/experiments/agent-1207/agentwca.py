# agentwca.py: the wca (webchat agent 0.1.0, proto9/iface/wca/; 04b of line p9-wca-1210) on a running agent -- what makes an agent a wca (wca_llm: its llm is webchat-llm and it carries llm-self; the one place that tells, registered in agentext, rule 15), "X wca session [-j] | new" (rules 4, 7; X/wca/session.json, line p9-wca-1214 03h), the start warning that wca is "not registered" taken away once it is one (its llm set to webchat-llm <W> after the start: at its next wca call or model call), and what it does with webchat-llm's answers: the warnings into status and X/log (rules 3, 8, 11), exit 6 -> compact -k 0 (with a note asking for a full summary) when it carries it, then ctl retry of that round (rule 10, the one exception to agent rule 16); a mixin of agent.Agent.
import json
import os
import threading

from agentbase import log, reply
import aoslib as L

LLM_NAME = 'webchat-llm'     # the webchat transfer's file name (wca rule 1)
OVER = 6                     # wca rule 12: what is to be sent is over W's limit; compact first (rule 10)
USAGE = 'usage: wca session [-j] | new | ext ls|add ...'
NO_COMPACT = 'wca carries no compact: an over-long turn is cut, not compacted'
FORCED_NOTE = ('This summary is all a new conversation will see of the entries above, so the system text\'s "answer '
               'briefly" does not apply to it: keep every fact, the exact words of short replies, and the latest messages '
               'in most detail, since the next message may refer to them.')     # rule 10: compact -k 0 with this


class WcaMixin:
    """wca rules 4, 7, 10, 11, 15, 17 on the agent's side; the rest is ./webchat-llm (wcllm*.py)."""

    def wca_llm(self):
        """(W, the transfer's other args) when this agent is a wca (rule 15: llm = webchat-llm <W> ..., with llm-self),
        else None."""
        with self.cv:
            llm = list(self.llm)
        if len(llm) < 2 or os.path.basename(llm[0]) != LLM_NAME or not self.has_ext('llm-self'):
            return None
        return llm[1], llm[2:]

    def wca_dir(self):
        return os.path.join(self.proc, 'wca')

    def wca_settled(self):
        """A wca started from a source folder with no llm warned at its start that "wca" is not there (agentext); once
        its llm is webchat-llm <W> (the second of the two lines that start one), that warning goes."""
        with self.cv:
            ws = [w for w in self.warnings if not w.startswith('"wca" is in the top-level ext list but it is not there')]
            if ws == self.warnings:
                return
            self.warnings = ws
        log('wca: its llm is webchat-llm now; the "not registered" warning is gone')
        self.update_state()

    def h_wca(self, argv, stdin, out):
        if self.wca_llm() is None:
            return reply(out, 2, 'this agent is no wca: its llm is not webchat-llm, or it does not carry llm-self '
                                 '(agent llm set <webchat-llm> <W> [flags]; agent ext add llm-self)')
        if not self.proc:
            return reply(out, 2, 'wca: a one-shot agent has no session of its own (each call opens a new one)')
        self.wca_settled()
        sub, rest = (argv[0], argv[1:]) if argv else ('', [])
        if sub == 'session' and rest in ([], ['-j']):      # rule 4: W's root TAB the session's id; nothing yet: no line
            try:
                with open(os.path.join(self.wca_dir(), 'session.json'), encoding='utf-8') as fh:
                    c = json.load(fh)
            except (OSError, ValueError):
                c = None
            if isinstance(c, dict) and c.get('webchat') and c.get('session'):
                out.write(json.dumps({'webchat': c['webchat'], 'session': c['session']}) + '\n' if rest else
                          f"{c['webchat']}\t{c['session']}\n")
            return 0
        if sub == 'new' and not rest:       # rule 7: from the next model call on, a new session (the transfer reads it)
            os.makedirs(self.wca_dir(), exist_ok=True)
            open(os.path.join(self.wca_dir(), 'new'), 'w').close()
            log('wca new: the next model call opens a new session')
            return 0
        raise L.UsageError(USAGE)

    def wca_after_start(self):
        """rule 17: a wca without compact says so once (an over-long turn is then only cut, rule 11)."""
        if self.proc and self.wca_llm() is not None and not self.has_ext('compact'):
            self.warn(NO_COMPACT)
            log('warning: ' + NO_COMPACT)

    def wca_warnings(self, rep):
        """rules 8, 11: webchat-llm's reply may carry "warnings" (cut): into status and
        X/log (only counts and ids there, never text: the transfer writes them so)."""
        if self.wca_llm() is None:
            return
        self.wca_settled()
        ws = rep.get('warnings') if isinstance(rep, dict) else None
        if not isinstance(ws, list):
            return
        for w in ws:
            if isinstance(w, str) and w.strip():
                w = L.one_line(w, 300)
                self.warn(w)
                log('warning: ' + w)

    def wca_over(self, rc, ids):
        """rule 10: webchat-llm exited 6 (over W's limit): the round has stopped like any failed call (agent rule 14: an
        ask gets 3, a listen the answer later); then compact if it carries it, and ctl retry that round, whatever compact
        did. Once a round: the transfer itself cuts the second time (rule 11), it never answers 6 twice for one round.
        Called on every call that reached the llm and failed: a wca that is one by now loses the start warning here too."""
        if self.wca_llm() is not None:
            self.wca_settled()
        if rc != OVER or self.oneshot or self.stopping or not ids or self.wca_llm() is None:
            return
        threading.Thread(target=self.wca_compact_retry, args=(list(ids),), daemon=True).start()

    def wca_compact_retry(self, ids):
        if self.has_ext('compact'):
            rc, text = self.compact(0, FORCED_NOTE)      # rule 10: -k 0, only what is not answered yet stays
            msg = f'wca: the turn was over the page limit: forced compact (exit {rc})'
            if rc == 0 and text.startswith('compacted'):      # not 'nothing to compact'
                with self.cv:
                    first = self.history[0].get('text', '') if self.history else ''
                msg += f' (summary {len(first)} chars)'
            self.warn('wca: a turn was over the page limit and was compacted (forced)')
        else:
            msg = 'wca: the turn was over the page limit; no compact carried, retried as it is (it will be cut)'
        log(msg)
        if self.stopping:
            return
        rc, text = self.ctl('retry', mid=ids[0])
        if rc:
            log(f'wca: retry after the forced compact: {L.one_line(text, 200)}')
