# tgletter.py: one letter as one Telegram message: its tag (【管家】, 【opus】, 〔未經管家〕), its text, the row kept in sent.jsonl, sending it.
import tgaos as A
import tgbot as T


def render(tag, l):
    """A letter as one message: the tag, the title on its own first line (unless the text starts with it), the text."""
    title = T.one_line(l.get('title'), 200)
    text = l.get('text') if isinstance(l.get('text'), str) else ''
    text = text.strip()
    body = text if title and text.startswith(title) else title + ('\n\n' + text if text else '')
    return T.cut(tag + body)


def tag_of(kind, l, line_name=None):
    if kind == 'butler':
        return T.w('tag_butler')
    if kind == 'line':
        return T.w('tag_agent', name=(line_name or A.short_name(l.get('from'))).split('/')[-1])
    return T.w('tag_raw', name=A.short_name(l.get('from')), status=T.one_line(l.get('status'), 20))


def meta(l, kind, orig):
    return {'n': l['n'], 'id': l.get('id'), 'kind': kind, 'from': l.get('from'), 'reply_to': l.get('reply_to'),
            'title': T.one_line(l.get('title'), 200), 'topic': l.get('topic'), 'orig': orig}


def send(ctx, text, m, seen):
    """One letter's message -> 'done' (sent, or given up), 'retry' (refused, try again next round), 'stop' (network)."""
    try:
        mid = ctx.bot.say(ctx.chat, text)
    except T.TgError as e:
        ctx.st.log('inbox: letter %s not sent: %s' % (m.get('n'), e))
        if e.http != 400:
            return 'stop'
        bad = seen.get('bad')
        if not isinstance(bad, dict):
            bad = seen['bad'] = {}
        k = str(m.get('n'))
        bad[k] = (bad.get(k) if isinstance(bad.get(k), int) else 0) + 1
        if bad[k] < 3:
            return 'retry'
        ctx.st.log('inbox: letter %s given up after 3 refusals' % m.get('n'))
        return 'done'
    ctx.record(dict(m, message_id=mid))
    ctx.st.log('inbox: letter %s sent as %s' % (m.get('n'), m.get('kind')))
    return 'done'
