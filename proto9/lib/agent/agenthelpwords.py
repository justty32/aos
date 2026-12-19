# agenthelpwords.py: what each level of a running agent takes (WORDS), the levels another part answers, the words taken but not listed, and the level words lead to.
# X's own levels and the eca, wca levels are here; the agent domain's levels are agenthelpagent's, laid in at their
# place. The mixin that answers help from this table and refuses a word it does not have is agenthelp.
from agenthelpagent import AGENT_WORDS, EVENT
from agenthelptimer import TIMER_WHY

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
    **AGENT_WORDS,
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
HIDDEN = {('ctl',): ('pause', 'resume'), ('agent',): ('state',)}     # taken, not listed (status; refused there)
# a level whose words are not known here (the timer's declaration could not be read): it refuses no word (timer answers
# them) and answers "<word> help" with its one line
UNKNOWN = {('agent', 'timer')} if TIMER_WHY else set()
OPEN = {('agent', 'hook')} | UNKNOWN     # a level whose next word may be a name (an event), not only its own words
ELSEWHERE = ('kernel', 'ext', 'attention', 'llm')  # levels answered by another part (kerncalls, extdom, attention_plug, the llm part): "help <word>" goes on to them


def level_of(words):
    """The level these words lead to (a key of WORDS), or None: not one of ours (kernel, ext, an action's arguments)."""
    t = tuple(words)
    if len(t) == 3 and t[:2] == ('agent', 'hook') and t[2] not in ('ls', 'help'):
        return ('agent', 'hook', EVENT)
    return t if t in WORDS else None

