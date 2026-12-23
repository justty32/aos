#!/usr/bin/env python3
# userstate.py: the user-state of a node a human is behind (afk or back): reading and setting X/user-state.json.
# "user-state" in aos-spec/agent/attention (main-user): the node's own state, there with or without the attention
# extension; anyone may read it. The file holds four things: {"state": "afk"|"back", "since": <UTC time>, "note": <the
# words given, kept as they are, never parsed>, "by": <who set it>}. Never set, missing or unreadable = afk.
# As a program (me and meweb use the module): userstate.py <root> [afk|back|bak [--by NAME] [note...]] -> prints the line.
import json
import os
import sys
import threading
import time

FILE = 'user-state.json'
STATES = ('afk', 'back')
ALIAS = {'bak': 'back'}


def read(root):
    """-> {"state", "since", "note", "by"}; never set or unreadable: {"state": "afk", "since": None, ...}."""
    try:
        with open(os.path.join(root, FILE), encoding='utf-8') as fh:
            d = json.load(fh)
        if isinstance(d, dict) and d.get('state') in STATES and isinstance(d.get('since'), str):
            return {'state': d['state'], 'since': d['since'], 'note': str(d.get('note') or ''), 'by': str(d.get('by') or '')}
    except (OSError, ValueError):
        pass
    return {'state': 'afk', 'since': None, 'note': '', 'by': ''}


def write(root, state, note='', by='user'):
    """Set it now -> what was written. The note is one line, kept as given."""
    d = {'state': ALIAS.get(state, state), 'since': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
         'note': ' '.join(str(note).split()), 'by': by or 'user'}
    p = os.path.join(root, FILE)
    own = f'.{os.getpid()}.{threading.get_ident()}.tmp'      # of this write alone: several may write at once
    tmp = os.path.join(root, 'agent', '.' + FILE + own) if os.path.isdir(os.path.join(root, 'agent')) else p + own
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(d, ensure_ascii=False) + '\n')
    os.replace(tmp, p)
    return d


def line(root, d=None):
    """The one English line agents read: user-state afk since <time> (set by user: <note>)."""
    d = d or read(root)
    if not d['since']:
        return 'user-state afk (never set)'
    return f'user-state {d["state"]} since {d["since"]} (set by {d["by"] or "user"}' + (f': {d["note"]})' if d['note'] else ')')


def status_line(root):
    """The line "agent status" adds for a node whose user-state was ever set; '' for any other agent."""
    return line(root) + '\n' if root and os.path.isfile(os.path.join(root, FILE)) else ''


def main(argv):
    if not argv or not argv[0].startswith('/') or (len(argv) > 1 and argv[1] not in STATES + tuple(ALIAS)):
        print('usage: userstate.py <absolute root> [afk|back|bak [--by NAME] [note...]]')
        return 2
    root, rest = argv[0], argv[2:]
    if len(argv) > 1:
        by = 'user'
        if rest[:1] == ['--by'] and len(rest) >= 2:
            by, rest = rest[1], rest[2:]
        if not os.path.isdir(root):
            print(f'error: {root} is not a folder; nothing set')
            return 1
        write(root, argv[1], ' '.join(rest), by)
    print(line(root))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
