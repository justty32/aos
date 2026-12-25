# ecaa2arun.py: eca-a2a's putting in and waiting: a round's words (wired by ecaa2awire.py) into the screen CLI's inbox, then its answer.
# Used by eca-llm while the screen is open and eca-a2a is carried ("Put in even while the CLI answers", "Delivered" and
# "Getting the answer" in aos-spec/agent/eca/eca-a2a). What both sides share (the events file, the busy mark, the
# receipt id) is in ecaa2a.py. The waiting mark holds the receipt ids, for the agent's Escape when it cancels (ecaa2aesc.py);
# The messages put in are also kept in X/eca/a2a/put until the agent has their answer (ecaa2a.put_list): a round that
# stopped waiting and starts again finds its own there and waits for their receipts, it puts none in twice. came() and
# settled() read the same for the agent (does a stopped round go on by itself) and eca-llm (what is answered already).
# A person's Escape on the turn that took our words in (an interrupt line) ends the wait without an answer and leaves
# the mark X/eca/a2a/stopped with the round's ids: the agent then drops the round as ctl cancel does ("A person stops
# the turn" in aos-spec/agent/eca/eca-a2a/interrupt).
import hashlib
import json
import os
import stat
import time

import ecaa2a as A
import ecascreen as S
from aos_file import write_json
from ecaa2awire import deliver, slashed, wire      # sender, envelope, NOTIFY... are in ecaa2awire; agentinterject imports slashed from here

POLL_S = 0.1               # seconds between two reads of the events file
SCREEN_EVERY_S = 1.0       # how often the wait asks tmux whether the screen is still there
IDLE_S = 1.0               # after a turn ends, seconds without a new one before the CLI counts as idle (a queued word
                           # or a person's question starts the next turn within a moment of the Stop hook)
STOPPED_RC = 4             # answer(): a person stopped our turn (run() returns 1 and leaves the stopped mark)
STOPPED_WHY = 'a person stopped the turn that took the words in (Escape in the screen): no answer'
FAILED = 'the CLI in the screen {} (it may have done part of the work: the words do not go in again by themselves)'      # {}: the fail line's "why"
YOUNG_S = 10.0             # a screen younger than this has not yet had time to say its inbox: waited for


def joined(turns):
    """The answers of the turns, in order, blank ones left out."""
    return '\n\n'.join(t for t in turns if t)


def inbox_of(evs):
    """The inbox socket the screen's CLI said at its last SessionStart, if it is a socket now; else ''."""
    path = ''
    for e in evs:
        if e.get('ev') == 'start':
            path = e.get('socket') or ''
    try:
        return path if path and stat.S_ISSOCK(os.stat(path).st_mode) else ''
    except OSError:
        return ''


NO_INBOX = 'blocked: the CLI in the screen has told no inbox yet'     # the start of that reason (eca-llm looks at the screen for it)


def young_inbox(root, tail, evs, screen_alive):
    """No inbox told yet: while the screen is younger than YOUNG_S (a kept round may go in the moment it opened), wait for
    its SessionStart line -> the socket, or '' when it did not come."""
    since = S.created(root)
    while since is not None and time.time() - since < YOUNG_S and screen_alive():
        time.sleep(POLL_S)
        evs += tail.read()
        path = inbox_of(evs)
        if path:
            return path
    return ''


def last_sha(text):
    """The hash of a message's last line: a reminder put in front of it at a later try does not change that."""
    return hashlib.sha256(str(text).rsplit('\n', 1)[-1].encode('utf-8', 'surrogatepass')).hexdigest()[:16]


def noted(root, items):
    """Which of items an earlier try put into the inbox (X/eca/a2a/put, by id and last line) -> {item index: receipt id}."""
    put = {(e.get('id'), e.get('sha')): e['ack'] for e in A.put_list(root)}
    had = {}
    for n, it in enumerate(items):
        ack = put.get((it.get('id'), it.get('sha') or last_sha(it.get('text', '')))) if it.get('id') else None
        if ack:
            had[n] = ack
    return had


def came(root, items, up):
    """For the agent: has the CLI taken in all of the noted words of items, so their stopped round can go on ("The round goes
    on when the CLI takes its words in" in aos-spec/agent/eca/eca-a2a/interrupt)? -> (their receipt ids sorted, 'taken' or
    'ended'), else None. 'ended': each one's turn has ended; 'taken' (only when up, the screen open): the others' turn runs
    now. One whose turn the CLI's own error ended: None, the round does not go on, nothing is put in again by itself; so
    too one taken in with no end while nothing runs."""
    acks = set(noted(root, items).values())
    if not acks:
        return None
    done, running, _ = A.fates(A.rows(os.path.join(A.a2a_dir(root), A.EVENTS)), acks)
    if 'fail' in done.values():
        return None
    if set(done) >= acks:
        return tuple(sorted(acks)), 'ended'
    if up and running and set(done) | running >= acks and A.is_busy(root):
        return tuple(sorted(acks)), 'taken'
    return None


def failed(root, items):
    """For the agent: the reason (FAILED) when the CLI's own error ended the turn that took in one of items; else ''."""
    acks = set(noted(root, items).values())
    why = [e.get('why') for e in A.ours(A.rows(os.path.join(A.a2a_dir(root), A.EVENTS)), acks) if e.get('ev') == 'fail'] if acks else []
    return FAILED.format(why[-1]) if why else ''


def settled(root, items):
    """For eca-llm: the items whose turn has ended, not by the CLI's own error (those are asked again) -> (their indexes, the answers in order, whether a person stopped all of
    those turns)."""
    had = noted(root, items)
    if not had:
        return set(), [], False
    done, _, answers = A.fates(A.rows(os.path.join(A.a2a_dir(root), A.EVENTS)), set(had.values()))
    at = {n for n, a in had.items() if done.get(a, 'fail') != 'fail'}
    return at, answers, bool(at) and all(done[had[n]] == 'interrupt' for n in at)


def earlier(root, tail, evs, items):
    """What an earlier try of this round put in ("Not put in twice" in aos-spec/agent/eca/eca-a2a) -> ({item index: receipt
    id}, the events that tell what became of them). One whose turn ended with no answer (the CLI's own error: a fail
    line, or no end line and nothing runs) is not in it: it goes in again."""
    had = noted(root, items)
    done = A.fates(evs, set(had.values()))[0]
    had = {n: a for n, a in had.items() if done.get(a) != 'fail'}
    old = A.ours(evs, set(had.values()))
    if old and old[-1].get('ev') == 'prompt' and not A.is_busy(root):      # taken in, no end seen, nothing runs
        time.sleep(IDLE_S)      # the busy mark goes off a moment before the stop line is written
        evs += tail.read()
        old = A.ours(evs, set(had.values()))
        if old[-1].get('ev') == 'prompt' and not A.is_busy(root):
            dead = set()
            while old and old[-1].get('ev') == 'prompt':
                dead.add(old.pop().get('ack'))
            had = {n: a for n, a in had.items() if a not in dead}
    return had, old


def run(root, items, wait, screen_alive, rids=()):
    """Put the sentences items (each {"text", "from"?, "id"?, "sha"?}) into the screen ("Putting into the screen" in eca-a2a) and
    wait for the answer. One with an id (the agent's; "sha": last_sha of its text) that an earlier try put in already is not
    put in again (earlier). -> (0, the answer) or (1, why in English: "blocked: ..." when it cannot put in, or the screen went,
    or a person stopped the turn, or the CLI's own error ended it: FAILED). screen_alive() says whether the eca's screen is still there; rids: the ids of the
    round's sentences ("round"), written into the stopped mark when a person stops the turn (none: no mark). The waiting
    mark holds the receipt ids ({"ids"}): an agent that cancels the round reads them (ecaa2aesc.py)."""
    tail = A.Tail(root)
    mark = os.path.join(A.a2a_dir(root), A.WAITING)
    try:
        evs = tail.read()
        had, old = earlier(root, tail, evs, items)
        new = [it for n, it in enumerate(items) if n not in had]
        path = inbox_of(evs) or young_inbox(root, tail, evs, screen_alive) if new or not had else ''
        if not path and (new or not had):
            return 1, (NO_INBOX + ' (no SessionStart seen: the screen was '
                       'opened without eca-a2a, or the CLI waits on a question such as trusting the folder; attach to '
                       'look)')
        ids, data = wire(new)
        with open(mark, 'w') as fh:      # before the words go in: from here on the hook keeps the stop lines (wanted)
            json.dump({'ids': list(had.values()) + ids}, fh)
        if had:      # what came between the first read and the mark
            old = A.ours(evs + tail.read(), set(had.values()))
        if new:
            mine = [{'id': it['id'], 'sha': it.get('sha'), 'ack': a} for it, a in zip(new, ids) if it.get('id')]
            again = {e['id'] for e in mine}
            if mine:      # before they go in: an adapter killed right after still leaves what it put in
                A.put_change(root, mine, lambda e: e.get('id') in again)
            try:
                deliver(path, data)
            except OSError as e:
                A.put_change(root, drop=lambda e: e.get('ack') in ids)
                return 1, f'blocked: cannot write to the CLI\'s inbox {path}: {e.strerror or e}'
        rc, text = answer(root, tail, list(had.values()) + ids, wait, screen_alive, old)
        if rc == STOPPED_RC:
            rc = 1
            A.put_change(root, drop=lambda e: e.get('ack') in had.values() or e.get('ack') in ids)
            if rids:
                mark_stopped(root, rids)
        return rc, text
    finally:
        tail.close()
        try:
            os.remove(mark)
        except OSError:
            pass


def mark_stopped(root, rids):
    """X/eca/a2a/stopped = {"ids": the round's ids, "at": now}, written whole (ecaa2aesc.stopped reads and removes it)."""
    f = os.path.join(A.a2a_dir(root), A.STOPPED)
    try:
        write_json(f, {'ids': list(rids), 'at': round(time.time(), 3)}, ensure_ascii=True)
    except OSError:      # the agent then keeps the round as a failed call (its words go again)
        pass


def answer(root, tail, ids, wait, screen_alive, old=()):
    """run()'s wait, after the words were put into the inbox: the receipts, then the turns' ends, from the events.
    T (wait) is the time the CLI was not busy (ecaa2a.working: a turn runs or it compacts) since they were put in,
    summed over the wait: a busy spell pauses the count, it does not reset it ("Delivered" in aos-spec/agent/eca/eca-a2a:
    a busy CLI takes words in only when it gets to them, so only an idle one that does not has failed). Once all
    are taken in and a turn has ended, the answers are joined in order until the CLI goes idle: a turn that starts within
    IDLE_S of the last end (a queued word, a person typing in the screen) is waited for and joined too ("Getting the
    answer"). Idle = no busy mark (X/eca/busy, taken off just before the stop line of a turn that truly ended: ecaa2astop).
    old: what became, before now, of those of ids an earlier try put in (earlier). When that is the end of all of ids, it
    is the reply; one whose turn a person stopped then has had its turn: the round is stopped only when no other gave words."""
    want, acked, turns, started, done = set(ids), set(), [], False, False
    ours = set()                          # the prompt_ids of the turns that took our words in
    idle, looked = 0.0, time.monotonic()     # seconds not busy since the words were put in; the last look
    ended = None                          # when the last turn after all were taken in ended; None: none yet, or one runs
    next_screen = time.time() + SCREEN_EVERY_S
    late = []                             # read when the screen was found gone: gone through first
    for e in old:
        if e['ev'] == 'prompt':
            acked.add(e.get('ack'))
            started = True
            ours.add(e.get('prompt_id') or '')
        elif e['ev'] == 'stop':
            turns.append(str(e.get('text') or ''))
        elif e['ev'] == 'fail':
            return 1, FAILED.format(e.get('why'))
    running = started      # the turn that took our words in last has not ended
    if old and old[-1]['ev'] != 'prompt':
        started = running = False
        if acked == want and turns:
            return 0, joined(turns)
        if acked == want:
            return STOPPED_RC, STOPPED_WHY
    while True:
        new, late = late + tail.read(), []
        for e in new:
            ev = e.get('ev')
            if e.get('carried'):          # copied over when the file started anew: seen already
                continue
            if ev == 'prompt':
                a = e.get('ack')
                if a in want:
                    acked.add(a)
                    started = running = True
                    if e.get('prompt_id'):
                        ours.add(e['prompt_id'])
            elif ev == 'interrupt' and started:      # an Escape stopped a turn
                if not done and e.get('prompt_id') in ours:      # one of ours, before it finished
                    return STOPPED_RC, ('a person stopped the turn that took the words in (Escape in the screen) before '
                                        'it finished: no answer')
                if done:          # a later turn (a person's, joined within IDLE_S) was stopped: ours were answered
                    ended = time.time()
                # else another turn's (a person's, ours queued behind it) or one without a prompt_id: not ours
            elif ev == 'fail' and started:       # the CLI's own error ended a turn: no stop line comes for it
                if done:          # a later turn (a person's): ours were answered
                    ended = time.time()
                elif running and (not e.get('prompt_id') or e['prompt_id'] in ours or not ours):
                    return 1, FAILED.format(e.get('why'))
                # else another turn's (a person's, ours queued behind it)
            elif ev == 'stop' and started:
                running = False
                turns.append(str(e.get('text') or ''))      # turns before the last receipt are joined as well
                if acked == want:
                    ended, done = time.time(), True
        now = time.time()
        look = time.monotonic()
        if not A.working(root, now):
            idle += look - looked
        looked = look
        if ended is not None:
            if A.is_busy(root):
                ended = None              # another turn runs: its stop line comes later
            elif now - ended >= IDLE_S:
                return 0, joined(turns)
        if acked != want and idle >= wait:
            return 1, (f'blocked: put into the CLI\'s inbox, but it did not take {len(want - acked)} of {len(want)} in '
                       f'within {wait:g} s of the CLI being idle ("Delivered" in eca-a2a: no receipt from its UserPromptSubmit '
                       'hook; it may still take them in: the round then goes on by itself)')
        if now >= next_screen:
            next_screen = now + SCREEN_EVERY_S
            if not screen_alive():
                late = tail.read()
                if late:
                    continue
                if done:
                    return 0, joined(turns)       # what was answered before the screen went
                if started:       # taken in, not finished, the screen is gone
                    return 1, ('the eca screen closed before the CLI finished the turn it took the words into; the round '
                               'runs again by itself without the screen (the CLI may see the words twice)')
                return 1, 'the eca screen closed before the CLI took the words in; the round runs again by itself without the screen'
        time.sleep(POLL_S)
