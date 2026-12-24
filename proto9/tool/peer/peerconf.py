# peerconf.py: one port's folder N/peer: its settings (conf.json), its state file, its log, and the lock of a sync.
"""A port is the folder N (an agent's root, or a link to one); everything of this program is in N/peer:

  conf.json   settings, written by whoever sets the port up (read here, never written); "include" and "exclude" in
              it are judged by peerserve.py
  state.json  what one sync leaves for the next (replaced whole: a temp file, then os.replace)
  log         one line a thing worth knowing: "<UTC time> peer: <sentence>"; renamed to log.1 at LOG_MAX
  lock        held (flock) for a whole sync; freed by the system when the process dies
  phase       what the running sync is doing: "waiting" (before loading) or "loading"
  hold.json   the hold (peerhold.py)
  repo/       the working copy of the hub repo (peergit.py)

load(peer_dir) -> Conf, or raises ConfError(why in English). Other functions do not fail on a missing file."""
import datetime
import fcntl
import json
import os

import peeraddr
import peerfile

WAIT = 120            # seconds between telling the port's agent and loading, when a timer runs the sync
HOLD_MAX = 86400      # seconds: sending is held at most this long, counted from the first hold since a ship sailed
TELL_AFTER = 3        # the port's agent is told when the repo could not be reached this many syncs in a row
STUCK_AFTER = 21600   # seconds: the port's agent is told about a letter that could not be put in for this long
BRANCH = 'main'
LOG_MAX = 1 << 20     # bytes: "Write little, and nothing that grows forever" in aos-spec/proc
MUST = ('self', 'addr', 'root', 'repo')
NUMBERS = {'wait': WAIT, 'hold_max': HOLD_MAX, 'tell_after': TELL_AFTER, 'stuck_after': STUCK_AFTER}


class ConfError(Exception):
    """conf.json is missing or wrong: the English reason."""


class Conf:
    """The settings of one port. node: N as found; dir: N/peer; me, peer: machine names; addr: the address of this
    port (peers/<peer>); peers: the folder ports are addressed in; root: this machine's root (real path); repo, branch;
    wait, hold_max, tell_after, stuck_after: numbers; window: the endpoint reports are mailed to, or ''; include: a
    list of paths from the root, or None when there is none; exclude: a list of them."""

    def __init__(self, peer_dir, d):
        self.dir = peer_dir
        self.node = os.path.dirname(peer_dir)
        self.me, self.addr, self.root, self.repo = (d[k] for k in MUST)
        self.peers, self.peer = os.path.split(self.addr)
        self.branch = d.get('branch', BRANCH)
        self.window = d.get('window', '')
        self.include, self.exclude = d.get('include'), d.get('exclude', [])
        for k, default in NUMBERS.items():
            setattr(self, k, d.get(k, default))
        self.stubs = os.path.join(self.node, peeraddr.ROOT_WORD)
        self.clone = os.path.join(peer_dir, 'repo')

    def path(self, name):
        return os.path.join(self.dir, name)


def why_bad(d):
    """-> '' when "include" and "exclude" of d are right or not there, else the English why."""
    for k in ('include', 'exclude'):
        if k in d and not (isinstance(d[k], list) and all(peeraddr.rel_ok(x) for x in d[k])):
            return (f'"{k}" must be a list of paths from the root as the list writes them, "name" or "name/name", with no '
                    'leading or trailing "/" ("" is the root: everything)')
    return ''


def load(peer_dir):
    """-> Conf of the port whose program folder is peer_dir. Raises ConfError."""
    p = os.path.join(peer_dir, 'conf.json')
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except OSError as e:
        raise ConfError(f'cannot read {p} ({e.strerror}): a port needs it; aos-peer-setup writes '
                        'it (proto9/tool/peer/README.md in the aos repo)')
    except ValueError as e:
        raise ConfError(f'{p} is not JSON ({e})')
    if not isinstance(d, dict):
        raise ConfError(f'{p} is not a JSON object')
    for k in MUST:
        if not isinstance(d.get(k), str) or not d[k]:
            raise ConfError(f'{p}: "{k}" must be a string (it needs {", ".join(MUST)})')
    for k in ('addr', 'root') + (('window',) if d.get('window') else ()):
        if not isinstance(d[k], str) or not d[k].startswith('/') or d[k] != os.path.normpath(d[k]):
            raise ConfError(f'{p}: "{k}" must be an absolute path without "..", "." or a trailing "/"')
    if not peeraddr.name_ok(d['self']) or not peeraddr.name_ok(os.path.basename(d['addr'])):
        raise ConfError(f'{p}: "self" and the last part of "addr" are machine names: letters, digits, "_", ".", "-"')
    if d['self'] == os.path.basename(d['addr']):
        raise ConfError(f'{p}: "self" and the last part of "addr" are the same machine: a port stands for another one')
    for k in NUMBERS:
        if k in d and (isinstance(d[k], bool) or not isinstance(d[k], int) or d[k] < 0):
            raise ConfError(f'{p}: "{k}" must be a whole number of 0 or more')
    if not isinstance(d.get('branch', BRANCH), str) or not d.get('branch', BRANCH):
        raise ConfError(f'{p}: "branch" must be a string')
    why = why_bad(d)
    if why:
        raise ConfError(f'{p}: {why}')
    return Conf(peer_dir, d)


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def stamp(t=None):
    """A time as letters write it: 2026-12-07T14:46:38Z."""
    return (t or now()).strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_stamp(s):
    """-> the time stamp() wrote, or None."""
    try:
        return datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def load_state(conf):
    return peerfile.read_json(conf.path('state.json'), {})


def save_state(conf, state):
    peerfile.write_json(conf.path('state.json'), state)


def log(conf, sentence):
    """One line in N/peer/log. Never raises: a log that cannot be written does not stop a sync."""
    p = conf.path('log')
    try:
        if os.path.getsize(p) > LOG_MAX:
            os.replace(p, p + '.1')
    except OSError:
        pass
    try:
        with open(p, 'a', encoding='utf-8') as f:
            f.write(f'{stamp()} peer: {sentence}\n')
    except OSError:
        pass


def take_lock(conf):
    """-> an fd holding the port's lock, or None when a sync holds it. The lock goes when the fd closes or the process
    dies."""
    fd = os.open(conf.path('lock'), os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


def set_phase(conf, word):
    """Write what the running sync is doing ('' when it ends)."""
    p = conf.path('phase')
    if not word:
        try:
            os.unlink(p)
        except OSError:
            pass
        return
    peerfile.replace(p, (word + '\n').encode('utf-8'))


def phase(conf):
    """-> 'waiting', 'loading' or '' (no sync is running): the phase file counts only while the lock is held."""
    fd = take_lock(conf)
    if fd is not None:
        os.close(fd)
        return ''
    try:
        with open(conf.path('phase'), encoding='utf-8') as f:
            return f.read().strip() or 'waiting'
    except OSError:
        return 'waiting'
