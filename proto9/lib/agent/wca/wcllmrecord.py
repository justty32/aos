# wcllmrecord.py: the record X/wca/session.json of a wca's webchat session, and whether a call still fits it (fingerprints of the history).
import hashlib
import json
import os

from aos_file import read_json, write_json


def fp(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:32]


def norm(m):
    """One history entry as compared (04b): role and text; an assistant's calls (id, name, args); a tool result's id; a
    user's from. ids, ok and the tool result's name do not count."""
    n = {'role': m.get('role'), 'text': m.get('text') or ''}
    if m.get('role') == 'assistant' and m.get('calls'):
        n['calls'] = [{k: c.get(k) for k in ('id', 'name', 'args')} for c in m['calls'] if isinstance(c, dict)]
    if m.get('role') == 'tool':
        n['id'] = m.get('id', '')
    if m.get('role') == 'user' and m.get('from'):
        n['from'] = m['from']
    return n


def tools_fp(tools):
    return fp(sorted(tools or [], key=lambda t: str(t.get('name'))))


class Record:
    """X/wca/session.json (written whole by aos_file) and X/wca/new (X wca new; taken away here)."""

    def __init__(self, x):
        self.dir = os.path.join(x, 'wca')
        self.path, self.newmark = os.path.join(self.dir, 'session.json'), os.path.join(self.dir, 'new')
        self.d = read_json(self.path, {}, dict)

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        write_json(self.path, self.d)

    def drop_newmark(self):
        try:
            os.remove(self.newmark)
        except OSError:
            pass


def fits(d, w, args, sysfp, fps, hist, newmark):
    """-> how many history entries were sent and answered already (the new ones follow), or None: a new session
    ("Switch when it does not match"; when in doubt, a new one)."""
    old = d.get('fp')
    if (newmark or d.get('state') != 'answered' or not d.get('session') or d.get('webchat') != w
            or d.get('model') != args.model or d.get('effort') != args.effort
            or d.get('sys') != sysfp or not isinstance(old, list)):      # the tools: no new session ("When the tool description is sent")
        return None
    if len(old) >= len(fps) or fps[:len(old)] != old:
        return None
    if any(m.get('role') == 'assistant' for m in hist[len(old):]):     # an assistant entry put in by hand: not ours
        return None
    return len(old)
