# ecainterject.py: X/eca/interject/, the folder through which a running eca's agent offers eca-llm sentences said during a CLI turn off screen.
# "Joining a running turn" in aos-spec/agent/eca and in aos-spec/agent/eca/impl. The keeper (ecallmkeep.py) is eca-llm's process that holds the
# CLI. The files, each written whole (a temporary name, then renamed):
#   the folder itself   made by the keeper when the CLI has started: offers are read from now on
#   cli                 the record {"keeper", "cli", "agent"}, each [pid, start time] or null (the keeper), with "session" and "how":
#                       the conversation and a hash a part of how the CLI was started (ecallmstream.py)
#   call                {"id", "text", "limit", "caller"}, a call's prompt (eca-llm); renamed call.in by the keeper just before it
#                       writes the prompt
#   reply               {"id", "rc", "results", "other", "err"} or {"id", "oserror"}: the call's end (the keeper); eca-llm removes it
#   shut                the keeper closes the CLI's stdin, or ends it: no call is written from now on
#   <id>.json           an offered sentence {"text", "from"?} (the agent; <id> is the message's id, m42)
#   <id>.taken          the CLI took that sentence in (the keeper, at its replay or command_lifecycle "started")
#   closed              the keeper writes no more sentences to the CLI for this call (it looks once more after writing this)
#   background          while only background work is left, or a turn of the CLI's own runs (the keeper): {"since": epoch seconds,
#                       "tasks": [{"type", "what"}], "turn": whether such a turn runs; then tasks may be empty}
# X/eca/own/<n>.json (beside the folder): {"at", "text"}, what a turn of the CLI's own said, until the agent takes it in.
# The keeper removes its files at its end, and the folder unless offers or marks are still in it. The agent removes its
# offers and marks before each model call of a round and after it (one last look for marks first), and a folder whose
# keeper is gone; a sentence moves into the round only on its mark, so one offered and never marked stays in the inbox.
# X/eca/interject.lock (beside the folder): a flock around writing "call", writing "shut" and removing the folder, so a call is
# either picked up or left untouched for its eca-llm to start a new CLI with.
# X/eca/agent-proc.json (beside the folder): {"agent": [pid, start time], "limit": the llm time limit}, written at the agent's
# start and before each round's call, left there; one of a dead process counts for nothing. The keeper ends the CLI when
# that process is gone; eca-llm hands it the limit with each call.
import contextlib
import fcntl
import json
import os
import re
import shutil
import time

import aos_file
import aos_kill as K

DIR = 'interject'
CLI, CALL, CALL_IN, REPLY = 'cli', 'call', 'call.in', 'reply'
AGENT = 'agent-proc.json'      # in X/eca
LOCK = 'interject.lock'        # in X/eca
CLOSED = 'closed'
BACKGROUND = 'background'
SHUT = 'shut'
OWN = 'own'                    # X/eca/own
OFFER, TAKEN = '.json', '.taken'
POLL = 0.2          # seconds between two looks, on both sides
ID = re.compile(r'[A-Za-z0-9_-]+')      # the agent's message ids (m42): safe as a file name


def folder(root):
    return os.path.join(root, 'eca', DIR)


@contextlib.contextmanager
def locked(root):
    """The folder's flock held (no X/eca to hold it in: nothing to guard, the writes and removals fail by themselves)."""
    try:
        fd = os.open(os.path.join(root, 'eca', LOCK), os.O_RDWR | os.O_CREAT, 0o600)
    except OSError:
        yield
        return
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def clear(root):
    with locked(root):
        shutil.rmtree(folder(root), ignore_errors=True)


def remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def listen(root):
    """The keeper: the CLI has started, offers are read from now on; what an earlier keeper left of its own is removed."""
    try:
        os.makedirs(folder(root), exist_ok=True)
    except OSError:
        return
    for n in (CLOSED, CALL, CALL_IN, REPLY, SHUT):
        remove(os.path.join(folder(root), n))


def listening(root):
    """The agent: may it offer now? (the keeper made the folder and has not said closed)"""
    d = folder(root)
    return os.path.isdir(d) and not os.path.exists(os.path.join(d, CLOSED))


def put(root, name, data):
    """Write the file name in the folder whole; False when it is not there (the turn is over)."""
    d = folder(root)
    try:
        aos_file.write_file(os.path.join(d, name), data)
    except OSError:
        return False
    return True


def offer(root, mid, item):
    """The agent offers the sentence item ({"text", "from"?}) said as message mid."""
    return bool(ID.fullmatch(mid)) and put(root, mid + OFFER, json.dumps(item, ensure_ascii=False))


def mark(root, mid):
    """The keeper: the CLI took message mid in."""
    return put(root, mid + TAKEN, '')


def close(root):
    put(root, CLOSED, '')


def get(root, name):
    """The JSON object in the folder's file name, or None."""
    try:
        with open(os.path.join(folder(root), name), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def ident(x):
    """[pid, start time] as written -> (pid, start), else None."""
    if isinstance(x, list) and len(x) == 2 and type(x[0]) is int and x[0] > 0 and isinstance(x[1], str):
        return x[0], x[1]
    return None


def put_record(root, keeper, cli, agent, how=None):
    """The keeper: make the folder and write the record, in one go with respect to clear_dead."""
    with locked(root):
        try:
            os.makedirs(folder(root), exist_ok=True)
        except OSError:
            return False
        return put(root, CLI, json.dumps(dict(how or {}, keeper=keeper, cli=cli, agent=agent)))


def record_since(root):
    """-> when the record was written (epoch seconds), or None."""
    try:
        return os.stat(os.path.join(folder(root), CLI)).st_mtime
    except OSError:
        return None


def clear_dead(root):
    """Remove the folder of a record whose keeper and CLI are both gone; looked at again under the lock."""
    with locked(root):
        rec = record(root)
        if rec and not any(x and K.proc_alive(x) for x in rec.values()):
            shutil.rmtree(folder(root), ignore_errors=True)


def record(root):
    """-> {"keeper": (pid, start), "cli": (pid, start) or None}, or None (no record)."""
    d = get(root, CLI)
    if d is None or ident(d.get('keeper')) is None:
        return None
    return {'keeper': ident(d['keeper']), 'cli': ident(d.get('cli'))}


def how_of(root):
    """-> (the conversation, {part: hash} of how the CLI on record was started); ('', {}) when the record does not say."""
    d = get(root, CLI) or {}
    how = d.get('how')
    return str(d.get('session') or ''), how if isinstance(how, dict) else {}


def shut_said(root):
    return os.path.exists(os.path.join(folder(root), SHUT))


def put_call(root, cid, text, limit, caller):
    """eca-llm: the call, unless the keeper has said shut (or the folder is gone). -> True: written."""
    with locked(root):
        return not shut_said(root) and put(root, CALL, json.dumps({'id': cid, 'text': text, 'limit': limit, 'caller': caller}))


def call_waits(root, cid):
    """eca-llm: is its call still there, never picked up?"""
    return (get(root, CALL) or {}).get('id') == cid


def shut_unless_call(root):
    """The keeper: say shut, unless a call waits to be picked up (then False: pick it up)."""
    with locked(root):
        if os.path.exists(os.path.join(folder(root), CALL)):
            return False
        put(root, SHUT, '')
        return True


def shut_now(root):
    """The keeper, its CLI gone: say shut; a call that waits is left as it is."""
    with locked(root):
        put(root, SHUT, '')


def pick_call(root):
    """The keeper: take the call that waits, renamed call.in first, "closed" of an earlier one removed -> {"id", "text"}, or None."""
    d = folder(root)
    try:
        os.replace(os.path.join(d, CALL), os.path.join(d, CALL_IN))
    except OSError:
        return None
    remove(os.path.join(d, CLOSED))
    return get(root, CALL_IN)


def reply(root):
    return get(root, REPLY)


def drop_reply(root):
    remove(os.path.join(folder(root), REPLY))


def end(root):
    """End the keeper and the CLI of the record, with all below them, and remove the folder. -> True when one was alive."""
    rec = record(root) or {}
    live = [x for x in rec.values() if x and K.proc_alive(x)]
    if live:
        K.stop_kill(live)
    clear(root)
    return bool(live)


def sweep(root):
    """The agent, between calls: its offers and marks removed; a folder with no live keeper goes whole, its CLI ended."""
    rec = record(root)
    if not rec or not K.proc_alive(rec['keeper']):
        end(root)
        return
    for n in names(root):
        if n.endswith((OFFER, TAKEN)):
            remove(os.path.join(folder(root), n))


def finish(root):
    """The keeper, at its end: its files removed; the folder too, unless offers or marks are in it (the agent reads the
    marks, then sweeps: "closed" stays with them) or a call it never picked up (its eca-llm looks for it)."""
    with locked(root):
        for n in (CLI, CALL_IN, REPLY, BACKGROUND):
            remove(os.path.join(folder(root), n))
        if not any(n == CALL or n.endswith((OFFER, TAKEN)) for n in names(root)):
            shutil.rmtree(folder(root), ignore_errors=True)


def put_own(root, at, text):
    """The keeper: what a turn of the CLI's own said, written whole, mode 0600, names in order. False: not kept."""
    d = os.path.join(root, 'eca', OWN)
    name = f'{time.time_ns():020d}.json'
    tmp = os.path.join(d, '.' + name + '.tmp')
    try:
        os.makedirs(d, exist_ok=True)
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as fh:
            json.dump({'at': at, 'text': text}, fh, ensure_ascii=False)
        os.replace(tmp, os.path.join(d, name))
    except (OSError, UnicodeError):
        remove(tmp)
        return False
    return True


def own_files(root):
    """-> the paths of X/eca/own/*.json, in order."""
    d = os.path.join(root, 'eca', OWN)
    try:
        return [os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith('.json') and not n.startswith('.')]
    except OSError:
        return []


def agent_file(root):
    return os.path.join(root, 'eca', AGENT)


def set_agent(root, limit):
    """The agent: it says which process it is and its llm time limit (a file that cannot be written: the keeper does not
    watch it)."""
    try:
        os.makedirs(os.path.dirname(agent_file(root)), exist_ok=True)
        aos_file.write_file(agent_file(root), json.dumps({'agent': K.proc_id(os.getpid()), 'limit': limit}), unique=True)
    except OSError:
        pass


def said(root):
    try:
        with open(agent_file(root), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def agent(root):
    """-> (pid, start) of the live agent that said so, or None (none said, or a dead one: eca-llm run by hand)."""
    x = ident(said(root).get('agent'))
    return x if x and K.proc_alive(x) else None


def limit(root):
    """-> the llm time limit the agent said (seconds), or None."""
    x = said(root).get('limit')
    return x if type(x) in (int, float) and x > 0 else None


def set_background(root, data):
    """The keeper: data is what is left running ({"since", "tasks"}), None: nothing to say. False when it could not be done."""
    if data is not None:
        return put(root, BACKGROUND, json.dumps(data, ensure_ascii=False))
    try:
        os.remove(os.path.join(folder(root), BACKGROUND))
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def background(root):
    """The agent: -> {"since", "tasks": [{"type", "what"}], "turn"}, or None (no such file, unreadable or malformed)."""
    try:
        with open(os.path.join(folder(root), BACKGROUND), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    since, tasks, turn = d.get('since'), d.get('tasks'), d.setdefault('turn', False)
    if type(since) not in (int, float) or not 0 <= since < 1e11 or not isinstance(tasks, list) or type(turn) is not bool \
            or not (tasks or turn):
        return None
    if not all(isinstance(x, dict) and isinstance(x.get('type'), str) and isinstance(x.get('what'), str) for x in tasks):
        return None
    return d


def names(root):
    try:
        return [n for n in os.listdir(folder(root)) if not n.startswith('.')]
    except OSError:
        return []


def taken(root):
    """The ids marked taken."""
    return {n[:-len(TAKEN)] for n in names(root) if n.endswith(TAKEN)}


def offers(root):
    """The keeper: the sentences offered and not marked yet, [(id, item)] in the order they were said (m9 before m10)."""
    ns = names(root)
    done = {n[:-len(TAKEN)] for n in ns if n.endswith(TAKEN)}
    out = []
    for mid in sorted((n[:-len(OFFER)] for n in ns if n.endswith(OFFER)), key=lambda m: (len(m), m)):
        if mid in done:
            continue
        try:
            with open(os.path.join(folder(root), mid + OFFER), encoding='utf-8') as fh:
                item = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(item, dict) and isinstance(item.get('text'), str):
            out.append((mid, item))
    return out
