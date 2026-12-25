# ecaa2aesc.py: the agent's side of a round put into the open screen, once its model call is over: one Escape, or the round dropped.
# eca-llm is ended with SIGKILL (run_capture's killtree) when the round is cancelled or timed out, so it cannot stop the
# CLI itself and leaves its waiting mark X/eca/a2a/waiting ({"ids": the receipt ids of the words it put in}). The agent
# (agentscreen.screen_after) calls interrupt() then: when one of our words was taken in (its receipt, a prompt line), no
# end came after it, the screen is open and a turn runs (X/eca/busy), it sends one Escape with tmux send-keys (never two:
# a second one clears a draft or opens the rewind menu; never Ctrl-C or a signal: the CLI exits). Words the CLI has
# not taken in yet (queued behind another turn, or not yet picked up) get none (an Escape would stop another turn, if
# any): the CLI may still answer them. Words taken into
# a turn a person started get none either: that is the person's work. dropped() does the same for messages whose round had stopped waiting for them and
# is then cancelled, or was cancelled before eca-llm wrote its waiting mark. The waiting mark is taken away either way; the busy mark goes at the CLI's
# Interrupt hook (eca-a2a-hook). stopped() reads the other way a round ends there: a person's Escape on its turn, said by
# eca-llm in X/eca/a2a/stopped (ecaa2arun). "A cancelled round stops its turn" and "A person stops the turn" in
# aos-spec/agent/eca/eca-a2a/interrupt.
import json
import os
import subprocess

import ecaa2a as A
import ecalib as E
import ecascreen as S


def our_turn(root, ids):
    """Of the events read now: None when none of ids was taken in; 'running' when one was and its turn has not ended
    (no stop line, no interrupt or fail line of its prompt_id, no other envelope's turn after it); else 'ended'. When the
    prompt line or the interrupt line has no prompt_id, any interrupt line after our receipt ends it (no Escape then)."""
    t = A.Tail(root)
    try:
        evs = t.read()
    finally:
        t.close()
    state, pid = None, None
    for e in evs:
        if e.get('ev') == 'prompt' and e.get('ack') in ids:
            state, pid = 'running', e.get('prompt_id')
        elif e.get('ev') == 'prompt' and state == 'running' and (not pid or e.get('prompt_id') != pid):      # another envelope's turn began: ours is over
            state = 'ended'
        elif state == 'running' and e.get('ev') == 'stop':
            state = 'ended'
        elif state == 'running' and e.get('ev') in ('interrupt', 'fail') and (not pid or not e.get('prompt_id')
                                                                     or e.get('prompt_id') == pid):
            state = 'ended'
    return state


def persons(root, acks):
    """Was the last of the messages acks to be taken in taken into a turn that aos did not start (its receipt has "person")?"""
    mine = [e for e in A.rows(os.path.join(root, 'eca', 'a2a', A.EVENTS)) if e.get('ev') == 'prompt' and e.get('ack') in acks]
    return bool(mine) and mine[-1].get('person') is True


def drop(f):
    try:
        os.remove(f)
    except OSError:
        pass


NOT_TAKEN = ('its words were put into the screen, but the CLI had not taken them in yet: not interrupted; the '
             'CLI may still answer them')


PERSONS = ('its words were already taken into a turn a person started in the screen: that turn goes on, not interrupted; the '
           'CLI may still act on them')


def forget(root, ids):
    """The agent has the answer of these messages (its ids), or dropped them: nothing waits for them any more."""
    try:
        A.put_change(root, drop=lambda e: e.get('id') in ids)
    except OSError:      # they are looked for only by a round with the same ids: there is none
        pass


def dropped(root, ids):
    """Messages of a stopped round were cancelled (ctl cancel) that the screen's CLI may still have: put in, not answered
    to the agent -> one English line for the agent's log, or '' when there is none. The turn that took them in gets one Escape,
    unless it also took in a message that still waits."""
    put = A.put_list(root)
    mine = {e['ack'] for e in put if e.get('id') in ids}
    if not mine:
        return ''
    try:
        return stop_turn(root, mine, {e['ack'] for e in put} - mine) if E.screen_open(root) else ''
    finally:
        forget(root, ids)


def interrupt(root, send=True, cancelled=True, rids=()):
    """cancelled: the round is dropped; else (its time limit) it goes again: what the CLI has not taken in yet, or has
    answered, is not put in twice then (ecaa2arun), the words of the turn stopped here are.
    -> one English line for the agent's log, or '' when no round of ours was in the screen. send=False (the agent
    is stopping: the screen closes with it): only the waiting mark is taken away. No mark and cancelled: eca-llm was
    killed before it wrote one, while an earlier try's words of rids, the round's ids, may be in the CLI (dropped)."""
    mark = os.path.join(root, 'eca', 'a2a', A.WAITING)
    try:
        with open(mark) as fh:
            d = json.load(fh)
        ids = set(d.get('ids') or []) if isinstance(d, dict) else set()
    except FileNotFoundError:
        try:
            return dropped(root, set(rids)) if send and cancelled else ''
        except OSError as e:
            return f'its turn in the screen could not be interrupted ({e})'
    except (OSError, ValueError):
        return ''
    try:
        if not send or not E.screen_open(root):      # a mark left from a screen that is gone: nothing to stop
            return ''
        went = {e['ack'] for e in A.put_list(root)
                if e['ack'] in ids and (cancelled or our_turn(root, {e['ack']}) == 'running')}
        said = stop_turn(root, ids)
        if said == PERSONS and not cancelled:      # that turn still has them: not put in twice
            went = set()
        A.put_change(root, drop=lambda e: e['ack'] in went)
        return said
    except OSError as e:
        return f'its turn in the screen could not be interrupted ({e})'
    finally:
        drop(mark)


def stop_turn(root, acks, others=()):
    """One Escape to the turn that took the messages acks in, when it still runs (not when it took one of others in
    too, nor when a person started that turn: PERSONS) -> the English line, '' when there was nothing to stop."""
    state = our_turn(root, acks)
    if state is None:
        return NOT_TAKEN
    if state == 'ended' or not A.is_busy(root) or any(our_turn(root, {a}) == 'running' for a in others):
        return ''
    if persons(root, acks):
        return PERSONS
    try:
        rc = S.escape(root)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f'its turn in the screen could not be interrupted ({e})'
    return ('its turn in the screen was interrupted (one Escape)' if rc == 0 else
            f'its turn in the screen could not be interrupted (tmux send-keys exited {rc})')


def stopped(root, ids, since):
    """Did a person's Escape stop the turn that took this round's words in: X/eca/a2a/stopped names exactly ids and
    was written at or after since (the call's start; an older one is stale)? The mark is taken away either way."""
    f = os.path.join(root, 'eca', 'a2a', A.STOPPED)
    try:
        with open(f) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return False
    drop(f)
    return (isinstance(d, dict) and d.get('ids') == list(ids) and isinstance(d.get('at'), (int, float))
            and d['at'] >= since - 1)      # (its time is rounded)
