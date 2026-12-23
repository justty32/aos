# attention_show.py: lays one batch out for the user to read: the frame `me ls` prints, its words taken from the standard.
# "What the user sees" in aos-spec/agent/attention (impl): the batch is the JSON "attention next -j" gives; every word
# written here for the user comes from the standard's "words" and "marks" (the node's own standard.json sets them in
# the user's language), nothing is translated and no item's words are changed. An item that came by letter in another
# language and was not translated shows as one line only: who, and the number of the original letter.
import os

from attention_std import word

WIDTH = 72


def short(root):
    """A root as a short name ("short names" in aos-spec/agent/mail): the part before the first kernel/procs, then the
    one after each kernel/procs; else its last two parts."""
    p = [x for x in str(root or '').split('/') if x]
    out, i = [], 0
    while i < len(p):
        if p[i] == 'kernel' and i + 1 < len(p) and p[i + 1] == 'procs':
            if not out and i > 0:
                out.append(p[i - 1])
            if i + 2 < len(p):
                out.append(p[i + 2])
            i += 3
        else:
            i += 1
    return '/'.join(out or p[-2:]) or '?'


def marks(it, std):
    m = std.get('marks') or {}
    out = []
    if it.get('state') == 'proxied':
        out.append(m.get('proxied', ''))
    elif it.get('type') == 'ask':
        out.append(m.get(it.get('kind') or 'open', ''))
    else:
        out.append(m.get('note', ''))
    if it.get('level') == 'high':
        out.append(m.get('high', ''))
    out += [m.get(x, '') for x in it.get('marks') or ()]
    out += [m.get(k, '') for k in ('unscreened',) if it.get(k)]
    out += [m.get('translated', '')] if 'translated' in (it.get('notes') or ()) else []
    out += [m.get('unfit', '')] if it.get('fit') is False and not it.get('untranslated') else []
    return ''.join(x for x in out if x)


def size(path):
    try:
        n = os.path.getsize(path)
    except OSError:
        return '?'
    return f'{n} B' if n < 1024 else f'{n // 1024} KB'


def one(it, std):
    """One item -> its lines."""
    who = short(it.get('origin') or it.get('from'))
    src, d = it.get('src') or {}, it.get('doc') or {}
    if it.get('untranslated'):
        key = 'untranslated_talk' if src.get('kind') == 'talk' else 'untranslated'
        n = '+'.join(src.get('ids') or ()) if src.get('kind') == 'talk' else src.get('n') or '?'      # ?: forgotten (attention_renum)
        return [f'{it["id"]} ' + word(std, key, mark=(std.get('marks') or {}).get('untranslated', ''), who=who, n=n)]
    by = '' if src.get('kind') == 'note' else f'    <- {who}'      # a note of the butler's names the sender in its own title
    out = [f'{it["id"]} {marks(it, std)} {d.get("title", "")}{by}']
    out += ['    ' + line for line in (d.get('text') or '').split('\n') if line.strip()]
    for f in d.get('figures') or ():
        out += ['    ' + line for line in f.get('text', '').split('\n')]
    for o in d.get('options') or ():
        rec = '   ' + word(std, 'recommend', why=d.get('why', '')) if o.get('key') and o['key'] == d.get('recommend') else ''
        key, then = f'{o["key"]} ' if o.get('key') else '', f' -> {o["then"]}' if o.get('then') else ''      # only a decide must have them
        out.append(f'    [ ] {key}{o.get("text")}{then}{rec}')
    out += ['    ' + word(std, 'step', n=i, text=s) for i, s in enumerate(d.get('steps') or (), 1)]
    if d.get('detail'):
        out.append('    ' + word(std, 'detail', path=d['detail'], size=size(d['detail'])))
    if it.get('proxy'):
        out += ['    ' + line for line in (it['proxy'].get('text') or '').split('\n') if line.strip()]
    orig = src.get('n') if src.get('kind') == 'mail' else src.get('orig')
    if orig is not None:
        out.append('    ' + word(std, 'original', n=orig))
    return out


def batch(doc, std):
    """The whole frame of one batch (the JSON of "attention next -j") -> text."""
    w, items, low, seen = doc.get('waiting') or {}, doc.get('items') or [], doc.get('low') or [], doc.get('seen') or []
    asks = [it for it in items if it.get('type') == 'ask' and it.get('state') != 'proxied']
    out = []
    if items:
        out += [word(std, 'head', asks=w.get('asks', 0), high=w.get('high', 0), basks=len(asks), bnotes=len(items) - len(asks)), '']
    for it in items:
        out += one(it, std) + ['']
    if low:
        out.append(word(std, 'low', n=len(low), ids=' '.join(low)))
    if doc.get('missed'):
        out.append(word(std, 'missed', n=doc['missed']))
    if seen:
        out.append(word(std, 'seen', n=len(seen), ids=' '.join(seen)))
    outside = doc.get('outside') or []      # rounds parked with no item
    if not out and not outside:
        return word(std, 'empty') + '\n'
    first = next((it for it in asks if not it.get('untranslated')), None)
    rec = [it['id'] for it in asks if (it.get('doc') or {}).get('recommend')]
    if first:
        keys = [str(o.get('key')) for o in (first.get('doc') or {}).get('options') or ()]
        if len(keys) > 1 and all(o.get('key') for o in first['doc']['options']):
            out.append(word(std, 'how_pick', id=first['id'], first=keys[0], others=', '.join(keys[1:])))
        else:
            out.append(word(std, 'how', id=first['id']))
    if rec:
        out.append(word(std, 'how_rec', id=' '.join(rec)))
    if outside:
        out.append(word(std, 'outside', n=len(outside), ids=' '.join(ids[0] for ids in outside)))
    return '\n'.join(out).rstrip('\n') + '\n'
