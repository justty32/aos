# trackslib.py: the rules of ./tracks-llm (draft extension "tracks" 0.1.0) -- find S/agent/tracks/, read every track afresh (weight, when, when-step, .exec or llm), decide which are usable for this call (a call with no "round" -- a compact summary -- goes to llm tracks only; deterministic tracks stop at --max-steps tool-call steps in a round), pick (priority or random with a logged seed), run the picked one and pick again on a failure, the one log line per call (X/agent/tracks.log), --ls and --dry-run.
import ctypes
import hashlib
import json
import os
import random
import re
import select
import signal
import stat
import subprocess
import sys
import threading
import time

USAGE = ('usage: tracks-llm [--tracks DIR] [--seed N] [--max-steps N] [--when-timeout S] [--run-timeout S]   (an llm: the request JSON on stdin)\n'
         '       tracks-llm --dry-run [--replay-seed N | --replay-seed A..B] [--tracks DIR] [--seed N] [--max-steps N] [--when-timeout S]\n'
         '       tracks-llm --ls [--tracks DIR]\n'
         'The tracks folder: --tracks DIR (relative: from the cwd), else tracks/ next to the path tracks-llm was called by\n'
         '(a link S/agent/tracks-llm finds S/agent/tracks/). --dry-run prints the pick and why and runs no track (when programs\n'
         'do run). --replay-seed: use this seed for the draw (random), as logged; A..B prints how often each track is drawn first.\n'
         '--max-steps N: a deterministic track is not usable once the round has made N tool-call steps (default 20; 0 = no limit).')
WHEN_TIMEOUT, RUN_TIMEOUT, MAX_STEPS = 10.0, 60.0, 20      # seconds: a when (program or pattern), an .exec track
LOG_NAME, COUNT_NAME, LOG_MAX = 'tracks.log', 'tracks.count', 1 << 20      # in X/agent/; over 1 MiB -> tracks.log.1
LINE_MAX = 1000          # one log line at most (characters)
SMALL_MAX = 4096         # weight, pick, when, when-step, llm, tracks.count: a regular file of at most this many bytes
WEIGHT_MAX = 2 ** 53
WEIGHT_RE = re.compile(r'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')    # ASCII decimal, no sign, no "_"
GRACE = 0.2              # seconds to read what is left on a track's pipes after it ended
LLM_OUT = 500            # characters of a failed llm track's stdout kept in the reason
PICKS = ('priority', 'random')
CHILD = {}               # the track program running now (its group is killed when we get SIGTERM)
NO_ROUND = 'no round'


class Usage(Exception):
    pass


class BadFile(Exception):
    pass


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def clean(s):
    """Control characters (ESC, NUL, line ends, DEL, C1) -> "?" (log lines and the one-line failure)."""
    return re.sub(r'[\x00-\x1f\x7f-\x9f]', '?', str(s))


def short(s, n=60):
    s = clean(' '.join(str(s).split()))
    return s if len(s) <= n else s[:n - 3] + '...'


def wfmt(w):
    return f'{w:g}'


# ---------- reading the folder ----------

def read_small(p):
    """The first line of a small regular file (without its line end; '' when empty). A FIFO, folder or device, or a
    file over SMALL_MAX bytes: BadFile (never blocks on it)."""
    try:
        st = os.stat(p)
    except OSError as e:
        raise BadFile(f'cannot be read ({e.strerror or e})')
    if not stat.S_ISREG(st.st_mode):
        raise BadFile('is not a regular file')
    if st.st_size > SMALL_MAX:
        raise BadFile(f'is over {SMALL_MAX} bytes')
    try:
        fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
        try:
            b = os.read(fd, SMALL_MAX + 1)
        finally:
            os.close(fd)
    except OSError as e:
        raise BadFile(f'cannot be read ({e.strerror or e})')
    return (b[:SMALL_MAX].decode('utf-8', 'replace').splitlines() or [''])[0]


def is_prog(p):
    return os.path.isfile(p) and os.access(p, os.X_OK)


def parse_weight(raw):
    """(weight, None) or (None, why): ASCII decimal digits with an optional point and exponent, no sign (so "-0", "1_0",
    "٣", "inf", "nan" are not weights), at most 2^53."""
    if not WEIGHT_RE.match(raw):
        return None, f'weight is not a plain decimal number of 0 or more: {short(raw, 30)!r}'
    w = float(raw)
    if not w <= WEIGHT_MAX:
        return None, f'weight is over 2^53: {short(raw, 30)!r}'
    return w, None


def read_pick(tdir):
    """tracks/pick: one line, priority or random; no file (or an empty one) = priority. Anything else: Usage."""
    p = os.path.join(tdir, 'pick')
    if not os.path.lexists(p):
        return 'priority', 'no pick file'
    try:
        v = read_small(p).strip()
    except BadFile as e:
        raise Usage(f'{p} {e}')
    if v == '':
        return 'priority', 'empty pick file'
    if v not in PICKS:
        raise Usage(f'{p} says {short(v, 30)!r}: it must be priority or random')
    return v, 'pick file'


def read_track(tdir, name):
    """One track folder -> a dict: name, dir, weight, kind (exec|llm), cmd (llm: argv), when (None | ('re', pattern) |
    ('prog', path)), step (any|first), problem (None, or why it is not well-formed: then it is left out)."""
    d = os.path.join(tdir, name)
    t = {'name': name, 'dir': d, 'weight': None, 'kind': None, 'cmd': None, 'when': None, 'step': 'any', 'problem': None}
    f = 'weight'
    try:
        p = os.path.join(d, 'weight')
        if os.path.lexists(p):
            w, why = parse_weight(read_small(p).strip())
            if why:
                t['problem'] = why
                return t
            t['weight'] = w
        else:
            t['weight'] = 1.0
        lp, ep = os.path.join(d, 'llm'), os.path.join(d, '.exec')
        f = 'llm'
        if os.path.lexists(lp):          # an llm file wins over .exec
            parts = read_small(lp).split()
            if not parts:
                t['problem'] = 'llm is empty (one line: the program and its arguments)'
                return t
            prog = parts[0] if os.path.isabs(parts[0]) else os.path.normpath(os.path.join(os.path.dirname(tdir), parts[0]))
            t['kind'], t['cmd'] = 'llm', [prog] + parts[1:]
        elif os.path.lexists(ep):
            if not is_prog(ep):
                t['problem'] = '.exec is not an executable file'
                return t
            t['kind'], t['cmd'] = 'exec', [ep]
        else:
            t['problem'] = 'no .exec and no llm'
            return t
        wp, f = os.path.join(d, 'when'), 'when'
        if os.path.lexists(wp):
            if is_prog(wp):
                t['when'] = ('prog', wp)
            else:
                pat = read_small(wp)
                try:
                    re.compile(pat)
                except re.error as e:
                    t['problem'] = f'when is not a valid regular expression: {e}'
                    return t
                t['when'] = ('re', pat)
        sp, f = os.path.join(d, 'when-step'), 'when-step'
        if os.path.lexists(sp):
            v = read_small(sp).strip()
            if v not in ('any', 'first'):
                t['problem'] = f'when-step says {short(v, 20)!r}: it must be first or any'
                return t
            t['step'] = v
    except BadFile as e:
        t['problem'] = f'{f} {e}'
    except OSError as e:
        t['problem'] = f'cannot be read: {e.strerror or e}'
    return t


def read_tracks(tdir):
    """Every folder under tracks/ (sorted by name; names starting with "." and what is not a folder are skipped)."""
    names = sorted(n for n in os.listdir(tdir) if not n.startswith('.') and os.path.isdir(os.path.join(tdir, n)))
    return [read_track(tdir, n) for n in names]


def find_tracks(opt, argv0):
    """--tracks DIR (relative: from the cwd); else tracks/ in the folder of the path we were called by (not resolved:
    the agent takes a relative llm path from S/agent/, so a link S/agent/tracks-llm is called as S/agent/tracks-llm)."""
    if opt is not None:
        d = os.path.abspath(opt)
        if not os.path.isdir(d):
            raise Usage(f'the tracks folder {d} is not there (--tracks)')
        return d
    d = os.path.join(os.path.dirname(os.path.abspath(argv0)), 'tracks')
    if os.path.isdir(d):
        return d
    raise Usage(f'no tracks folder: {d} is not there; give --tracks DIR, or call tracks-llm through a link '
                'S/agent/tracks-llm next to S/agent/tracks/')


# ---------- this call ----------

def subject(req):
    """(texts, step, has_round, steps). texts: what when's pattern is matched against -- this round's sentences (the
    agent's "round", agent rule 29); with no "round", the last user entry of the history. step: first (the history ends
    with a user entry) or later. has_round: the request has "round" (a round's call: every step of a round has it; the
    agent's compact summary call has none). steps: the tool-call steps this round has made so far (assistant entries
    with calls after the last user entry)."""
    rnd = req.get('round')
    has_round = isinstance(rnd, list)
    texts = [x.get('text', '') for x in rnd if isinstance(x, dict)] if has_round else []
    hist = req.get('history') if isinstance(req.get('history'), list) else []
    hist = [e for e in hist if isinstance(e, dict)]
    if not texts:
        users = [e.get('text', '') for e in hist if e.get('role') == 'user']
        texts = users[-1:]
    step = 'first' if not hist or hist[-1].get('role') == 'user' else 'later'
    steps = 0
    for e in reversed(hist):
        if e.get('role') == 'user':
            break
        if e.get('role') == 'assistant' and e.get('calls'):
            steps += 1
    return [t if isinstance(t, str) else '' for t in texts], step, has_round, steps


def track_env(t, step):
    env = dict(os.environ)
    env.update(AOS_TRACK=t['name'], AOS_TRACK_DIR=t['dir'], AOS_TRACK_STEP=step)
    return env


try:
    _PRCTL = ctypes.CDLL(None, use_errno=True).prctl      # resolved before any fork (the child only calls it)
except (OSError, AttributeError):
    _PRCTL = None


def _die_with_us():
    """In the child before exec: PR_SET_PDEATHSIG = SIGKILL (Linux), so it dies when tracks-llm dies, even by SIGKILL."""
    if _PRCTL is not None:
        _PRCTL(1, int(signal.SIGKILL), 0, 0, 0)


def kill_group(p):
    """Kill the process group a program started with start_new_session leads (its id is the program's pid; Linux does
    not give that id to anything else while the group has members, even after the program itself is gone)."""
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass


def kill_child(*_):
    p = CHILD.get('p')
    if p is not None and CHILD.get('group'):
        kill_group(p)


def run_prog(argv, data, env, timeout, own_group=True, join_err=False):
    """Run one program: (exit, stdout, stderr, seconds); exit None = could not be started (stderr says why), 124 = timed
    out. It is done when it exits: what it left running on its pipes is read for GRACE seconds more, then (own_group)
    its whole process group is killed. own_group (.exec, when): a session of its own, killed whole at the timeout and
    when we get SIGTERM; not own_group (an llm track): it stays in ours, so the agent's kill at its llm limit (which
    kills our group) takes all of it. Either way it gets PR_SET_PDEATHSIG = SIGKILL (dies when we die)."""
    t0 = time.time()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT if join_err else subprocess.PIPE, env=env,
                             start_new_session=own_group, preexec_fn=_die_with_us)
    except OSError as e:
        return None, '', f'cannot run {argv[0]}: {e.strerror or e}', 0.0
    CHILD.update(p=p, group=own_group)
    bufs = {'out': [], 'err': []}

    def feed():
        try:
            p.stdin.write(data)
            p.stdin.close()
        except OSError:
            pass

    def drain(fh, key):
        try:
            for b in iter(lambda: fh.read1(65536), b''):
                bufs[key].append(b)
        except (OSError, ValueError):
            pass
    ths = [threading.Thread(target=feed, daemon=True), threading.Thread(target=drain, args=(p.stdout, 'out'), daemon=True)]
    if not join_err:
        ths.append(threading.Thread(target=drain, args=(p.stderr, 'err'), daemon=True))
    for th in ths:
        th.start()
    try:
        try:
            p.wait(timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            if own_group:
                kill_group(p)
            else:
                p.kill()
            p.wait()
            rc = 124
        end = time.time() + GRACE
        for th in ths[1:]:
            th.join(max(0, end - time.time()))
        if own_group:
            kill_group(p)       # what it left behind (e.g. "sleep 5 &" still on its stdout)
            for th in ths[1:]:
                th.join(0.5)
    finally:
        CHILD.clear()
    out = b''.join(bufs['out']).decode('utf-8', 'replace')
    err = b''.join(bufs['err']).decode('utf-8', 'replace')
    return rc, out, err, round(time.time() - t0, 3)


def re_search(pat, texts, timeout):
    """Does pat match any of texts (re.search)? In a forked child, so a pattern that runs away (e.g. (a+)+$) is killed
    at the timeout: True, False, or None (timed out)."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        try:
            ok = any(re.search(pat, x) for x in texts)
            os.write(w, b'1' if ok else b'0')
        finally:
            os._exit(0)
    os.close(w)
    try:
        if not select.select([r], [], [], timeout)[0]:
            os.kill(pid, signal.SIGKILL)
            return None
        return os.read(r, 1) == b'1'
    finally:
        os.close(r)
        os.waitpid(pid, 0)


def usable(t, sub, data, o):
    """(True, '') or (False, why). Not usable: weight 0; a deterministic track in a call with no "round" (a compact
    summary: llm tracks only) or once the round has made --max-steps tool-call steps; when-step first at a later step;
    when not matching (a pattern none of the texts matches, a when program exiting 1); a when that errs or times out."""
    texts, step, has_round, steps = sub
    if t['weight'] == 0:
        return False, 'weight 0'
    if t['kind'] == 'exec' and not has_round:
        return False, NO_ROUND
    if t['kind'] == 'exec' and o['max_steps'] and steps >= o['max_steps']:
        return False, f'max steps: this round already made {steps} tool-call steps (--max-steps {o["max_steps"]})'
    if t['step'] == 'first' and step != 'first':
        return False, 'when-step first, this is a later step'
    w = t['when']
    if w is None:
        return True, ''
    if w[0] == 're':
        ok = re_search(w[1], texts, o['when_timeout'])
        if ok is None:
            return False, f'when error: the pattern ran over {o["when_timeout"]:g} s'
        return (True, '') if ok else (False, 'when: no match')
    rc, out, err, sec = run_prog([w[1]], data, track_env(t, step), o['when_timeout'])
    if rc == 0:
        return True, ''
    if rc == 1:
        return False, 'when: exit 1'
    if rc is None:
        return False, f'when error: {short(err, 80)}'
    if rc == 124:
        return False, f'when error: timed out after {o["when_timeout"]:g} s'
    return False, f'when error: exit {rc}' + (f': {short(err or out, 80)}' if (err or out).strip() else '')


def good_reply(d):
    """llm interface rule 4: one reply {"text": "...", "calls": [...]} -- an object with "text" (a string); "calls", when
    there, a list. Other keys are allowed (rule 7). The same test for .exec and llm tracks."""
    return isinstance(d, dict) and isinstance(d.get('text'), str) and isinstance(d.get('calls', []) or [], list)


def reply_of(out):
    """An .exec track's stdout -> (reply JSON text, None) or (None, why). Starting with "{": it must be a good reply
    (good_reply), used as it is; anything else is plain text, wrapped as {"text": it without its trailing line ends,
    "calls": []}; nothing at all is a bad output."""
    s = out.strip()
    if not s:
        return None, 'no output'
    if s.startswith('{'):
        try:
            d = json.loads(s)
        except ValueError:
            return None, f'output starts with "{{" but is not JSON: {short(s, 60)}'
        if not good_reply(d):
            return None, f'output is not a {{"text", "calls"}} reply: {short(s, 60)}'
        return s, None
    return json.dumps({'text': out.rstrip('\r\n'), 'calls': []}, ensure_ascii=False), None


def run_track(t, data, step, run_timeout):
    """('answer', exit, stdout, note) -- to be given back as it is (exit 0 or an llm track's 3); or ('failed', why)."""
    if t['kind'] == 'llm':
        rc, out, _, sec = run_prog(t['cmd'], data, track_env(t, step), None, own_group=False, join_err=True)
        if rc is None:
            return 'failed', f'cannot run {t["cmd"][0]}'
        if rc == 3:           # llm rule 5: taken, no answer yet -- not a failure, passed on as it is
            return 'answer', 3, out, f'exit 3, {sec:g} s, passed on'
        if rc != 0:
            return 'failed', f'exit {rc}, {sec:g} s: {short(out, LLM_OUT)}'
        try:
            good = good_reply(json.loads(out))
        except ValueError:
            good = False
        if not good:
            return 'failed', f'exit 0, {sec:g} s, not a {{"text", "calls"}} reply: {short(out, 60)}'
        return 'answer', 0, out, f'exit 0, {sec:g} s'
    rc, out, err, sec = run_prog(t['cmd'], data, track_env(t, step), run_timeout)
    if rc is None:
        return 'failed', short(err, 80)
    if rc == 124:
        return 'failed', f'timed out after {run_timeout:g} s'
    if rc != 0:
        return 'failed', f'exit {rc}, {sec:g} s' + (f': {short(err or out, 80)}' if (err or out).strip() else '')
    rep, why = reply_of(out)
    if rep is None:
        return 'failed', f'exit 0, {sec:g} s, {why}'
    return 'answer', 0, rep + '\n', f'exit 0, {sec:g} s'


# ---------- picking ----------

def call_seed(base, k):
    """--seed N: the seed of the k-th call (k from 1) -- the first 32 bits of sha256("N:k")."""
    return int(hashlib.sha256(f'{base}:{k}'.encode()).hexdigest()[:8], 16)


class Picker:
    """The order the usable tracks are tried in. priority: the highest weight first, ties by name. random: each next
    one drawn in proportion to the weights among those left, from one random.Random(seed)."""
    def __init__(self, mode, cands, seed):
        self.mode, self.left = mode, list(cands)
        self.rng = random.Random(seed) if mode == 'random' else None

    def next(self):
        if not self.left:
            return None
        if self.mode == 'priority':
            t = min(self.left, key=lambda t: (-t['weight'], t['name']))
        else:
            r = self.rng.random() * sum(t['weight'] for t in self.left)
            t = self.left[-1]
            for c in self.left:          # sorted by name
                if r < c['weight']:
                    t = c
                    break
                r -= c['weight']
        self.left.remove(t)
        return t


# ---------- the body: counter and log ----------

def body():
    """X/agent of the running agent (AOS_AGENT_SELF, extension llm-self), or None (then no log file, no counter)."""
    x = os.environ.get('AOS_AGENT_SELF')
    if x and os.path.isabs(x) and os.path.isdir(os.path.join(x, 'agent')):
        return os.path.join(x, 'agent')
    return None


def next_count(bd, peek=False):
    """The number of this call (from 1) kept in X/agent/tracks.count (one line; missing, not a whole number of 0 or
    more, or not a small regular file: taken as 0); peek: the next one, not written. No body: 1."""
    if bd is None:
        return 1
    p = os.path.join(bd, COUNT_NAME)
    try:
        v = read_small(p).strip() if os.path.lexists(p) else ''
    except BadFile:
        v = ''
    k = (int(v) if re.fullmatch(r'[0-9]{1,15}', v) else 0) + 1
    if not peek:
        try:
            if os.path.lexists(p) and not os.path.isfile(p):
                os.unlink(p)
            tmp = f'{p}.{os.getpid()}'
            with open(tmp, 'w') as fh:
                fh.write(f'{k}\n')
            os.replace(tmp, p)
        except OSError:
            pass
    return k


def write_log(bd, line):
    if bd is None:
        return
    p = os.path.join(bd, LOG_NAME)
    try:
        if os.path.isfile(p) and os.path.getsize(p) > LOG_MAX:
            os.replace(p, p + '.1')
        with open(p, 'a', encoding='utf-8') as fh:
            fh.write(clean(line)[:LINE_MAX] + '\n')
    except OSError:
        pass       # not on stderr: the agent reads our stdout and stderr joined as the reply


# ---------- the modes ----------

def parse(argv):
    o = {'tracks': None, 'seed': None, 'replay': None, 'when_timeout': WHEN_TIMEOUT, 'run_timeout': RUN_TIMEOUT,
         'max_steps': MAX_STEPS, 'ls': False, 'dry': False}
    a = list(argv)
    while a:
        k = a.pop(0)
        if k in ('--ls', '--dry-run'):
            o['ls' if k == '--ls' else 'dry'] = True
            continue
        if k in ('-h', '--help'):
            raise Usage('help')
        if k not in ('--tracks', '--seed', '--replay-seed', '--when-timeout', '--run-timeout', '--max-steps') or not a:
            raise Usage(f'unknown or incomplete option: {k}')
        v = a.pop(0)
        try:
            if k == '--tracks':
                o['tracks'] = v
            elif k == '--seed':
                o['seed'] = int(v)
            elif k == '--max-steps':
                if not re.fullmatch(r'[0-9]{1,9}', v):
                    raise ValueError
                o['max_steps'] = int(v)
            elif k == '--replay-seed':
                m = re.fullmatch(r'(\d+)\.\.(\d+)', v)
                o['replay'] = (int(m.group(1)), int(m.group(2))) if m else int(v)
            else:
                f = float(v)
                if not 0 < f < 1e6:
                    raise ValueError
                o[k[2:].replace('-', '_')] = f
        except ValueError:
            raise Usage(f'{k} {v}: not a valid value')
    if o['replay'] is not None and not o['dry']:
        raise Usage('--replay-seed goes with --dry-run')
    return o


def ls(tdir):
    mode, src = read_pick(tdir)
    out = [f'tracks: {tdir}', f'pick: {mode} ({src})', 'NAME\tWEIGHT\tKIND\tWHEN\tSTEP\tPROBLEM']
    for t in read_tracks(tdir):
        if t['problem']:
            out.append(f'{clean(t["name"])}\t-\t-\t-\t-\t{t["problem"]}')
            continue
        w = t['when']
        ws = 'always' if w is None else (f're {short(w[1], 40)}' if w[0] == 're' else 'program')
        out.append(f'{clean(t["name"])}\t{wfmt(t["weight"])}\t{t["kind"]}\t{ws}\t{t["step"]}\t-')
    print('\n'.join(out))
    return 0


def read_req():
    raw = sys.stdin.buffer.read()
    try:
        req = json.loads(raw)
    except ValueError:
        raise Usage('stdin is not the request JSON (llm interface rule 3)')
    if not isinstance(req, dict):
        raise Usage('stdin is not a JSON object (llm interface rule 3)')
    return raw, req


def judge(tdir, req, raw, o):
    """(mode, tracks, cands, reasons, sub): read everything afresh and decide which tracks are usable."""
    mode, _ = read_pick(tdir)
    tracks = read_tracks(tdir)
    if not tracks:
        raise Usage(f'the tracks folder {tdir} has no track in it')
    sub = subject(req)
    cands, reasons = [], {}
    for t in tracks:
        if t['problem']:
            reasons[t['name']] = 'broken: ' + t['problem']
            continue
        ok, why = usable(t, sub, raw, o)
        if ok:
            cands.append(t)
        else:
            reasons[t['name']] = why
    if not any(not t['problem'] for t in tracks):
        raise Usage(f'no track in {tdir} is well-formed: ' + '; '.join(f'{n}: {r}' for n, r in reasons.items()))
    return mode, tracks, cands, reasons, sub


def dry_run(o, tdir, bd):
    raw, req = read_req()
    mode, tracks, cands, reasons, sub = judge(tdir, req, raw, o)
    if mode == 'random' and isinstance(o['replay'], tuple):
        a, b = o['replay']
        tally = {t['name']: 0 for t in cands}
        for s in range(a, b + 1):
            t = Picker(mode, cands, s).next()
            if t:
                tally[t['name']] += 1
        print(f'seeds {a}..{b}: ' + ', '.join(f'{clean(n)} {c}' for n, c in tally.items()))
        return 0
    seed = None
    if mode == 'random':
        if isinstance(o['replay'], int):
            seed = o['replay']
        elif o['seed'] is not None:
            seed = call_seed(o['seed'], next_count(bd, peek=True))
        else:
            seed = random.SystemRandom().randrange(1 << 32)
    texts, step, has_round, steps = sub
    print(f'pick: {mode}' + (f' seed={seed}' if seed is not None else ''))
    print(f'step: {step} (tool-call steps so far: {steps})' + ('' if has_round else ' (no round)'))
    print('round: ' + ' | '.join(short(x, 80) for x in texts))
    for t in tracks:
        print(f'{clean(t["name"])}: ' + (f'usable (weight {wfmt(t["weight"])})' if t['name'] not in reasons
                                         else f'not usable ({reasons[t["name"]]})'))
    pk, order = Picker(mode, cands, seed), []
    while True:
        t = pk.next()
        if t is None:
            break
        order.append(clean(t['name']))
    print('order: ' + (' '.join(order) or '-'))
    print('would pick: ' + (order[0] if order else 'none'))
    return 0


def answer(o, argv0, bd):
    k = next_count(bd)
    try:
        tdir = find_tracks(o['tracks'], argv0)
        raw, req = read_req()
        mode, tracks, cands, reasons, sub = judge(tdir, req, raw, o)
    except Usage as e:
        write_log(bd, f'{now()} tracks: call={k} -> none (exit 2: {e})')
        raise
    texts, step, has_round, steps = sub
    seed = None
    if mode == 'random':
        seed = call_seed(o['seed'], k) if o['seed'] is not None else random.SystemRandom().randrange(1 << 32)
    head = (f'{now()} tracks: call={k} pick={mode}' + (f' seed={seed}' if seed is not None else '') +
            f' step={step}' + (f' steps={steps}' if steps else '') +
            (f' round="{short(" | ".join(texts), 60)}"' if has_round else ' round=none') +
            ' tracks=' + ','.join(f'{t["name"]}:{wfmt(t["weight"])}' for t in tracks if not t['problem']) +
            ' usable=' + (','.join(t['name'] for t in cands) or '-') +
            (' skipped=' + ','.join(f'{n}({r})' for n, r in reasons.items()) if reasons else ''))
    pk, tried = Picker(mode, cands, seed), []
    while True:
        t = pk.next()
        if t is None:
            break
        res = run_track(t, raw, step, o['run_timeout'])
        if res[0] == 'answer':
            _, rc, out, note = res
            write_log(bd, head + ''.join(f' failed={n}({short(w, 120)})' for n, w in tried) + f' -> {t["name"]} ({note})')
            sys.stdout.write(out)
            return rc
        tried.append((t['name'], res[1]))
    why = '; '.join([f'{n}: not usable ({r})' for n, r in reasons.items()] + [f'{n}: failed ({w})' for n, w in tried])
    hint = ''
    if not has_round:
        hint = 'this call has no round (e.g. a compact summary): only an llm track can answer it; '
    elif any(r.startswith('max steps') for r in reasons.values()):
        hint = (f'this round already made {steps} tool-call steps: deterministic tracks stop at --max-steps '
                f'{o["max_steps"]}; ')
    write_log(bd, head + ''.join(f' failed={n}({short(w, 120)})' for n, w in tried) + ' -> none (exit 1)')
    print(clean(f'error: tracks-llm: no track could answer (pick={mode}' + (f', seed={seed}' if seed is not None else '') +
                f'; tracks in {tdir}): {hint}{why}'))
    return 1


def main(argv):
    signal.signal(signal.SIGTERM, lambda *_: (kill_child(), os._exit(143)))
    try:
        o = parse(argv[1:])
        if not o['ls'] and not o['dry']:
            return answer(o, argv[0], body())
        tdir = find_tracks(o['tracks'], argv[0])
        return ls(tdir) if o['ls'] else dry_run(o, tdir, body())
    except Usage as e:
        if str(e) == 'help':
            print(USAGE)
            return 0
        print(clean(f'error: tracks-llm: {e}'))
        if 'option' in str(e) or 'value' in str(e) or 'replay' in str(e):
            print(USAGE)
        return 2
