# tginbox.py: the user's mailbox -> Telegram: who a letter is from decides how it goes (butler, the line, raw), held while connected.
import os
import time

import tgaos as A
import tgbot as T
import tghold as TH
import tgletter as TT
import tgstate as S

NOROW_S = 30            # a letter with no row in copies.jsonl after this long (or AOS_TG_WAIT, if shorter) goes raw


def load_seen(ctx):
    """seen.json normalized; a file of another shape is as if not there (the next round is a first run)."""
    s = ctx.st.get('seen.json', {})
    if not isinstance(s.get('floor'), int):
        return {}
    num = (int, float)
    return {'floor': s['floor'], 'done': [x for x in s.get('done', []) if isinstance(x, int)] if isinstance(s.get('done'), list) else [],
            'first': {k: v for k, v in s['first'].items() if isinstance(v, num)} if isinstance(s.get('first'), dict) else {},
            'bad': {k: v for k, v in s['bad'].items() if isinstance(v, int)} if isinstance(s.get('bad'), dict) else {}}


def orig_of(ctx, note):
    """A butler note's original: note "re" -> the copy's row in copies.jsonl -> "orig" (None when not known)."""
    re_ = note.get('re')
    if not isinstance(re_, int) or not ctx.user:
        return None
    for r in reversed(S.State(os.path.join(ctx.user, 'agent', 'mail_copy')).lines('copies.jsonl')):
        if r.get('copy') == re_:
            return r.get('orig')
    return None


def copy_row(ctx, n):
    rows = [r for r in S.State(os.path.join(ctx.user, 'agent', 'mail_copy')).lines('copies.jsonl') if r.get('orig') == n]
    return rows[-1] if rows else None


def route(ctx, l, line, seen, cache):
    """One new letter -> 'done', 'retry', 'stop' or 'wait' (not yet: the butler may still look at it)."""
    frm, n = l.get('from'), l['n']
    if frm == ctx.user:
        return 'done'
    if ctx.butler and frm == ctx.butler:
        orig = orig_of(ctx, l)
        if orig is not None and any(r.get('n') == orig and r.get('kind') == 'line' for r in ctx.sent_rows()):
            ctx.st.log('inbox: butler note %s dropped: its original %s went on the line' % (n, orig))
            return 'done'
        return deliver(ctx, l, 'butler', line, orig, seen)
    if line['to'] and frm == line['to']:
        return deliver(ctx, l, 'line', line, None, seen)
    waited = time.time() - seen.setdefault('first', {}).setdefault(str(n), time.time())
    if not ctx.butler_up():
        return deliver(ctx, l, 'raw', line, None, seen)
    row = copy_row(ctx, n)
    if row is None:
        return deliver(ctx, l, 'raw', line, None, seen) if waited >= min(NOROW_S, ctx.wait) else 'wait'
    if row.get('copy') is None:
        return deliver(ctx, l, 'raw', line, None, seen)
    if 'new' not in cache:
        try:
            cache['new'] = A.mail_ls(ctx.butler, ['--in', '--new', '-a'])
        except T.TgError as e:
            ctx.st.log('inbox: %s' % e)
            cache['new'] = None
    if cache['new'] is None:
        return 'wait' if ctx.butler_up() else deliver(ctx, l, 'raw', line, None, seen)
    if not any(r.get('id') == row['copy'] and r.get('from') == ctx.user for r in cache['new']):
        ctx.st.log('inbox: letter %s: the butler has read its copy %s; not sent raw' % (n, row['copy']))
        return 'done'
    return deliver(ctx, l, 'raw', line, None, seen) if waited >= ctx.wait else 'wait'


def deliver(ctx, l, kind, line, orig, seen):
    tag = TT.tag_of(kind, l, line.get('name') if kind == 'line' else None)
    text, m = TT.render(tag, l), TT.meta(l, kind, orig)
    if line['to'] and kind != 'line':
        return TH.hold(ctx, text, tag, m)
    return TT.send(ctx, text, m, seen)


def inbox_round(ctx):
    """One look at the user's mailbox (only `mail ls`); returns how many letters were handled."""
    line = TH.check_line(ctx)
    if line['to'] is None:
        TH.flush_held(ctx)
    try:
        rows = A.mail_ls(ctx.user, ['--in', '-n', '200'])
    except T.TgError as e:
        if str(e) != ctx.last_err:          # once per kind of failure, not every round
            ctx.st.log('inbox: %s' % e)
        ctx.last_err = str(e)
        return 0
    ctx.last_err = None
    seen = load_seen(ctx)
    if 'floor' not in seen:
        top = max([r['n'] for r in rows] or [0])
        ctx.st.put('seen.json', {'floor': top, 'done': [], 'first': {}, 'bad': {}})
        ctx.st.log('inbox: first run, letters up to %d taken as handled' % top)
        return 0
    done, cache, count = set(seen.get('done', [])), {}, 0
    for l in sorted(rows, key=lambda r: r['n']):
        n = l['n']
        if n <= seen['floor'] or n in done:
            continue
        r = route(ctx, l, line, seen, cache)
        if r == 'stop':
            break
        if r == 'done':
            done.add(n)
            count += 1
            seen['first'].pop(str(n), None)
            seen['bad'].pop(str(n), None)
            seen['done'] = sorted(done)
            ctx.st.put('seen.json', seen)
    todo = [l['n'] for l in rows if l['n'] > seen['floor'] and l['n'] not in done]
    floor = (min(todo) - 1) if todo else max([seen['floor']] + [l['n'] for l in rows])
    seen['floor'] = max(seen['floor'], floor)
    seen['done'] = sorted(x for x in done if x > seen['floor'])
    ctx.st.put('seen.json', seen)
    return count
