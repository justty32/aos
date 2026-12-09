# llmkbase.py: what the parts of the llm kernel (llm-kernel and its mixins llmkconf, llmksend, llmkhook) share (from llm-kernel, 12-09: the 300-line limit) -- the flags, limits and timeouts, the usage line, Bad (a bad call, exit 2) and utc_day.
import re, time

FLAGS = {'--temperature': ('temperature', float), '--top-p': ('top_p', float), '--top-k': ('top_k', int),
         '--max-tokens': ('max_tokens', int), '--effort': ('effort', str)}      # llm kernel rule 3: the flags the spec names
EVENTS = ['before_call']       # llm kernel rule 15: the only event; no emit
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
LIMIT = 2                      # ours: at most 2 sending at once unless conf.json says "limit" (llm kernel rule 4)
MODEL_TIMEOUT = 300            # ours: a model call taking longer is cut (exit 1); "timeout" per model in conf.json
KILL_GRACE = 3                 # ours: on SIGTERM (kernel kill gives 5 s) the ones in flight get 3 s, then they are cut
HOOK_TIMEOUT = 60              # hook rules 8, 9
FROM_MAX = 256                 # llm kernel rule 3
TAIL = 20                      # llm kernel rule 5: at most 20 lines of what a failed model printed
KEY_TO_ENV = 'LLM_API_KEY'     # ours: the env name a self-executed model gets its key in (rule 9), unless "key_to_env"
DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
USAGE = ('usage: llm models | presets | status (= state) | call [<preset>] [--model <name>] [flags...] [--from <name>] | queue | '
         'tokens [--day YYYY-MM-DD] | hook ls [-a] | hook <event> add [-b] [-t S] [--name N] <target> | '
         'hook <event> rm <name> | hook <event> ls')


class Bad(Exception):
    """A bad call (exit 2, llm kernel rule 5)."""


def utc_day(t=None):
    return time.strftime('%Y-%m-%d', time.gmtime(t))
