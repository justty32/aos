# mailcopy.py: the work of the mail_copy hook: copy each letter that reaches the user to the butler once, and keep the record.
# The record is <user>/agent/mail_copy/copies.jsonl, one JSON line for every received letter it has handled:
#   {"at", "orig": <its number in the user's mailbox>, "copy": <the user's number of the copy sent, or null>,
#    "from": <who sent the original>, "status": <its status>, "why": null | "preexisting" | "butler" | "own" | "skip" | "rate"}
# why says a letter was not copied: it was in the mailbox before the hook's first run, the butler (or the user) wrote it,
# its sender is in the skip list (<user>/agent/mail_copy/skip.json, {"from": [roots]}: written by whatever puts the user
# straight through to that agent, while that line is up), or its sender had more than the limit copied within the last
# hour. A skipped letter is handled for good: it is not copied later, when the list changes. A copy the butler's
# mailbox did not take is not recorded, so the next run tries it again. The note the butler writes back answers the copy (its "re" is the copy's
# number), which is how a reader of this record finds the original of a note. No model is asked; the original letters
# are only looked at (`mail ls -j`), never read, changed or removed.
import calendar
import json
import os
import time

import butlerio as B

STATE = os.path.join('agent', 'mail_copy')
RECORD = 'copies.jsonl'
SKIP = 'skip.json'
PER_HOUR = 10          # copies of one sender within an hour before the brake holds the next ones back
STATUSES = ('REQUEST', 'PROGRESS', 'DONE', 'BLOCKED', 'NEEDS-USER', 'FAILED')
ORIG_KEYS = ('id', 'from', 'at', 'topic', 'status', 're')


def record_path(user):
    return os.path.join(user, STATE, RECORD)


def seconds(ts):
    try:
        return calendar.timegm(time.strptime(ts, '%Y-%m-%dT%H:%M:%SZ'))
    except (TypeError, ValueError):
        return 0


def skip_list(user):
    """The normalized roots in <user>/agent/mail_copy/skip.json ({"from": [...]}); a file not there, not readable or not of
    that shape is an empty list (nothing skipped)."""
    try:
        with open(os.path.join(user, STATE, SKIP), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return set()
    roots = d.get('from') if isinstance(d, dict) else None
    if not isinstance(roots, list):
        return set()
    return {os.path.normpath(r) for r in roots if isinstance(r, str) and r.startswith('/')}


def recent(rows, sender, at):
    """How many letters of this sender were copied within the hour before `at` (seconds)."""
    return sum(1 for r in rows if r.get('from') == sender and r.get('copy') is not None and at - seconds(r.get('at')) < 3600)


def copy_letter(n, l, topic):
    """The copy of letter n as `mail send -j` takes it: the title led by the original's number and status, its text as
    it is, who sent it and when under "orig" (no reply_to: the butler's answer must come back to the user)."""
    orig = {'n': n}
    orig.update((k, l[k]) for k in ORIG_KEYS if k in l)
    title = ' '.join(str(l.get('title', '')).split())
    d = {'title': f'#{n} {l.get("status")} {title}', 'topic': topic, 'orig': orig}
    if isinstance(l.get('text'), str) and l['text']:
        d['text'] = l['text']
    return d


def send_copy(user, butler, n, l, topic):
    """Send the copy from the user's mailbox -> (the user's number of the copy, None) or (None, why)."""
    status = l.get('status') if l.get('status') in STATUSES else 'PROGRESS'
    data = json.dumps(copy_letter(n, l, topic), ensure_ascii=False).encode()
    rc, out = B.aos(user, ['agent', 'mail', 'send', '--to', butler, '--status', status, '-j'], data)
    last = out.strip().splitlines()[-1].strip() if out.strip() else ''
    if rc != 0 or not last.isdigit():
        return None, f'copy of letter {n} not sent (exit {rc}): {out.strip()[:200]}'
    return int(last), None


def why_not(l, user, butler, rows, limit, at, skip=()):
    """Why this letter is not copied, or None when it is to be copied. skip: the roots of skip_list."""
    sender = l.get('from')
    if sender == butler:
        return 'butler'
    if sender == user:
        return 'own'
    if isinstance(sender, str) and sender.startswith('/') and os.path.normpath(sender) in skip:
        return 'skip'
    if recent(rows, sender, at) >= limit:
        return 'rate'
    return None


def mark_seen(user):
    """Record every letter now in the user's mailbox as handled without copying it (before the hook is first hung)
    -> (how many were marked, None) or (0, why)."""
    with B.locked(os.path.join(user, STATE)):
        box, why = B.mailbox(user)
        if why:
            return 0, why
        done = {r.get('orig') for r in B.read_jsonl(record_path(user))}
        new = [n for n in sorted(box) if n not in done]
        for n in new:
            B.append_jsonl(record_path(user), row(n, box[n], None, 'preexisting'))
        if not new and not os.path.exists(record_path(user)):
            open(record_path(user), 'a').close()
        return len(new), None


def row(n, l, copy, why):
    return {'at': B.now(), 'orig': n, 'copy': copy, 'from': l.get('from'), 'status': l.get('status'), 'why': why}


def run(event, butler, topic, limit=PER_HOUR):
    """One new_mail event of the user -> the lines to log (English). Every received letter in the mailbox that the
    record does not have is handled, in number order: so a letter whose copy failed before is tried again, and what a
    restart reports again is not copied twice. On the first run (no record yet) only the event's new letters are
    copied; the rest was there before and is recorded as preexisting."""
    user = event.get('agent')
    if not isinstance(user, str) or not user.startswith('/'):
        return ['no "agent" in the event; nothing done']
    notes = []
    with B.locked(os.path.join(user, STATE)):
        first = not os.path.exists(record_path(user))
        rows = B.read_jsonl(record_path(user))
        box, why = B.mailbox(user)
        if why:
            return [why]
        done = {r.get('orig') for r in rows}
        fresh = {l.get('n') for l in event.get('letters') or [] if isinstance(l, dict)}
        skips = skip_list(user)
        for n in sorted(box):
            if n in done:
                continue
            l = box[n]
            skip = 'preexisting' if first and n not in fresh else why_not(l, user, butler, rows, limit, time.time(), skips)
            copy = None
            if skip is None:
                copy, bad = send_copy(user, butler, n, l, topic)
                if bad:
                    notes.append(bad)
                    continue
            elif skip == 'rate':
                notes.append(f'letter {n} not copied: more than {limit} copies of {l.get("from")} within an hour')
            r = row(n, l, copy, skip)
            B.append_jsonl(record_path(user), r)
            rows.append(r)
        if first and not os.path.exists(record_path(user)):
            open(record_path(user), 'a').close()
    return notes
