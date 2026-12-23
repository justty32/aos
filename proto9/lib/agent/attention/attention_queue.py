# attention_queue.py: the queue of one attention folder as numbers and order: who goes first, what one batch holds, the readings a limit is judged on.
# "The order", "A batch", "What a reading counts" in aos-spec/agent/attention. Fixed rules, no model: the same queue gives
# the same order. Works on the items of a Store (attention_store) and the standard in force (attention_std).
import statistics

from attention_store import OPEN, now, parse_ts

RANK = {'high': 0, 'normal': 1, 'low': 2}
# what one item adds to a used reading; asked of a ledger line or of an item with its chars at the top level
COUNTS = {'asks': lambda r: r.get('type') == 'ask', 'notes': lambda r: r.get('type') == 'notify', 'high': lambda r: r.get('level') == 'high',
          'do': lambda r: r.get('kind') == 'do', 'chars_used': lambda r: r.get('chars', 0)}


def who(it):
    """Whose amount an item counts in: the one it was passed on for, else the one who sent it."""
    return it.get('origin') or it.get('from')


def num(it):
    return int(it['id'][1:]) if it['id'][1:].isdigit() else 0


def hidden(it, t=None):
    """Not given out yet: waiting for the butler's look (hold) or put off by the user (later)."""
    t = now() if t is None else t
    return any((parse_ts(it.get(k) or '') or 0) > t for k in ('hold', 'later'))


def pending(store, t=None):
    """What a next can give out now, unordered: queued items not hidden; a proxied ask not yet reported counts as a note."""
    out = []
    for it in store.all():
        if it['state'] == 'queued' and not hidden(it, t):
            out.append(it)
        elif it['state'] == 'proxied' and not it.get('reported'):
            out.append(it)
    return out


def is_ask(it):
    return it['type'] == 'ask' and it['state'] != 'proxied'


def key(it):
    by = parse_ts(it.get('by') or '') if it.get('due') else None      # the three days a note lives is not a deadline its sender gave
    behind = 1 if it.get('fit') is False or it.get('unscreened') or it.get('notes') else 0
    return (RANK.get(it.get('level'), 1), behind, 0 if by else 1, by or 0, it.get('cost', {}).get('chars', 0),
            0 if it.get('cost', {}).get('figures') else 1, num(it))


def order(items):
    """Urgent first, then a near deadline, then short, then with a figure, then first come; after that the items of one
    topic are put next to the first of them."""
    out, left = [], sorted(items, key=key)
    while left:
        it = left.pop(0)
        out.append(it)
        if it.get('topic'):
            same = [x for x in left if x.get('topic') == it['topic']]
            out += same
            left = [x for x in left if x.get('topic') != it['topic']]
    return out


def batch(store, std, more=False):
    """One batch -> (items in order, low notes left out, counts). At most batch.asks asks, batch.notes notes and
    batch.chars characters in all (the first item always goes in); low notes are only counted; more = three times."""
    b = std['batch']
    k = b.get('more', 3) if more else 1
    todo = order(pending(store))
    low = [it for it in todo if not is_ask(it) and it.get('level') == 'low' and it['state'] != 'proxied']
    got, asks, notes, chars = [], 0, 0, 0
    for it in todo:
        if it in low:
            continue
        c = it.get('cost', {}).get('chars', 0)
        if got and chars + c > b['chars'] * k:
            break
        if is_ask(it):
            if asks >= b['asks'] * k:
                continue
            asks += 1
        else:
            if notes >= b['notes'] * k:
                continue
            notes += 1
        got.append(it)
        chars += c
    return got, low, counts(store)


def counts(store):
    """What waits for the user now: asks not answered (queued or shown), notes not seen, urgent ones among them."""
    op = store.open_items()
    asks = [it for it in op if it['type'] == 'ask']
    notes = [it for it in pending(store) if it['type'] != 'ask']      # a proxied ask is counted once, with the asks
    high = [it for it in op if it.get('level') == 'high' and (it['type'] == 'ask' or it['state'] == 'queued')]
    oldest = min((parse_ts(it['at']) or now() for it in asks), default=None)
    return {'asks': len(asks), 'notes': len(notes), 'high': len(high),
            'oldest_min': None if oldest is None else int((now() - oldest) // 60)}


def rows_in(store, per, started, keep):
    """The ledger lines a used reading is summed over: this UTC day, this run, or all that is kept."""
    if per == 'day':
        return store.day()
    rows = store.days(keep + 1)
    return [r for r in rows if r.get('at', '') >= started] if per == 'run' else rows


def measure(store, row, w, this, started, keep, tr=None):
    """One limit row for caller w and this call (an item not stored yet) -> (measured already, what this call adds)."""
    cost, each = row['cost'], row['who'] != 'all'
    if cost in ('chars', 'lines'):
        return 0, this['cost'][cost]
    if cost == 'waiting':
        n = sum(1 for it in store.open_items('ask') if not each or who(it) == w)
        return n, 1 if this['type'] == 'ask' else 0
    if cost == 'tr_chars':
        return (tr(w if each else None, row['per']) if tr else 0), 0
    rows = [r for r in rows_in(store, row['per'], started, keep)
            if r.get('ev') in ('in', 'record') and (not each or (r.get('origin') or r.get('from')) == w)]
    val = COUNTS[cost]
    return sum(int(val(r)) for r in rows), int(val(dict(this, chars=this['cost']['chars'])))


def usual(store, days=30):
    """How long the user usually takes to answer after an item was shown, by kind: the median of the ledger's answers;
    fewer than five of a kind: not said."""
    secs = {}
    for r in store.days(days):
        if r.get('ev') == 'answer' and isinstance(r.get('sec'), (int, float)):
            secs.setdefault(r.get('kind') or 'open', []).append(r['sec'])
    parts = [f'{k} {max(1, round(statistics.median(v) / 60))} min' for k, v in sorted(secs.items()) if len(v) >= 5]
    return ', '.join(parts) + ' (after shown)' if parts else 'unknown'
