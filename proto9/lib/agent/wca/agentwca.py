# agentwca.py: the wca on a running agent (a mixin of agent.Agent): "X wca session [-j] | new" and what it does with webchat-llm's answers.
# A wca is one by its own declaration: X's ext list names wca ("Which agent is a wca" in aos-spec/agent/wca/as-wca); its llm
# and llm-self are not looked at, so with another llm its features may not work. X/wca/session.json is the record of the
# conversation on W ("One wca, one conversation" in aos-spec/agent/wca). webchat-llm's warnings go into status and X/log;
# its exit 6 (over W's limit) -> compact -k 0 when it carries compact, then ctl retry of that round ("Forced compacting"
# in aos-spec/agent/wca/long). The adapter itself is ./webchat-llm (wcllm*.py).
import json
import os
import threading

from agentbase import log, reply
import aos_lib as L

OVER = 6                     # "The adapter's exit codes" in aos-spec/agent/wca/exit: over W's limit; compact first ("Forced compacting")
USAGE = 'usage: wca session [-j] | new | ext ls|add ...'
NO_COMPACT = 'wca carries no compact: an over-long turn is cut, not compacted'
FORCED_NOTE = ('This summary is all a new conversation will see of the entries above, so write it in full, even though '
               'the system text asks for short replies: keep every fact, the exact words of short replies, and the latest '
               'messages in most detail, since the next message may refer to them.')     # "Forced compacting" in aos-spec/agent/wca/long: compact -k 0 with this


class WcaMixin:
    """The wca on the agent's side (aos-spec/agent/wca); the rest is ./webchat-llm (wcllm*.py)."""

    def wca_dir(self):
        return os.path.join(self.proc, 'wca')

    def h_wca(self, argv, stdin, out):
        if not self.ext_here('wca'):      # not declared: non-zero even when its llm is webchat-llm
            return reply(out, 2, 'wca: this agent has not declared wca ("X ext ls" has no wca; "X ext add wca" declares it); '
                                 'nothing done')
        if not self.proc:
            return reply(out, 2, 'wca: a one-shot agent has no session of its own (each call opens a new one)')
        sub, rest = (argv[0], argv[1:]) if argv else ('', [])
        if sub == 'session' and rest in ([], ['-j']):      # "wca session" in aos-spec/agent/wca: W's root TAB the session's id; nothing yet: no line
            try:
                with open(os.path.join(self.wca_dir(), 'session.json'), encoding='utf-8') as fh:
                    c = json.load(fh)
            except (OSError, ValueError):
                c = None
            if isinstance(c, dict) and c.get('webchat') and c.get('session'):
                out.write(json.dumps({'webchat': c['webchat'], 'session': c['session']}) + '\n' if rest else
                          f"{c['webchat']}\t{c['session']}\n")
            return 0
        if sub == 'new' and not rest:       # "wca new" in aos-spec/agent/wca: from the next model call on, a new session (the transfer reads it)
            self.wca_forget('wca new')
            return 0
        raise L.UsageError(USAGE)

    def wca_clear(self):
        """agent clear (PLUG 'at' clear): a wca starts a new session (wca_forget)."""
        if self.ext_here('wca') and self.proc:
            self.wca_forget()

    def wca_forget(self, why='clear'):
        """The mark X/wca/new: from the next model call on, a new session ("wca new", and clear: "Four reasons to switch" in aos-spec/agent/wca)."""
        os.makedirs(self.wca_dir(), exist_ok=True)
        open(os.path.join(self.wca_dir(), 'new'), 'w').close()
        log(f'{why}: the next model call opens a new session')

    def wca_after_start(self):
        """A wca without compact says so once at start (an over-long turn is then only cut: "Forced cutting from the
        front" in aos-spec/agent/wca/long)."""
        if self.ext_here('wca'):
            self.wca_warn_compact()

    def wca_warn_compact(self):
        if self.proc and not self.has_ext('compact'):
            self.warn(NO_COMPACT)
            log('warning: ' + NO_COMPACT)

    def wca_note_llm_self(self):
        """What X agent ext rm llm-self says on a wca (PLUG 'ext'; eca-llm's is eca_ext.eca_note_llm_self)."""
        if self.ext_here('wca'):
            return 'a wca\'s webchat adapter needs llm-self: it may stop working from its next call (it is still a wca)'
        return ''

    def note_compact(self):
        return ('a wca needs compact for an over-long turn: from now on such a turn is retried without compacting, then cut'
                if self.ext_here('wca') else '')

    def wca_warnings(self, rep):
        """webchat-llm's reply may carry "warnings" (cut; "Tell people about compacting and cutting" in aos-spec/agent/wca/long): into status and
        X/log (only counts and ids there, never text: the transfer writes them so)."""
        if not self.ext_here('wca'):
            return
        ws = rep.get('warnings') if isinstance(rep, dict) else None
        if not isinstance(ws, list):
            return
        for w in ws:
            if isinstance(w, str) and w.strip():
                w = L.one_line(w, 300)
                self.warn(w)
                log('warning: ' + w)

    def wca_over(self, rc, ids):
        """webchat-llm exited 6 (over W's limit; "Forced compacting" in aos-spec/agent/wca/long): the round has stopped like any failed call (an
        ask gets 3, a listen the answer later); then compact if it carries it, and ctl retry that round, whatever compact
        did. Once a round: the transfer itself cuts the second time ("Forced cutting from the front"), it never answers 6 twice for one round.
        Only for a declared wca: exit 6 of another llm means nothing here."""
        if rc != OVER or self.oneshot or self.stopping or not ids or not self.ext_here('wca'):
            return
        threading.Thread(target=self.wca_compact_retry, args=(list(ids),), daemon=True).start()

    def wca_compact_retry(self, ids):
        """"Forced compacting" in aos-spec/agent/wca/long: compact -k 0 (when carried), then ctl retry; the warning says which of three happened
        (compacted, nothing to compact, compact failed with its reason): the same words each time, so one is not added twice."""
        if self.has_ext('compact'):
            rc, text, kind = self.compact_run(0, FORCED_NOTE)      # -k 0: only what is not answered yet stays
            if self.stopping:
                return
            if kind == 'compacted':
                self.warn('wca: a turn was over the page limit and was compacted (forced)')
            elif kind == 'nothing':
                self.warn('wca: a turn was over the page limit and there was nothing to compact')
            else:      # failed, or refused (one is running already)
                self.warn('wca: a turn was over the page limit and forced compacting failed: ' + L.one_line(text, 300))
            msg = f'wca: the turn was over the page limit: forced compact ({kind}, exit {rc})'
            if kind == 'compacted':
                with self.cv:
                    first = self.history[0].get('text', '') if self.history else ''
                msg += f' (summary {len(first)} chars)'
        else:
            msg = 'wca: the turn was over the page limit; no compact carried, retried as it is (it will be cut)'
        log(msg)
        if self.stopping:
            return
        rc, text = self.ctl('retry', mid=ids[0])
        if rc:
            log(f'wca: retry after the forced compact: {L.one_line(text, 200)}')


HELP_ROW = ('wca', 'the web chat session of this wca: session, new')
HELP_ROWS = [('session [-j]', 'the web chat and the session this agent talks in'),
             ('new', 'from the next model call on, a new session'),
             ('ext ls | add <name> | rm <name>', 'what the wca level carries')]
PLUG = {'name': 'wca', 'mixins': (WcaMixin,),     # this extension's plug (agent_plug.py)
        'calls': {('wca',): 'h_wca'},
        'help': {'rows': {(): ('eca', [HELP_ROW]), ('wca',): (None, HELP_ROWS)},
                 'here': {('wca',): ('ext_here', 'wca')}},
        'ext': {'names': {'X': ('eca', ('wca',)), 'wca': (None, ())},
                'switch': {('X', 'wca'): {'add': 'wca_warn_compact'}, ('agent', 'llm-self'): {'note': 'wca_note_llm_self'},
                           ('agent', 'compact'): {'note': 'note_compact'}}},
        'at': {'reply': 'wca_warnings', 'reply_failed': 'wca_over', 'clear': 'wca_clear'}}
