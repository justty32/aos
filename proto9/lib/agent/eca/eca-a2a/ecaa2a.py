# ecaa2a.py: what eca-a2a's two sides share: the busy mark, the receipt id, the marks' names; the rest is re-imported here.
# eca-a2a: while an eca's screen is open, eca-llm puts the round's words into the inbox of the CLI in it (Claude Code's
# cross-session socket; only Claude Code has an inbox here) and answers with the turn the CLI finished; putting in and
# waiting is ecaa2arun.py. The events file is ecaa2aevents.py, the screen's settings and hooks ecaa2aset.py; callers still
# reach their names as ecaa2a.<name>.
import json
import os
import time

import ecalib as E

import aos_path  # noqa: F401
from aos_file import write_json
# moved to ecaa2aevents / ecaa2aset; callers still reach them as ecaa2a.<name>
from ecaa2aevents import (EVENTS, EVENTS_MAX, LOCK, LOCK_S, WAITING, Tail, a2a_dir, last_start, locked,  # noqa: F401
                          put_event, wanted)
from ecaa2aset import (HOOK, HOOK_EVENTS, SESSION_ONLY, SESSION_SETTINGS, SETTINGS, STEPS_EVENTS, STEPS_HOOK,  # noqa: F401
                       add_hooks, guard_hooks, steps_hooks, write_session_settings, write_settings)

STOPPED = 'stopped'            # X/eca/a2a/stopped: a person's Escape stopped the turn on a round's words ({"ids", "at"}; ecaa2aesc.stopped)
BUSY = 'busy'                 # X/eca/busy: a turn of the screen's CLI is running ({"at": <s since the epoch>, "prompt"?}; read by mail_gate)
STOP_EVENT = 'eca_stop'       # emitted on the agent (agent emit) when the screen's CLI ends a turn (Stop, StopFailure, Interrupt)
ENVELOPE_FROM = '<cross-session-message from="aos-'     # how our envelope starts (ecaa2arun.envelope, ack_id)
HAS_INBOX = E.A2A_CLIS          # eca-a2a: which CLIs have an inbox is the implementation's (codex and pi: none here)


def reset(root):
    """eca open: what an earlier screen left (its socket, its receipts, its marks) does not count."""
    d = a2a_dir(root)
    for f in (os.path.join(d, EVENTS), os.path.join(d, WAITING), os.path.join(d, STOPPED), os.path.join(root, 'eca', BUSY)):
        try:
            os.remove(f)
        except OSError:
            pass



def mark_busy(root, on, prompt=None, only=None):
    """Task 004 (builtin/mail_gate): X/eca/busy while a turn of the screen's CLI runs -- put at its UserPromptSubmit
    ({"at": now}), taken off at its Stop, StopFailure, Interrupt (a turn ended by an Esc) and SessionStart; an older
    mark than 3 h counts for none (mail_gate). prompt: the turn's prompt_id, kept so that an Interrupt takes off only
    its own turn's mark: only=that prompt_id (busy_prompt). The put and that check-and-take-off hold X/eca/a2a/.lock, so
    a queued prompt's mark put in between is not taken off. -> whether the mark was taken off (on False)."""
    f = os.path.join(root, 'eca', BUSY)
    if not on and only is None:
        try:
            os.remove(f)
        except OSError:
            pass
        return True
    with locked(root):
        if not on:
            if busy_prompt(root) != only:
                return False
            mark_busy(root, False)
            return True
        os.makedirs(os.path.dirname(f), exist_ok=True)
        write_json(f, dict({'at': round(time.time(), 3)}, **({'prompt': prompt} if prompt else {})), ensure_ascii=True)



def busy_prompt(root):
    """The prompt_id kept in the busy mark, or None."""
    try:
        with open(os.path.join(root, 'eca', BUSY)) as fh:
            d = json.load(fh)
        return d.get('prompt') if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None



def is_busy(root):
    """Is a turn of the screen's CLI running: the mark X/eca/busy (mark_busy) is there. Not read from events.jsonl: a
    prompt that is not ours is not written there."""
    return os.path.lexists(os.path.join(root, 'eca', BUSY))



def ack_id(prompt):
    """The receipt id in a prompt the UserPromptSubmit hook saw, when it is one of our envelopes."""
    if not isinstance(prompt, str):
        return None
    head = prompt.lstrip()[:80]
    pre = ENVELOPE_FROM
    if head.startswith(pre) and head[len(pre) + 12:len(pre) + 13] == '"':
        return head[len(pre):len(pre) + 12]
    return None

