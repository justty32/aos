# agenthelpagent.py: the rows of the agent domain's levels (X agent ...), in the order help prints them, and the history row's text on an eca.
# Each level: [(usage, sentence[, details[, typed fields]])] (aoshelp). The timer's rows are agenthelptimer's; the flag
# lines and typed declarations of say, ask, mail send, status are agenthelpflags'.
from agenthelpflags import SAY_FLAGS, SAY_STDIN, SAY_TYPES, SEND_FLAGS, SEND_TYPES, STATUS_TYPES
from agenthelptimer import TIMER_ROW, TIMER_ROWS

EVENT = '<event>'
AGENT_WORDS = {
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
                 TIMER_ROW,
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
    ('agent', 'timer'): TIMER_ROWS,
    ('agent', 'mail'): [('send --to <root> | --re <n> --status S [title...]', 'send a letter, the text on stdin', SEND_FLAGS,
                         SEND_TYPES),
                        ('ls [-a|-n K] [--new] [--in|--out] [--topic T] [-j]', 'the letters, one a line'),
                        ('show [--keep] [-j] <n>', 'print a letter (gone after reading unless --keep)'),
                        ('rm <n>...', 'delete letters'),
                        ('put', 'put a letter (JSON on stdin) into this mailbox; what a sender does')]}
HISTORY_ECA = 'the conversation: ls, append (its CLI keeps it: rm, set, summarize are refused on an eca)'     # row_here
