# agentbase.py: what every part of the running agent (agent.py and its agent*.py mixins) shares -- the constants (built-in events, env names, exit codes, timeouts, the timer, mail and compact settings), the process log, the event id checks, the English texts of ask/stop, --from, and small helpers (reply with the exit code, ranges, read/write a file).
import errno, json, os, re

import aoslib as L


HERE = os.path.dirname(os.path.realpath(__file__))
# agent rule 19: the built-in events (12 since spec-1208; "llm" is fired since round 12: agent rule 41).
EVENTS = ['received', 'done', 'tool', 'llm_failed', 'status', 'cancelled', 'started', 'parked', 'llm',
          'before_received', 'before_tool', 'before_llm']
BEFORE_EVENTS = [e for e in EVENTS if e.startswith('before_')]     # v0.1.5: before_ names are kept for these
EVENT_RE = re.compile(r'^[A-Za-z0-9_-]+$')
GOAL_HOOKS = {'done': ('goal_remind', os.path.join(HERE, 'builtin', 'goal_remind'))}      # v0.1.7: event -> (hook name, target)
GOAL_TOOL = os.path.join(HERE, 'builtin', 'goal_done')
SELF_ENV = 'AOS_AGENT_SELF'   # v0.1.4: put in the env of the tools it calls = this agent's root (absolute)
PROC_ENV = 'AOS_PROC_SELF'    # kernel v0.1.0: kernel exec runs the target with no argv and this = the proc's root (absolute)
HOOK_ENV = 'AOS_HOOK_EVENT'   # v0.1.5: put in the env of a hook = the event's name (built-in and emitted alike)
MAX_WARNINGS = 10      # status keeps the last 10 distinct warnings (lines after the first)
LLM_TIMEOUT, TOOL_TIMEOUT, HOOK_TIMEOUT = 300, 300, 60    # llm: agent rule 67 (the default); tool: ours (no spec); hook: source v0.1.3, v0.1.5
ECA_LLM_TIMEOUT = 10800    # eca rule 12: an eca's llm (a CLI adapter doing the whole turn) gets 3 hours (user 12-12 paragraph 462)
LOG = {'on': False}     # a running agent logs into PROC/log (its own file); a one-shot or read-only S command logs nowhere
ASK_TIMEOUT = 600      # v0.1.0 ask -t default
GOAL_NUDGES = 3        # v0.1.7 goal set -n default
TIMED_OUT = 124        # our exit code for an ask that timed out and was withdrawn (as timeout(1))
TAKEN = 3              # agent rule 5: taken (the sentence or the request), not done yet; do not send it again
TOOL_FAILED = 4        # tools-call rule 2: the tool ran but failed (it may have done part of it)
LLM_PARKED = 3         # llm rule 5: taken, no answer yet -> the round is parked (agent rule 30)
TIMERPROC = os.path.join(HERE, 'timerproc')       # agent rule 51, timer rule 1: the timer proc
MAIL_EXEC = os.path.join(HERE, 'mail-exec')       # agent rule 57: X/agent/mail/.exec is a symlink to this
TIMER_WAIT = 15        # ours: a timer command waits at most 15 s for the timer proc to be up (agent rule 53)
TIMER_TRIES = 3        # agent rule 54: three failed starts in a row and it is not started again
TIMER_FAILED_START = 5     # ours: a timer proc that ends before it says it is up, or within 5 s, did not come up
MEDIA_MAX_BYTES = 5 << 20     # agent rule 62 (the limits are ours): one picture at most 5 MiB ...
MEDIA_MAX_COUNT = 8           # ... and at most 8 pictures in one message
COMPACT_KEEP = 6       # compact rule 2: the last K entries stay (6 by default)
COMPACT_ASK = ('Write a summary of the conversation above. It will replace those entries in the history, so keep what is '
               'needed to go on: facts, decisions, names, file paths, numbers, and what is still to be done. Reply with the '
               'summary only.')      # compact rule 3: the English asking for it (the caller's instructions follow it)


def log(msg):
    """The process log: a running agent writes its own, PROC/log (the kernel keeps none of a target's output, user-advice
    12-07); a one-shot has no PROC, so nothing. Never the output of a call: warnings go into status (v0.1.1)."""
    if LOG['on']:      # proc rules 11, 14: "<time> agent: <one sentence>" on our stderr, which the kernel joined to PROC/log
        L.logline('agent', msg)


def not_absolute(what, path):
    """v0.1.3 llm set, v0.1.4 tools add, v0.1.5 hook add (as kernel exec/add): only absolute paths; one that does not start
    with "/" and has "://" is not a unix path (user-advice 12-07, part 97), and what the agent calls is a root, a unix path.
    -> (exit code, English stdout) or None."""
    return L.path_check(what, path, 'the agent calls roots, which are unix paths (give an absolute one)')


def check_event(ev):
    """v0.1.5 rules for an event id; since v0.1.6 any valid id can take hooks, not only the eight in EVENTS."""
    if not EVENT_RE.match(ev or ''):
        return f'bad event id "{ev}": only letters, digits, _ and -'
    if ev == 'ls':
        return 'an event cannot be called "ls"'
    return None


def check_hook_event(ev):
    """v0.1.5: before_ names are kept for the built-in ones: a hook on a before_ event that does not exist is refused."""
    if ev.startswith('before_') and ev not in BEFORE_EVENTS:
        return (f'"{ev}" is not a built-in before_ event; before_ names are kept for the agent\'s own, and the ones there '
                f'are: {" ".join(BEFORE_EVENTS)}')
    return None


def check_emit(ev):
    """v0.1.6: what `agent emit` may not send -> (exit code, reason) or None."""
    bad = check_event(ev)
    if bad:
        return 2, bad
    if ev in EVENTS:
        return 1, f'cannot emit "{ev}": the {len(EVENTS)} built-in events ({" ".join(EVENTS)}) are the agent\'s own'
    if ev.startswith('before_'):
        return 1, f'cannot emit "{ev}": before_ events cannot be emitted'
    return None


def ask_timeout_text(t, mid, where, root):
    """v0.1.0 ask -t: the English stdout of an ask that timed out. where: 'gate' | 'queue' | 'next' (withdrawn: exit 124)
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


def ask_stalled_text(reason, mid, root):
    """v0.1.3 "the one who asks does not just wait": an ask (no -k) whose round stopped (llm failed / blocked) ends at once
    with exit 3 (taken, do not send it again). "llm failed|blocked: <reason>" (the reason as it is, any number of lines);
    then, in English, what became of the message; the last line is its id."""
    why = ('a before_llm hook blocked the model call' if reason.startswith('llm blocked:')
           else 'the model call did not go through')
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe round that took in this message (id {mid}) stopped without an answer: {why}. The message is not lost: '
            f'it stays in the history and goes to the model again with the next message said to the agent, which answers it '
            f'too (one answer for all of them). Use "{root} agent listen {mid}" to get that answer later (listen keeps waiting), '
            f'or ask with -k (--keep-waiting) to wait for it instead of ending at once. To drop it instead, "{root} agent ctl '
            f'cancel" before the next message (it drops every message waiting from that round).\n{mid}')


def ask_parked_text(reason, mid, root):
    """agent rule 30: an ask (no -k) whose round got exit 3 from the llm (taken, no answer yet) ends at once with exit 3:
    the reason as it is (the llm's stdout), then what became of the message; the last line is its id."""
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe model took the round with this message (id {mid}) but has no answer yet (it exited 3), so the '
            f'round is parked: the message stays in the history, and it will not go along with the next message (that one '
            f'starts a round of its own). "{root} agent ctl retry {mid}" runs the parked round again; "{root} agent listen '
            f'{mid}" gets its answer then.\n{mid}')


def stopped_text(mid, root):
    """agent rules 44, 47: an ask (or the line a chat waits on) still waiting when the agent is stopped: exit 3."""
    return (f'agent stopped. The message (id {mid}) is kept: it will be answered after the agent is started again. Use '
            f'"{root} agent listen {mid}" to get the answer then.\n{mid}')


def from_check(frm):
    """agent rule 35: --from <root> takes absolute paths only (as kernel rule 9 reads them) -> (exit code, English) or None."""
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
    """Write a command's result; the exit code goes back in the trailer (call format v0.0.9 rule 6). A failure says why in
    English, with "error: " in front as our habit (agent v0.1.0 #5 asks for none; nothing on stderr ever); exit 3 (taken,
    not done yet) is not a failure, so it has no "error: "."""
    if rc and rc != TAKEN:
        out.write(L.err_text(text))
    elif text:
        out.write(text if text.endswith('\n') else text + '\n')
    return rc


def write_file(path, text, tmpdir=None):
    """Write by a temp file and a rename. tmpdir: where the temp file goes (PROC/state's goes in PROC/agent/, so not even
    for a moment is there anything at the top level but the proc entries the recommended layout keeps there, base spec
    0.2.0 request spec rule 9)."""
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
    with none is given back as it is, the same object: nothing in a good file is changed (task 010 exp1, item 2: one
    such letter kept from before stopped the agent from starting)."""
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
    """Take these files away if they are there (user 12-09 paragraph 297: an agent that ended leaves no PROC/state and no
    PROC/agent/status saying it is still there)."""
    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass


def place_mail_exec(proc):
    """agent rule 57: X/agent/mail/.exec (a link to ./mail-exec), so a letter goes in while it is stopped (mail rule 4)."""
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
