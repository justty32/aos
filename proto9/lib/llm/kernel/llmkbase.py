# llmkbase.py: what the parts of the llm kernel share (llm-kernel and its mixins llmkconf, llmksend) -- the flags,
# limits and timeouts, the usage line and the words of help, Bad (a bad call, exit 2) and utc_day.
import re, time

from aoshelp import HELP_ROW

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
USAGE = ('usage: llm models [-j] | presets | status (= state) | call [<preset>] [--model <name>] [flags...] [--from <name>] | queue | '
         'tokens [--day YYYY-MM-DD] | hook ls [-a] | hook <event> add [-b] [-t S] [--name N] <target> | '
         'hook <event> rm <name> | hook <event> ls')

HELP = [('models [-j]', 'list the models: name TAB takes TAB gives back TAB about (- for none; text is not listed)', [
            ('-j', 'one JSON a line: {"name", "media", "media_out", "about"}')]),
        ('presets', 'list the presets'), ('status', 'the llm kernel\'s own status: idle, busy, stopping'),
        ('state', 'the same as status'),
        ('call [<preset>] [--model <name>] [flags...] [--from <name>]', 'send a conversation (JSON on stdin) to a model', [
            ('<preset>', 'a preset name: its model and flags'), ('--model <name>', 'the model, by its name in llm models'),
            ('flags', ' '.join(FLAGS) + ': passed to the model'), ('--from <name>', 'who calls (kept in the ledger)'),
            ('stdin', 'the conversation, JSON')]),
        ('queue', 'list the calls waiting and sending'), ('tokens [--day YYYY-MM-DD]', 'add up a day\'s tokens (UTC)'),
        ('hook', 'the programs run before a call'), HELP_ROW]      # "help" in aos-spec/base/call


class Bad(Exception):
    """A bad call (exit 2, "llm call exit codes" in aos-spec/llm/kernel)."""


def utc_day(t=None):
    return time.strftime('%Y-%m-%d', time.gmtime(t))
