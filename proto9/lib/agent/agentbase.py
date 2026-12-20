# agentbase.py: what every part of the running agent shares: the process log, small tools, and the names of the modules below (callers reach them all here).
# The constants are in agentbaseconst, the checks in agentbasecheck, the English texts in agentbasetext; they are re-imported so `from agentbase import X` still works.
import json, os, re

import aoslib as L
from aosfile import write_file     # others call agentbase.write_file / import it from here
from agentbaseconst import (ASK_TIMEOUT, BEFORE_EVENTS, COMPACT_ASK, COMPACT_KEEP, ECA_LLM_TIMEOUT, EVENT_RE, EVENTS, GOAL_HOOKS,   # noqa: F401
                            GOAL_NUDGES, GOAL_TOOL, HOOK_ENV, HOOK_TIMEOUT, LLM_PARKED, LLM_TIMEOUT, MAX_WARNINGS, MEDIA_MAX_BYTES,
                            MEDIA_MAX_COUNT, PROC_ENV, SELF_ENV, TIMED_OUT, TIMER_FAILED_START, TIMER_TRIES, TIMER_WAIT, TIMERPROC,
                            TOOL_FAILED, TOOL_TIMEOUT)     # moved to agentbaseconst; callers still reach them as agentbase.X
from agentbaseconst import LOG, MAIL_EXEC, TAKEN
from agentbasecheck import not_absolute, check_event, check_hook_event, check_emit, from_check, parse_range   # noqa: F401  moved to agentbasecheck
from agentbasetext import ask_timeout_text, ask_stalled_text, image_way_out, ask_parked_text, stopped_text   # noqa: F401  moved to agentbasetext


def log(msg):
    """The process log: a running agent writes its own, PROC/log (the kernel keeps none of a target's output: "No log by
    default" in aos-spec/proc/kernel/log); a one-shot has no PROC, so nothing. Never the output of a call: warnings go into status."""
    if LOG['on']:      # "Where the content comes from", "Format" in aos-spec/proc/log: "<time> agent: <one sentence>" on our stderr, which the kernel joined to PROC/log
        L.logline('agent', msg)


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
