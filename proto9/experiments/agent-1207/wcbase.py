# wcbase.py: what the parts of the webchat proc W (webchat and its mixins wcconf, wcconv, wcpage) share -- the usage line, the constants, Bad (a bad call, exit 2), parse_flags (flags first, then the words, webchat rule 5), chars() (counted in UTF-16 units, as a page's input box counts), the page's codes and the time format (webchat interface 0.1.0).
import time

USAGE = ('usage: webchat new [--model M] [--effort E] [--from N] | send [--conv ID] [-t S] [--from N] [-j] '
         '[--model M] [--effort E] [words...] | ls [-j] | rm ID | forget ID | queue | limit | status (= state) | '
         'features | models | hook ...')
FROM_MAX = 256           # webchat rule 8
ONLINE_GRACE = 5         # ours (04a): the tab is online this long after its last /script/next ended
MAX_WAIT = 30            # ours: a long poll is held at most this long
MAX_BODY = 8 << 20       # ours: 8 MiB a request
MAX_QUIET = 600          # ours: a tab may say it goes quiet for at most this long
CODES = {'notsent': 1, 'sent': 3, 'gone': 4, 'human': 5}       # 04a: the page's codes -> send's exit codes (rule 6)
CONF_DEFAULT = {'port': 47319, 'limit': 300000, 'running': 1, 'gap': 0, 'timeout': 240, 'token_file': None,
                'max_sends': None, 'features': [], 'gone': 10}
FEATURES = {'rm': 'rm ID takes a conversation off the page',
            'model': 'new and send (without --conv) take --model NAME',
            'effort': 'new and send (without --conv) take --effort LEVEL',
            'models': 'models lists the models the page offers',
            'hook': 'hook: before_send, asked once before a message joins the queue'}


class Bad(Exception):
    """A bad call (exit 2, webchat rule 6)."""


def chars(s):
    """04a: characters are counted in UTF-16 units (an emoji outside the BMP is 2), as a page's input box counts them."""
    return len(s.encode('utf-16-le')) // 2


def ts(t):
    """proc rule 14: UTC, written 2026-12-07T14:46:38Z."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))


VALUED = {'--conv': 'conv', '-t': 'timeout', '--timeout': 'timeout', '--from': 'frm', '--model': 'model',
          '--effort': 'effort'}


def parse_flags(argv, allowed, words=True):
    """Flags first, then the words (webchat rule 5: the first word that is no flag starts the words; "--" ends the
    flags). -> (dict of the flags given, the words)."""
    got, i = {}, 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            i += 1
            break
        if not a.startswith('-') or a == '-':
            break
        if a == '-j' and '-j' in allowed:
            got['j'] = True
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
    if 'frm' in got and not (0 < len(got['frm']) <= FROM_MAX and not any(c.isspace() for c in got['frm'])):
        raise Bad(f'--from is a name of 1 to {FROM_MAX} characters with no blank or TAB')
    if 'timeout' in got:
        try:
            got['timeout'] = float(got['timeout'])
            if not got['timeout'] > 0:
                raise ValueError
        except ValueError:
            raise Bad(f'-t takes a number of seconds above 0, not "{got["timeout"]}"') from None
    return got, rest
