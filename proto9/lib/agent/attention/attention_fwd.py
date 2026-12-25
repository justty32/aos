# attention_fwd.py: what reaches the user by the old ways, turned into items: letters, spoken rounds, and the butler's notes about them.
# "Letters are passed on", "Spoken rounds are passed on", "With a butler" in aos-spec/agent/attention. The two hooks
# (mail_to_user, talk_to_user) call "attention forward mail|talk" with their event on stdin; the work is here, in the
# agent's own process, where the mailbox is. A letter is never changed or moved here, nor marked read when it comes in. With a butler named
# in conf.json, a letter waits for the butler's note about it (found by the note's "re", never by its words) and comes
# in by itself, marked unscreened, when the butler is not running or has not read its copy within the wait. No word of a
# title or text is read: a letter is an open ask, except a reply to a letter of ours from the one it went to, which is a notice (notify).
import json
import os

import aos_lib as L
import humandesk
import attention_item as item
import attention_queue as queue
from attention_host import UNSURE
import attention_std as stdlib
from attention_store import OPEN, now, parse_ts, read_json, ts

NOTE_TOPIC, COPY_TOPIC = 'butler', 'attention-in'
OUTSIDE_AFTER = 60      # seconds a round is without an item before the ledger says so: a hook may still be on its way


def conf(A):
    c = read_json(os.path.join(A.folder, 'conf.json'), {})
    c = c if isinstance(c, dict) else {}
    b = c.get('butler') if isinstance(c.get('butler'), str) and c['butler'].startswith('/') else None
    near = os.path.join(A.root, 'kernel', 'procs', 'butler')      # not named: the proc called butler under this node, when there is one
    b = near if 'butler' not in c and os.path.isdir(near) else b
    return {'butler': b, 'wait': c.get('butler_wait', 600), 'per_hour': c.get('copy_per_hour', 10),
            'copies': c.get('copies') or os.path.join(A.root, 'agent', 'mail_copy', 'copies.jsonl'),
            'translations': c.get('translations') or (os.path.join(b, 'translated', 'ledger.jsonl') if b else None)}


def jsonl(path):
    out = []
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
    except (OSError, TypeError):
        pass
    return out


def copy_row(A, c, key, value):
    """The newest row of the butler's copy record with this "copy" or "orig" -> row or None. The record is only ever added to,
    so a row from before the numbers started again (attention_renum) is skipped: its numbers name other letters."""
    since = A.store.state.get('renumbered')
    return next((r for r in reversed(jsonl(c['copies'])) if r.get(key) == value and not (since and str(r.get('at', '')) < since)), None)


def running(root):
    try:
        with open(os.path.join(root, 'state'), encoding='utf-8') as fh:
            return fh.read().startswith('running')
    except OSError:
        return False


def unread_at(A, butler):
    """The ids of the letters from this node the butler has not read yet -> a set, None when it cannot be asked."""
    rc, text = A.host.req(butler, ['agent', 'mail', 'ls', '--new', '-a', '-j'])
    if rc != 0:
        return None
    return {d.get('id') for d in map(json.loads, [x for x in text.split('\n') if x.startswith('{')]) if d.get('from') == A.root}


def translated(A, c, orig, w):
    """The characters translated for original letter orig on its sender w's account (the translator's ledger) -> a number or None."""
    rows = [r for r in jsonl(c['translations']) if r.get('orig') == orig and r.get('ok') and r.get('from') == w]
    return rows[-1].get('chars_out', 0) if rows else None


def tr_used(A, w, per):
    c = conf(A)
    day = ts()[:10]
    return sum(r.get('chars_out', 0) for r in jsonl(c['translations']) if r.get('ok') and (w is None or r.get('from') == w)
               and (per != 'day' or str(r.get('at', '')).startswith(day)))


def judged(A, doc, typ, kind):
    """The keys of an item that follow from its words: cost, notes, and the marks of what breaks the standard."""
    std = A.std_or(None) or stdlib.shipped()      # a broken own standard.json must not lose an arrival: queue it by the shipped one
    bad = sorted({r for r, _ in item.check(doc, typ, 'open' if typ == 'ask' else None, std)})
    cost = item.cost(doc)
    out = {'doc': doc, 'cost': cost, 'notes': [n for n, _ in item.notes(doc, typ, kind, cost, std)]}
    if bad:
        out.update(fit=False, rules=bad, untranslated=any(r.startswith(item.LANG) for r in bad))
    return out


def make(A, typ, kind, frm, doc, src, level='normal', **more):
    """Queue an item that came by an old way: never refused; what breaks the standard is marked (fit false, untranslated
    when it is the language), and it counts on its sender's account."""
    std = A.std_or(None) or stdlib.shipped()
    it = {'id': A.store.new_id(), 'type': typ, 'kind': kind, 'level': level, 'from': frm, 'origin': None, 'topic': None,
          'by': ts(now() + std['notify_days'] * 86400) if typ == 'notify' else None, 'at': ts(), 'state': 'queued', 'src': src}
    it.update(judged(A, doc, typ, kind), **more)
    cost, bad = it['cost'], it.get('rules')
    A.store.put(it)
    A.store.ledger('in', id=it['id'], way=src['kind'], rules=bad, **dict(cost, **{'from': frm, 'type': typ, 'kind': kind,
                                                                                         'level': level}))
    A.count_in(it)
    return it


def is_reply(A, l):
    """A reply ("re") to a letter attention sent, from the one that letter went to: a notice for the user, not an ask."""
    sent = A.store.state['sent'].get(str(l.get('re')))
    it = A.store.get(sent) if sent else None
    if it is None:
        return False
    passed_on = (it.get('src') or {}).get('kind') in ('mail', 'note')      # answered to who(it); an ask's letters go to its "from"
    return l.get('from') == (queue.who(it) if passed_on else it.get('from'))


def letter_item(A, n, l, unscreened, notice=False):
    typ, kind = ('notify', None) if notice else ('ask', 'open')      # nothing in the title is read
    doc = {'title': L.one_line(str(l.get('title') or ''), 200)}
    if isinstance(l.get('text'), str) and l['text'].strip():
        doc['text'] = l['text'].strip()
    return make(A, typ, kind, l.get('from') or 'unknown', doc, {'kind': 'mail', 'n': n}, unscreened=unscreened or None)


def mark_of(title, std):
    """The mark a note's title starts with -> (what it means, the title without it); ('', title) when it has none."""
    for m, what in sorted((std.get('note_marks') or {}).items(), key=lambda kv: -len(kv[0])):
        if title.startswith(m):
            return what, title[len(m):].strip()
    return '', title


def note(A, n, l, c):
    """A note of the butler's (a letter from it, topic butler). Its "re" is the number of the copy it answers: a copy of
    an ask (the verdict on that ask) or a copy of a letter (the note stands for that letter); neither: a plain note."""
    std = A.std_or(None) or stdlib.shipped()      # a broken own standard.json must not lose the butler's note
    what, title = mark_of(str(l.get('title') or ''), std)
    doc = {'title': title or '-', **({'text': l['text'].strip()} if isinstance(l.get('text'), str) and l['text'].strip() else {})}
    re_ = l.get('re')
    ask = next((x for x in A.store.all() if x.get('copy') == re_ and re_ is not None), None)
    if ask is not None:
        ask['hold'] = None
        A.host.mail_seen(n)      # what it says is on the ask from here on; the letter is done
        if ask.get('untranslated'):      # a spoken round in another language: the note is its translation
            ask.update(doc=doc, untranslated=None, verdict=n, state='queued' if ask['state'] == 'shown' else ask['state'])
            tr = translated(A, c, ask['id'], queue.who(ask))      # the translator's ledger names a copied ask by its id
            if tr is not None:
                ask.update(notes=(ask.get('notes') or []) + ['translated'], tr_chars=tr)
                A.store.add_totals(tr_chars=tr)
        elif what == 'note' and ask['state'] in ('queued', 'shown'):
            ask.update(state='proxied', proxy={'at': ts(), 'note': n, 'title': title, 'text': doc.get('text', '')}, reported=None)
            A.store.ledger('proxied', id=ask['id'], **{'from': queue.who(ask)})
        elif what in ('suspect', 'unsure'):
            ask['marks'] = list(dict.fromkeys((ask.get('marks') or []) + [what]))
        A.store.put(ask)
        return 'verdict'
    row = copy_row(A, c, 'copy', re_) if re_ is not None else None
    orig = row.get('orig') if row else None
    if orig is not None:
        A.store.state['held'].pop(str(orig), None)
        for x in A.store.open_items():
            if (x.get('src') or {}) == {'kind': 'mail', 'n': orig} and x['state'] == 'queued':
                A.end(x, 'replaced')
    frm = (row.get('from') if row else None) or l.get('from') or 'unknown'
    typ, kind = ('ask', 'decide') if what == 'decide' else ('ask', 'open') if what == 'high' else ('notify', None)
    more = {'marks': [what]} if what in ('suspect', 'unsure') else {}
    tr = translated(A, c, orig, frm) if orig is not None else None
    it = make(A, typ, kind, frm, doc, {'kind': 'note', 'n': n, 'orig': orig}, 'high' if what == 'high' else 'normal', **more)
    if tr is not None:
        it.update(notes=it['notes'] + ['translated'], tr_chars=tr)
        A.store.put(it)
        A.store.add_totals(tr_chars=tr)
    return 'note'


def mail(A, stdin, out):
    """forward mail: the new_mail event on stdin; every letter in it not handled yet is handled once."""
    try:
        ev = json.loads(stdin.read().decode('utf-8', 'replace') or '{}')
    except ValueError:
        raise L.UsageError('attention forward mail: stdin is not the new_mail event (JSON)')
    c, done = conf(A), A.store.state['mail']
    for e in list(ev.get('letters') or []) + list(ev.get('unread') or []):
        n = e.get('n')
        if not isinstance(n, int) or str(n) in done:
            continue
        l = A.host.mail_letter(n)
        if l is None:
            continue
        if is_reply(A, l):      # first: queued at once, butler or not; the letter is read when the notice is shown
            done[str(n)] = letter_item(A, n, l, False, notice=True)['id']
        elif c['butler'] and l.get('from') == c['butler'] and l.get('topic') == NOTE_TOPIC:
            done[str(n)] = note(A, n, l, c)
        elif c['butler'] and running(c['butler']) and l.get('from') != c['butler']:
            done[str(n)] = 'held'
            A.store.state['held'][str(n)] = ts()
            A.store.ledger('held', n=n, **{'from': l.get('from')})
        else:
            done[str(n)] = letter_item(A, n, l, bool(c['butler']) and l.get('from') != c['butler'])['id']
    A.store.save_state()
    A.changed()
    return 0


def talk(A, stdin, out):
    """forward talk: the parked event on stdin; the round becomes one ask, answered later by "attention answer"."""
    try:
        ev = json.loads(stdin.read().decode('utf-8', 'replace') or '{}')
    except ValueError:
        raise L.UsageError('attention forward talk: stdin is not the parked event (JSON)')
    ids = (ev.get('ids') or []) if isinstance(ev, dict) else None
    if not isinstance(ids, list) or not all(humandesk.is_id(i) for i in ids):      # before they reach any path: the desk's files are named by them
        raise L.UsageError(f'attention forward talk: stdin must be a JSON object, its "ids" a list, each {humandesk.ID_RULE}; nothing taken')
    if ids:
        take_round(A, ids)
    return 0


def round_doc(rnd):
    text = '\n'.join(str(r.get('text') or '') for r in rnd).strip() or '(nothing was said)'
    first = text.split('\n')[0]
    return {'title': first[:60], **({'text': text} if text != first[:60] else {})}


def talk_items(A):
    """The items of spoken rounds that are open or answered, the open ones first."""
    got = [it for it in A.store.all() if (it.get('src') or {}).get('kind') == 'talk' and it['state'] in OPEN + ('answered',)]
    return sorted(got, key=lambda it: it['state'] not in OPEN)


def covered(its):
    return {i for it in its for i in it['src']['ids']}


def extend_round(A, it, ids):
    """A round that has new messages beside those of open item it: the item holds them all and is queued again."""
    for k in ('fit', 'rules', 'untranslated', 'unscreened', 'copy', 'hold', 'tr_chars', 'proxy', 'reported', 'later'):
        it.pop(k, None)
    it['src']['ids'] = list(dict.fromkeys(it['src']['ids'] + ids))
    it.update(judged(A, round_doc(A.host.talk_round(ids)), it['type'], it['kind']), state='queued', shown=None)
    A.store.put(it)
    A.store.ledger('extended', id=it['id'], ids=ids)


def new_round(A, ids):
    rnd = A.host.talk_round(ids)
    frm = next((r['from'] for r in rnd if isinstance(r.get('from'), str) and r['from'].startswith('/')), 'unknown')
    return make(A, 'ask', 'open', frm, round_doc(rnd), {'kind': 'talk', 'ids': ids})


def take_round(A, ids):
    """One round, one item, for a parked event and the import alike."""
    key = '+'.join(ids)
    if key in A.store.state['talk']:      # known: a late "parked" must not reopen an item; the sweep looks (redeliver)
        return
    its = talk_items(A)
    shared = next((it for it in its if set(it['src']['ids']) & set(ids)), None)
    fresh = not set(ids) <= covered(its)
    changed = True
    if not fresh:
        it, changed = shared, False
    elif shared and shared['state'] in OPEN:
        it = shared
        extend_round(A, it, ids)
    else:
        it = new_round(A, ids)
    A.store.state['talk'][key] = it['id']
    A.store.save_state()
    if changed:
        if it.get('untranslated'):      # not in the user's language: the butler gets a copy to translate, and it waits for that
            A.copy_to_butler(it)
        A.changed()


def bring_in(A):
    """Once: the rounds parked on the desk before attention was there to hear of them."""
    for ids in A.host.talk_rounds():
        try:
            if any(humandesk.on_desk(A.host.desk, i) for i in ids):
                take_round(A, ids)
        except Exception as e:      # one broken round must not keep the others out
            A.log(f'round {"+".join(ids)} was not brought in ({type(e).__name__}: {e})')
    A.store.state['talk_in'] = ts()


def outside(A):
    """The rounds parked now with a message that no open or answered item has."""
    have = covered(talk_items(A))
    return [ids for ids in A.host.talk_rounds() if not set(ids) <= have]


def outside_line(rounds):
    return f'outside the queue: {len(rounds)} spoken rounds: {" ".join("+".join(r) for r in rounds)}\n' if rounds else ''


def note_outside(A):
    """The ledger names a round that stayed outside, once."""
    now_out = {'+'.join(ids): ids for ids in outside(A)}
    A.outside_since = {k: A.outside_since.get(k, now()) for k in now_out}
    for k, ids in now_out.items():
        if k not in A.outside_said and now() - A.outside_since[k] >= OUTSIDE_AFTER:
            A.outside_said.add(k)
            A.store.ledger('outside', ids=ids)


def copy_to_butler(A, it, hold=True):
    """An ask taken in is copied to the butler (a letter, topic attention-in) so it can mark it or answer a plain fact;
    an urgent one does not wait for it. Not copied: no butler named, it is not running, or this asker had its share
    of copies this hour."""
    c = conf(A)
    if not c['butler'] or not running(c['butler']):
        return
    w, t = queue.who(it), now()
    if w == c['butler']:      # the butler's own question: it needs no look of its own
        return
    log = [x for x in A.store.state['copies'] if x[0] > t - 3600]
    if sum(1 for x in log if x[1] == w) >= c['per_hour']:
        A.store.ledger('nocopy', id=it['id'], why='rate', **{'from': w})
        return
    d = it['doc']
    body = '\n'.join([d.get('text', '')] + [f'{o["key"]} {o["text"]} -> {o["then"]}' for o in d.get('options') or ()]
                     + ([f'recommend {d["recommend"]}: {d.get("why", "")}'] if d.get('recommend') else [])
                     + [f'step: {s}' for s in d.get('steps') or ()]).strip()
    n, why = A.host.mail_send(to=c['butler'], title=f'{it["id"]} {it.get("kind")} {d.get("title", "")}',
                              text=body, topic=COPY_TOPIC,
                              extra={'orig': {'n': it['id'], 'from': w, 'kind': it.get('kind'),
                                              'level': it.get('level'), 'way': (it.get('src') or {}).get('kind', 'ask')}})
    if n is None or n == UNSURE:      # unsure: no number to wait on either
        A.log(f'{it["id"]}: not copied to the butler ({L.one_line(why or "", 200)})')
        return
    A.store.state['copies'] = log + [[t, w]]
    A.store.save_state()
    it['copy'] = n
    if hold and it.get('level') != 'high':
        it['hold'] = ts(t + c['wait'])
    A.store.put(it)


def redeliver(A, it):
    """An answered item whose round is parked again: the node ended before the round ran with the answer. The stored words
    go once more; with none, when that fails or it is parked yet again, the item is back in the queue."""
    ids, text = it['src']['ids'], (it.get('answer') or {}).get('text')
    A.host.talk_forget(ids)      # the answer still on the desk would refuse the next one
    if text and not it.get('redelivered'):
        it['redelivered'] = True
        A.store.put(it)      # first: whatever happens now, it is tried once
        if A.host.talk_answer(ids, text)[0] == 0:
            A.store.ledger('redelivered', id=it['id'])
            return
    it.update(state='queued', shown=None)
    for k in ('ended', 'answer', 'redelivered'):
        it.pop(k, None)
    A.store.put(it)
    A.store.ledger('requeued', id=it['id'])
    A.changed()


def sweep(A):
    """What time brings: letters and asks the butler did not look at in time come in marked unscreened; a letter whose
    copy it read without writing a note stays out; a round the agent has an outcome for ends its item; a letter read in the mailbox
    marks its item shown."""
    c, t, unread = conf(A), now(), False
    for n, at in list(A.store.state['held'].items()):
        late = t - (parse_ts(at) or 0) >= c['wait']
        if c['butler'] and running(c['butler']) and not late:
            continue
        unread = unread_at(A, c['butler']) if unread is False and c['butler'] and running(c['butler']) else unread
        row = copy_row(A, c, 'orig', int(n))
        del A.store.state['held'][n]
        l = A.host.mail_letter(int(n))
        if unread not in (None, False) and row and row.get('copy') is not None and row['copy'] not in unread:
            A.store.state['mail'][n] = 'screened'      # the butler read it and wrote nothing: not for the user
            A.store.ledger('screened', n=int(n))
        elif l is not None:
            A.store.state['mail'][n] = letter_item(A, int(n), l, True)['id']
    for it in A.store.open_items():
        src = it.get('src') or {}
        if it.get('hold') and (parse_ts(it['hold']) or 0) <= t:
            unread = unread_at(A, c['butler']) if unread is False and c['butler'] and running(c['butler']) else unread
            it.update(hold=None, unscreened=True if unread in (None, False) or it.get('copy') in (None, *unread) else None)
            A.store.put(it)
        outcome = A.host.talk_outcome(src['ids']) if src.get('kind') == 'talk' else None
        if outcome == 'cancelled':
            A.end(it, 'dropped', 'the round was cancelled outside attention')
            A.changed()
        elif outcome:
            it.update(state='answered', answer={'at': ts(), 'text': None, 'via': 'desk'}, ended=ts())
            A.store.put(it)
            A.store.ledger('answer', id=it['id'], kind=it.get('kind'), via='desk')
            A.changed()
        if src.get('kind') == 'mail' and it['state'] == 'queued' and not it.get('letter_read') and A.host.mail_read(src['n']):
            it.update(state='shown', shown={'at': ts(), 'via': 'mailbox'})
            if it['type'] == 'notify':      # done; "letter_read" keeps a later "later" from being undone by the next sweep
                it.update(ended=ts(), letter_read=True)
            A.store.put(it)
    for it in [] if A.host.stopping() else A.store.all():      # stopping: its rounds are being put away, not parked for good
        src = it.get('src') or {}
        if src.get('kind') == 'talk' and it['state'] == 'answered':
            live = A.host.talk_live(src['ids'])
            if live and set(live) <= set(src['ids']):      # with a new message it is another round, not the answered one again
                redeliver(A, it)
    if A.host.up() and not A.host.stopping():      # a call can sweep before the start is over: the desk and the parked rounds are not all there
        if 'talk_in' not in A.store.state:
            bring_in(A)
        note_outside(A)
    A.store.save_state()
