# ecainterject.py: X/eca/interject/, the folder through which a running eca's agent offers eca-llm sentences said during a CLI turn off screen.
# "Joining a running turn" in aos-spec/agent/eca and in aos-spec/agent/eca/impl. The files, each written whole (a temporary name, then renamed):
#   the folder itself   made by eca-llm when its stream-json turn has started: it reads offers from now on
#   <id>.json           an offered sentence {"text", "from"?} (the agent; <id> is the message's id, m42)
#   <id>.taken          the CLI took that sentence in (eca-llm, at its replay or command_lifecycle "started")
#   closed              eca-llm writes no more sentences to the CLI (it looks once more after writing this)
#   background          while only background work is left of the turn (eca-llm): {"since": epoch seconds, "tasks": [{"type", "what"}]}
# The agent clears the folder before each model call of a round and after it (one last look for marks first); a
# sentence moves into the round only on its mark, so one offered and never marked stays in the inbox.
import json
import os
import re
import shutil

import aos_file

DIR = 'interject'
CLOSED = 'closed'
BACKGROUND = 'background'
OFFER, TAKEN = '.json', '.taken'
POLL = 0.2          # seconds between two looks, on both sides
ID = re.compile(r'[A-Za-z0-9_-]+')      # the agent's message ids (m42): safe as a file name


def folder(root):
    return os.path.join(root, 'eca', DIR)


def clear(root):
    shutil.rmtree(folder(root), ignore_errors=True)


def listen(root):
    """eca-llm: its turn has started, offers are read from now on (a folder that cannot be made: no offers, the turn runs)."""
    try:
        os.makedirs(folder(root), exist_ok=True)
    except OSError:
        pass


def listening(root):
    """The agent: may it offer now? (eca-llm made the folder and has not said closed)"""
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
    """eca-llm: the CLI took message mid in."""
    return put(root, mid + TAKEN, '')


def close(root):
    put(root, CLOSED, '')


def set_background(root, data):
    """eca-llm: data is what is left running ({"since", "tasks"}), None: nothing to say. False when it could not be done."""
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
    """The agent: -> {"since", "tasks": [{"type", "what"}]}, or None (no such file, unreadable or malformed)."""
    try:
        with open(os.path.join(folder(root), BACKGROUND), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    since, tasks = d.get('since'), d.get('tasks')
    if type(since) not in (int, float) or not 0 <= since < 1e11 or not isinstance(tasks, list) or not tasks:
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
    """eca-llm: the sentences offered and not marked yet, [(id, item)] in the order they were said (m9 before m10)."""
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
