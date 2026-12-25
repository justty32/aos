# ecallmkeep.py: the keeper, the process that holds one Claude Code CLI off screen: `claude -p` in stream-json, stdin kept open, over one call or several.
# eca-llm starts it (`eca-llm _keep <fd>`; ecallmstream.py) as a child in a session of its own, stdin, stdout and stderr
# /dev/null; what to start comes as JSON on the pipe <fd>: nothing of it on a command line or in a file. It writes the
# record X/eca/interject/cli, picks up "call" (renamed call.in before the prompt is written) and writes "reply" with its id.
# "Joining a running turn" in aos-spec/agent/eca and in aos-spec/agent/eca/impl: the prompt is a user message on stdin; each
# sentence the agent offers in X/eca/interject/ (ecainterject.py) is written as one more, each with a uuid of its own and
# no "priority" ("now" would end the turn without its answer). Claude Code takes one in before its next model request
# (at a tool boundary); one that comes after the last request gets a turn of its own after the result, in the same
# process (several results). Taken in = its replay (--replay-user-messages) or its command_lifecycle "started", not its
# writing: only then it is marked. A call is replied when every uuid written for it is answered (in a result's
# user_message_uuids, or its command_lifecycle "completed") and no turn of the main conversation runs: first "closed" in
# the folder, one more look (what it finds is written and waited for too).
# "A CLI that stays" in aos-spec/agent/eca/background: with no background work alive then, stdin is closed, the CLI's end
# waited for (CLOSE_WAIT at most) and the reply written; else the reply is written and the CLI stays: the next call is
# picked up by the same loop. A result that names none of the call's messages is a turn of the CLI's own: usage kind
# "own", a line in X/log, X/eca/own/<n>.json. Once no work and no turn are left, stdin is closed. AOS_ECA_STAY=0, or no
# agent to watch: nothing stays; stdin is closed once all is answered and the reply is written when the CLI has ended.
# It ends the CLI and all below it, and itself, within a second of the agent being gone, or of the eca-llm of an open
# call being gone; and one llm time limit after the last reply.
import json
import os
import queue
import threading
import time
import traceback
import uuid

import aos_kill as K
from aos_time import utc_iso
import ecaclaudellm as CL
import ecainterject as I
import ecallmrun as R
import ecallmslot as SL
import ecamedia as M
from agentkept import what_runs
from ecallmusage import keep_usage

WHAT_MAX = 80       # characters of a background task's description shown
MAIN = ('assistant', 'user', 'stream_event')      # events that show a turn runs, unless a subagent's or a replay
WATCH = 0.5         # seconds between two looks at whether eca-llm and the agent are still there
WAITING = 0.01      # seconds between two looks for the call, before it is picked up
TAKING = 0.02       # seconds between two looks for eca-llm having taken the reply
ERR_KEPT = 65536    # bytes of the CLI's stderr kept, the last ones
ERR_WAIT = 2.0      # seconds waited for the end of stderr or stdout once the CLI has ended (something it left may hold it open)
IDLE = 0.05         # seconds between two looks for a call while the CLI stays
CLOSE_WAIT = 5.0    # seconds waited for the CLI to end, its stdin closed, before the reply goes out without its end
QUIET = 2.0         # seconds with no work and no turn before a staying CLI's stdin is closed: the turn about an ended job starts just after
LIMIT = 10800       # seconds a CLI stays after its last reply when the call said no llm time limit
WORDS_MAX = 2000    # characters of an own turn's words in X/log
WRITING = threading.Lock()      # held to write a reply or remove the folder; the watch takes it for good


def message(text, u):
    """One user message on stream-json stdin (as Claude Code 2.1.353 takes it)."""
    return json.dumps({'type': 'user', 'message': {'role': 'user', 'content': text}, 'parent_tool_use_id': None,
                       'session_id': '', 'uuid': u}, ensure_ascii=False) + '\n'


def pump(fh, q):
    """Every line the CLI prints on stdout into q, then None at its end."""
    for line in iter(fh.readline, b''):
        q.put(line.decode('utf-8', 'replace'))
    q.put(None)


def keep_tail(fh, buf):
    """The CLI's stderr read as it comes, the last ERR_KEPT bytes of it kept in buf (a bytearray)."""
    for b in iter(lambda: fh.read1(ERR_KEPT), b''):
        buf += b
        del buf[:-ERR_KEPT]


class Turn:
    """What has been written to the CLI and seen of it: of the CLI itself, and of the call that is open (nothing is kept of
    the calls before it)."""

    def __init__(self, p, root, stay):
        self.p, self.root, self.stay = p, root, stay
        self.open = True         # its stdin
        self.running = True      # a turn of the main conversation runs
        self.tasks = []          # the background work alive, [{"type", "what"}]; ambient ones left out
        self.said = None         # what X/eca/interject/background says now, None: no file
        self.call = None         # the call that is open
        self.first = True        # no reply has been written yet
        self.since = time.time()      # the last reply (an own turn's "sec" counts from it)
        self.other = []          # the call's stdout that is no event
        self.clear()

    def clear(self):
        self.ids = {}            # uuid written -> the agent's message id (None: the call's own prompt)
        self.started, self.answered = set(), set()
        self.results = []        # [(the time it came, a result event)] that make the reply
        self.closed = False      # "closed" is said: no more offers read
        self.complete = False    # all is answered: what comes now is the CLI's own

    def write(self, text, mid=None):
        u = str(uuid.uuid4())
        try:
            self.p.stdin.write(message(text, u).encode())
            self.p.stdin.flush()
        except OSError:          # the CLI has ended: not written, so never taken in
            self.shut()
            return 0
        self.ids[u] = mid
        self.running = True
        return 1

    def shut(self):
        if self.open:
            self.open = False
            try:
                self.p.stdin.close()
            except OSError:
                pass

    def look(self):
        """Write each sentence offered since the last look ("[from x] words", as in the prompt). -> how many."""
        have, n = set(self.ids.values()), 0
        for mid, item in I.offers(self.root):
            if mid not in have and self.open:
                n += self.write(M.block_of(item), mid)
        return n

    def took(self, u):
        if u in self.ids and u not in self.started:
            self.started.add(u)
            if self.ids[u] is not None:
                I.mark(self.root, self.ids[u])

    def own(self, ev):
        """Is this result event a turn of the CLI's own?"""
        if not self.stay:
            return False
        if self.call is None:
            return not self.first      # before the first call is picked up: what the CLI says about its start
        if self.complete:
            return True
        us = ev.get('user_message_uuids')
        if self.first and ev.get('is_error') and not us:
            return False      # a CLI that fails at its start (no such conversation) names no message
        if us:
            return not any(u in self.ids for u in us)
        # no list or an empty one (Claude Code 2.1.353 at an own turn): the call's only if a message of it was taken in
        return not any(u in self.started for u in self.ids)

    def own_turn(self, ev):
        """Its usage, one line in X/log, and, with words and no error, X/eca/own/<n>.json for the agent."""
        keep_usage(self.root, ev, round(time.time() - self.since, 3), 'own')
        words = str(ev.get('result') or '').strip()
        said = ' '.join(words.split()) or '; '.join(str(x) for x in ev.get('errors') or []) or '(no words)'
        CL.log(self.root, f'a turn of the CLI\'s own{" failed" if ev.get("is_error") else ""}: {said[:WORDS_MAX]}')
        if words and not ev.get('is_error') and not I.put_own(self.root, utc_iso(), words):
            CL.log(self.root, 'what that turn said could not be kept for the history')

    def seen(self, ev):
        t = ev.get('type')
        if t == 'result':
            us = ev.get('user_message_uuids')
            if self.own(ev):
                self.own_turn(ev)
            else:
                self.results.append((time.time(), ev))
            # a result that names no message answers what was taken in before it
            self.answered.update(u for u in (us or self.started) if u in self.ids)
            self.running = False
        elif (t in MAIN and ev.get('parent_tool_use_id') is None and not ev.get('isReplay')
              or t == 'system' and ev.get('subtype') == 'init' or t == 'command_lifecycle' and ev.get('state') == 'started'):
            self.running = True
        if t == 'system' and ev.get('subtype') == 'background_tasks_changed':
            self.live(ev.get('tasks'))
        if t == 'user' and ev.get('isReplay'):
            self.took(ev.get('uuid'))
        elif t == 'command_lifecycle' and ev.get('state') == 'started':
            self.took(ev.get('command_uuid'))
        elif t == 'command_lifecycle' and ev.get('state') == 'completed' and ev.get('command_uuid') in self.ids:
            self.answered.add(ev.get('command_uuid'))

    def done(self):
        return all(u in self.answered for u in self.ids)

    def live(self, tasks):
        """The event carries the whole set, so it replaces the one kept."""
        self.tasks = [{'type': str(x.get('task_type') or '?'), 'what': ' '.join(str(x.get('description') or '').split())[:WHAT_MAX]}
                      for x in (tasks if isinstance(tasks, list) else []) if isinstance(x, dict) and x.get('ambient') is not True]

    def tell(self):
        """Write, rewrite or remove X/eca/interject/background when what it should say has changed; "since" stays while what
        it says is of the same kind (work left, or a turn of the CLI's own)."""
        now = None
        turn = self.call is None and self.running
        if turn or self.tasks and not self.running and (self.call is None or self.done()):
            since = self.said['since'] if self.said and self.said['turn'] == turn else time.time()
            now = {'since': since, 'tasks': self.tasks, 'turn': turn}
        if now != self.said and I.set_background(self.root, now):
            self.said = now


def event(line):
    try:
        ev = json.loads(line)
    except ValueError:
        return None
    return ev if isinstance(ev, dict) else None


def end_all(p):
    """SIGKILL to the CLI p (None: not started) and to everything below this process."""
    mine = K.procs_below(os.getpid())
    cli = K.proc_id(p.pid) if p is not None and p.returncode is None else None
    K.stop_kill(mine + ([cli] if cli else []))


def watch(spec, held):
    """(a thread) the eca-llm of the open call, or the agent, gone: the CLI and all below it end, then this process."""
    agent = tuple(spec['agent']) if spec['agent'] else None

    def there():
        caller = held.get('caller')      # None: no call is open
        return (agent is None or K.proc_alive(agent)) and (caller is None or K.proc_alive(caller))
    while there():
        time.sleep(WATCH)
    WRITING.acquire()      # never given back: the main thread writes nothing from here on
    try:
        end_all(held.get('p'))
        I.finish(spec['root'])
    finally:
        os._exit(1)


def wait_call(spec):
    """The first call, waited for while eca-llm and the record are there -> the call, or None."""
    root = spec['root']
    while True:
        call = I.pick_call(root)
        if call or not I.record(root) or not K.proc_alive(tuple(spec['caller'])):
            return call
        time.sleep(WAITING)


def put_reply(root, held, call, reply):
    """Write the call's reply; from here its eca-llm may end: it is watched no more."""
    with WRITING:
        held['caller'] = held['call'] = None
        I.close(root)
        I.put(root, I.REPLY, json.dumps(dict(reply, id=call['id'])))
    I.remove(os.path.join(I.folder(root), I.CALL_IN))


def hand_over(spec, held, call, reply):
    """The CLI has ended: write reply, the call's (None: not picked up yet, waited for), and wait until eca-llm has taken it
    or is gone."""
    root = spec['root']
    call = call or wait_call(spec)
    if call is None:
        return
    caller = I.ident(call.get('caller')) or tuple(spec['caller'])
    put_reply(root, held, call, reply)
    while os.path.exists(os.path.join(I.folder(root), I.REPLY)) and K.proc_alive(caller):
        time.sleep(TAKING)


def text_of(err):
    return bytes(err).decode('utf-8', 'replace')


def serve(spec, held):
    """Start the CLI, run the calls on it, hand their replies over. held: 'p' the CLI, 'call' and 'caller' the open call and
    its eca-llm (for watch() and main()), 'served' a reply has gone out."""
    root = spec['root']
    SL.kernel = spec['kernel']
    how = {'session': spec.get('session'), 'how': spec.get('how')}
    try:
        p = R.spawn(spec['cmd'], spec['env'], 'claude')
    except OSError as e:
        I.listen(root)
        I.put_record(root, K.proc_id(os.getpid()), None, spec['agent'])
        hand_over(spec, held, None, {'oserror': [e.errno, e.strerror, e.filename]})
        return
    held['p'] = p
    q, err = queue.Queue(), bytearray()
    ths = [threading.Thread(target=pump, args=(p.stdout, q), daemon=True),
           threading.Thread(target=keep_tail, args=(p.stderr, err), daemon=True)]
    for th in ths:
        th.start()
    I.listen(root)
    I.put_record(root, K.proc_id(os.getpid()), K.proc_id(p.pid), spec['agent'], how)
    t = Turn(p, root, spec['stay'] and bool(spec['agent']))
    call, limit, last = None, LIMIT, 0.0
    closing = replied = quiet = exited = None
    while True:
        if call is None and t.open and (t.first or p.poll() is None):
            call = I.pick_call(root)
            if call is not None:
                held['call'] = call
                held['caller'] = I.ident(call.get('caller')) or tuple(spec['caller'])
                limit = call.get('limit') or LIMIT
                if not t.first:
                    del err[:]
                t.call, closing = call, None
                t.write(call['text'])
        try:
            line = q.get(timeout=I.POLL if call else WAITING if t.first else IDLE)
        except queue.Empty:
            line = ''
        if line is None:
            break
        if line or p.poll() is None:
            exited = None
        else:      # ended, and something it left holds its stdout
            exited = exited or time.monotonic()
            if time.monotonic() - exited > ERR_WAIT:
                break
        ev = event(line) if line.strip() else None
        if ev is None and line.strip():
            if call is not None or t.first:
                t.other.append(line)
        elif ev is not None:
            t.seen(ev)
        if call is None:
            if t.first:
                continue      # nothing is written, and stdin stays open, until the prompt is in
            t.tell()
            now = time.monotonic()
            if now - replied >= limit:
                if I.shut_unless_call(root):
                    CL.log(root, f'the CLI that stayed was ended: {limit:g} s (the llm time limit) after its last reply; it ran: '
                                 f'{what_runs({"tasks": t.tasks, "turn": t.running})}')
                    t.shut()
                    end_all(p)
                    break
            elif t.open and not t.tasks and not t.running:
                quiet = quiet or now
                if now - quiet >= QUIET and I.shut_unless_call(root):
                    t.shut()
            else:
                quiet = None
            continue
        t.tell()
        if closing is None:
            if t.open and not t.closed and time.time() - last >= I.POLL:
                last = time.time()
                t.look()
            if not (t.open and t.done()) or t.stay and t.running:
                continue
            if not t.closed:
                I.close(root)
                t.closed = True
                if t.look():      # offered just before "closed": written, and waited for like the rest
                    continue
            if not t.stay:
                t.shut()
                continue
            t.complete = True
            if not t.tasks and I.shut_unless_call(root):
                t.shut()
                closing = time.monotonic() + CLOSE_WAIT
                continue
        elif not t.tasks and time.monotonic() < closing:
            continue      # its end is waited for; a set that comes late does not hold the reply
        # the reply goes out and the CLI stays
        reply = {'rc': 0, 'results': t.results, 'other': ''.join(t.other), 'err': text_of(err), 'stays': True}
        done, call, closing, quiet = call, None, None, None
        replied, t.since = time.monotonic(), time.time()
        t.call, t.first, t.other = None, False, []
        t.clear()
        held['served'] = True
        t.tell()      # before the reply: the agent looks when its call ends
        put_reply(root, held, done, reply)
    died = t.open
    t.shut()
    p.wait()
    I.set_background(root, None)      # the CLI has ended, and its background work with it
    if not t.first:
        I.shut_now(root)      # a call that waits starts a new CLI; the first call is this keeper's, however the CLI ended
    ths[0].join(ERR_WAIT)
    ths[1].join(ERR_WAIT)
    if call is not None or t.first:
        hand_over(spec, held, call, {'rc': p.returncode, 'results': t.results, 'other': ''.join(t.other), 'err': text_of(err)})
    elif died:
        CL.log(root, f'the CLI that stayed ended by itself (exit {p.returncode}): {R.ended(p.returncode, "", text_of(err))}')


def main(argv):
    """argv: the number of the pipe's read end. -> the exit code."""
    with os.fdopen(int(argv[0]), 'rb') as fh:
        spec = json.loads(fh.read())
    held = {'caller': tuple(spec['caller'])}
    threading.Thread(target=watch, args=(spec, held), daemon=True).start()
    try:
        serve(spec, held)
    except Exception as e:      # a bug: stderr is /dev/null, so it is left in X/log, and the call gets a reason
        CL.log(spec['root'], 'keeper failed: ' + ' | '.join(traceback.format_exc().split('\n')))
        end_all(held.get('p'))
        if held.get('call') or not held.get('served'):
            hand_over(spec, held, held.get('call'), {'rc': 1, 'results': [], 'other': '',
                                                     'err': f'the CLI\'s keeper failed: {e!r} (more in X/log)'})
    with WRITING:
        I.finish(spec['root'])
    return 0
