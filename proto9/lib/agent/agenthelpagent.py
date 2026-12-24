# agenthelpagent.py: the rows of the agent domain's levels (X agent ...), in the order help prints them, and the history row's text on an eca.
# The rows extensions bring (goal, compact, timer, mail) are their PLUG's 'help' (agent_plug.words).
from agenthelpflags import SAY_FLAGS, SAY_STDIN

EVENT = '<event>'
TERMINAL = '(in a terminal it waits until Ctrl-D)'
RANGE_LINE = ('range', 'N, A-B or A-; a negative number counts from the end: -1 the last, -3- the last three, 2--2 from 2 to the one '
              'before the last')      # "Ranges" in aos-spec/agent/detail
N_LINE = ('n', 'an entry number; a negative number counts from the end (-1 is the last)')
AGENT_WORDS = {
    ('agent',): [('say [flags] <words>', 'give it a message, answered later; prints the message id', SAY_FLAGS + [SAY_STDIN]),
                 ('ask [flags] [-t S] [-k] <words>', 'give it a message and wait for the answer', SAY_FLAGS + [
                     ('-t S', 'wait at most S seconds'), ('-k', 'keep waiting when the round stops on a failed model call')]),
                 ('listen [<id>]', 'the answer to that message; without an id, the earliest reply not yet heard, or else the answer to the earliest message still waiting'),
                 ('chat [-k] [--from <root>]', 'one message a line on stdin, the answers on stdout', [
                     ('-k', 'keep waiting when a round stops on a failed model call'),
                     ('--from <root>', 'who says every line: an absolute root, kept with each message')]),
                 ('ctl', 'steer the rounds: pause, resume, cancel, retry'),
                 ('status', "the agent's state, one line first, then details"),
                 ('history', 'the conversation: ls, append, rm, set, summarize'),
                 ('clear', 'start a new conversation: history emptied; goal, tools, mail and counters kept'),
                 ('system [set]', 'print the system text; system set takes a new one on stdin'),
                 ('llm [set | timeout]', 'print the model command; llm set, llm timeout change it'),
                 ('tools', 'the tools the model can call: ls, get, add, rm, call'),
                 ('hook', 'the programs run when an event happens: hook ls, hook <event> add|rm|ls'),
                 ('emit <event>', 'fire an event of your own, its content on stdin'),
                 ('tokens [-j]', 'what the model calls used; -j for JSON'),
                 ('ext ls | add <name> | rm <name>', 'what the agent level carries')],
    ('agent', 'ctl'): [('pause [-t S]', 'stop at the next point between two steps; -t S waits at most S seconds'),
                       ('resume', 'go on after pause'),
                       ('cancel [<id>]', 'drop the round running and the stopped ones; with an id, one message that waits (not yet taken in, or stopped)'),
                       ('retry [<id>]', 'run the stopped or parked rounds again')],
    ('agent', 'history'): [('ls [range] [-a|-n N] [-l] [-j] [--tools skip|brief|full]', 'print entries with their numbers', [RANGE_LINE]),
                           ('append [--role R] [--id ID] [--image <abs>]...', 'add one entry at the end, the text read from stdin ' + TERMINAL),
                           ('rm <range> | --all', 'take out a range of entries, or all of them with --all', [RANGE_LINE]),
                           ('set <n>', 'replace entry n with the text read from stdin ' + TERMINAL, [N_LINE]),
                           ('summarize [--role R] <range>', 'replace a range with one entry holding the text read from stdin, no model '
                            'is called ' + TERMINAL, [RANGE_LINE, ('model', 'none is called; for a model-written summary use agent compact '
                                                                    '(if this agent has compact)')])],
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
    ('agent', 'hook'): [('ls [-a|-l]', 'each event and how many hooks it has; -a every hook; -l its time limit in seconds too'),
                        (EVENT, 'the hooks of one event: add, rm, ls')],
    ('agent', 'hook', EVENT): [('add [-b] [-t S] [--name N] [--] <target> [argv...]', 'add a hook to this event; argv '
                                'needs "--" before the target; a word $AOS_X or $AOS_X/... is replaced at each run'),
                               ('rm <name>', 'take a hook off this event'),
                               ('ls [-l]', 'the hooks of this event')]}
HISTORY_ECA = 'the conversation: ls, append (its CLI keeps it: rm, set, summarize are refused on an eca; clear starts a new one)'     # row_here
