# agenthelpflags.py: the detail lines (flags, stdin) of the agent's say, ask and mail send rows.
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
