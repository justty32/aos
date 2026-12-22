# agentbaseconst.py: the constants every part of the running agent shares: events, env names, exit codes, timeouts, timer, mail, media and compact settings.
import re

import aos_path


# "Built-in events" in aos-spec/agent/hook: the built-in events (12; "llm": "The llm event" in aos-spec/agent/tokens).
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'cancelled', 'started', 'parked', 'llm',
          'before_received', 'before_tool', 'before_llm']
BEFORE_EVENTS = [e for e in EVENTS if e.startswith('before_')]     # "before_ is reserved for built-ins" in aos-spec/agent/hook
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
GOAL_HOOKS = {'done': ('goal_remind', aos_path.prog('goal_remind'))}      # "goal set" in aos-spec/agent/goal: event -> (hook name, target)
GOAL_TOOL = aos_path.prog('goal_done')
SELF_ENV = 'AOS_AGENT_SELF'   # "Calling a tool" in aos-spec/agent: put in the env of the tools it calls = this agent's root (absolute)
PROC_ENV = 'AOS_PROC_SELF'    # "exec" in aos-spec/proc/kernel: kernel exec runs the target with no argv and this = the proc's root (absolute)
HOOK_ENV = 'AOS_HOOK_EVENT'   # "Registering hooks" in aos-spec/agent/hook: put in the env of a hook = the event's name (built-in and emitted alike)
MAX_WARNINGS = 10      # status keeps the last 10 distinct warnings (lines after the first)
LLM_TIMEOUT, TOOL_TIMEOUT, HOOK_TIMEOUT = 300, 300, 60    # llm: "llm timeout" in aos-spec/agent/timeout; tool: ours (no spec); hook: "Blocking hooks" in aos-spec/proc/hook
ECA_LLM_TIMEOUT = 10800    # "The CLI adapter's limit" in aos-spec/agent/eca/timeout: an eca's llm (a CLI adapter doing the whole turn) gets 3 hours
LOG = {'on': False}     # a running agent logs into PROC/log (its own file); a one-shot or read-only S command logs nowhere
ASK_TIMEOUT = 600      # "ask waits too long" in aos-spec/agent: ask -t default
GOAL_NUDGES = 3        # "goal set" in aos-spec/agent/goal: -n default
TIMED_OUT = 124        # our exit code for an ask that timed out and was withdrawn (as timeout(1))
TAKEN = 3              # "Exit code tells success" in aos-spec/agent: taken (the sentence or the request), not done yet; do not send it again
TOOL_FAILED = 4        # "Exit code 4" in aos-spec/agent/tools-call: the tool ran but failed (it may have done part of it)
LLM_PARKED = 3         # "Exit code" in aos-spec/llm: taken, no answer yet -> parked ("Park when the llm returns 3" in aos-spec/agent/park)
TIMERPROC = aos_path.prog('timerproc')      # "The timer proc" in aos-spec/agent/timer
MAIL_EXEC = aos_path.prog('mail-exec')      # "The delivery program is always there" in aos-spec/agent/mail: X/agent/mail/.exec is a stub of it (aos_mt.place_stub)
TIMER_WAIT = 15        # ours: a timer command waits at most 15 s for the timer proc to be up ("timer when agent stops and starts" in aos-spec/agent/timer)
TIMER_TRIES = 3        # "When the timer proc crashes" in aos-spec/agent/timer: three failed starts in a row and it is not started again
TIMER_FAILED_START = 5     # ours: a timer proc that ends before it says it is up, or within 5 s, did not come up
MEDIA_MAX_BYTES = 5 << 20     # "Attaching images" in aos-spec/agent/image (the limits are ours): one picture at most 5 MiB ...
MEDIA_MAX_COUNT = 8           # ... and at most 8 pictures in one message
COMPACT_WAIT = 300     # "Time limit before the model call" in aos-spec/agent/compact: compact waits for its turn at most min(the llm limit, 300) s before the model call
COMPACT_KEEP = 6       # "Which part is replaced" in aos-spec/agent/compact: the last K entries stay (6 by default)
COMPACT_ASK = ('Write a summary of the conversation above. It will replace those entries in the history, so keep what is '
               'needed to go on: facts, decisions, names, file paths, numbers, and what is still to be done. Reply with the '
               'summary only.')      # "Writing the summary" in aos-spec/agent/compact: the English asking for it (the caller's instructions follow it)
