# inbox.py: the agent's mouth — a unix socket in P that say / ask / prompts talk to, feeding one in-memory inbox the main loop reads.
"""Wire (implementation, not interface): the client sends one JSON line {"op", "id", "text"} and reads one JSON
line back {"ok": bool, "text" or "id"}. say gets its id back at once (0 = received, not done). ask keeps the
connection open until the round its words landed in has a final answer; if the agent dies first the
connection just closes (ask exits 4). The socket file is P/.agent.sock."""
import collections, json, os, socket, threading
import msgs


class Item:
    """One thing someone said. conn is None for say (nobody waits), a socket for ask, or a callable sink."""

    def __init__(self, id, text, conn=None):
        self.id, self.text, self.conn = id, text, conn

    def answer(self, ok, text):
        if self.conn is None:
            return
        if callable(self.conn):
            return self.conn(ok, text)
        try:
            self.conn.sendall((json.dumps({"ok": ok, "text": text}) + "\n").encode())
        except OSError:
            pass                              # the asker went away; nobody to give it to
        self.conn.close()


class Inbox:
    """Thread-safe queue in arrival order. The main loop peeks with first(), takes with take(), waits with wait()."""

    def __init__(self):
        self.q = collections.deque()
        self.cv = threading.Condition()

    def put(self, item):
        with self.cv:
            self.q.append(item)
            self.cv.notify()

    def first(self):
        with self.cv:
            return self.q[0] if self.q else None

    def take(self):
        with self.cv:
            return self.q.popleft()

    def __len__(self):
        with self.cv:
            return len(self.q)

    def wait(self, timeout):
        """The pseudo code's wait(self.inbox): sleep until someone speaks (timeout only so signals get through)."""
        with self.cv:
            if not self.q:
                self.cv.wait(timeout)


def serve(P, inbox, prompts, log, heard=lambda: None):
    """Bind P/.agent.sock and answer connections in a background thread. chdir + relative bind:
    a unix socket path is at most 107 bytes and kernel slots nest deep."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    here = os.getcwd()
    os.chdir(P)
    try:
        if os.path.lexists(".agent.sock"):
            os.unlink(".agent.sock")
        s.bind(".agent.sock")
    finally:
        os.chdir(here)
    s.listen(64)
    threading.Thread(target=accept_loop, args=(s, inbox, prompts, log, heard), daemon=True).start()
    return s


def reply(conn, obj):
    try:
        conn.sendall((json.dumps(obj) + "\n").encode())
    except OSError:
        pass
    conn.close()


def accept_loop(s, inbox, prompts, log, heard):
    while True:
        conn, _ = s.accept()
        try:
            conn.settimeout(2)
            line = conn.makefile("rb").readline()
            conn.settimeout(None)
            req = json.loads(line)
            op, id, text = req["op"], req.get("id", ""), req.get("text", "")
        except (OSError, ValueError, KeyError):
            reply(conn, {"ok": False, "text": "bad request"})
            continue
        if op in ("say", "ask"):
            log(f"heard {op} id={id}: {text!r}")
            inbox.put(Item(id, text, conn if op == "ask" else None))
            heard()                           # state's queue goes up now, even while the loop is busy
            if op == "say":
                reply(conn, {"ok": True, "id": id})
        elif op == "prompts" and prompts.how == "memory":
            reply(conn, {"ok": True, "text": msgs.show(prompts.all())})
        else:
            reply(conn, {"ok": False, "text": f"unknown op {op}"})
