# llmkbase.py: what the parts of the llm kernel share (llmkpart and its mixins llmkconf, llmksend) -- the flags,
# limits and timeouts, the usage line and the words of help, Bad (a bad call, exit 2), utc_day, num (a finite number:
# limits.json, notify.json, window.json), and button_args (the words of hold, go, drop, move_to, limit set, quiet).
import re, time

from aos_args import UsageError
from aos_limit import num, to_num      # a finite number (limits.json, notify.json, window.json), a word as one; here for the ones that import them from llmkbase
from aos_help import HELP_ROW

FLAGS = {'--temperature': ('temperature', float), '--top-p': ('top_p', float), '--top-k': ('top_k', int),
         '--max-tokens': ('max_tokens', int), '--effort': ('effort', str)}      # "llm call flags" in aos-spec/llm/kernel: the flags the spec names
EVENTS = ['before_call']       # "before_call" in aos-spec/llm/kernel/hook: the only event; no emit
LIMIT = 2                      # ours: at most 2 sending at once unless conf.json says "limit" ("llm limit" in aos-spec/llm/kernel/impl)
MODEL_TIMEOUT = 300            # ours: a model call taking longer is cut (exit 1); "timeout" per model in conf.json
KILL_GRACE = 3                 # ours: on SIGTERM (kernel kill gives 5 s) the ones in flight get 3 s, then they are cut
FROM_MAX = 256                 # "llm call --from" in aos-spec/llm/kernel
TAIL = 20                      # "stdout on non-zero" in aos-spec/llm/kernel: at most 20 lines of what a failed model printed
KEY_TO_ENV = 'LLM_API_KEY'     # ours: the env name a self-executed model gets its key in ("Keys for another llm" in aos-spec/llm/kernel/key), unless "key_to_env"
DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
USAGE = ('usage: llm models [-j] | presets | status (= state) | reload [--from <name>] | call [<preset>] [--model <name>] [flags...] [--from <name>] | queue | '
         'hold [<duration>] [reason...] [--from <name>] | go [--from <name>] | drop <number> [reason...] [--from <name>] | '
         'move_to <number> [<position>] [--from <name>] | quiet [<duration>] [reason...] [--from <name>] | '
         'quiet off [--from <name>] | limit ls | limit set <number> <max> [--from <name>] | '
         'tokens [--day YYYY-MM-DD] | readings <format> | hook ls [-a] | hook <event> add [-b] [-t S] [--name N] [--content] <target> | '
         'hook <event> rm <name> | hook <event> ls')
FROM_ROW = ('--from <name>', 'who presses it (kept in the log; X\'s root or a path under it is X itself)')

HELP = [('models [-j]', 'list the models: name TAB takes TAB gives back TAB about (- for none; text is not listed)', [
            ('-j', 'one JSON a line: {"name", "media", "media_out", "about"}')]),
        ('presets', 'list the presets: name TAB model TAB flags TAB about'), ('status', 'the llm kernel\'s own status: idle, busy, stopping'),
        ('state', 'the same as status'),
        ('reload [--from <name>]', 'read the model list again now: models, presets, keys (not "limit"); all or nothing', [FROM_ROW]),
        ('call [<preset>] [--model <name>] [flags...] [--from <name>]', 'send a conversation (JSON on stdin) to a model', [
            ('<preset>', 'a preset name: its model and flags'), ('--model <name>', 'the model, by its name in llm models'),
            ('flags', ' '.join(FLAGS) + ': passed to the model'), ('--from <name>', 'who calls (kept in the ledger); without it, "agent" in stdin'),
            ('stdin', 'the conversation, JSON')]),
        ('queue', 'list the calls sending and waiting: number, state, seconds, model, name, bytes, messages; the first line says a hold'),
        ('hold [<duration>] [<reason>...] [--from <name>]', 'stop sending onward: calls in flight finish, waiting and new ones wait', [
            ('<duration>', 'it releases itself then: 90, 90s, 10m, 2h, 1d; none = until go'),
            ('<reason>', 'one short sentence, shown in llm queue (no content of calls)'), FROM_ROW]),
        ('go [--from <name>]', 'release the hold: the waiting calls are sent in order', [FROM_ROW]),
        ('drop <number> [<reason>...] [--from <name>]', 'drop one call: waiting, or cut while being sent; its caller gets 5', [
            ('<number>', 'the call\'s number in llm queue'), ('<reason>', 'one short sentence; its caller reads it'), FROM_ROW]),
        ('move_to <number> [<position>] [--from <name>]', 'move a waiting call to that place among the waiting calls', [
            ('<number>', 'the call\'s number in llm queue'),
            ('<position>', '0 (the default) first, 1 second, ...; -1 last, -2 the one before; out of range: the nearest end'),
            FROM_ROW]),
        ('quiet [<duration>|off] [<reason>...] [--from <name>]', 'no notices to X\'s agent for a while (memory only: '
                                                                  'gone at a restart; letters to the window still go)', [
            ('<duration>', 'how long: 90, 90s, 10m, 2h, 1d; none = until quiet off'), ('off', 'end quiet now'),
            ('<reason>', 'one short sentence, kept in the log'), FROM_ROW]),
        ('limit', 'the limit table (limits.json): ls, set'),
        ('tokens [--day YYYY-MM-DD]', 'add up a day\'s tokens (UTC)'),
        ('readings <format>', 'typed readings, one JSON line per caller and model: llm.tokens/v1'),
        ('hook', 'the programs run before a call'), HELP_ROW]      # "help" in aos-spec/base/call


class Bad(Exception):
    """A bad call (exit 2, "llm call exit codes" in aos-spec/llm/kernel)."""


def caller(req, frm):
    """The caller's name ("llm call --from" in aos-spec/llm/kernel): --from when given, else "agent" in stdin, else '-'. Raises Bad."""
    if frm != '-' or 'agent' not in req:
        return frm
    a = req['agent']
    if not isinstance(a, str) or not a or len(a) > FROM_MAX or any(c.isspace() for c in a):
        raise Bad(f'"agent" in stdin is a name of 1 to {FROM_MAX} characters, no blanks')
    return a


def utc_day(t=None):
    return time.strftime('%Y-%m-%d', time.gmtime(t))


NEG_RE = re.compile(r'^-\d+$')      # a negative number is a word, not a flag (move_to 3 -1)


def button_args(argv, what):
    """The words of a button (hold, go, drop, move_to, limit set, quiet): --from <name> (or --from=<name>) anywhere, "-1" and
    the like are words, any other word starting with "-" is an unknown flag, after "--" all is words.
    -> (words, the name given or '-'). Raises UsageError (exit 2)."""
    words, frm, i = [], '-', 0
    while i < len(argv):
        a = argv[i]
        if a == '--':
            words += argv[i + 1:]
            break
        if a == '--from' or a.startswith('--from='):
            if a == '--from' and i + 1 >= len(argv):
                raise UsageError(f'llm {what}: --from needs a name (nothing done)')
            frm = a[len('--from='):] if '=' in a else argv[i + 1]
            i += 1 if '=' in a else 2
            if not frm or len(frm) > FROM_MAX or any(c.isspace() for c in frm):
                raise UsageError(f'llm {what}: --from is a name of 1 to {FROM_MAX} characters, no blanks (nothing done)')
            continue
        if a.startswith('-') and not NEG_RE.match(a):
            raise UsageError(f'llm {what}: unknown flag "{a}" (nothing done; put words starting with "-" after --)')
        words.append(a)
        i += 1
    return words, frm
