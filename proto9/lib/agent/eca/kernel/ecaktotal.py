# ecaktotal.py: the limit on the memory all ecas of one eca kernel use together -- K's own slice, given it and kept as limits.json says.
# aos-spec/agent/eca/kernel/impl/total. Off without a "kill" row for "all" (ecaklimit.total): then nothing here asks systemd for anything, and
# the scopes are made in aos-eca.slice as ever. That slice is shared by every eca kernel of the account, so the limit is
# never put there but on a slice below it named after K's path. What holds now is read from the slice's cgroup, never
# remembered: a K started again finds what the last one left. eca-run asks in_force() where to make its scope.
import hashlib, os, shutil, subprocess, threading, time

from aos_cgcap import eca_slice
from ecaklimit import Broken, Limits, total

PAGE = os.sysconf('SC_PAGE_SIZE')      # the system keeps memory.max in whole pages
WAIT = 10              # ours: seconds systemctl may take
RETRY = 60             # ours: seconds until the same limit is tried again after it could not be set


def slice_of(K):
    return f'aos-eca-{hashlib.sha1(os.fsencode(os.path.realpath(K))).hexdigest()[:10]}.slice'


def folder(K):
    """The cgroup folder of K's slice, there or not."""
    return os.path.join(eca_slice(), slice_of(K))


def _read(path, name):
    try:
        with open(os.path.join(path, name)) as fh:
            return fh.read(4096).strip()
    except OSError:
        return None


def in_force(K):
    """-> the limit K's slice has now, in bytes, or None."""
    mx = _read(folder(K), 'memory.max') or 'max'
    return int(mx) if mx.isdigit() else None


def written(K):
    """The limit in force as the table writes it, else its bytes."""
    try:
        mx = total(Limits(os.path.join(K, 'eca-kernel')).table())[1]
    except (Broken, ValueError):
        mx = None
    return str(mx if mx is not None else in_force(K) or 'none')


def set_slice(K, limit):
    """Give K's slice the limit (bytes; None: take it off) -> '' or why not."""
    ctl = shutil.which('systemctl')
    if ctl is None:
        return 'there is no systemctl on the PATH'
    env = dict(os.environ)
    if not env.get('XDG_RUNTIME_DIR'):      # systemctl --user finds the user's bus there (as ecakspawn.scoped)
        env['XDG_RUNTIME_DIR'] = f'/run/user/{os.getuid()}'
    name, mx, swap = slice_of(K), 'infinity' if limit is None else limit, 'infinity' if limit is None else 0
    words = [['set-property', '--runtime', name, f'MemoryMax={mx}', f'MemorySwapMax={swap}']]
    for w in words + ([] if limit is None else [['start', name]]):      # started: its folder is there before the first CLI
        try:
            r = subprocess.run([ctl, '--user', *w], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace', timeout=WAIT)
        except subprocess.TimeoutExpired:
            return 'systemctl did not answer'
        except OSError as e:
            return f'systemctl cannot be run ({e.strerror or e})'
        if r.returncode:
            said = ' '.join(r.stderr.split())[:200]
            return 'systemd did not do it' + (f' ({said.rstrip(".")})' if said else '')
    if limit is not None and in_force(K) is None:
        return 'its slice has no memory limit (no memory controller for this account)'
    return ''


class Total:
    """K's side: sync() makes the slice agree with the table, close() leaves none behind."""

    def __init__(self, root, limits, log):
        self.root, self.limits, self.log = root, limits, log
        self.lock = threading.Lock()      # taken alone, never with the part's cv held
        self.why, self.tried, self.at, self.mx = '', None, 0.0, None

    def sync(self):
        """-> '' (they agree, or the table is broken: what holds stays), or why the limit is not in force. Cheap when they agree."""
        with self.lock:
            rows = self.limits.snapshot()
            if isinstance(rows, Broken):
                return ''
            want, self.mx = total(rows)
            now, swap = in_force(self.root), _read(folder(self.root), 'memory.swap.max')
            if want is None:
                if now is not None and not (why := set_slice(self.root, None)):
                    self.log('the memory limit on all ecas together is taken off')
                elif now is not None:
                    self.say(f'the memory limit on all ecas together cannot be taken off: {why}')
                    return self.why
                self.why, self.tried = '', None
                return ''
            if now == want // PAGE * PAGE and swap in ('0', None):
                self.why, self.tried = '', None
                return ''
            if self.tried == want and time.time() - self.at < RETRY:
                return self.why
            self.tried, self.at = want, time.time()
            why = set_slice(self.root, want)
            if why:
                self.say(f'the memory limit of {self.mx} on all ecas together is not in force: {why}')
                return self.why
            self.why, self.tried = '', None
            self.log(f'the memory limit on all ecas together is {self.mx} now')
            return ''

    def say(self, text):
        """One log line for each reason."""
        if text != self.why:
            self.why = text
            self.log(text)

    def head(self, scopes):
        """The part of queue's first line, '' while no limit is set. scopes: the scope folder (or None) of each slot held."""
        rows = self.limits.snapshot()
        now, d = in_force(self.root), folder(self.root)
        want = now if isinstance(rows, Broken) else total(rows)[0]
        if want is None:
            return ''
        if now is None:
            return f'all ecas mem -/{want}, not in force'
        out = sum(1 for s in scopes if not (s or '').startswith(d + '/'))
        return f'all ecas mem {_read(d, "memory.current") or "-"}/{want}' + (f', {out} outside' if out else '')

    def close(self):
        """K ends: with nothing running in the slice its limit is taken off; else it stays on what runs."""
        with self.lock:
            if in_force(self.root) is not None and 'populated 0' in (_read(folder(self.root), 'cgroup.events') or ''):
                set_slice(self.root, None)
