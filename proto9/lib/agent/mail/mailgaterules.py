# mailgaterules.py: mail_gate's rules file, which letters were told, and its log line; how each letter is decided.
# Rules file: $AOS_MAIL_GATE_RULES, else <agent source>/agent/mail-gate.json; none, unreadable or wrong = every letter "hold",
# the problem logged once. What was told: <agent>/agent/mail-gate-told.json. The format is at the head of mail_gate.
import fnmatch, json, os, sys, time

from mailgatefree import req, whole

DOS = ('drop', 'now', 'hold')
FIELDS = ('from', 'status', 'topic', 'title')
TOLD_FILE = 'mail-gate-told.json'
TOLD_MAX = 2000
CTX_KEY = 'hold_when_context_over'


# ---------- the log ----------
def log(agent, msg):
    line = '%s mail_gate: %s\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), msg)
    try:
        sys.stderr.write(line)
    except OSError:
        pass
    append_log(agent, line)


def append_log(agent, line):
    """One line into the agent's log only when it keeps one ("Finding the file" in aos-spec/proc/log: <agent>/log,
    then <agent>/log.*, a plain file, not through a link; none unless asked with --log): never made here."""
    import stat
    try:
        got = [n for n in os.listdir(agent) if (n == 'log' or n.startswith('log.'))
               and stat.S_ISREG(os.lstat(os.path.join(agent, n)).st_mode)]
    except OSError:
        return
    if not got:
        return
    first = ('log', 'log.json', 'log.md', 'log.txt')
    got.sort(key=lambda n: (first.index(n) if n in first else len(first), n))
    try:
        fd = os.open(os.path.join(agent, got[0]), os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return
    try:
        if stat.S_ISREG(os.fstat(fd).st_mode):
            os.write(fd, line.encode('utf-8', 'replace'))
    except OSError:
        pass
    finally:
        os.close(fd)


# ---------- what was told ----------
def load_state(agent):
    try:
        with open(os.path.join(agent, 'agent', TOLD_FILE)) as fh:
            d = json.load(fh)
        told = {n for n in d.get('told', []) if isinstance(n, int)}
        held = [n for n in d.get('ctxheld', []) if isinstance(n, int)]
        return {'told': told, 'complaint': d.get('complaint') if isinstance(d.get('complaint'), str) else None,
                'ctxheld': held}
    except (OSError, ValueError, AttributeError, TypeError):
        return {'told': set(), 'complaint': None, 'ctxheld': []}


def save_state(agent, st):
    p = os.path.join(agent, 'agent', TOLD_FILE)
    told = sorted(st['told'])[-TOLD_MAX:]
    try:
        tmp = p + '.tmp'
        with open(tmp, 'w') as fh:
            json.dump({'told': told, 'complaint': st['complaint'], 'ctxheld': st['ctxheld']}, fh)
        os.replace(tmp, p)
    except OSError:
        pass


# ---------- the rules ----------
def rules_path(agent):
    p = os.environ.get('AOS_MAIL_GATE_RULES')
    if p:
        return p, True
    rc, out = req(agent, ['src'])
    src = out.strip().splitlines()[-1].strip() if rc == 0 and out.strip() else ''
    if not src.startswith('/') or not os.path.isdir(src):
        return None, False
    return os.path.join(src, 'agent', 'mail-gate.json'), False


def check_rules(d):
    """-> (rules, default, the context line or None) or raises ValueError with what is wrong."""
    if not isinstance(d, dict):
        raise ValueError('not a JSON object')
    extra = set(d) - {'rules', 'default', CTX_KEY}
    if extra:
        raise ValueError('unknown key(s) %s (only "rules", "default", "%s")'
                         % (', '.join(sorted(map(json.dumps, extra))), CTX_KEY))
    limit = d.get(CTX_KEY)
    if limit is not None and not (whole(limit) and limit > 0):
        raise ValueError('"%s" is not a whole number of tokens above 0' % CTX_KEY)
    default = d.get('default', 'hold')
    if default not in DOS:
        raise ValueError('"default" is not one of "drop", "now", "hold"')
    rules = d.get('rules', [])
    if not isinstance(rules, list):
        raise ValueError('"rules" is not a list')
    for i, r in enumerate(rules, 1):
        if not isinstance(r, dict):
            raise ValueError('rule %d is not a JSON object' % i)
        extra = set(r) - set(FIELDS) - {'do'}
        if extra:
            raise ValueError('rule %d: unknown key(s) %s' % (i, ', '.join(sorted(map(json.dumps, extra)))))
        if r.get('do') not in DOS:
            raise ValueError('rule %d: "do" is missing or not one of "drop", "now", "hold"' % i)
        for k in ('from', 'title'):
            if k in r and not isinstance(r[k], str):
                raise ValueError('rule %d: "%s" is not a string (a glob)' % (i, k))
        for k in ('status', 'topic'):
            if k in r and not (isinstance(r[k], str) or
                               (isinstance(r[k], list) and all(isinstance(x, str) for x in r[k]))):
                raise ValueError('rule %d: "%s" is not a string or a list of strings' % (i, k))
    return rules, default, limit


def load_rules(agent, st):
    """-> (rules, default, context line or None); none, unreadable or wrong -> ([], "hold", None), the problem logged
    once."""
    p, named = rules_path(agent)
    problem = None
    res = [], 'hold', None
    if p is not None:
        if not os.path.isabs(p):
            p = os.path.abspath(p)
        try:
            with open(p) as fh:
                raw = fh.read()
        except FileNotFoundError:
            if named:
                problem = 'rules file %s (AOS_MAIL_GATE_RULES) is not there; telling every letter as "hold"' % p
        except OSError as e:
            problem = 'rules file %s cannot be read (%s); telling every letter as "hold"' % (p, e.strerror or e)
        else:
            try:
                res = check_rules(json.loads(raw))
            except ValueError as e:      # json.JSONDecodeError is a ValueError
                problem = 'rules file %s is not right (%s); telling every letter as "hold"' % (p, e)
    if problem and problem != st['complaint']:
        log(agent, problem)
    st['complaint'] = problem
    return res


def match(r, l):
    for k in FIELDS:
        if k not in r:
            continue
        v = l.get(k)
        if k in ('from', 'title'):
            if not isinstance(v, str) or not fnmatch.fnmatchcase(v, r[k]):
                return False
        else:
            want = [r[k]] if isinstance(r[k], str) else r[k]
            if not isinstance(v, str) or v not in want:
                return False
    return True


def decide(rules, default, l):
    for r in rules:
        if match(r, l):
            return r['do']
    return default
