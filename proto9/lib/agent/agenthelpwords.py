# agenthelpwords.py: the body's help levels (WORDS), the levels another part answers, the words taken but not listed, and the level words lead to.
# X's own levels are here; the agent domain's levels are agenthelpagent's, laid in at their place.
# The plugs' rows are laid in by agent_plug.words into Agent.WORDS.
from agenthelpagent import AGENT_WORDS, EVENT
from aos_use import FORMAT

# level (the words from X down to it) -> [(usage, sentence[, details])]; the order is the order help prints.
WORDS = {
    (): [('ctl stop', 'stop this agent (pausing a round is "agent ctl")'),
         ('state', "this proc's state (running); the agent's own state is \"agent status\""),
         ('status', 'the same as state'),
         ('src', 'the source folder this agent was started from'),
         ('log', "the last lines of this agent's log"),
         ('cwd [set <absolute folder>]', 'print the folder the agent works in; cwd set changes it'),
         ('ext ls | add <name> | rm <name>', 'what this level carries'),
         ('kernel', 'the kernel domain: the procs this agent started as a kernel'),
         ('readings <format> [-t <seconds>]', 'who uses what at this agent (its kernel, its llm part), one JSON snapshot a line; '
          'the format: ' + FORMAT),
         ('agent', 'the agent domain: talk to it, steer it, its conversation, model, tools, hooks, timer, mail')],
    ('src',): [('diff', 'what src merge would do now, one line each: take, keep or conflict, then the item (changes nothing)'),
               ('merge ["<item>" ...]', 'take what the source changed since this agent took it, keep what was changed here; with '
                'items (one quoted argument each, as diff prints them) only those, and a conflict named so takes the source\'s')],
    ('ctl',): [('stop', 'stop this agent; the calls in hand are still answered')],
    ('cwd',): [('set <absolute folder>', 'the folder the agent and what it runs work in from now on')],
    **AGENT_WORDS}
HIDDEN = {('ctl',): ('pause', 'resume'), ('agent',): ('state',)}     # taken, not listed (status; refused there)
OPEN = {('agent', 'hook')}     # a level whose next word may be a name (an event), not only its own words
ELSEWHERE = ('kernel', 'ext')  # levels answered by another part; plugs add theirs (PLUG help 'elsewhere')


def level_of(words, table):
    """The level these words lead to (a key of table), or None: not one of ours (kernel, ext, an action's arguments)."""
    t = tuple(words)
    if len(t) == 3 and t[:2] == ('agent', 'hook') and t[2] not in ('ls', 'help'):
        return ('agent', 'hook', EVENT)
    return t if t in table else None

