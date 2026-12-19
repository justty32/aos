# agenthelp.py: what each level of a running agent takes -- its "help" lines (usage TAB sentence), a walk down "help <word>...", and the refusal of a word it does not know; a mixin of agent.Agent.
# "help" and "Common exit codes" in aos-spec/base/call: every level answers help (exit 0, one "usage TAB sentence" line a
# word), "help <word>..." goes down to that level or explains that action, "<action> help" explains it too, and a word
# the level does not know is exit 2 with what the level takes (the texts: aoshelp, through aoslib). The kernel domain
# answers its own (kerncalls), each ext level its own (extdom.ExtList.call: it has a .sock of its own too).
import aoslib as L
from aosdeclw import typed
from agenthist import ECA_REFUSED
from mailspool import STATUSES

EVENT = '<event>'
SAY_FLAGS = [('--from <root>', 'who says it: an absolute root, kept with the message'),
             ('--image <abs>', 'a picture to go with it; can be given again'),
             ('--queue', 'take it in only after the round running ends, answered on its own'),
             ('-- <words>', 'everything after -- is words, "help" too; or give the message on stdin')]
SAY_STDIN = ('stdin', 'the message, when no words are given')
SEND_FLAGS = [('--to <root>', "the receiving agent's root (absolute)"),
              ('--re <n>', 'answer letter n of this mailbox (its sender, its topic)'),
              ('--status S', 'required: ' + ' | '.join(STATUSES)),
              ('--topic T', 'which matter it is about; a reply keeps it'),
              ('--keep', 'keep a copy in this mailbox'),
              ('-j', 'stdin is a JSON object (title, text, ...) instead of the text'),
              ('stdin', 'the text of the letter; with -j a JSON object (title, text, ...)'),
              ('example', 'echo hi | aos req X agent mail send --to /abs/root --status DONE hello')]
TIMER_FLAGS = [('--name N', 'its name (letters, digits, _ and -); else t1, t2, ...'),
               ('-t S', 'a run may take at most S seconds (60); then it is ended and counts as failed'),
               ('--missed once|skip', 'runs missed while the agent was stopped: made up once (the default), or not'),
               ('--every D', 'every D from now on: seconds, or with s, m, h, d (90, 10m, 1d)'),
               ('--after D', 'once, D from now'),
               ('--at T', 'once at T (09:00, or ISO 8601 with no blanks); with --every D, every D from T on'),
               ('-- <target> [argv...]', 'what is run: an absolute path or a $AOS_X word, then its arguments'),
               ('stdin', 'kept and given to each run')]
# The typed declarations (a row's 4th element, aos-spec/base/decl-fields: aosdeclw.typed keeps "usage" and "help" as the
# details say): say, mail send, status. Help never prints these; the agent's X/.decl/agent.json carries them.
SAY_TYPES = {'args': typed(SAY_FLAGS, {'--from <root>': {'name': 'from', 'flag': '--from', 'type': 'path'},
                                       '--image <abs>': {'name': 'image', 'flag': '--image', 'type': 'path', 'many': True},
                                       '--queue': {'name': 'queue', 'flag': '--queue', 'type': 'bool'},
                                       '-- <words>': {'name': 'words', 'many': True, 'dashdash': True}}),
             'stdin': {'type': 'text', 'help': SAY_STDIN[1]},
             'stdout': {'type': 'text', 'last': 'the id of the message (m1, m2, ...)'},
             'changes': True}
SEND_TYPES = {'args': typed(SEND_FLAGS, {'--to <root>': {'name': 'to', 'flag': '--to', 'type': 'path'},
                                         '--re <n>': {'name': 're', 'flag': '--re', 'type': 'integer'},
                                         '--status S': {'name': 'status', 'flag': '--status', 'required': True,
                                                        'enum': list(STATUSES)},
                                         '--topic T': {'name': 'topic', 'flag': '--topic'},
                                         '--keep': {'name': 'keep', 'flag': '--keep', 'type': 'bool'},
                                         '-j': {'name': 'json', 'flag': '-j', 'type': 'bool'}},
                            [{'name': 'title', 'many': True,
                              'help': 'the title; without it, the first line of stdin (or "title" in the -j JSON)'}]),
              'stdin': {'type': 'text', 'help': dict(SEND_FLAGS)['stdin']},      # with -j it is JSON: the help says so
              'stdout': {'type': 'text', 'last': "the letter's number in this mailbox"},
              'changes': True}
STATUS_TYPES = {'args': [], 'stdin': None,
                'stdout': {'type': 'lines', 'help': 'idle, busy, paused or stopping; then lines of details'},
                'changes': False}
# level (the words from X down to it) -> [(usage, sentence[, details[, typed fields]])]; the order is the order help prints.
WORDS = {
    (): [('ctl stop', 'stop this agent (pausing a round is "agent ctl")'),
         ('state', "this proc's state (running); the agent's own state is \"agent status\""),
         ('status', 'the same as state'),
         ('src', 'the source folder this agent was started from'),
         ('log', "the last lines of this agent's log"),
         ('cwd [set <absolute folder>]', 'print the folder the agent works in; cwd set changes it'),
         ('ext ls | add <name> | rm <name>', 'what this level carries'),
         ('kernel', 'the kernel domain: the procs this agent started as a kernel'),
         ('agent', 'the agent domain: talk to it, steer it, its conversation, model, tools, hooks, timer, mail'),
         ('eca', 'the CLI screen of this eca: open, close, watch, peek'),
         ('wca', 'the web chat session of this wca: session, new'),
         ('attention', 'the queue for the user behind this node: ask, notify, listen, status'),
         ('llm', 'the llm kernel this object is too: models, call, queue, hold, drop, limit, tokens, hook')],
    ('ctl',): [('stop', 'stop this agent; the calls in hand are still answered')],
    ('cwd',): [('set <absolute folder>', 'the folder the agent and what it runs work in from now on')],
    ('agent',): [('say [flags] <words>', 'give it a message, answered later; prints the message id', SAY_FLAGS + [SAY_STDIN],
                  SAY_TYPES),
                 ('ask [flags] [-t S] [-k] <words>', 'give it a message and wait for the answer', SAY_FLAGS + [
                     ('-t S', 'wait at most S seconds'), ('-k', 'keep waiting when the round stops on a failed model call')]),
                 ('listen <id>', 'wait for the answer to that message'),
                 ('chat [-k] [--from <root>]', 'one message a line on stdin, the answers on stdout', [
                     ('-k', 'keep waiting when a round stops on a failed model call'),
                     ('--from <root>', 'who says every line: an absolute root, kept with each message')]),
                 ('ctl', 'steer the rounds: pause, resume, cancel, retry'),
                 ('status', "the agent's state, one line first, then details", (), STATUS_TYPES),
                 ('history', 'the conversation: ls, append, rm, set, summarize'),
                 ('system [set]', 'print the system text; system set takes a new one on stdin'),
                 ('llm [set | timeout]', 'print the model command; llm set, llm timeout change it'),
                 ('tools', 'the tools the model can call: ls, get, add, rm, call'),
                 ('hook', 'the programs run when an event happens: hook ls, hook <event> add|rm|ls'),
                 ('emit <event>', 'fire an event of your own, its content on stdin'),
                 ('tokens [-j]', 'what the model calls used; -j for JSON'),
                 ('goal', 'a goal it is reminded of until done: set, done, clear, remind'),
                 ('compact [-k N] [words]', 'replace older history with a summary; -k keeps the last lines', [
                     ('-k N', 'keep the last N entries as they are (refused where Claude Code compacts the eca itself)'),
                     ('[words]', 'what the summary should mind, given to the model with the request; or on stdin')]),
                 ('timer', 'calls run at set times: add, rm, ls'),
                 ('mail', 'the mailbox: send, ls, show, rm, put'),
                 ('ext ls | add <name> | rm <name>', 'what the agent level carries')],
    ('agent', 'ctl'): [('pause [-t S]', 'stop at the next point between two steps; -t S waits at most S seconds'),
                       ('resume', 'go on after pause'),
                       ('cancel [<id>]', 'drop the round running and the stopped ones, or one message of them'),
                       ('retry [<id>]', 'run the stopped or parked rounds again')],
    ('agent', 'history'): [('ls [range] [-a|-n N] [-l] [-j] [--tools skip|brief|full]', 'print entries'),
                           ('append [--role R] [--id ID] [--image <abs>]...', 'add one entry, JSON on stdin'),
                           ('rm <range>', 'take entries out'),
                           ('set <n>', 'replace entry n, JSON on stdin'),
                           ('summarize <range>', 'replace a range with one summary, the text on stdin')],
    ('agent', 'system'): [('set', 'replace the system text with stdin')],
    ('agent', 'llm'): [('set <absolute path> [args...]', 'the model command from the next call on; a word $AOS_X or '
                        '$AOS_X/... is kept as written and replaced from the agent\'s env at each call (quote it in a shell)'),
                       ('timeout [<seconds> | default]', 'how long one model call may take')],
    ('agent', 'tools'): [('ls [-j]', 'the tools, one a line'),
                         ('get <name>', 'one tool'),
                         ('add [--name N] [--desc D] [--] <target> [argv...]', 'add a tool; argv needs "--" before the '
                          'target; a word $AOS_X or $AOS_X/... is kept as written and replaced at each run'),
                         ('rm <name>', 'take a tool out'),
                         ('call <name>', 'run a tool as the model would, args JSON on stdin')],
    ('agent', 'hook'): [('ls [-a]', 'each event and how many hooks it has; -a every hook'),
                        (EVENT, 'the hooks of one event: add, rm, ls')],
    ('agent', 'hook', EVENT): [('add [-b] [-t S] [--name N] [--] <target> [argv...]', 'add a hook to this event; argv '
                                'needs "--" before the target; a word $AOS_X or $AOS_X/... is replaced at each run'),
                               ('rm <name>', 'take a hook off this event'),
                               ('ls', 'the hooks of this event')],
    ('agent', 'goal'): [('set [-n N] [-m M] <words>', 'the goal; -n reminders a round, -m in all'),
                        ('done', 'mark the goal done'),
                        ('clear', 'drop the goal'),
                        ('remind [--tools K]', 'remind the model of the goal now')],
    ('agent', 'timer'): [('add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> '
                          '[argv...]', 'a new timer; prints its name', TIMER_FLAGS),
                         ('rm <name>', 'take a timer out'),
                         ('ls [-j]', 'the timers, one a line')],
    ('agent', 'mail'): [('send --to <root> | --re <n> --status S [title...]', 'send a letter, the text on stdin', SEND_FLAGS,
                         SEND_TYPES),
                        ('ls [-a|-n K] [--new] [--in|--out] [--topic T] [-j]', 'the letters, one a line'),
                        ('show [--keep] [-j] <n>', 'print a letter (gone after reading unless --keep)'),
                        ('rm <n>...', 'delete letters'),
                        ('put', 'put a letter (JSON on stdin) into this mailbox; what a sender does')],
    ('eca',): [('open [--wait [S]]', 'open the screen; the last line is its name (aos exec X eca open -a also attaches)'),
               ('close', 'close the screen, keeping the conversation'),
               ('watch', 'follow what it does until this round is answered'),
               ('peek status|usage', 'the answer at once, not queued'),
               ('ext ls | add <name> | rm <name>', 'what the eca level carries'),
               ('claude', 'what Claude Code as this eca is handed: claude ext ls | add <name> | rm <name>')],
    ('eca', 'claude'): [('ext ls | add <name> | rm <name>', 'the items at the claude level (memory, compact); compact is on '
                                                             'unless taken off')],
    ('wca',): [('session [-j]', 'the web chat and the session this agent talks in'),
               ('new', 'from the next model call on, a new session'),
               ('ext ls | add <name> | rm <name>', 'what the wca level carries')]}
HISTORY_ECA = 'the conversation: ls, append (its CLI keeps it: rm, set, summarize are refused on an eca)'     # row_here
HIDDEN = {('ctl',): ('pause', 'resume'), ('agent',): ('state',)}     # taken, not listed (status; refused there)
OPEN = {('agent', 'hook')}     # a level whose next word may be a name (an event), not only its own words
ELSEWHERE = ('kernel', 'ext', 'attention', 'llm')  # levels answered by another part (kerncalls, extdom, attention_plug, the llm part): "help <word>" goes on to them


def level_of(words):
    """The level these words lead to (a key of WORDS), or None: not one of ours (kernel, ext, an action's arguments)."""
    t = tuple(words)
    if len(t) == 3 and t[:2] == ('agent', 'hook') and t[2] not in ('ls', 'help'):
        return ('agent', 'hook', EVENT)
    return t if t in WORDS else None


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
        ("Without image" in aos-spec/agent/image); history without rm, set, summarize on an eca."""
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
            if lv not in OPEN and word not in [L.word_of(r) for r in WORDS[lv]] + list(HIDDEN.get(lv, ())):
                raise L.unknown_word(word, rows, name)      # one not carried is taken: it goes on to its own explanation
        return None
