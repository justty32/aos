# agenthelp.py: help at every level of a running agent -- its "help" lines (usage TAB sentence), a walk down "help <word>...", and the refusal of a word it does not know; a mixin of agent.Agent.
# "help" and "Common exit codes" in aos-spec/base/call: every level answers help (exit 0, one "usage TAB sentence" line a
# word), "help <word>..." goes down to that level or explains that action, "<action> help" explains it too, and a word
# the level does not know is exit 2 with what the level takes (the texts: aoshelp, through aoslib). The kernel domain
# answers its own (kerncalls), each ext level its own (extdom.ExtList.call: it has a .sock of its own too).
# The rows it answers from: agenthelpwords.WORDS (the agent domain's from agenthelpagent, the timer's from agenthelptimer).
import aoslib as L
from agenthelpagent import HISTORY_ECA
from agentecacost import with_cost
from agenthelpwords import ELSEWHERE, HIDDEN, OPEN, UNKNOWN, WORDS, level_of
from agenthist import ECA_REFUSED


class HelpMixin:
    """help at every level of ours and the refusal of an unknown word: a mixin of agent.Agent."""

    def level_here(self, lv):
        """A level that is there now: eca, wca only while declared, goal and timer only while carried (else the call goes
        on to its own explanation)."""
        if lv == ('eca', 'claude'):
            return self.claude_on()      # a declared eca carrying claude, listed or by default (agentext)
        if lv[:1] in (('eca',), ('wca',)):
            return self.ext_here(lv[0])
        if lv == ('agent', 'goal'):
            return self.has_ext('goal')
        if lv == ('agent', 'timer'):
            return self.timer is not None
        return True

    def word_here(self, lv, w):
        """Whether help lists w at lv: what this agent does not carry is not listed."""
        if lv == () and w == 'kernel':
            return self.kernel is not None
        if lv == () and w in ('eca', 'wca'):
            return self.ext_here(w)
        if lv == () and w == 'attention':
            return self.attention_on()
        if lv == () and w == 'llm':
            return self.llm_on()
        if lv == ('eca',) and w == 'claude':
            return self.claude_on()
        if lv == ('agent',) and w in ('goal', 'compact'):
            return self.has_ext(w)
        if lv == ('agent',) and w == 'timer':
            return self.timer is not None
        if lv == ('agent', 'tools') and w == 'call':
            return self.has_ext('tools-call')
        if lv == ('agent', 'history') and w in ECA_REFUSED:      # refused on an eca (agenthist)
            return not self.ext_here('eca')
        return True

    def row_here(self, r):
        """A row as this agent takes it: --image (say, ask, history append) only while it carries image
        ("Without image" in aos-spec/agent/image); history without rm, set, summarize on an eca; on an eca, the cost of
        eca open, say and ask (agentecacost: declared, help does not print it)."""
        if self.ext_here('eca'):
            r = with_cost(r, self.llm_limit())
        if r[0] == 'history' and self.ext_here('eca'):
            return (r[0], HISTORY_ECA) + tuple(r[2:])
        if self.has_ext('image'):
            return r
        r = (r[0].replace(' [--image <abs>]...', ''),) + tuple(r[1:])
        if len(r) > 2 and isinstance(r[2], list):
            r = r[:2] + ([f for f in r[2] if not f[0].startswith('--image')],) + r[3:]
        if len(r) > 3 and isinstance(r[3], dict) and 'args' in r[3]:      # its typed declaration, the same
            r = r[:3] + ({**r[3], 'args': [a for a in r[3]['args'] if a.get('flag') != '--image']},) + r[4:]
        return r

    def is_level(self, lv, w):
        """w, said at level lv, is a level (of ours, or one another part answers), not an action."""
        return w in ELSEWHERE or lv in OPEN and w not in ('ls', L.HELP) or level_of(lv + (w,)) is not None

    def help_check(self, argv, out, down):
        """Walk argv level by level -> 0 when it is "<level> help [word...]" or "<action> help" (the lines written), None
        to dispatch it as usual; a word a closed level does not know raises UsageError (exit 2, nothing done). down(argv)
        dispatches a call again from the top: "help <level> ..." goes on as "<level> help ..." ("help" in aos-spec/base/call)."""
        for k, word in enumerate(argv):
            lv = level_of(argv[:k])
            if lv is None or not self.level_here(lv):
                return None
            name = ' '.join(argv[:k])
            rows = [self.row_here(r) for r in WORDS[lv] if self.word_here(lv, L.word_of(r))]      # what this agent does not carry: not listed
            rows.append(L.HELP_ROW)      # help is a word every level takes: listed as the kernel's and the llm kernel's levels list it
            is_level = lambda w, lv=lv: self.is_level(lv, w)
            rc = L.help_at(argv[k:], rows, out, name, lambda a, k=k: down(argv[:k] + a), is_level)
            if rc is not None:
                return rc
            if lv in UNKNOWN and argv[k + 1:k + 2] == [L.HELP]:      # words not known here: "<word> help" is the one line, never sent on as a call
                out.write(L.help_text(rows[:1]))
                return 0
            if lv not in OPEN and word not in [L.word_of(r) for r in WORDS[lv]] + list(HIDDEN.get(lv, ())):
                raise L.unknown_word(word, rows, name)      # one not carried is taken: it goes on to its own explanation
        return None
