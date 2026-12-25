# wcbase.py: what the parts of the webchat proc W (webchat and its mixins) share: the words of help, constants, Bad, parse_flags.
# The words of the webchat level ("help" in aos-spec/base/call), the constants (keep-or-delete: current, kept, removing,
# rm-by-hand), Bad (a wrong call, exit 2), parse_flags ("The message" in spec webchat/main-detail: flags first, then the
# words), chars() ("Character total": UTF-16 units, as a page's input box counts), the page's codes and NOID (the
# script's word for a sent chat with no id yet), the time format.

from aos_args import CALLER_MAX, CALLER_RULE, caller_why
from aos_time import utc_iso
from aos_help import HELP_ROW, word_of

# "webchat send help": send's flags, one a line ("help" in aos-spec/base/call); --model, --effort only when had.
SEND_HELP = [('--session ID', 'send after that conversation'),
             ('--new', 'open a new conversation and send to it'),
             ('--throwaway', 'open a new conversation, send, and W deletes it once answered'),
             ('--keep', 'the conversation W would delete this time stays, kept'),
             ('-t S', '(--timeout S) wait at most S seconds, counted from when W receives the call'),
             ('--from NAME', f'the name the caller gives itself (1 to {CALLER_MAX} bytes, no TAB, newline or control character; a space may be in it)'),
             ('-j', 'print one line of JSON: {"session", "text"}'),
             ('--model NAME', 'the model of a new conversation (with --new or --throwaway)'),
             ('--effort LEVEL', 'the thinking level of a new conversation (with --new or --throwaway)'),
             ('-- <words>', 'the words after -- are the message, "help" too; or give it on stdin')]
# The words of the webchat level: help prints them, a word not here is exit 2 ("help" in aos-spec/base/call). OPTIONAL
# ones are listed only when conf "features" has them ("Optional items" in spec webchat/optional); models never.
HELP = [('send [--session ID | --new | --throwaway] [--keep] [-t S] [--from NAME] [-j] [--model M] [--effort E] [words...]',
         'send one message (stdin, or words after the flags) and print the answer', SEND_HELP),
        ('ls [-j]', 'the conversations W knows, one a line; -j for JSON'),
        ('rm ID', 'delete that conversation from the page'),
        ('forget ID', 'W no longer knows that conversation; the page is not touched'),
        ('queue', 'the messages being sent and waiting'),
        ('limit', 'the most characters one message, and one conversation, may have (- for none)'),
        ('status', "W's state in the webchat domain: offline, idle, busy or stopping"),
        ('state', 'the same as status'),
        ('features', 'what this webchat proc does beyond the required, one a line'),
        ('hook', 'the programs run before a message enters the queue (before_send)'),
        ('reload-page [-t S]', "have the tab reload the page (W's own)"),
        HELP_ROW]
OPTIONAL = {'rm': 'rm', 'hook': 'hook', 'reload-page': 'reload-page', 'models': 'models'}   # word -> feature name


def help_rows(features):
    """HELP as this W has it: the OPTIONAL words and send's --model, --effort only when features has them."""
    def had(w):
        return w not in OPTIONAL or OPTIONAL[w] in features
    flags = [r for r in SEND_HELP if word_of(r) not in ('--model', '--effort') or word_of(r)[2:] in features]
    return [(r[0], r[1], flags) if word_of(r) == 'send' else r for r in HELP if had(word_of(r))]
ONLINE_GRACE = 5         # ours: the tab is online this long after its last /script/next ended
MAX_WAIT = 30            # ours: a long poll is held at most this long
MAX_BODY = 8 << 20       # ours: 8 MiB a request
MAX_TIMEOUT = 1e9        # ours: the biggest -t (about 30 years); "inf" and "nan" are not numbers of seconds
MAX_QUIET = 600          # ours: a tab may say it goes quiet for at most this long
CODES = {'notsent': 1, 'bad': 2, 'sent': 3, 'gone': 4, 'human': 5}   # the page's codes -> "send's exit codes";
# bad: nothing sent, the page cannot do what the job asks (a model or effort it cannot pick, over the limit)
NOANS = 7                # send's exit code for "sent, but no complete answer"; inside W a job still ends with 3 (base's 3 is not ours)


def wire(rc):
    """A job's internal result code -> the exit code the caller gets (3 -> NOANS)."""
    return NOANS if rc == 3 else rc


NOID = 'aos-no-id'       # what the tab says for a chat it sent to but whose id it has not seen: W takes it as no id
OVER = 6                 # "Does not fit": what the conversation holds and this message are over the limit
CONF_DEFAULT = {'port': 41319, 'limit': 300000, 'running': 1, 'gap': 0, 'timeout': 240, 'token_file': None,
                'max_sends': None, 'max_sessions': 8, 'features': [], 'gone': 10}
FEATURES = {'rm': 'rm ID takes a session off the page',
            'model': 'send --new and send --throwaway take --model NAME',
            'effort': 'send --new and send --throwaway take --effort LEVEL',
            'hook': 'hook: before_send, asked once before a message joins the queue',
            'reload-page': 'reload-page [-t S] has the tab reload the page (W\'s own; a script 0.3.9 or later)'}


CURRENT, KEPT, REMOVING, BYHAND = 'current', 'kept', 'removing', 'rm-by-hand'    # "Keep-or-delete" in spec webchat/main-stage
RM_TRIES = 5             # ours: W tries to take a removing session off the page this many times, then it is rm-by-hand
RM_WAIT = 2              # ours: seconds before the first try again, doubled after each (at most RM_WAIT_MAX)
RM_WAIT_MAX = 60


class Bad(Exception):
    """A wrong call (exit 2, "send's exit codes")."""


def chars(s):
    """"Character total": characters are counted in UTF-16 units (an emoji outside the BMP is 2), as a page's input box counts them."""
    return len(s.encode('utf-16-le')) // 2


def ts(t):
    """The time of a log line ("Format" in aos-spec/proc/log): UTC, written 2026-12-07T14:46:38Z."""
    return utc_iso(t)


BOOL = {'-j': 'j', '--new': 'new', '--throwaway': 'throwaway', '--keep': 'keep'}
VALUED = {'--session': 'session', '-t': 'timeout', '--timeout': 'timeout', '--from': 'frm', '--model': 'model',
          '--effort': 'effort'}


def parse_flags(argv, allowed, words=True):
    """Flags first, then the words ("The message" in spec webchat/main-detail: the first word that is no flag starts
    the words; "--" ends the flags). -> (dict of the flags given, the words)."""
    got, i = {}, 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            i += 1
            break
        if not a.startswith('-') or a == '-':
            break
        if a in BOOL and a in allowed:
            got[BOOL[a]] = True
            i += 1
            continue
        k, eq, v = a.partition('=')
        if k not in VALUED or k not in allowed:
            raise Bad(f'unknown flag "{a}"')
        if not eq:
            if i + 1 >= len(argv):
                raise Bad(f'{k} takes a value')
            v, i = argv[i + 1], i + 1
        got[VALUED[k]] = v
        i += 1
    rest = argv[i:]
    if rest and not words:
        raise Bad(f'unexpected "{rest[0]}"')
    why = caller_why(got['frm']) if 'frm' in got else ''      # "--from" in spec webchat/main-queue
    if why:
        raise Bad(f'--from is {CALLER_RULE}: {why}')
    if 'timeout' in got:
        try:
            got['timeout'] = float(got['timeout'])
            if not 0 < got['timeout'] <= MAX_TIMEOUT:      # inf and nan would overflow the timer once the job is taken
                raise ValueError
        except ValueError:
            raise Bad(f'-t takes a number of seconds above 0 (and finite), not "{got["timeout"]}"') from None
    return got, rest
