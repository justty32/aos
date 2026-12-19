# agentbase.py: what every part of the running agent (agent.py and its agent*.py mixins) shares: constants, log, checks, texts.
# The constants: built-in events, env names, exit codes, timeouts, the timer, mail and compact settings; the process log;
# the event id checks; the English texts of ask/stop, --from; small helpers (reply with the exit code, ranges, read/write a file).
import errno, json, os, re

import aoslib as L
import aospath


# "Built-in events" in aos-spec/agent/hook: the built-in events (12; "llm": "The llm event" in aos-spec/agent/tokens).
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'cancelled', 'started', 'parked', 'llm',
          'before_received', 'before_tool', 'before_llm']
BEFORE_EVENTS = [e for e in EVENTS if e.startswith('before_')]     # "before_ is reserved for built-ins" in aos-spec/agent/hook
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
GOAL_HOOKS = {'done': ('goal_remind', aospath.prog('goal_remind'))}      # "goal set" in aos-spec/agent/goal: event -> (hook name, target)
GOAL_TOOL = aospath.prog('goal_done')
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
TIMERPROC = aospath.prog('timerproc')      # "The timer proc" in aos-spec/agent/timer
MAIL_EXEC = aospath.prog('mail-exec')      # "The delivery program is always there" in aos-spec/agent/mail: X/agent/mail/.exec links here
TIMER_WAIT = 15        # ours: a timer command waits at most 15 s for the timer proc to be up ("timer when agent stops and starts" in aos-spec/agent/timer)
TIMER_TRIES = 3        # "When the timer proc crashes" in aos-spec/agent/timer: three failed starts in a row and it is not started again
TIMER_FAILED_START = 5     # ours: a timer proc that ends before it says it is up, or within 5 s, did not come up
MEDIA_MAX_BYTES = 5 << 20     # "Attaching images" in aos-spec/agent/image (the limits are ours): one picture at most 5 MiB ...
MEDIA_MAX_COUNT = 8           # ... and at most 8 pictures in one message
COMPACT_KEEP = 6       # "Which part is replaced" in aos-spec/agent/compact: the last K entries stay (6 by default)
COMPACT_ASK = ('Write a summary of the conversation above. It will replace those entries in the history, so keep what is '
               'needed to go on: facts, decisions, names, file paths, numbers, and what is still to be done. Reply with the '
               'summary only.')      # "Writing the summary" in aos-spec/agent/compact: the English asking for it (the caller's instructions follow it)


def log(msg):
    """The process log: a running agent writes its own, PROC/log (the kernel keeps none of a target's output: "No log by
    default" in aos-spec/proc/kernel/log); a one-shot has no PROC, so nothing. Never the output of a call: warnings go into status."""
    if LOG['on']:      # "Where the content comes from", "Format" in aos-spec/proc/log: "<time> agent: <one sentence>" on our stderr, which the kernel joined to PROC/log
        L.logline('agent', msg)


def not_absolute(what, path):
    """llm set, tools add, hook add (as kernel exec/add): only absolute paths; one that does not start
    with "/" and has "://" is not a unix path ("How absolute paths are recognized" in aos-spec/proc), and what the agent calls is a root, a unix path.
    -> (exit code, English stdout) or None."""
    return L.path_check(what, path, 'the agent calls roots, which are unix paths (give an absolute one)')


def check_event(ev):
    """The rules for an event id ("Events" in aos-spec/proc/hook); any valid id can take hooks, not only the eight in EVENTS."""
    if not EVENT_RE.match(ev or ''):
        return f'bad event id "{ev}": only letters, digits, _ and -'
    if ev in ('ls', 'help'):      # "List the events" in aos-spec/proc/hook: ls and help are words of the hook level
        return f'an event cannot be called "{ev}"'
    return None


def check_hook_event(ev):
    """"before_ is reserved for built-ins" in aos-spec/agent/hook: before_ names are kept for the built-in ones: a hook on a before_ event that does not exist is refused."""
    if ev.startswith('before_') and ev not in BEFORE_EVENTS:
        return (f'"{ev}" is not a built-in before_ event; before_ names are kept for the agent\'s own, and the ones there '
                f'are: {" ".join(BEFORE_EVENTS)}')
    return None


def check_emit(ev):
    """"emit" in aos-spec/agent/hook: what `agent emit` may not send -> (exit code, reason) or None."""
    bad = check_event(ev)
    if bad:
        return 2, bad
    if ev in EVENTS:
        return 1, f'cannot emit "{ev}": the {len(EVENTS)} built-in events ({" ".join(EVENTS)}) are the agent\'s own'
    if ev.startswith('before_'):
        return 1, f'cannot emit "{ev}": before_ events cannot be emitted'
    return None


def ask_timeout_text(t, mid, where, root):
    """"ask waits too long" in aos-spec/agent: the English stdout of an ask that timed out. where: 'gate' | 'queue' | 'next' (withdrawn: exit 124)
    or 'round' | 'stalled:<reason>' (taken in: exit 3, the last line is the id)."""
    head = f'ask timed out after {t:g}s. '
    if where == 'gate':
        return (head + 'The message had not been taken in yet (it was still waiting on the before_received hooks, so it never got '
                'an id), so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still '
                'want an answer.')
    if where.startswith('stalled'):
        return (head + f'The message (id {mid}) was taken in, but its round stopped without an answer '
                f'({where[len("stalled:"):] or "the model call failed or was blocked"}). It stays in the history and goes to '
                f'the model again with the next message said to the agent, and gets that answer. Use "{root} agent listen '
                f'{mid}" to get it later, or "{root} agent ctl cancel" before then to drop it.\n{mid}')
    if where in ('queue', 'next'):
        at = ('it was still waiting in the queue (--queue) for the current round to finish' if where == 'queue'
              else 'it was waiting for the agent\'s next call to the model')
        return (head + f'The message (id {mid}) had not been taken in yet ({at}), so it was withdrawn: the agent never saw it '
                'and will not answer it. Say or ask again if you still want an answer.')
    return (head + f'The message (id {mid}) was already taken into the current round, so it could not be withdrawn: the agent '
            f'may still answer it. Use "{root} agent listen {mid}" to get the answer later, or "{root} agent ctl cancel" to '
            f'drop the whole round (and every message in it).\n{mid}')


def ask_stalled_text(reason, mid, root, pictures=0, eca=False):
    """"ask on a failed llm call" in aos-spec/agent: an ask (no -k) whose round stopped (llm failed / blocked) ends at once
    with exit 3 (taken, do not send it again). "llm failed|blocked: <reason>" (the reason as it is, any number of lines);
    then, in English, what became of the message; the last line is its id. pictures: how many entries (history, messages
    not taken in) carry pictures; with some, a failed call says the other two ways out ("When the llm takes no images"
    in aos-spec/agent/image); eca: X is an eca, whose history rm is refused (aos-spec/agent/eca)."""
    why = ('a before_llm hook blocked the model call' if reason.startswith('llm blocked:')
           else 'the model call did not go through')
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe round that took in this message (id {mid}) stopped without an answer: {why}. The message is not lost: '
            f'it stays in the history and goes to the model again with the next message said to the agent, which answers it '
            f'too (one answer for all of them). Use "{root} agent listen {mid}" to get that answer later (listen keeps waiting), '
            f'or ask with -k (--keep-waiting) to wait for it instead of ending at once. To drop it instead, "{root} agent ctl '
            f'cancel" before the next message (it drops every message waiting from that round).'
            + (image_way_out(root, pictures, eca) if pictures and not reason.startswith('llm blocked:') else '') + f'\n{mid}')


def image_way_out(root, pictures, eca=False):
    """The two sentences a failed call adds while the history has pictures: one bad picture, or no more pictures. On an
    eca the bad picture is one of this round's (eca-llm hands only those): the round is dropped, history rm is refused."""
    one = (f'drop the round that carries it with "{root} agent ctl cancel" (an eca\'s history rm is refused)' if eca
           else f'remove that entry with "{root} agent history rm <n>" (the number "{root} agent history ls" shows)')
    return (f' The history has pictures ({pictures} entr{"ies" if pictures != 1 else "y"}); if the llm refused them: when '
            f'only one picture is the problem (broken, or refused), {one}; if the llm takes no pictures at all, switch to '
            f'one that does ("{root} agent llm set ...") and then "{root} agent ctl retry", or, when this agent should take '
            f'no more pictures, "{root} agent ext rm image" (each picture becomes a mark, the words stay).')


def ask_parked_text(reason, mid, root):
    """"ask when parked" in aos-spec/agent/park: an ask (no -k) whose round got exit 3 from the llm (taken, no answer yet) ends at once with exit 3:
    the reason as it is (the llm's stdout), then what became of the message; the last line is its id."""
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe model took the round with this message (id {mid}) but has no answer yet (it exited 3), so the '
            f'round is parked: the message stays in the history, and it will not go along with the next message (that one '
            f'starts a round of its own). "{root} agent ctl retry {mid}" runs the parked round again; "{root} agent listen '
            f'{mid}" gets its answer then.\n{mid}')


def stopped_text(mid, root):
    """"ask at stop", "chat at stop" in aos-spec/agent: an ask (or the line a chat waits on) still waiting when the agent is stopped: exit 3."""
    return (f'agent stopped. The message (id {mid}) is kept: it will be answered after the agent is started again. Use '
            f'"{root} agent listen {mid}" to get the answer then.\n{mid}')


def from_check(frm):
    """"--from" in aos-spec/agent/from: --from <root> takes absolute paths only ("How absolute paths are recognized" in aos-spec/proc) -> (exit code, English) or None."""
    return L.path_check('--from', frm, 'a --from is the root of who said it (give an absolute path)')


def parse_range(spec, n):
    """N, A-B or A- (1-based) -> list of 0-based indexes; raises UsageError."""
    m = re.fullmatch(r'(\d+)(?:(-)(\d*))?', spec or '')
    if not m:
        raise L.UsageError(f'bad range "{spec}": use N, A-B or A-')
    a = int(m.group(1))
    b = a if not m.group(2) else (int(m.group(3)) if m.group(3) else n)
    if a < 1 or b > n or a > b:
        raise L.UsageError(f'range "{spec}" is outside 1-{n}')
    return list(range(a - 1, b))


def read_text(words, stdin):
    if words:
        return ' '.join(words)
    return stdin.read().decode('utf-8', 'replace').rstrip('\n') if stdin is not None else ''


def reply(out, rc, text):
    """Write a command's result; the exit code goes back in the trailer ("Exit codes and frames" in aos-spec/base/req). A failure says why in
    English, with "error: " in front as our habit ("Exit code tells success" in aos-spec/agent asks for none; nothing on stderr ever); exit 3 (taken,
    not done yet) is not a failure, so it has no "error: "."""
    if rc and rc != TAKEN:
        out.write(L.err_text(text))
    elif text:
        out.write(text if text.endswith('\n') else text + '\n')
    return rc


def write_file(path, text, tmpdir=None):
    """Write by a temp file and a rename. tmpdir: where the temp file goes (PROC/state's goes in PROC/agent/, so not even
    for a moment is there anything at the top level but the proc entries the recommended layout keeps there,
    "Wrap the endpoint's top level" in aos-spec/base/req/top)."""
    tmp = os.path.join(tmpdir or os.path.dirname(path), '.' + os.path.basename(path) + '.tmp')
    with open(tmp, 'w') as fh:
        fh.write(text)
    try:
        os.replace(tmp, path)
    except OSError as e:      # shut in by a namespace, PROC/agent is a mount of its own (kernns.mail_guard): next to it
        os.unlink(tmp)
        if e.errno != errno.EXDEV or not tmpdir:
            raise
        write_file(path, text)


def no_lone_surrogate(d, what):
    """d as read from JSON (save.json), with each lone surrogate in it (a "\\ud800" escape with no pair, in a key or a
    value at any depth: not a character, UTF-8 cannot hold it) as U+FFFD, said once in the log (what: the file). A d
    with none is given back as it is, the same object: nothing in a good file is changed (one such letter
    kept from before stopped the agent from starting)."""
    s = json.dumps(d, ensure_ascii=False)
    try:
        s.encode('utf-8')
        return d
    except UnicodeEncodeError:
        log(f'{what} holds a lone surrogate (not a character): read as U+FFFD')
        return json.loads(re.sub(r'[\ud800-\udfff]', '�', s))


def read_file(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


def drop_files(*paths):
    """Take these files away if they are there ("agent status" in aos-spec/agent: an agent that ended leaves no PROC/state and no
    PROC/agent/status saying it is still there)."""
    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass


def place_mail_exec(proc):
    """"The delivery program is always there" in aos-spec/agent/mail: X/agent/mail/.exec (a link to ./mail-exec), so a letter goes in while it is stopped ("Delivery" there)."""
    d = os.path.join(proc, 'agent', 'mail')
    os.makedirs(d, exist_ok=True)
    e = os.path.join(d, '.exec')
    if os.path.islink(e) and os.readlink(e) == MAIL_EXEC:
        return
    try:
        if os.path.lexists(e):
            os.unlink(e)
        os.symlink(MAIL_EXEC, e)
    except OSError as x:      # shut in by a namespace: the kernel put one there, read-only (kernns.mail_guard)
        log(f'warning: {e} is left as the kernel put it ({x.strerror or x})')
