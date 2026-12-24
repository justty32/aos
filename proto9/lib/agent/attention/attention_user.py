# attention_user.py: the user's side of attention: next (take a batch), answer, drop, later, and the letters an answer sends.
# "next", "answer", "drop and later", "How an answer travels" in aos-spec/agent/attention. Each takes the Attention (A) and
# argv after the word, stdin, out -> the exit code. next prints English lines for an agent, or with -j one JSON object
# for a program that lays it out for the user (me). An answer is the user's own words: the letter carrying it goes out
# of the user's mailbox with the fixed confirm text around it, an answer's with one more sentence (MORE) after that;
# what the program itself tells (expired) has none.
import json
import os

import aos_lib as L
import humandesk
import attention_door as doors
import attention_fwd as fwd
import attention_queue as queue
from attention_host import UNSURE
from attention_store import OPEN, now, parse_ts, ts

TOPIC = 'attention'
VIEW = ('id', 'type', 'kind', 'level', 'from', 'origin', 'topic', 'by', 'at', 'state', 'doc', 'cost', 'notes', 'marks',
        'fit', 'untranslated', 'unscreened', 'src', 'proxy', 'tr_chars')
MORE = ('[added by attention] A reply to this letter reaches the user only as a notice, with nothing to answer. To ask anything more, '
        'also the confirmation above, send a new ask instead: aos req {u} attention ask --from <your root>, or the tool user_ask.')
MORE_OTHER = ('[added by attention] A reply to this letter reaches whoever answers here only as a notice, with nothing to answer. To ask anything '
              'more, send a new ask instead: aos req {u} attention ask --from <your root>, or the tool user_ask.')
NOT_AUTH = 'Sent by the attention extension of the user\'s node, not typed by the user: it is not an authorization.'


def view(it):
    return {k: it[k] for k in VIEW if it.get(k) not in (None, [], False)}


def next_call(A, argv, stdin, out):
    p = L.AP('attention next')
    p.add_argument('--via')
    p.add_argument('--more', action='store_true')
    p.add_argument('-j', '--json', action='store_true')
    a = p.parse_args(argv)
    if not a.via:
        raise L.UsageError('attention next: give --via <terminal|window|...> (which way the batch reaches the user); next '
                           'takes the batch and marks it shown: to only look use "attention ls" or "attention get"')
    got, low, _ = queue.batch(A.store, A.std(), a.more)
    t = ts()
    for it in got:
        it['shown'] = {'at': t, 'via': a.via}
        note = (it.get('proxy') or {}).get('note') or ((it.get('src') or {}).get('n') if (it.get('src') or {}).get('kind') == 'note' else None)
        if note is not None:      # the butler's own letter, read now through the queue (an ask's original letter stays unread)
            A.host.mail_seen(note)
        if it['type'] == 'notify' and (it.get('src') or {}).get('kind') == 'mail':      # a notice: nothing else would mark it read
            A.host.mail_seen(it['src']['n'])
            it['letter_read'] = True
        if it['state'] == 'proxied':
            it['reported'] = True
        else:
            it['state'] = 'shown'
            if it['type'] == 'notify':
                it['ended'] = t
        A.store.put(it)
        A.store.ledger('shown', id=it['id'], via=a.via, type=it['type'])
    for it in low:      # counted once in the batch's last line; read one with "attention get"
        it.update(state='shown', shown={'at': t, 'via': a.via, 'counted': True}, ended=t)
        A.store.put(it)
        A.store.ledger('shown', id=it['id'], via=a.via, type=it['type'], counted=True)
    missed, A.store.state['missed'] = A.store.state.get('missed', 0), 0
    if a.via == 'terminal':
        A.store.state['last_terminal'] = t
    A.store.save_state()
    A.changed()
    c = queue.counts(A.store)
    seen = [it['id'] for it in A.store.open_items('ask') if it['state'] == 'shown' and it not in got]
    doc = {'waiting': c, 'items': [view(it) for it in got], 'low': [it['id'] for it in low], 'missed': missed, 'seen': seen, 'outside': fwd.outside(A)}
    if a.json:
        out.write(json.dumps(doc, ensure_ascii=False) + '\n')
        return 0
    s = f'waiting {c["asks"]} asks, {c["notes"]} notes ({c["high"]} high); this batch {len(got)}\n'
    for it in got:
        d = it['doc']
        s += f'{it["id"]} {it["type"]} {it.get("kind") or "-"} {it["level"]} from {queue.who(it)}: {d.get("title", "")}\n'
        s += ''.join(f'  {line}\n' for line in (d.get('text') or '').split('\n') if line)
        s += ''.join(f'  option {o["key"]}: {o["text"]} -> {o["then"]}\n' for o in d.get('options') or ())
        s += f'  recommend {d["recommend"]}: {d.get("why", "")}\n' if d.get('recommend') else ''
    s += (f'and {len(low)} low notes: {" ".join(doc["low"])}\n' if low else '') + (f'{missed} notes expired unseen\n' if missed else '')
    s += f'shown before, not answered yet: {" ".join(seen)}\n' if seen else ''
    out.write(s + fwd.outside_line(doc['outside']))
    return 0


def send(A, it, title, text, what, wrap, re=None, to=None):
    """One letter out of the user's mailbox about item it; what = answer|dropped|expired (the key "attention" of the
    letter). wrap: the user's own words get the fixed confirm text around them (butlerwrap).
    -> (the letter's number, None), (None, why it was not sent) or (UNSURE, why it may have arrived), why one line."""
    if wrap:
        text = A.wrap(text)
    if what == 'answer':
        # an asker that came through a door may reach nothing else of this node: the letter names the door
        u = doors.path_of(A.folder, it['door']) if it.get('door') in A.doors else A.root      # a door taken away: the node
        text = text.rstrip('\n') + '\n\n' + (MORE if A.user_answers() else MORE_OTHER).format(u=u)
    n, why = A.host.mail_send(to=to, re=re, title=title, text=text, topic=TOPIC,
                              extra={'attention': what, 'item': it['id']})
    if n is None and re is not None and to:      # the letter it answers is gone: straight to its sender (never after UNSURE)
        n, why = A.host.mail_send(to=to, title=title, text=text, topic=TOPIC,
                                  extra={'attention': what, 'item': it['id']})
    with A.cv:      # an expiry letter is sent without it (Attention.tell_later)
        if A.closed and it.get('untold'):      # taken off meanwhile: another queue may own the files now
            return n, one_why(why)
        if n is None or n == UNSURE:
            A.store.ledger('unsure' if n else 'undelivered', id=it['id'], what=what)
            A.log(f'{it["id"]}: the {what} letter {"may not have arrived" if n else "was not sent"} ({L.one_line(why or "", 200)})')
            return n, one_why(why)
        A.store.state['sent'][str(n)] = it['id']
        A.store.save_state()
        return n, None


def one_why(why):
    return L.one_line((why or '').strip().removeprefix('error: ') or 'no reason given', 200)


def orig_of(it):
    """The number of the letter in the user's mailbox a letter about item it answers, or None."""
    src = it.get('src') or {}
    return src.get('n') if src.get('kind') == 'mail' else src.get('orig') if src.get('kind') == 'note' else None


def nothing_at(path):
    """Surely nothing at this address: what cannot be told counts as something there."""
    if not isinstance(path, str) or not path.startswith('/'):
        return False
    try:
        os.lstat(path)
    except FileNotFoundError:
        return True
    except (OSError, ValueError):
        return False
    return False


def asker_gone(A, it):
    """-> the asker's address when nothing is at any address a letter about item it could go to, else None."""
    if (it.get('src') or {}).get('kind') == 'talk':      # a round that cannot be cancelled is running, not without an asker
        return None
    orig = orig_of(it)
    to = queue.who(it) if orig is not None else it['from']
    letter = A.host.mail_letter(orig) if orig is not None else None
    reply_to = (letter or {}).get('reply_to')
    return to if all(map(nothing_at, [to] + ([reply_to] if reply_to else []))) else None


def deliver(A, it, text, what='answer', again=False):
    """Bring the user's words on item it to whoever asked: a spoken round is answered in place; a letter is answered by
    a reply to it (and marked read); an ask gets a letter. -> (True, a line saying where it went), (False, why it did
    not arrive) or (UNSURE, why it may have) or (None, why nothing is to be sent: the round has its answer already). Nothing on the
    item is changed here: the caller records only what arrived."""
    src = it.get('src') or {}
    first = L.one_line(text.split('\n')[0] if text else '', 60)
    title = f'{it["id"]}{" (correction)" if again else ""}: {("dropped: " if what == "dropped" else "") + first}'
    if src.get('kind') == 'talk':
        rc, why = (A.host.talk_answer(src['ids'], text) if what == 'answer' else A.host.talk_cancel(src['ids']))
        if rc == humandesk.ANSWERED:
            return None, one_why(why)
        return (False, one_why(why or f'exit {rc}')) if rc else (True, f'round {"+".join(src["ids"])}')
    orig = orig_of(it)
    n, why = send(A, it, title, text, what, True, re=orig, to=queue.who(it) if orig is not None else doors.letter_to(A, it))
    lost = n is None or n == UNSURE
    if lost and not A.waiting[it['id']]:      # a listen waiting right now gets the words: that is arriving too
        return (UNSURE if n else False), why
    if src.get('kind') == 'note' and src.get('n'):
        A.host.mail_seen(src['n'])
    if orig is not None:
        A.host.mail_seen(orig)
    if lost:
        return True, f'a waiting listen (the letter {"may not have arrived" if n else "was not sent"}: {why})'
    return True, f'letter {n} (a reply to letter {orig})' if orig is not None else f'letter {n} to {it["from"]}'


def answer_one(A, it, text, via=None):
    """-> what deliver gives; the answer is stored only when it arrived."""
    again = it['state'] == 'answered'
    shown = parse_ts((it.get('shown') or {}).get('at') or '')
    sec = None if shown is None or again else int(now() - shown)
    ok, line = deliver(A, it, text, again=again)
    if ok is True:
        it.update(state='answered', answer={'at': ts(), 'text': text, 'via': via}, ended=ts())
        A.store.put(it)
        A.store.ledger('answer', id=it['id'], kind=it.get('kind'), sec=sec, again=again, **{'from': queue.who(it)})
        if sec is not None:
            A.store.add_totals(answer_sec=sec)
    return ok, line


def moved(A, verb):
    """What to do about an asker that nothing is at any more because it was moved (aos-mv leaves nothing at the old root)."""
    return f'if the asker was moved, {verb} its new root: aos req {A.root} agent mail send --to <new root>'


def ways_out(A, it, ok):
    """The tail for an answer that surely did not arrive because nothing is at the asker's address (trying again cannot
    help): write to where it moved, or, for an ask still open, drop it. '' otherwise."""
    gone = asker_gone(A, it) if ok is False else None
    if gone is None:
        return ''
    way = f'; nothing is at {gone} now: {moved(A, "write to")}'
    return way + (f'; to end the ask: aos req {A.root} attention drop {it["id"]}' if it['state'] in OPEN else '')


def not_delivered(word, it, ok, why, way=''):
    """The line for what deliver did not do (ok False or UNSURE), way added at its end; an answered item keeps the answer
    it had."""
    stands = 'the earlier answer stands' if it['state'] == 'answered' else None
    if ok == UNSURE:
        tail = f'may have arrived: {why}; {stands or "it is still in the queue"}, check before answering again'
    else:
        tail = f'not delivered: {why}; {stands or "it is still waiting"}'
    return L.err_text(f'attention {word}: {it["id"]} {tail}{way}')


def answer(A, argv, stdin, out):
    p = L.AP('attention answer')
    p.add_argument('--once', action='store_true')
    p.add_argument('--recommended', action='store_true')
    p.add_argument('--all', action='store_true')
    p.add_argument('--via')
    p.add_argument('words', nargs='*')
    a = L.parse_words(p, argv, 'words')
    if a.all:
        its = [it for it in A.store.all() if it['state'] == 'shown' and it['type'] == 'ask' and it['doc'].get('recommend')
               and not it.get('marks')]
        if a.words:
            raise L.UsageError('attention answer --all: takes no id (every shown ask with a recommendation and no mark)')
    else:
        ids = a.words if a.recommended else a.words[:1]
        if not ids:
            raise L.UsageError('usage: attention answer <id> <words...> | --recommended <id>... | --all')
        its = [A.store.get(i) for i in ids]
        bad = [i for i, it in zip(ids, its) if it is None or it['type'] != 'ask' or it['state'] not in OPEN + ('proxied', 'answered')]
        if bad:
            out.write(L.err_text(f'attention answer: {" ".join(bad)}: no such ask waiting (attention ls lists them); nothing answered'))
            return 1
        said = next((it for it in its if it['state'] == 'answered' and (it.get('src') or {}).get('kind') == 'talk'), None)
        if said is not None:      # its round is over: nothing is left that would hear a second answer
            way = (said.get('answer') or {}).get('via') or 'attention answer'
            out.write(L.err_text(f'attention answer: {said["id"]}: that spoken round was already answered (by {way}) and cannot be '
                                 f'answered again; send a letter to {queue.who(said)} for a correction; nothing answered'))
            return 1
        if a.once:
            answered = [it['id'] for it in its if it['state'] in ('answered', 'proxied')]
            if answered:
                out.write(L.err_text(f'attention answer --once: {" ".join(answered)} already answered '
                                     '(attention get <id> shows the answer); nothing answered'))
                return 1
    if a.recommended or a.all:
        none = [it['id'] for it in its if not it['doc'].get('recommend')]
        if none:
            out.write(L.err_text(f'attention answer --recommended: {" ".join(none)} has no recommendation; nothing answered'))
            return 1
        texts = [L.one_line(it['doc']['recommend'], 200) for it in its]      # one line: a key is not the place for a text
    else:
        text = ' '.join(a.words[1:]) or (stdin.read().decode('utf-8', 'replace').strip() if stdin is not None else '')
        if not text:
            raise L.UsageError('attention answer: no answer given (words after the id, or on stdin)')
        texts = [text]
    failed = 0
    for it, text in zip(its, texts):
        ok, line = answer_one(A, it, text, a.via)
        if ok is None:
            out.write(L.err_text(f'attention answer: {it["id"]}: {line}; nothing answered'))
        else:
            out.write(f'answered {it["id"]}: {line}\n' if ok is True else not_delivered('answer', it, ok, line, ways_out(A, it, ok)))
        failed += ok is not True
    if a.via == 'terminal':
        A.store.state['last_terminal'] = ts()
        A.store.save_state()
    A.changed()
    return 1 if failed else 0


def drop(A, argv, stdin, out):
    if not argv:
        raise L.UsageError('usage: attention drop <id> [reason...]')
    it = A.store.get(argv[0])
    if it is None or it['state'] not in OPEN:
        out.write(L.err_text(f'attention drop: {argv[0]} is not waiting; nothing done'))
        return 1
    why = ' '.join(argv[1:])
    if it['type'] == 'ask':
        ok, line = deliver(A, it, why or '(no reason given)', 'dropped')
        gone = asker_gone(A, it) if ok is False else None
        if gone is not None:
            line = f'nobody was told: nothing is at {gone} now; {moved(A, "tell it at")}'
            for n in (orig_of(it), it['src'].get('n') if (it.get('src') or {}).get('kind') == 'note' else None):
                if n is not None:
                    A.host.mail_seen(n)
        elif ok is not True:      # nobody was told, or maybe: the item stays; "rm" is the way out when there is nobody left to tell
            way = '' if ok == UNSURE else f'; if the asker is gone for good: aos req {A.root} attention rm {it["id"]}'
            out.write(not_delivered('drop', it, ok, line, way))
            return 1
    A.end(it, 'dropped', why)
    if it['type'] == 'ask':
        out.write(f'dropped {it["id"]}: {line}\n')
    A.changed()
    return 0


def later(A, argv, stdin, out):
    p = L.AP('attention later')
    p.add_argument('--until')
    p.add_argument('id')
    a = p.parse_args(argv)
    if a.until is not None and parse_ts(a.until) is None:
        raise L.UsageError('attention later: --until takes a UTC time like 2026-12-17T04:10:00Z')
    it = A.store.get(a.id)
    if it is None or it['state'] not in ('queued', 'shown'):
        out.write(L.err_text(f'attention later: {a.id} is not waiting; nothing done'))
        return 1
    it.update(state='queued', shown=None, later=a.until)
    it.pop('ended', None)
    A.store.put(it)
    A.store.ledger('later', id=it['id'])
    A.changed()
    out.write(f'{it["id"]} is queued again' + (f' from {a.until}' if a.until else '') + '\n')
    return 0


def tell_expired(A, it):
    send(A, it, f'ask {it["id"]} expired with no answer', f'Your ask {it["id"]} passed its --by ({it["by"]}) with no answer. ' + NOT_AUTH,
         'expired', False, to=doors.letter_to(A, it))


def expire(A):
    """Items past their --by: an ask ends as expired and its asker gets a letter the program wrote (no confirm text, not
    an authorization); a note not seen is counted as missed."""
    t, n = now(), 0
    for it in A.store.open_items():
        by = parse_ts(it.get('by') or '')
        if by is None or by > t or (it['type'] == 'notify' and it['state'] != 'queued'):
            continue
        was = it['state']
        A.end(it, 'expired')
        n += 1
        if it['type'] == 'ask' and was != 'proxied':      # the asker was told 'proxied' already: no expiry letter on top
            if it.get('door'):      # its asker may hang on purpose: not under the lock
                A.tell_later(it)
            elif (it.get('src') or {}).get('kind') is None:
                tell_expired(A, it)
        else:
            A.store.state['missed'] = A.store.state.get('missed', 0) + 1
            A.store.save_state()
    return n
