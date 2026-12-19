# ecaa2arun.py: eca-a2a's putting in and waiting: a round's words into the screen CLI's inbox, then its answer from the events.
# Used by eca-llm while the screen is open and eca-a2a is carried ("Put in even while the CLI answers", "Delivered" and
# "Getting the answer" in aos-spec/agent/eca/eca-a2a). What both sides share (the events file, the busy mark, the
# receipt id) is in ecaa2a.py. The waiting mark holds the receipt ids, for the agent's Escape when it cancels (ecaa2aesc.py);
# a person's Escape on the turn that took our words in (an interrupt line) ends the wait without an answer and leaves
# the mark X/eca/a2a/stopped with the round's ids: the agent then drops the round as ctl cancel does ("A person stops
# the turn" in aos-spec/agent/eca/eca-a2a/interrupt).
import json
import os
import socket
import stat
import time
import uuid

import ecaa2a as A

NOTIFY = 'aos-notify'      # the sender shown when a sentence has no "from"
NAME_MAX = 1024            # characters of a sender's name kept (a root); a longer one keeps its tail
CONNECT_S = 3              # seconds to connect to the inbox socket
POLL_S = 0.1               # seconds between two reads of the events file
SCREEN_EVERY_S = 1.0       # how often the wait asks tmux whether the screen is still there
IDLE_S = 1.0               # after a turn ends, seconds without a new one before the CLI counts as idle (a queued word
                           # or a person's question starts the next turn within a moment of the Stop hook)
STOPPED_RC = 4             # answer(): a person stopped our turn (run() returns 1 and leaves the stopped mark)
# said inside every message: it is not a Claude session that wrote it, so no SendMessage back
NOTE = ('(put into this screen by aos for its agent, not sent by a Claude session: answer in your normal reply; do not '
        'use SendMessage for it)')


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


def sender(frm):
    """The name shown ("Each message names its sender" in eca-a2a): the sentence's "from", else aos-notify. What cannot go between the quotes of the
    envelope (" < > & and control characters) is dropped; a root is shown whole: past NAME_MAX characters only its tail
    is kept (the end of a root tells which agent), after "..."."""
    name = ''.join(c for c in str(frm or '') if c not in '"<>&' and ord(c) >= 32 and ord(c) != 127).strip()
    if len(name) > NAME_MAX:
        name = '...' + name[len(name) - NAME_MAX + 3:]
    return name or NOTIFY


def envelope(name, text, ident):
    """One message as Claude Code shows a cross-session one ("Message from @name"); not in its documentation (as
    seen with 2.1.340). The closing tag inside the text is broken up so it cannot end the message early."""
    body = text.replace('</cross-session-message', '< /cross-session-message')
    return f'{A.ENVELOPE_FROM}{ident}" from-name="{name}">\n{body}\n{NOTE}\n</cross-session-message>'


def wire(items):
    """items = [{"text", "from"?}] -> ([ids], the bytes for the socket: one JSON line a message)."""
    ids, lines = [], []
    for it in items:
        ident = uuid.uuid4().hex[:12]
        ids.append(ident)
        msg = {'type': 'user', 'message': {'role': 'user',
                                           'content': envelope(sender(it.get('from')), str(it.get('text', '')), ident)}}
        lines.append(json.dumps(msg, ensure_ascii=False) + '\n')
    return ids, ''.join(lines).encode('utf-8')


def deliver(path, data):
    """Connect, write all, close (the socket answers nothing, as seen). OSError when it cannot."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.settimeout(CONNECT_S)
        s.connect(path)
        s.sendall(data)
        s.shutdown(socket.SHUT_WR)
        try:
            s.settimeout(1)
            s.recv(4096)
        except OSError:
            pass
    finally:
        s.close()


def slashed(items):
    """A sentence starting with "/" (after blanks): not put in ("Slash messages are not put in" in eca-a2a)."""
    return [str(it.get('text', '')) for it in items if str(it.get('text', '')).lstrip().startswith('/')]


def run(root, items, wait, screen_alive, rids=()):
    """Put the sentences items (each {"text", "from"?}) into the screen ("Putting into the screen" in eca-a2a) and wait
    for the answer. -> (0, the answer) or (1, why in English: "blocked: ..." when it cannot put in, or the screen went,
    or a person stopped the turn). screen_alive() says whether the eca's screen is still there; rids: the ids of the
    round's sentences ("round"), written into the stopped mark when a person stops the turn (none: no mark). The waiting
    mark holds the receipt ids ({"ids"}): an agent that cancels the round reads them (ecaa2aesc.py)."""
    tail = A.Tail(root)
    mark = os.path.join(A.a2a_dir(root), A.WAITING)
    try:
        path = inbox_of(tail.read())
        if not path:
            return 1, ('blocked: the CLI in the screen has told no inbox yet (no SessionStart seen: the screen was '
                       'opened without eca-a2a, or the CLI waits on a question such as trusting the folder; attach to '
                       'look)')
        ids, data = wire(items)
        with open(mark, 'w') as fh:      # before the words go in: from here on the hook keeps the stop lines (wanted)
            json.dump({'ids': ids}, fh)
        try:
            deliver(path, data)
        except OSError as e:
            return 1, f'blocked: cannot write to the CLI\'s inbox {path}: {e.strerror or e}'
        rc, text = answer(root, tail, ids, wait, screen_alive)
        if rc == STOPPED_RC:
            rc = 1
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
        with open(f + '.tmp', 'w') as fh:
            json.dump({'ids': list(rids), 'at': round(time.time(), 3)}, fh)
        os.replace(f + '.tmp', f)
    except OSError:      # the agent then keeps the round as a failed call (its words go again)
        pass


def answer(root, tail, ids, wait, screen_alive):
    """run()'s wait, after the words were put into the inbox: the receipts, then the turns' ends, from the events.
    T (wait) counts from the moment they were put in, busy or not ("Delivered" in aos-spec/agent/eca/eca-a2a). Once all
    are taken in and a turn has ended, the answers are joined in order until the CLI goes idle: a turn that starts within
    IDLE_S of the last end (a queued word, a person typing in the screen) is waited for and joined too ("Getting the
    answer"). Idle = no busy mark (X/eca/busy, taken off by the Stop hook before it writes the stop line)."""
    want, acked, turns, started, done = set(ids), set(), [], False, False
    ours = set()                          # the prompt_ids of the turns that took our words in
    put_at = time.time()
    ended = None                          # when the last turn after all were taken in ended; None: none yet, or one runs
    next_screen = put_at + SCREEN_EVERY_S
    late = []                             # read when the screen was found gone: gone through first
    while True:
        new, late = late + tail.read(), []
        for e in new:
            ev = e.get('ev')
            if e.get('carried'):          # a start line copied over when the file started anew: seen already
                continue
            if ev == 'prompt':
                a = e.get('ack')
                if a in want:
                    acked.add(a)
                    started = True
                    if e.get('prompt_id'):
                        ours.add(e['prompt_id'])
            elif ev == 'interrupt' and started:      # an Escape stopped a turn
                if not done and e.get('prompt_id') in ours:      # one of ours, before it finished
                    return STOPPED_RC, ('a person stopped the turn that took the words in (Escape in the screen) before '
                                        'it finished: no answer')
                if done:          # a later turn (a person's, joined within IDLE_S) was stopped: ours were answered
                    ended = time.time()
                # else another turn's (a person's, ours queued behind it) or one without a prompt_id: not ours
            elif ev == 'stop' and started:
                turns.append(str(e.get('text') or ''))      # turns before the last receipt are joined as well
                if acked == want:
                    ended, done = time.time(), True
        now = time.time()
        if ended is not None:
            if A.is_busy(root):
                ended = None              # another turn runs: its stop line comes later
            elif now - ended >= IDLE_S:
                return 0, joined(turns)
        if acked != want and now - put_at >= wait:
            return 1, (f'blocked: put into the CLI\'s inbox, but it did not take {len(want - acked)} of {len(want)} in '
                       f'within {wait:g} s of being put in ("Delivered" in eca-a2a: no receipt from its UserPromptSubmit '
                       'hook; it may still answer later)')
        if now >= next_screen:
            next_screen = now + SCREEN_EVERY_S
            if not screen_alive():
                late = tail.read()
                if late:
                    continue
                if done:
                    return 0, joined(turns)       # what was answered before the screen went
                if started:       # taken in, not finished, the screen is gone
                    return 1, ('the eca screen closed before the CLI finished the turn it took the words into; the words '
                               'wait for the next round (the CLI may see them twice)')
                return 1, 'blocked: the eca screen closed before the CLI took the words in'
        time.sleep(POLL_S)
