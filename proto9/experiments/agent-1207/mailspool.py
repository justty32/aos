# mailspool.py: what the agent's mail (mail.md) and its X/agent/mail/.exec (mail-exec) share (from agentmail.py, 12-09: the 300-line limit) -- the letter check of put (mail rules 2-4: a JSON object, the keys it must have, one of the six statuses, a "topic" when there is one), the topic and title checks send uses too (mail 0.5.0 rules 2, 7; 0.6.0, 0.7.0: no control characters in the topic, the title), the spool where the .exec puts a letter while the agent is stopped or asleep (X/agent/mail/spool/, one file a letter; the agent takes them in when it starts and on every mail command, agent rule 58), and the English of "X is not running".
import json, os, time, unicodedata

STATUSES = ('REQUEST', 'PROGRESS', 'DONE', 'BLOCKED', 'NEEDS-USER', 'FAILED')     # mail rule 3
MUST = ('id', 'from', 'to', 'at', 'status', 'title')                               # mail rule 2
TOPIC_MAX = 80        # mail 0.5.0 rule 2: "topic" is one line, not empty, at most 80 characters


def is_ctl(c):
    """A control character (Unicode category Cc: TAB, ESC, DEL, ...)."""
    return unicodedata.category(c) == 'Cc'


def topic_why(t, ctl=True):
    """mail rule 2 (0.5.0; 0.6.0: no TAB or other control character): what is wrong with a "topic", or None when it is
    fine. ctl=False: the 0.5.0 check only, for letters taken before 0.6.0 (the spool; they are not checked again)."""
    if not isinstance(t, str) or not t.strip() or '\n' in t or '\r' in t:
        return 'the topic is not one line of text (it must be one line, not empty: mail rule 2)'
    if len(t) > TOPIC_MAX:
        return f'the topic is longer than {TOPIC_MAX} characters (mail rule 2)'
    if ctl and any(is_ctl(c) for c in t):
        return f'the topic {CTL_WHY}'
    return None


CTL_WHY = 'has a TAB or another control character (it must be one line of plain text: mail rule 2)'


def title_ctl_why(t):
    """mail 0.7.0 rule 2: "title" (one line, not empty, checked apart) with a TAB or another control character -> why."""
    return f'the title {CTL_WHY}' if isinstance(t, str) and any(is_ctl(c) for c in t) else None


def plain(t):
    """mail 0.7.0 rule 8: a title as ls and mail_notify print it: a control character (in a letter taken before 0.7.0)
    printed as a blank, so the columns stay as they are; not a string -> as str() prints it."""
    return ''.join(' ' if is_ctl(c) else c for c in t) if isinstance(t, str) else str(t)


def topic_shown(t):
    """mail 0.6.0 rule 8: the topic as ls prints it, or None when it has none: a control character (a TAB in a letter
    taken before 0.6.0) is printed as a blank, so the columns stay as they are."""
    if topic_why(t, ctl=False):
        return None
    return plain(t)


def spool_dir(X):
    return os.path.join(X, 'agent', 'mail', 'spool')


def check_letter(raw, new=True):
    """mail rule 4 (put's check): readable as a JSON object, has every key rule 2 says it must, status one of the six.
    "to" is not compared. Ours on top (the rule-2 shape, so ls stays one line a letter): "title" a string, one line, not
    empty. new=False: a letter put before (the spool), its "title" and "topic" not checked again for control characters
    (mail 0.6.0, 0.7.0 rule 4).
    -> (letter, None) or (None, English why it is refused)."""
    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8')
        except UnicodeDecodeError:
            return None, 'not UTF-8 text'
    try:
        d = json.loads(raw)
    except ValueError as e:
        return None, f'not JSON ({e})'
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    miss = [k for k in MUST if k not in d]
    if miss:
        return None, f'no {", ".join(json.dumps(k) for k in miss)} (a letter must have {", ".join(MUST)}: mail rule 2)'
    if d['status'] not in STATUSES:
        return None, (f'status {json.dumps(d["status"], ensure_ascii=False)} is not one of the six: '
                      f'{" ".join(STATUSES)} (mail rule 3)')
    t = d['title']
    if not isinstance(t, str) or not t.strip() or '\n' in t or '\r' in t:
        return None, 'the title is not one line of text (it must be one line, not empty: mail rule 2)'
    if new and title_ctl_why(t):      # mail 0.7.0 rule 4; a letter put before (the spool) is not checked again
        return None, title_ctl_why(t)
    if 'topic' in d:      # mail 0.5.0 rule 4: a letter without one is taken as before
        why = topic_why(d['topic'], ctl=new)
        if why:
            return None, why
    return d, None


def spool_put(X, letter_bytes):
    """Put a checked letter into X's spool: a temp file, then a rename (the agent skips names starting with "."); the
    names sort in the order they came. -> the path."""
    d = spool_dir(X)
    os.makedirs(d, exist_ok=True)
    name = f'{time.time_ns():020d}-{os.getpid()}.json'
    tmp = os.path.join(d, '.' + name + '.tmp')
    with open(tmp, 'wb') as fh:
        fh.write(letter_bytes)
    os.replace(tmp, os.path.join(d, name))
    return os.path.join(d, name)


def spool_files(X):
    d = spool_dir(X)
    try:
        return [os.path.join(d, n) for n in sorted(os.listdir(d)) if not n.startswith('.')]
    except OSError:
        return []


def not_running_text(X):
    return f'{X} is not running; the letter will be read when it starts.'
