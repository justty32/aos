# tghold.py: the line as the user sees it: letters held while connected (held.json), sent in order back on the default line, and each line change announced once.
import tgbot as T
import tgletter as TT
import tgline as TL


def held_items(ctx):
    """held.json: the items of the right shape (others logged and left out)."""
    out = []
    for it in ctx.st.get('held.json', []):
        if isinstance(it, dict) and isinstance(it.get('text'), str) and isinstance(it.get('meta'), dict):
            out.append(it)
        else:
            ctx.st.log('inbox: held.json: an item that is not a held letter, left out')
    return out


def hold(ctx, text, tag, m):
    held = held_items(ctx)
    held.append({'text': text, 'meta': m})
    ctx.st.put('held.json', held)
    ctx.st.log('inbox: letter %s held (%s)' % (m['n'], m['kind']))
    if not ctx.quiet:
        try:
            mid = ctx.bot.say(ctx.chat, T.cut(T.w('held_line', tag=tag.strip(), title=m['title'])))
            ctx.record(dict(m, message_id=mid, notice=True))
        except T.TgError as e:
            ctx.st.log('inbox: notice for letter %s not sent: %s' % (m['n'], e))
    return 'done'


def flush_held(ctx):
    """On the default line: the held letters, in order; stops at a network error (the rest next round)."""
    held = held_items(ctx)
    while held:
        it = held[0]
        r = TT.send(ctx, it['text'], it['meta'], it)
        if r == 'stop':
            break
        if r == 'retry':
            ctx.st.put('held.json', held)
            break
        held.pop(0)
        ctx.st.put('held.json', held)


def check_line(ctx):
    """Announce a line change not announced yet (whoever made it), once, and once that the connected agent stopped
    running: what was said is kept in announced.json ({"line": [to, since], "down": bool})."""
    cur = TL.read_line(ctx.st)
    ann = ctx.st.get('announced.json', {})
    seen_line, down = ann.get('line'), ann.get('down') is True
    if seen_line == TL.line_key(cur) or (seen_line is None and cur['to'] is None):
        if seen_line is None:
            ctx.st.put('announced.json', {'line': TL.line_key(cur), 'down': False})
        if cur['to'] and ctx.line_up(cur) == down:          # stopped (say it once) or running again (forget it)
            ctx.st.put('announced.json', {'line': TL.line_key(cur), 'down': not down})
            if not down:
                ctx.st.log('line: %s is not running' % cur['name'])
                ctx.tell(T.w('line_stopped', name=cur['name']))
        return cur
    if cur['to']:
        by = T.w('by_butler') if cur.get('by') == 'butler' else T.w('by_user')
        said = T.w('connected', name=cur['name'], by=by)
        if not ctx.line_up(cur):
            said += '\n' + T.w('line_stopped', name=cur['name'])
    else:
        n = len(held_items(ctx))
        said = T.w('over_held', n=n) if n else T.w('over')
    # first: announced at most once, even if the send fails
    ctx.st.put('announced.json', {'line': TL.line_key(cur), 'down': bool(cur['to']) and not ctx.line_up(cur)})
    ctx.tell(said)
    if cur['to'] is None:
        flush_held(ctx)
    return cur
