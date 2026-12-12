# trackslib.py: the rules of ./tracks-llm (draft extension "tracks" 0.1.0) -- find S/agent/tracks/, read every track afresh (weight, when, when-step, .exec or llm), decide which are usable for this call, pick (priority or random with a logged seed), run the picked one and pick again on a failure, the one log line per call (X/agent/tracks.log), --ls and --dry-run.
import hashlib
import json
import math
import os
import random
import re
import signal
import subprocess
import sys
import time

USAGE = ('usage: tracks-llm [--tracks DIR] [--seed N] [--when-timeout S] [--run-timeout S]   (an llm: the request JSON on stdin)\n'
         '       tracks-llm --dry-run [--replay-seed N | --replay-seed A..B] [--tracks DIR] [--seed N] [--when-timeout S]\n'
         '       tracks-llm --ls [--tracks DIR]\n'
         'The tracks folder: --tracks DIR (relative: from the cwd), else tracks/ next to the path tracks-llm was called by\n'
         '(a link S/agent/tracks-llm finds S/agent/tracks/). --dry-run prints the pick and why and runs no track (when programs\n'
         'do run). --replay-seed: use this seed for the draw (random), as logged; A..B prints how often each track is drawn first.')
WHEN_TIMEOUT, RUN_TIMEOUT = 10.0, 60.0      # seconds: a when program, an .exec track (an llm track: the agent's own limit)
LOG_NAME, COUNT_NAME, LOG_MAX = 'tracks.log', 'tracks.count', 1 << 20      # in X/agent/; over 1 MiB -> tracks.log.1
LINE_MAX = 1000          # one log line at most (characters)
PICKS = ('priority', 'random')
CHILD = {}               # the track program running now (killed with its group when we are told to stop)


class Usage(Exception):
    pass


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def short(s, n=60):
    s = ' '.join(str(s).split())
    return s if len(s) <= n else s[:n - 3] + '...'


def wfmt(w):
    return f'{w:g}'


# ---------- reading the folder ----------

def read_line(p):
    """The first line of a file (without its line end), '' for an empty file."""
    with open(p, encoding='utf-8', errors='replace') as fh:
        return (fh.read().splitlines() or [''])[0]


def is_prog(p):
    return os.path.isfile(p) and os.access(p, os.X_OK)


def read_pick(tdir):
    """tracks/pick: one line, priority or random; no file (or an empty one) = priority. Anything else: Usage."""
    p = os.path.join(tdir, 'pick')
    if not os.path.lexists(p):
        return 'priority', 'no pick file'
    try:
        v = read_line(p).strip()
    except OSError as e:
        raise Usage(f'{p}: cannot be read ({e.strerror or e})')
    if v == '':
        return 'priority', 'empty pick file'
    if v not in PICKS:
        raise Usage(f'{p} says {v!r}: it must be priority or random')
    return v, 'pick file'


def read_track(tdir, name):
    """One track folder -> a dict: name, dir, weight, kind (exec|llm), cmd (llm: argv), when (None | ('re', pattern) |
    ('prog', path)), step (any|first), problem (None, or why it is not well-formed: then it is left out)."""
    d = os.path.join(tdir, name)
    t = {'name': name, 'dir': d, 'weight': None, 'kind': None, 'cmd': None, 'when': None, 'step': 'any', 'problem': None}
    try:
        p = os.path.join(d, 'weight')
        if os.path.lexists(p):
            raw = read_line(p).strip()
            try:
                w = float(raw)
            except ValueError:
                w = None
            if w is None or not math.isfinite(w) or w < 0:
                t['problem'] = f'weight is not a finite number of 0 or more: {short(raw, 30)!r}'
                return t
            t['weight'] = w
        else:
            t['weight'] = 1.0
        lp, ep = os.path.join(d, 'llm'), os.path.join(d, '.exec')
        if os.path.lexists(lp):          # an llm file wins over .exec
            if not os.path.isfile(lp):
                t['problem'] = 'llm is not a file'
                return t
            parts = read_line(lp).split()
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
        wp = os.path.join(d, 'when')
        if os.path.lexists(wp):
            if is_prog(wp):
                t['when'] = ('prog', wp)
            elif os.path.isfile(wp):
                pat = read_line(wp)
                try:
                    re.compile(pat)
                except re.error as e:
                    t['problem'] = f'when is not a valid regular expression: {e}'
                    return t
                t['when'] = ('re', pat)
            else:
                t['problem'] = 'when is not a file'
                return t
        sp = os.path.join(d, 'when-step')
        if os.path.lexists(sp):
            v = read_line(sp).strip()
            if v not in ('any', 'first'):
                t['problem'] = f'when-step says {short(v, 20)!r}: it must be first or any'
                return t
            t['step'] = v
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
    """What when's pattern is matched against: the texts of this round's sentences (the agent's "round", agent rule 29);
    with no "round", the last user entry of the history. And the step: first (the history ends with a user entry) or
    later (it ends with a tool result or anything else: the round goes on after tool calls)."""
    rnd = req.get('round')
    texts = [x.get('text', '') for x in rnd if isinstance(x, dict)] if isinstance(rnd, list) else []
    hist = req.get('history') if isinstance(req.get('history'), list) else []
    if not texts:
        users = [e.get('text', '') for e in hist if isinstance(e, dict) and e.get('role') == 'user']
        texts = users[-1:]
    last = hist[-1] if hist and isinstance(hist[-1], dict) else {}
    step = 'first' if not hist or last.get('role') == 'user' else 'later'
    return [t if isinstance(t, str) else '' for t in texts], step


def track_env(t, step):
    env = dict(os.environ)
    env.update(AOS_TRACK=t['name'], AOS_TRACK_DIR=t['dir'], AOS_TRACK_STEP=step)
    return env


def kill_child(*_):
    """Kill the running track program's own process group (an llm track has none: it goes with ours)."""
    p = CHILD.get('p')
    if p is not None:
        try:
            if os.getpgid(p.pid) == p.pid:
                os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass


def run_prog(argv, data, env, timeout, join_err=False):
    """Run one program: (exit, stdout, stderr, seconds); exit None = could not be started (stderr says why), 124 = timed
    out. With a timeout (.exec, when) it gets a process group of its own, killed whole at the timeout or when we get
    SIGTERM; with none (an llm track) it stays in ours, so the agent's kill at its llm limit (which kills our group)
    takes it too."""
    t0 = time.time()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT if join_err else subprocess.PIPE, env=env, start_new_session=timeout is not None)
    except OSError as e:
        return None, '', f'cannot run {argv[0]}: {e.strerror or e}', 0.0
    CHILD['p'] = p
    try:
        out, err = p.communicate(data, timeout=timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        kill_child()
        out, err = p.communicate()
        rc = 124
    finally:
        CHILD.pop('p', None)
    dec = lambda b: (b or b'').decode('utf-8', 'replace')     # noqa: E731
    return rc, dec(out), dec(err), round(time.time() - t0, 3)


def usable(t, texts, step, data, when_timeout):
    """(True, '') or (False, why). Not usable: weight 0, when-step first at a later step, when's pattern matching none of
    the texts, a when program exiting 1; a when program that exits otherwise or times out counts as not usable too."""
    if t['weight'] == 0:
        return False, 'weight 0'
    if t['step'] == 'first' and step != 'first':
        return False, 'when-step first, this is a later step'
    w = t['when']
    if w is None:
        return True, ''
    if w[0] == 're':
        return (True, '') if any(re.search(w[1], x) for x in texts) else (False, 'when: no match')
    rc, out, err, sec = run_prog([w[1]], data, track_env(t, step), when_timeout)
    if rc == 0:
        return True, ''
    if rc == 1:
        return False, 'when: exit 1'
    if rc is None:
        return False, f'when error: {short(err, 80)}'
    if rc == 124:
        return False, f'when error: timed out after {when_timeout:g} s'
    return False, f'when error: exit {rc}' + (f': {short(err or out, 80)}' if (err or out).strip() else '')


def reply_of(out):
    """An .exec track's stdout -> (reply JSON text, None) or (None, why). A JSON object with "text" (a string) and/or
    "calls" (a list) is used as it is; anything not starting with "{" is plain text, wrapped as {"text": it without its
    trailing line ends, "calls": []}; nothing at all, or a "{" that is not such an object, is a bad output."""
    s = out.strip()
    if not s:
        return None, 'no output'
    if s.startswith('{'):
        try:
            d = json.loads(s)
        except ValueError:
            return None, f'output starts with "{{" but is not JSON: {short(s, 60)}'
        if not isinstance(d, dict) or not ('text' in d or 'calls' in d) \
                or not isinstance(d.get('text', ''), str) or not isinstance(d.get('calls') or [], list):
            return None, f'output is not a {{"text", "calls"}} reply: {short(s, 60)}'
        return s, None
    return json.dumps({'text': out.rstrip('\r\n'), 'calls': []}, ensure_ascii=False), None


def run_track(t, data, step, run_timeout):
    """('answer', exit, stdout, note) -- to be given back as it is; or ('failed', why, sec)."""
    if t['kind'] == 'llm':
        rc, out, _, sec = run_prog(t['cmd'], data, track_env(t, step), None, join_err=True)
        if rc is None:
            return 'failed', f'cannot run {t["cmd"][0]}', sec
        if rc == 3:           # llm rule 5: taken, no answer yet -- not a failure, passed on as it is
            return 'answer', 3, out, f'exit 3, {sec:g} s, passed on'
        if rc != 0:
            return 'failed', f'exit {rc}, {sec:g} s: {short(out, 80)}', sec
        try:
            d = json.loads(out)
            good = isinstance(d, dict) and isinstance(d.get('text', ''), str) and isinstance(d.get('calls') or [], list)
        except ValueError:
            good = False
        if not good:
            return 'failed', f'exit 0, {sec:g} s, not a {{"text", "calls"}} reply: {short(out, 60)}', sec
        return 'answer', 0, out, f'exit 0, {sec:g} s'
    rc, out, err, sec = run_prog(t['cmd'], data, track_env(t, step), run_timeout)
    if rc is None:
        return 'failed', short(err, 80), sec
    if rc == 124:
        return 'failed', f'timed out after {run_timeout:g} s', sec
    if rc != 0:
        return 'failed', f'exit {rc}, {sec:g} s' + (f': {short(err or out, 80)}' if (err or out).strip() else ''), sec
    rep, why = reply_of(out)
    if rep is None:
        return 'failed', f'exit 0, {sec:g} s, {why}', sec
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
    """The number of this call (from 1) kept in X/agent/tracks.count; peek: the next one, not written. No body: 1."""
    if bd is None:
        return 1
    p = os.path.join(bd, COUNT_NAME)
    import fcntl
    try:
        with open(p, 'a+') as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            fh.seek(0)
            try:
                k = int(fh.read().strip() or 0) + 1
            except ValueError:
                k = 1
            if not peek:
                fh.seek(0)
                fh.truncate()
                fh.write(f'{k}\n')
            return k
    except OSError:
        return 1


def write_log(bd, line):
    if bd is None:
        return
    p = os.path.join(bd, LOG_NAME)
    try:
        if os.path.isfile(p) and os.path.getsize(p) > LOG_MAX:
            os.replace(p, p + '.1')
        with open(p, 'a', encoding='utf-8') as fh:
            fh.write(line[:LINE_MAX] + '\n')
    except OSError:
        pass       # not on stderr: the agent reads our stdout and stderr joined as the reply


# ---------- the modes ----------

def parse(argv):
    o = {'tracks': None, 'seed': None, 'replay': None, 'when_timeout': WHEN_TIMEOUT, 'run_timeout': RUN_TIMEOUT,
         'ls': False, 'dry': False}
    a = list(argv)
    while a:
        k = a.pop(0)
        if k in ('--ls', '--dry-run'):
            o['ls' if k == '--ls' else 'dry'] = True
            continue
        if k in ('-h', '--help'):
            raise Usage('help')
        if k not in ('--tracks', '--seed', '--replay-seed', '--when-timeout', '--run-timeout') or not a:
            raise Usage(f'unknown or incomplete option: {k}')
        v = a.pop(0)
        try:
            if k == '--tracks':
                o['tracks'] = v
            elif k == '--seed':
                o['seed'] = int(v)
            elif k == '--replay-seed':
                m = re.fullmatch(r'(\d+)\.\.(\d+)', v)
                o['replay'] = (int(m.group(1)), int(m.group(2))) if m else int(v)
            else:
                f = float(v)
                if not (math.isfinite(f) and f > 0):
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
            out.append(f'{t["name"]}\t-\t-\t-\t-\t{t["problem"]}')
            continue
        w = t['when']
        ws = 'always' if w is None else (f're {short(w[1], 40)}' if w[0] == 're' else 'program')
        out.append(f'{t["name"]}\t{wfmt(t["weight"])}\t{t["kind"]}\t{ws}\t{t["step"]}\t-')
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


def judge(tdir, req, raw, when_timeout):
    """(mode, tracks, cands, reasons, texts, step): read everything afresh and decide which tracks are usable."""
    mode, _ = read_pick(tdir)
    tracks = read_tracks(tdir)
    if not tracks:
        raise Usage(f'the tracks folder {tdir} has no track in it')
    texts, step = subject(req)
    cands, reasons = [], {}
    for t in tracks:
        if t['problem']:
            reasons[t['name']] = 'broken: ' + t['problem']
            continue
        ok, why = usable(t, texts, step, raw, when_timeout)
        if ok:
            cands.append(t)
        else:
            reasons[t['name']] = why
    if not any(not t['problem'] for t in tracks):
        raise Usage(f'no track in {tdir} is well-formed: ' + '; '.join(f'{n}: {r}' for n, r in reasons.items()))
    return mode, tracks, cands, reasons, texts, step


def dry_run(o, tdir, bd):
    raw, req = read_req()
    mode, tracks, cands, reasons, texts, step = judge(tdir, req, raw, o['when_timeout'])
    if mode == 'random' and isinstance(o['replay'], tuple):
        a, b = o['replay']
        tally = {t['name']: 0 for t in cands}
        for s in range(a, b + 1):
            t = Picker(mode, cands, s).next()
            if t:
                tally[t['name']] += 1
        print(f'seeds {a}..{b}: ' + ', '.join(f'{n} {c}' for n, c in tally.items()))
        return 0
    seed = None
    if mode == 'random':
        if isinstance(o['replay'], int):
            seed = o['replay']
        elif o['seed'] is not None:
            seed = call_seed(o['seed'], next_count(bd, peek=True))
        else:
            seed = random.SystemRandom().randrange(1 << 32)
    print(f'pick: {mode}' + (f' seed={seed}' if seed is not None else ''))
    print(f'step: {step}')
    print('round: ' + ' | '.join(short(x, 80) for x in texts))
    for t in tracks:
        print(f'{t["name"]}: ' + (f'usable (weight {wfmt(t["weight"])})' if t['name'] not in reasons
                                  else f'not usable ({reasons[t["name"]]})'))
    pk, order = Picker(mode, cands, seed), []
    while True:
        t = pk.next()
        if t is None:
            break
        order.append(t['name'])
    print('order: ' + (' '.join(order) or '-'))
    print('would pick: ' + (order[0] if order else 'none'))
    return 0


def answer(o, tdir, bd):
    raw, req = read_req()
    k = next_count(bd)
    try:
        mode, tracks, cands, reasons, texts, step = judge(tdir, req, raw, o['when_timeout'])
    except Usage as e:
        write_log(bd, f'{now()} tracks: call={k} -> none (exit 2: {e})')
        raise
    seed = None
    if mode == 'random':
        seed = call_seed(o['seed'], k) if o['seed'] is not None else random.SystemRandom().randrange(1 << 32)
    head = (f'{now()} tracks: call={k} pick={mode}' + (f' seed={seed}' if seed is not None else '') +
            f' step={step} round="{short(" | ".join(texts), 60)}"' +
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
            write_log(bd, head + ''.join(f' failed={n}({w})' for n, w in tried) + f' -> {t["name"]} ({note})')
            sys.stdout.write(out)
            return rc
        tried.append((t['name'], res[1]))
    why = '; '.join([f'{n}: not usable ({r})' for n, r in reasons.items()] + [f'{n}: failed ({w})' for n, w in tried])
    write_log(bd, head + ''.join(f' failed={n}({w})' for n, w in tried) + ' -> none (exit 1)')
    print(f'error: tracks-llm: no track could answer (pick={mode}' + (f', seed={seed}' if seed is not None else '') +
          f'; tracks in {tdir}): {why}')
    return 1


def main(argv):
    signal.signal(signal.SIGTERM, lambda *_: (kill_child(), os._exit(143)))
    try:
        o = parse(argv[1:])
        tdir = find_tracks(o['tracks'], argv[0])
        if o['ls']:
            return ls(tdir)
        return dry_run(o, tdir, body()) if o['dry'] else answer(o, tdir, body())
    except Usage as e:
        if str(e) == 'help':
            print(USAGE)
            return 0
        print(f'error: tracks-llm: {e}')
        if 'option' in str(e) or 'value' in str(e) or 'replay' in str(e):
            print(USAGE)
        return 2
