# ecallmstream.py: one Claude Code turn off screen as `claude -p` in stream-json with stdin kept open, so sentences said meanwhile join it.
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
import queue
import threading
import time
import uuid

import ecainterject as I
import ecallmrun as R
import ecamedia as M

WHAT_MAX = 80       # characters of a background task's description shown
MAIN = ('assistant', 'user', 'stream_event')      # events that show a turn runs, unless a subagent's or a replay


def message(text, u):
    """One user message on stream-json stdin (as Claude Code 2.1.353 takes it)."""
    return json.dumps({'type': 'user', 'message': {'role': 'user', 'content': text}, 'parent_tool_use_id': None,
                       'session_id': '', 'uuid': u}, ensure_ascii=False) + '\n'


def pump(fh, q):
    """Every line the CLI prints on stdout into q, then None at its end."""
    for line in iter(fh.readline, b''):
        q.put(line.decode('utf-8', 'replace'))
    q.put(None)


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

    def seen(self, ev):
        t = ev.get('type')
        if t == 'result':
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
            now = {'since': self.said['since'] if self.said else time.time(), 'tasks': self.tasks}
        if now != self.said and I.set_background(self.root, now):
            self.said = now


def event(line):
    try:
        ev = json.loads(line)
    except ValueError:
        return None
    return ev if isinstance(ev, dict) else None


def run(cmd, env, root, text):
    """The turn, text its prompt -> (exit code, [(the time it came, a result event)], stdout that is no event, stderr).
    OSError: not started."""
    p = R.spawn(cmd, env, 'claude')
    q, err = queue.Queue(), []
    ths = [threading.Thread(target=pump, args=(p.stdout, q), daemon=True),
           threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)]
    for th in ths:
        th.start()
    I.listen(root)
    t = Turn(p, root)
    t.write(text)
    results, other, last = [], [], 0.0
    while True:
        try:
            line = q.get(timeout=I.POLL)
        except queue.Empty:
            line = ''
        if line is None:
            break
        ev = event(line) if line.strip() else None
        if ev is None and line.strip():
            other.append(line)
        elif ev is not None:
            t.seen(ev)
            if ev.get('type') == 'result':
                results.append((time.time(), ev))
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
    for th in ths:
        th.join()
    return p.returncode, results, ''.join(other), (err[0] if err else b'').decode('utf-8', 'replace')
