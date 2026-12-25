# ecaa2a.py: what eca-a2a's two sides share: the busy and compaction marks, the receipt id, the marks' names; the rest is re-imported here.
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
from ecaa2aevents import (EVENTS, EVENTS_MAX, LOCK, LOCK_S, PUT, WAITING, Tail, a2a_dir, fail_why, fates, keep_answered,  # noqa: F401
                          last_start, locked, ours, put_change, put_event, put_held, put_list, rows,  # noqa: F401
                          wanted)
from ecaa2aset import (HOOK, HOOK_EVENTS, SESSION_ONLY, SESSION_SETTINGS, SETTINGS, STEPS_EVENTS, STEPS_HOOK,  # noqa: F401
                       add_hooks, guard_hooks, steps_hooks, write_session_settings, write_settings)

STOPPED = 'stopped'            # X/eca/a2a/stopped: a person's Escape stopped the turn on a round's words ({"ids", "at"}; ecaa2aesc.stopped)
BUSY = 'busy'                 # X/eca/busy: a turn of the screen's CLI is running ({"at": <s since the epoch>, "prompt"?}; read by mail_gate)
BUSY_MAX_S = 3 * 3600          # an older busy mark is a CLI that died or hung in a turn (the number mail_gate uses)
PERSON = 'person'              # X/eca/a2a/person: the last turn aos did not start ({"prompt": its prompt_id}, none of its words; note_starter)
STOPPING = 'stopping'          # X/eca/a2a/stopping: a Stop of the CLI not known to be its turn's end yet (ecaa2astop)
COMPACTING = 'compacting'      # X/eca/a2a/compacting: the screen's CLI is compacting ({"at"}; put at PreCompact: mark_compacting)


def _seconds(name, default):
    """The env variable name as a number of seconds > 0, else default."""
    try:
        v = float(os.environ.get(name, ''))
    except ValueError:
        return default
    return v if v > 0 else default


# how long the compaction mark counts: a compaction that fails or is stopped has no hook to take it off
COMPACT_MAX_S = _seconds('AOS_A2A_COMPACT_MAX', 600.0)
STOP_EVENT = 'eca_stop'       # emitted on the agent (agent emit) when the screen's CLI ends a turn (Stop, StopFailure, Interrupt)
ENVELOPE_FROM = '<cross-session-message from="aos-'     # how our envelope starts (ecaa2arun.envelope, ack_id)
HAS_INBOX = E.A2A_CLIS          # eca-a2a: which CLIs have an inbox is the implementation's (codex and pi: none here)


def reset(root):
    """eca open: what an earlier screen left (its socket, its marks, its receipts) does not count; an answer it gave does
    (keep_answered)."""
    d = a2a_dir(root)
    gone = [os.path.join(d, WAITING), os.path.join(d, STOPPED), os.path.join(d, COMPACTING), os.path.join(d, PERSON), os.path.join(d, STOPPING),
            os.path.join(root, 'eca', BUSY)]
    try:
        keep_answered(root)
    except OSError:      # the old socket must not be kept: both go whole
        gone += [os.path.join(d, EVENTS), os.path.join(d, PUT)]
    for f in gone:
        try:
            os.remove(f)
        except OSError:
            pass



def mark_busy(root, on, prompt=None, only=None):
    """Task 004 (builtin/mail_gate): X/eca/busy while a turn of the screen's CLI runs -- put at its UserPromptSubmit
    ({"at": now}), taken off at the Stop that ends it (ecaa2astop), StopFailure, Interrupt (a turn ended by an Esc) and SessionStart (not a
    compaction's, source "compact"); an older mark than 3 h counts for none (mail_gate). prompt: the turn's prompt_id, kept so that an Interrupt takes off only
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
        busy_on(root, prompt, bool(prompt) and busy_prompt(root) == prompt)



def busy_on(root, prompt, queued=False):
    """The busy mark put, the lock held. queued: this prompt came while the turn ran, so it may get a turn of its own right after."""
    f = os.path.join(root, 'eca', BUSY)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    write_json(f, dict({'at': round(time.time(), 3)}, **({'prompt': prompt} if prompt else {}), **({'queued': True} if queued else {})),
               ensure_ascii=True)



def queued(root):
    """Did a prompt come while the turn of the busy mark ran (busy_on)?"""
    return _busy(root).get('queued') is True



def note_starter(root, pid, mine):
    """The UserPromptSubmit hook, before the busy mark is put: a prompt with the prompt_id pid came, one of our envelopes
    (mine) or not. A prompt that joins a running turn has that turn's prompt_id (seen with 2.1.358), so the first one says who
    started it: one not ours, of a turn we did not start (the busy mark has our turn's id), is kept in X/eca/a2a/person. -> for
    one of ours: whether it joined such a turn."""
    f = os.path.join(a2a_dir(root), PERSON)
    if mine:
        try:
            with open(f) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return False
        return isinstance(d, dict) and bool(pid) and d.get('prompt') == pid
    if pid and busy_prompt(root) != pid:
        write_json(f, {'prompt': pid}, ensure_ascii=True)
    return False



def _busy(root):
    try:
        with open(os.path.join(root, 'eca', BUSY)) as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}



def busy_prompt(root):
    """The prompt_id kept in the busy mark, or None."""
    return _busy(root).get('prompt')



def is_busy(root):
    """Is a turn of the screen's CLI running: the mark X/eca/busy (mark_busy) is there. Not read from events.jsonl: a
    prompt that is not ours is not written there."""
    return os.path.lexists(os.path.join(root, 'eca', BUSY))



def mark_compacting(root, on):
    """X/eca/a2a/compacting while the screen's CLI compacts: put at its PreCompact ({"at": now}), taken off at its
    PostCompact, SessionStart, UserPromptSubmit, Stop,
    StopFailure or Interrupt (an Esc ends a compaction too), whichever comes first. OSError when it cannot put."""
    if on:
        write_json(os.path.join(a2a_dir(root), COMPACTING), {'at': round(time.time(), 3)}, ensure_ascii=True)
        return
    try:
        os.remove(os.path.join(root, 'eca', 'a2a', COMPACTING))
    except OSError:
        pass



def _fresh(f, max_s, now):
    """Is the mark f there and not older than max_s: by its "at", or its mtime when that cannot be read."""
    try:
        at = os.stat(f).st_mtime
    except OSError:
        return False
    try:
        with open(f) as fh:
            v = json.load(fh).get('at')
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            at = v
    except (OSError, ValueError, AttributeError):
        pass
    return now - at <= max_s



def working(root, now=None):
    """Is the screen's CLI busy, as far as our hooks can see: a turn runs (the busy mark, not older than BUSY_MAX_S)
    or it compacts (the compaction mark, not older than COMPACT_MAX_S). now: s since the epoch (None: the clock's)."""
    now = time.time() if now is None else now
    return (_fresh(os.path.join(root, 'eca', BUSY), BUSY_MAX_S, now)
            or _fresh(os.path.join(root, 'eca', 'a2a', COMPACTING), COMPACT_MAX_S, now))



def ack_id(prompt):
    """The receipt id in a prompt the UserPromptSubmit hook saw, when it is one of our envelopes."""
    if not isinstance(prompt, str):
        return None
    head = prompt.lstrip()[:80]
    pre = ENVELOPE_FROM
    if head.startswith(pre) and head[len(pre) + 12:len(pre) + 13] == '"':
        return head[len(pre):len(pre) + 12]
    return None

