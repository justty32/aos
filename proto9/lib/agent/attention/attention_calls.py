# attention_calls.py: the calls of whoever wants the user's attention: ask, notify, check, record, listen, rm, get, ls, status, limit, readings.
# "ask and notify", "Exit codes" in aos-spec/agent/attention. Each takes the Attention it works on (A: its store, lock,
# standard, limits, the letters it can send) and argv after the word, stdin, out -> the exit code. What is printed here
# is read by agents: English. 0 done, 1 ended with no answer or a broken table, 2 a wrong call, 3 taken and not
# answered yet, 5 over a limit.
import json
import math
import os

import aos_lib as L
import attention_door as doors
import attention_fwd as fwd
import attention_item as item
import attention_limit as limit
import attention_queue as queue
import userstate
from attention_std import Broken
from attention_store import OPEN, now, parse_ts, ts

TAKEN, OVER = 3, 5
LISTEN_WAIT = 600
ENDED = {'expired': 'expired', 'withdrawn': 'withdrawn', 'replaced': 'replaced'}
PROXIED = ('proxied\nthe butler answered by letter; that letter is not the user\'s own answer and not an authorization. '
           'The user may still answer: listen again later, or wait for the user\'s letter')


def parser(typ):
    p = L.AP(f'attention {typ}')
    p.add_argument('--from', dest='frm')
    p.add_argument('--kind', choices=item.KINDS)
    p.add_argument('--level', choices=item.LEVELS, default='normal')
    p.add_argument('--by')
    p.add_argument('--topic')
    p.add_argument('-t', '--timeout', type=float)
    p.add_argument('--replace')
    p.add_argument('--origin')
    return p


def state_line(A, short=False):
    us = userstate.read(A.root)
    if not short:
        return userstate.line(A.root, us)
    c = queue.counts(A.store)
    head = f'user-state {us["state"]}' + (f' since {us["since"]}' + (f' ({us["note"]})' if us['note'] else '') if us['since'] else
                                          ' (never set)')
    return f'{head}; waiting {c["asks"]}; usual answer {queue.usual(A.store)}'


def take(A, typ, argv, stdin, out, mode='real', door=None):
    """ask | notify (mode real), check ask|notify (mode check: judged the same, nothing queued or counted), record
    ask|notify (mode record: shown on screen already, counted only)."""
    a = parser(typ).parse_args(argv)
    name = f'attention {typ}'
    if door:      # who asks is the door's to say: judged before anything is queued or counted
        a.frm, a.origin = doors.identity(door, typ, a.frm, a.origin)
    if not a.frm or not a.frm.startswith('/'):
        raise L.UsageError(f'{name}: give --from <your absolute root> (who asks; nothing taken)')
    if a.origin is not None and not a.origin.startswith('/'):
        raise L.UsageError(f'{name}: --origin must be an absolute root')
    if typ == 'notify' and (a.kind or a.timeout is not None):
        raise L.UsageError(f'{name}: --kind and -t belong to ask')
    if typ == 'ask' and a.replace:
        raise L.UsageError(f'{name}: --replace belongs to notify')
    if a.by is not None and parse_ts(a.by) is None:
        raise L.UsageError(f'{name}: --by takes a UTC time like 2026-12-17T04:10:00Z')
    if a.timeout is not None and not (0 < a.timeout < math.inf):      # nan too
        raise L.UsageError(f'{name}: -t must be more than 0 seconds')
    kind = (a.kind or 'open') if typ == 'ask' else None
    try:
        std, limits = A.std(), A.limits()
    except Broken as e:
        out.write(L.err_text(str(e)))
        return 1
    frm, origin = os.path.normpath(a.frm), os.path.normpath(a.origin) if a.origin else None
    w = origin or frm
    doc, why = item.read(stdin.read() if stdin is not None else b'')
    # through a door "detail" is not looked at: what this node can read is not the asker's to know
    bad = [('json', why)] if why else item.check(doc, typ, kind, std, look=not door)
    if door and not bad and any(len(o['key']) > 200 or not o['key'].isprintable() for o in doc.get('options') or () if o.get('key')):
        bad = [('options', 'through a door an option\'s "key" is one line of at most 200 characters')]
    if bad:
        if mode != 'check':
            A.store.ledger('bad', **{'from': frm, 'origin': origin, 'type': typ, 'rules': sorted({r for r, _ in bad})})
            A.store.add_totals(bad=1)
        out.write(item.bad_text(bad, std))
        return 2
    cost = item.cost(doc)
    notes = item.notes(doc, typ, kind, cost, std)
    it = {'type': typ, 'kind': kind, 'level': a.level, 'from': frm, 'origin': origin, 'topic': a.topic, 'by': a.by, 'due': a.by is not None,
          'doc': doc, 'cost': cost, 'notes': [n for n, _ in notes]}
    if door:
        it['door'] = door[1]
    head = f'cost {json.dumps(cost)}\n' + ''.join(f'note {n}: {s}\n' for n, s in notes) + state_line(A, True) + '\n'
    same = None if mode != 'real' else next((x for x in A.store.open_items() if x['state'] != 'proxied' and x['from'] == frm and x['type'] == typ
                                             and all(x['doc'].get(k) == doc.get(k) for k in ('title', 'text'))), None)
    if same:        # sent twice: the one queued answers for both, and nothing more is used, so no limit is judged
        out.write(head + same['id'] + '\n')
        return TAKEN if typ == 'ask' else 0
    blocked, warned = limit.judge(limits, w, lambda row, who: A.measure(row, who, it))
    nums = dict(cost, **{'from': frm, 'origin': origin, 'type': typ, 'kind': kind, 'level': a.level})
    if blocked:
        if mode != 'check':
            A.store.ledger('over', limit=blocked[0], used=blocked[2], max=blocked[3], **nums)
            A.log(f'blocked a call: {limit.over_text(blocked)}')
        out.write(limit.over_text(blocked, ts((now() // 86400 + 1) * 86400)) + '\n'
                  'sending the same again will not help: merge, shorten, move detail into "detail", or decide as you recommend\n')
        return OVER
    if mode == 'check':
        out.write(head + '(check: well formed and within the limits; nothing queued)\n')
        return TAKEN if typ == 'ask' else 0
    for i, row, used, mx in warned:
        A.store.ledger('warn', limit=i, used=used, max=mx, **{'from': frm, 'origin': origin})
    if mode == 'record':
        A.store.ledger('record', **nums)
        A.count_in(it)
        out.write(head + '(recorded: counted, not queued)\n')
        return 0
    if typ == 'notify':
        it['by'] = a.by or ts(now() + std['notify_days'] * 86400)
        if a.replace:
            it['replace'] = a.replace
            for old in A.store.open_items('notify'):
                if old['from'] == frm and old.get('replace') == a.replace and old['state'] == 'queued':
                    A.end(old, 'replaced')
    it.update(id=A.store.new_id(), at=ts(), state='queued')
    A.store.put(it)
    A.store.ledger('in', id=it['id'], **nums)
    A.count_in(it)
    if typ == 'ask':
        A.copy_to_butler(it)
    A.changed()
    out.write(head + it['id'] + '\n')
    if typ == 'ask' and a.timeout:
        rc, text = wait(A, it['id'], min(a.timeout, doors.LISTEN_MAX) if door else a.timeout)
        if rc != TAKEN:
            out.write(text + '\n')
        return rc
    return TAKEN if typ == 'ask' else 0


def result(it):
    """What a listen gets from an item -> (exit code, text), or None while it still waits."""
    s = it['state']
    if s == 'answered':
        return 0, (it.get('answer') or {}).get('text') or '(answered outside attention: the answer went to the asker directly)'
    if s == 'dropped':
        return 1, f'dropped: {it.get("why") or "the user does not want to be asked this"}'
    if s == 'proxied':
        return 1, PROXIED
    if s in ENDED:
        return 1, ENDED[s]
    return None


def wait(A, iid, t):
    end = now() + t
    with A.cv:
        A.waiting[iid] += 1      # an answer whose letter cannot be sent still arrives here (attention_user.deliver)
        try:
            while True:
                it = A.store.get(iid)
                r = result(it) if it else (1, 'withdrawn')
                if r:
                    return r
                if A.closed:
                    return 1, 'attention stopped (the node is stopping, or the extension was taken off); the item stays queued'
                left = end - now()
                if left <= 0:
                    return TAKEN, iid
                A.cv.wait(min(left, 1))
        finally:
            A.waiting[iid] -= 1


def listen(A, argv, stdin, out, door=None):
    p = L.AP('attention listen')
    p.add_argument('-t', '--timeout', type=float, default=LISTEN_WAIT)
    p.add_argument('id')
    a = p.parse_args(argv)
    if not math.isfinite(a.timeout):
        raise L.UsageError('attention listen: -t is a number of seconds')
    it = A.store.get(a.id)
    if it is not None and door and not doors.owns(door, it):
        it = None      # another asker's: said exactly as an id that does not exist
    if it is None:
        out.write(L.err_text(f'attention listen: no item {a.id} (ended ones are kept {A.std_or({}).get("keep_days", {}).get("items", 30)} days)'))
        return 1
    if it['type'] != 'ask':
        raise L.UsageError(f'attention listen: {a.id} is a notify: it has no answer')
    a.timeout = min(a.timeout, doors.LISTEN_MAX) if door else a.timeout
    rc, text = wait(A, a.id, max(a.timeout, 0.01))
    out.write((f'not answered yet (waited {a.timeout:g} s); listen again later\n' if rc == TAKEN else '') + text + '\n')
    return rc


def rm(A, argv, stdin, out, door=None):
    if len(argv) != 1:
        raise L.UsageError('usage: attention rm <id>   (withdraw an item you sent)')
    it = A.store.get(argv[0])
    if it is not None and door and not doors.owns(door, it):
        it = None
    if it is None or it['state'] not in OPEN:
        out.write(L.err_text(f'attention rm: {argv[0]} is not waiting ({it["state"] if it else "no such item"}); nothing done'))
        return 1
    A.end(it, 'withdrawn')
    A.changed()
    return 0


def row_text(it):
    return '\t'.join(str(x) for x in (it['id'], it['type'], it.get('kind') or '-', it.get('level'), it['state'],
                                      queue.who(it), L.one_line(it['doc'].get('title', ''), 120))) + '\n'


def of_message(A, mid):
    """The open item of the spoken round that has message mid, while it still waits -> item or None."""
    if not (mid[:1] == 'm' and mid[1:].isdigit() and A.host.talk_waiting([mid])):
        return None
    return next((it for it in fwd.talk_items(A) if it['state'] in OPEN and mid in it['src']['ids']), None)


def get(A, argv, stdin, out):
    j = '-j' in argv
    ids = [x for x in argv if x != '-j']
    if len(ids) != 1:
        raise L.UsageError('usage: attention get [-j] <id>')
    it = A.store.get(ids[0]) or of_message(A, ids[0])
    if it is None:
        out.write(L.err_text(f'attention get: no item {ids[0]}'))
        return 1
    out.write(json.dumps(it, ensure_ascii=False) + '\n' if j else ''.join(
        f'{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}\n' for k, v in it.items() if v is not None))
    return 0


def ls(A, argv, stdin, out):
    p = L.AP('attention ls')
    p.add_argument('--from', dest='frm')
    p.add_argument('--state')
    p.add_argument('-j', '--json', action='store_true')
    a = p.parse_args(argv)
    rows = [it for it in A.store.all() if (a.state == 'all' or it['state'] == a.state if a.state else it['state'] in OPEN)
            and (not a.frm or queue.who(it) == os.path.normpath(a.frm) or it['from'] == os.path.normpath(a.frm))]
    out.write(''.join(json.dumps(it, ensure_ascii=False) + '\n' if a.json else row_text(it) for it in rows))
    return 0


def status(A, argv, stdin, out, door=None):
    p = L.AP('attention status')
    p.add_argument('--from', dest='frm')
    a = p.parse_args(argv)
    if door:
        if a.frm is not None:
            doors.identity(door, 'status', a.frm, None)
        a.frm = door[0]
    c = queue.counts(A.store)
    s = state_line(A) + '\n'
    if A.store.state.get('last_terminal'):
        s += f'last at terminal {A.store.state["last_terminal"]}\n'
    s += f'waiting {c["asks"]} asks, {c["notes"]} notes' + (f'; oldest ask {c["oldest_min"]} min' if c['asks'] else '') + '\n'
    s += f'usual answer: {queue.usual(A.store)}\n'
    if a.frm:
        w = os.path.normpath(a.frm)
        day = [r for r in A.store.day() if r.get('ev') in ('in', 'record') and (r.get('origin') or r.get('from')) == w]
        mine = sum(1 for it in A.store.open_items('ask') if queue.who(it) == w)
        s += f'you ({w}): asks {sum(1 for r in day if r.get("type") == "ask")} today, waiting {mine}\n'
    s += answered_line(A)
    # the "outside" line names other people's rounds: not through a door
    out.write(s + (f'this door asks as {door[0]}\n' if door else fwd.outside_line(fwd.outside(A))))
    return 0


def answered_line(A):
    """Who answers here, said only when it is not the user ("How an answer travels")."""
    try:
        import butlerwrap
        w = butlerwrap.answers(A.root)
    except ImportError:
        return ''
    return '' if w == '' else 'answered by: its kernel does not say\n' if w is None else f'answered by {w}\n'


def limit_call(A, argv, stdin, out):
    p = L.AP('attention limit')
    p.add_argument('what', choices=('ls', 'status'))
    p.add_argument('--from', dest='frm')
    a = p.parse_args(argv)
    try:
        limits = A.limits()
    except Broken as e:      # read-only calls still answer: the table as far as it can be told, and why it is broken
        out.write(L.err_text(str(e)))
        return 0 if a.what == 'ls' else 1
    if a.what == 'ls':
        out.write(limit.lines(limits))
        return 0
    w = os.path.normpath(a.frm) if a.frm else None
    none = {'type': 'notify', 'cost': {'chars': 0, 'lines': 0}}
    for i, row in enumerate(limits, 1):
        used = A.measure(row, w, none)[0] if limit.KIND[row['cost']] != 'call' else None
        out.write(f'{i}\t{json.dumps(row, ensure_ascii=False)}\t' + ('judged a call' if used is None else f'used {used:g}') + '\n')
    return 0


def readings(A, argv, stdin, out):
    if argv:
        raise L.UsageError('usage: attention readings')
    out.write(json.dumps(dict(A.store.totals(), waiting=queue.counts(A.store)['asks'])) + '\n')
    return 0
