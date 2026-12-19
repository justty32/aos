# agenthelpflags.py: the detail lines (flags, stdin) and the typed declarations of the agent's say, ask, mail send and status rows.
# The typed declarations (a row's 4th element, aos-spec/base/decl-fields: aosdeclw.typed keeps "usage" and "help" as the
# details say): say, mail send, status. Help never prints these; the agent's X/.decl/agent.json carries them.
from aosdeclw import typed
from mailspool import STATUSES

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
