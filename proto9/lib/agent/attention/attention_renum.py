# attention_renum.py: when attention starts, it forgets the message and letter numbers its node has not given out.
# The numbers are the agent's (agent/save.json). With that file removed, or put back from an older copy, while attention/ is kept,
# they are given out again, and what is kept here would take the new message or letter for the old one. "Stop and start" in
# aos-spec/agent/attention. Numbers the node still has are the same messages and stay as they are.
from attention_store import OPEN, ts

GONE = 'its spoken round is gone: the node lost its messages and numbers them from the start again'


def over(x, top, mark=''):
    """Is x (a number, or with mark "m" a message id) a number above top? An odd value is not."""
    s = str(x)
    n = s[len(mark):] if s.startswith(mark) else ''
    return n.isascii() and n.isdigit() and int(n) > top


def forget(A):
    """Once, at the start and before the first sweep. With nothing above the node's numbers, nothing is written."""
    m, l = A.host.numbers()
    st, count = A.store.state, {}
    for name, keys in (('talk', None), ('mail', l), ('held', l), ('sent', l)):
        d = st.get(name) if isinstance(st.get(name), dict) else {}
        for k in list(d):
            ids = k.split('+')
            if not (any(over(i, m, 'm') for i in ids) if keys is None else over(k, keys)):
                continue
            del d[k]
            count[name] = count.get(name, 0) + 1
            if keys is None:      # an answer still on the desk would go to the new round of the same name
                A.host.talk_forget(ids)
    dropped = 0
    for it in A.store.all():
        src = it.get('src') if isinstance(it.get('src'), dict) else {}
        proxy = it.get('proxy') if isinstance(it.get('proxy'), dict) else {}
        changed = lost = False
        ids = src.get('ids')
        if src.get('kind') == 'talk' and isinstance(ids, list) and any(over(i, m, 'm') for i in ids):
            src.update(ids=[], old_ids=ids)
            changed, lost = True, it.get('state') in OPEN
        if src.get('kind') in ('mail', 'note'):
            for k in ('n', 'orig'):
                if over(src.get(k), l):
                    src.update({k: None, 'old_' + k: src[k]})
                    changed = True
        if over(proxy.get('note'), l):      # next would mark the new letter of that number read
            proxy.update(note=None, old_note=proxy['note'])
            changed = True
        if over(it.get('copy'), l):
            it['copy'] = None
            changed = True
        if not changed:
            continue
        count['items'] = count.get('items', 0) + 1
        if lost:
            dropped += 1
            A.end(it, 'dropped', GONE)      # writes the item too
        else:
            A.store.put(it)
    if not count:
        return
    st['renumbered'] = ts()      # rows of the butler's copy record from before this name other letters (attention_fwd.copy_row)
    A.store.save_state()
    A.log(f'the node has given out messages up to m{m} and letters up to {l}: forgot the numbers above them '
          f'({", ".join(f"{k} {v}" for k, v in count.items())})')
    A.store.ledger('renumbered', dropped=dropped, **count)
    if dropped:
        A.changed()
