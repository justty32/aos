# butlerleavestate.py: what the leave programs share: today's entry of <butler>/leave.json, leave-conf.json, the user-facing words.
# Used by butlerleave.py (leave_set, leave_ask) and butlersail.py (leave_sail); imports nothing of theirs.
import datetime
import glob
import os
import re

import butlerio as io
from aos_file import read_json as _read_json, write_json      # write_json: others call butlerleavestate.write_json

HERE = os.path.dirname(os.path.realpath(__file__))
TIME_RE = re.compile(r'([01]?\d|2[0-3]):([0-5]\d)')
TIMER, SAIL_LIMIT, PORT_LIMIT = 'leave-sail', 1500, 700      # seconds: the whole timer run; one port's sync
BEFORE, ASK_AFTER = 300, 3600
HELD, BUSY = 'sending held by', 'already running'      # in a sync's result line ("sync" in aos-spec/other/peer)


def now():
    return datetime.datetime.now().astimezone()


def stamp(t):
    return t.isoformat(timespec='seconds')


def read_json(path, default):
    return _read_json(path, default, dict)


def words(key, **kw):
    return read_json(os.path.join(HERE, 'butler-words.json'), {}).get(key, key).format(**kw)


def conf(butler):
    c = read_json(os.path.join(butler, 'leave-conf.json'), {})
    ports = c.get('ports')
    if not isinstance(ports, list):      # not named: every port node under ~/aos/peer (where a port is set up)
        ports = sorted(os.path.dirname(os.path.dirname(p)) for p in glob.glob(os.path.expanduser('~/aos/peer/*/peer/.exec')))
    return {'ports': [p for p in ports if isinstance(p, str) and p.startswith('/')], 'before': c.get('before', BEFORE),
            'ask_after': c.get('ask_after', ASK_AFTER), 'user': c.get('user') or io.kernel_over(butler)}


def today(butler):
    """Today's entry of <butler>/leave.json, {} when it holds another day's."""
    d = read_json(os.path.join(butler, 'leave.json'), {})
    return d if d.get('date') == now().date().isoformat() else {}


def keep(butler, **kw):
    d = dict(today(butler), date=now().date().isoformat(), **kw)
    write_json(os.path.join(butler, 'leave.json'), d)
    return d
