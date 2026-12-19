# agentdecl.py: a running agent declares the words it takes in X/.decl/ (aos-spec/base/decl), one file an aspect, from the same tables its help prints; a mixin of agent.Agent.
# The files: x.json (X's own top-level words: ctl stop, state, src, log, cwd, ext), and one for each thing X ext ls lists
# now (agent.json, kernel.json, eca.json, wca.json, attention.json, ...). The words are what help lists now: agenthelpwords'
# WORDS through level_here, word_here and row_here; the levels another part answers from that part's own rows (ext:
# extdom; kernel: kerncalls; attention: attention_plug; llm: llmkdom.LEVELS; one whose rows are not known here: only
# its own entry); eca's "exec eca open" from eca-attach's rows (ecalib.ATTACH_ROWS). Not listed now (HIDDEN, an
# extension not carried): not declared. decl_write_all, once X's .sock is open, writes the folder anew and from then on every X ext / X <sub> ext
# call (add, rm at any level) and agent llm set (eca claude follows the llm: agentclaude.claude_on) writes what changed: N.json written or dropped, agent.json written again when an agent
# extension changes its words. A stop leaves the files. Failing to write never stops the agent: one log line.
import threading

import aosdeclfile as F
import aosdeclw as D
import attention_plug
import ecalib
import extdom
import kerncalls
import llmkdom
from agentbase import log
from agenthelpwords import ELSEWHERE, WORDS

BELOW = {('kernel',): kerncalls.HELP, ('attention',): attention_plug.HELP, **llmkdom.LEVELS}     # the levels another part answers, its rows


class DeclMixin:
    """X/.decl/ of a running agent (self.proc): decl_write_all on start, then decl_sync after each ext call."""

    def decl_levels(self, lv):
        """aosdeclw.rows_to_calls's levels: the rows of the level lv leads to, as help walks down to it."""
        if lv in WORDS:
            return WORDS[lv] if self.level_here(lv) else None
        if lv[-1] == 'ext':
            return extdom.HELP
        if lv in BELOW:
            return BELOW[lv]
        return [] if len(lv) == 1 and lv[0] in ELSEWHERE else None

    def decl_keep(self, lv, w):
        return lv not in WORDS or self.word_here(lv, w)

    def decl_fix(self, r):
        return self.row_here(r)

    def decl_docs(self):
        """{file name: envelope} of what this agent takes now."""
        calls = D.rows_to_calls('req', (), WORDS[()], self.decl_levels, self.decl_keep, self.decl_fix)
        names = self.extd['X'].names()
        files = D.by_aspect(calls, names)
        if 'eca' in files and self.ext_here('eca'):       # X/eca/.exec: what it does on the caller's side
            files['eca'].update(D.rows_to_calls('exec', ('eca',), ecalib.ATTACH_ROWS))
        return {n: D.envelope(n, c) for n, c in files.items()}

    def decl_write_all(self):
        """Start ("do, then write": called once X's .sock is open, the attached programs in place): X/.decl cleared and
        written, one file an aspect; then every ext call of this agent's lists writes what changed (decl_sync). X/.decl a
        file or a link: one warning, nothing written this run."""
        if not self.proc:
            return
        self.decl_lock = threading.Lock()
        with self.decl_lock:      # the ext .socks are open already: an ext call done before the snapshot below is in it,
            for lst in self.extd.values():       # one done after waits for this lock, then writes what changed (decl_sync)
                lst.after = self.decl_after(lst.after)       # after taking on and registering, or taking off and unregistering
            self.decl_last, why = D.write_all(self.proc, self.decl_docs())
        if why:
            log('warning: ' + why)

    def decl_after(self, after):
        def both():
            try:
                if after:
                    after()
            finally:
                self.decl_sync()
        return both

    def decl_write(self, name, docs=None):
        """X/.decl/<name>.json as it is now (dropped when X does not carry name); written only when its text changed.
        -> '' or why it could not be written."""
        docs = self.decl_docs() if docs is None else docs
        if name not in docs:
            return self.decl_drop(name)
        text = F.dumps(docs[name])
        if self.decl_last.get(name) == text:
            return ''
        self.decl_last[name] = text      # failed too: not tried again until it changes (one warning, not one a call)
        return F.write_one(F.place(self.proc)[0], name, text)

    def decl_drop(self, name):
        """X/.decl/<name>.json taken away (X ext rm name). -> '' or why it could not be."""
        self.decl_last.pop(name, None)
        return F.drop(F.place(self.proc)[0], name)

    def decl_sync(self):
        """What changed since the last write: each aspect's file written again if its text changed, the ones no longer
        carried dropped; one warning line for what failed."""
        if not self.proc or getattr(self, 'decl_lock', None) is None:
            return
        with self.decl_lock:
            d, why = F.place(self.proc)
            if why:
                return
            docs = self.decl_docs()
            failed = [(n + '.json', self.decl_write(n, docs)) for n in docs]
            kept = [(n + '.json', self.decl_drop(n)) for n in list(self.decl_last) if n not in docs]
        why = F.warning(d, [x for x in failed if x[1]], '', [x for x in kept if x[1]])
        if why:
            log('warning: ' + why)
