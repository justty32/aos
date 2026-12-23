# ecallmkeep.py: the keeper, the process that holds one Claude Code turn off screen: `claude -p` in stream-json, stdin kept open, so sentences join it.
# eca-llm starts it (`eca-llm _keep <fd>`; ecallmstream.py) as a child in a session of its own, stdin, stdout and stderr
# /dev/null; what to start comes as JSON on the pipe <fd>: nothing of it on a command line or in a file. It writes the
# record X/eca/interject/cli, reads "call" (renamed call.in before the prompt is written), writes "reply" with the call's
# id, waits for eca-llm to take it, removes its files and ends. It ends the CLI and all below it, and itself, within a
# second of the agent being gone, or of eca-llm being gone before the reply was written.
# "Joining a running turn" in aos-spec/agent/eca and in aos-spec/agent/eca/impl: the prompt is the first user message on stdin; each
# sentence the agent offers in X/eca/interject/ (ecainterject.py) is written as one more, each with a uuid of its own and
# no "priority" ("now" would end the turn without its answer). Claude Code takes one in before its next model request
# (at a tool boundary); one that comes after the last request gets a turn of its own after the result, in the same
# process (several results). Taken in = its replay (--replay-user-messages) or its command_lifecycle "started", not its
# writing: only then it is marked. Stdin is closed only when every uuid written is answered (in a result's
# user_message_uuids, or its command_lifecycle "completed"): first "closed" in the folder, one more look (what it finds is
# written and waited for too), then the close, and the CLI ends, once its background work has.
# While only that work is left (every uuid answered, no turn of the main conversation running, background_tasks_changed's last
# list not empty), X/eca/interject/background says so, for the agent's status.
import json
import os
import queue
import threading
import time
import traceback
import uuid

import aos_kill as K
import ecaclaudellm as CL
import ecainterject as I
import ecallmrun as R
import ecallmslot as SL
import ecamedia as M

WHAT_MAX = 80       # characters of a background task's description shown
MAIN = ('assistant', 'user', 'stream_event')      # events that show a turn runs, unless a subagent's or a replay
WATCH = 0.5         # seconds between two looks at whether eca-llm and the agent are still there
WAITING = 0.01      # seconds between two looks for the call, before it is picked up
TAKING = 0.02       # seconds between two looks for eca-llm having taken the reply
ERR_KEPT = 65536    # bytes of the CLI's stderr kept, the last ones
ERR_WAIT = 2.0      # seconds waited for the end of stderr once the CLI has ended (something it left may hold it open)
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
    """What one run has written to the CLI and seen of it."""

    def __init__(self, p, root):
        self.p, self.root = p, root
        self.ids = {}            # uuid written -> the agent's message id (None: the turn's own prompt)
        self.started, self.answered = set(), set()
        self.closed = False      # "closed" is said: no more offers read
        self.open = True         # its stdin
        self.running = True      # a turn of the main conversation runs
        self.tasks = []          # the background work alive, [{"type", "what"}]; ambient ones left out
        self.said = None         # what X/eca/interject/background says now, None: no file
        self.results = []        # [(the time it came, a result event)] that make the reply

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

    def sort(self, ev):
        """Where a result event goes: today every one is part of the call's reply."""
        self.results.append((time.time(), ev))

    def seen(self, ev):
        t = ev.get('type')
        if t == 'result':
            self.sort(ev)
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
        elif t == 'command_lifecycle' and ev.get('state') == 'completed':
            self.answered.add(ev.get('command_uuid'))
        elif t == 'result':
            us = ev.get('user_message_uuids')
            # a result without the list (a Claude Code that does not give it): it answers what was taken in before it
            self.answered.update(us if isinstance(us, list) else self.started)

    def done(self):
        return all(u in self.answered for u in self.ids)

    def live(self, tasks):
        """The event carries the whole set, so it replaces the one kept."""
        self.tasks = [{'type': str(x.get('task_type') or '?'), 'what': ' '.join(str(x.get('description') or '').split())[:WHAT_MAX]}
                      for x in (tasks if isinstance(tasks, list) else []) if isinstance(x, dict) and x.get('ambient') is not True]

    def tell(self):
        """Write, rewrite or remove X/eca/interject/background when what it should say has changed; "since" stays while it holds."""
        now = None
        if self.tasks and not self.running and self.done():
            now = {'since': self.said['since'] if self.said else time.time(), 'tasks': self.tasks, 'turn': False}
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
    """(a thread) eca-llm or the agent gone: the CLI and all below it end, then this process."""
    caller, agent = tuple(spec['caller']), tuple(spec['agent']) if spec['agent'] else None
    while (agent is None or K.proc_alive(agent)) and (held.get('replied') or K.proc_alive(caller)):
        time.sleep(WATCH)
    WRITING.acquire()      # never given back: the main thread writes nothing from here on
    try:
        end_all(held.get('p'))
        I.finish(spec['root'])
    finally:
        os._exit(1)


def wait_call(spec):
    """The call, waited for while eca-llm and the record are there -> {"id", "text"}, or None."""
    root = spec['root']
    while True:
        call = I.pick_call(root)
        if call or not I.record(root) or not K.proc_alive(tuple(spec['caller'])):
            return call
        time.sleep(WAITING)


def hand_over(spec, held, call, reply):
    """Write reply, the call's (None: not picked up yet, waited for), and wait until eca-llm has taken it or is gone."""
    root = spec['root']
    call = call or wait_call(spec)
    if call is None:
        return
    with WRITING:
        held['replied'] = True      # from here eca-llm may end: it is watched no more
        I.close(root)
        I.put(root, I.REPLY, json.dumps(dict(reply, id=call['id'])))
    while os.path.exists(os.path.join(I.folder(root), I.REPLY)) and K.proc_alive(tuple(spec['caller'])):
        time.sleep(TAKING)


def serve(spec, held):
    """Start the CLI, run its turn on the call, hand the reply over. held: 'p' the CLI, 'call' the call, for watch() and main()."""
    root, call = spec['root'], None
    SL.kernel = spec['kernel']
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
    I.put_record(root, K.proc_id(os.getpid()), K.proc_id(p.pid), spec['agent'])
    t = Turn(p, root)
    other, last = [], 0.0
    while True:
        if call is None:
            call = held['call'] = I.pick_call(root)
            if call is not None:
                held['limit'] = call.get('limit')      # the llm time limit of this call: stored; nothing stays yet to apply it to
                t.write(call['text'])
        try:
            line = q.get(timeout=I.POLL if call else WAITING)
        except queue.Empty:
            line = ''
        if line is None:
            break
        ev = event(line) if line.strip() else None
        if ev is None and line.strip():
            other.append(line)
        elif ev is not None:
            t.seen(ev)
        if call is None:
            continue      # nothing is written, and stdin stays open, until the prompt is in
        t.tell()
        if t.open and not t.closed and time.time() - last >= I.POLL:
            last = time.time()
            t.look()
        if t.open and t.done():
            if not t.closed:
                I.close(root)
                t.closed = True
                if t.look():      # offered just before "closed": written, and waited for like the rest
                    continue
            t.shut()
    t.shut()
    p.wait()
    I.set_background(root, None)      # the CLI has ended, and its background work with it
    ths[0].join()
    ths[1].join(ERR_WAIT)
    hand_over(spec, held, call, {'rc': p.returncode, 'results': t.results, 'other': ''.join(other),
                                 'err': bytes(err).decode('utf-8', 'replace')})


def main(argv):
    """argv: the number of the pipe's read end. -> the exit code."""
    with os.fdopen(int(argv[0]), 'rb') as fh:
        spec = json.loads(fh.read())
    held = {}
    threading.Thread(target=watch, args=(spec, held), daemon=True).start()
    try:
        serve(spec, held)
    except Exception as e:      # a bug: stderr is /dev/null, so it is left in X/log, and the call gets a reason
        CL.log(spec['root'], 'keeper failed: ' + ' | '.join(traceback.format_exc().split('\n')))
        end_all(held.get('p'))
        hand_over(spec, held, held.get('call'), {'rc': 1, 'results': [], 'other': '',
                                                 'err': f'the CLI\'s keeper failed: {e!r} (more in X/log)'})
    with WRITING:
        I.finish(spec['root'])
    return 0
