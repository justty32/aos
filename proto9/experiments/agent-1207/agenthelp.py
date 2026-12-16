# agenthelp.py: what each level of a running agent takes -- its "help" lines and the refusal of a word it does not know; a mixin of agent.Agent.
# "help" and "Common exit codes" in aos-spec/base/call: every level answers help (exit 0, one "word TAB sentence" line a
# word), and a word the level does not know is exit 2 with what the level takes (the texts: aoshelp, through aoslib). The
# kernel domain answers its own (kernlib), each ext level its own (extdom.ExtList.call: it has a .sock of its own too).
import aoslib as L

EVENT = '<event>'
# level (the words from X down to it) -> [(word, sentence)]; the order is the order help prints.
WORDS = {
    (): [('ctl', 'ctl stop: stop this agent (pausing a round is "agent ctl")'),
         ('state', "this proc's state (running); the agent's own state is \"agent status\""),
         ('status', 'the same as state'),
         ('src', 'the source folder this agent was started from'),
         ('log', "the last lines of this agent's log"),
         ('cwd', 'print the folder the agent works in; cwd set <absolute folder> changes it'),
         ('ext', 'what this level carries: ext ls | ext add <name> | ext rm <name>'),
         ('kernel', 'the kernel domain: the procs this agent started as a kernel'),
         ('agent', 'the agent domain: talk to it, steer it, its conversation, model, tools, hooks, timer, mail'),
         ('eca', 'the CLI screen of this eca: open, close, watch, peek'),
         ('wca', 'the web chat session of this wca: session, new')],
    ('ctl',): [('stop', 'stop this agent; the calls in hand are still answered')],
    ('cwd',): [('set', 'set <absolute folder>: the folder the agent and what it runs work in from now on')],
    ('agent',): [('say', 'say <words>: give it a message, answered later; prints the message id'),
                 ('ask', 'ask <words>: give it a message and wait for the answer'),
                 ('listen', 'listen <id>: wait for the answer to that message'),
                 ('chat', 'one message a line on stdin, the answers on stdout'),
                 ('ctl', 'steer the rounds: pause, resume, cancel, retry'),
                 ('status', "the agent's state, one line first, then details"),
                 ('history', 'the conversation: ls, append, rm, set, summarize'),
                 ('system', 'print the system text; system set takes a new one on stdin'),
                 ('llm', 'print the model command; llm set, llm timeout change it'),
                 ('tools', 'the tools the model can call: ls, get, add, rm, call'),
                 ('hook', 'the programs run when an event happens: hook ls, hook <event> add|rm|ls'),
                 ('emit', 'emit <event>: fire an event of your own, its content on stdin'),
                 ('tokens', 'what the model calls used; -j for JSON'),
                 ('goal', 'a goal it is reminded of until done: set, done, clear, remind'),
                 ('compact', 'replace older history with a summary; -k keeps the last lines'),
                 ('timer', 'calls run at set times: add, rm, ls'),
                 ('mail', 'the mailbox: send, ls, show, rm, put'),
                 ('ext', "what the agent level carries: ext ls | ext add <name> | ext rm <name>")],
    ('agent', 'ctl'): [('pause', 'stop at the next point between two steps; -t S waits at most S seconds'),
                       ('resume', 'go on after pause'),
                       ('cancel', 'cancel [<id>]: drop the round running and the stopped ones, or one message of them'),
                       ('retry', 'retry [<id>]: run the stopped or parked rounds again')],
    ('agent', 'history'): [('ls', 'ls [range] [-a|-n N] [-l] [-j] [--tools skip|brief|full]: print entries'),
                           ('append', 'add one entry, JSON on stdin'),
                           ('rm', 'rm <range>: take entries out'),
                           ('set', 'set <n>: replace entry n, JSON on stdin'),
                           ('summarize', 'replace a range with one summary, the text on stdin')],
    ('agent', 'system'): [('set', 'replace the system text with stdin')],
    ('agent', 'llm'): [('set', 'set <absolute path> [args...]: the model command from the next call on'),
                       ('timeout', 'timeout [<seconds> | default]: how long one model call may take')],
    ('agent', 'tools'): [('ls', 'ls [-j]: the tools, one a line'),
                         ('get', 'get <name>: one tool'),
                         ('add', 'add a tool'),
                         ('rm', 'rm <name>: take a tool out'),
                         ('call', 'call <name>: run a tool as the model would, args JSON on stdin')],
    ('agent', 'hook'): [('ls', 'ls [-a]: each event and how many hooks it has; -a every hook'),
                        (EVENT, 'the hooks of one event: add, rm, ls')],
    ('agent', 'hook', EVENT): [('add', 'add a hook to this event'),
                               ('rm', 'rm <name>: take a hook off this event'),
                               ('ls', 'the hooks of this event')],
    ('agent', 'goal'): [('set', 'set <words>: the goal; -n reminders a round, -m in all'),
                        ('done', 'mark the goal done'),
                        ('clear', 'drop the goal'),
                        ('remind', 'remind [--tools K]: remind the model of the goal now')],
    ('agent', 'timer'): [('add', 'add [--name N] (--every D | --after D | --at T) -- <target> [argv...]: a new timer'),
                         ('rm', 'rm <name>: take a timer out'),
                         ('ls', 'ls [-j]: the timers, one a line')],
    ('agent', 'mail'): [('send', 'send --to <root> | --re <n> --status S [title...]: send a letter, the text on stdin'),
                        ('ls', 'ls [-a|-n K] [--new] [--in|--out] [--topic T] [-j]: the letters, one a line'),
                        ('show', 'show [--keep] [-j] <n>: print a letter (gone after reading unless --keep)'),
                        ('rm', 'rm <n>...: delete letters'),
                        ('put', 'put a letter (JSON on stdin) into this mailbox; what a sender does')],
    ('eca',): [('open', 'open [--wait [S]]: open the screen; the last line is its name'),
               ('close', 'close the screen, keeping the conversation'),
               ('watch', 'follow what it does until this round is answered'),
               ('peek', 'peek status|usage: the answer at once, not queued'),
               ('ext', 'what the eca level carries: ext ls | ext add <name> | ext rm <name>'),
               ('claude', 'what Claude Code as this eca is handed: claude ext ls | add <name> | rm <name>')],
    ('eca', 'claude'): [('ext', 'the items at the claude level (memory, compact): ext ls | ext add <name> | ext rm <name>')],
    ('wca',): [('session', 'session [-j]: the web chat and the session this agent talks in'),
               ('new', 'from the next model call on, a new session'),
               ('ext', 'what the wca level carries: ext ls | ext add <name> | ext rm <name>')]}
HIDDEN = {('ctl',): ('pause', 'resume'), ('agent',): ('state',)}     # taken, not listed (status; refused there)
OPEN = {('agent', 'hook')}     # a level whose next word may be a name (an event), not only its own words


def level_of(words):
    """The level these words lead to (a key of WORDS), or None: not one of ours (kernel, ext, an action's arguments)."""
    t = tuple(words)
    if len(t) == 3 and t[:2] == ('agent', 'hook') and t[2] not in ('ls', 'help'):
        return ('agent', 'hook', EVENT)
    return t if t in WORDS else None


class HelpMixin:
    """help at every level of ours and the refusal of an unknown word: a mixin of agent.Agent."""

    def eca_has(self, name):
        """The eca level carries name (X eca ext ls)."""
        with self.cv:
            return name in self.extl.get('eca', ())

    def level_here(self, lv):
        """A level that is there now: eca, wca only while declared, goal and timer only while carried (else the call goes
        on to its own explanation)."""
        if lv == ('eca', 'claude'):
            return self.ext_here('eca') and self.eca_has('claude')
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
        if lv == ('eca',) and w == 'claude':
            return self.eca_has('claude')
        if lv == ('agent',) and w in ('goal', 'compact'):
            return self.has_ext(w)
        if lv == ('agent',) and w == 'timer':
            return self.timer is not None
        if lv == ('agent', 'tools') and w == 'call':
            return self.has_ext('tools-call')
        return True

    def help_check(self, argv, out):
        """Walk argv level by level -> 0 when it is "<level> help" (the lines written), None to dispatch it as usual;
        a word a closed level does not know raises UsageError (exit 2, nothing done)."""
        for k, word in enumerate(argv):
            lv = level_of(argv[:k])
            if lv is None or not self.level_here(lv):
                return None
            name = ' '.join(argv[:k])
            rows = [(w, t) for w, t in WORDS[lv] if self.word_here(lv, w)]      # what this agent does not carry: not listed
            if word == L.HELP:
                return L.answer_help(argv[k:], rows, out, name)
            if lv not in OPEN and word not in [w for w, _ in WORDS[lv]] + list(HIDDEN.get(lv, ())):
                raise L.unknown_word(word, rows, name)      # one not carried is taken: it goes on to its own explanation
        return None
