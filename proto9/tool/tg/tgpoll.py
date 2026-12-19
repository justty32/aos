# tgpoll.py: Telegram -> aos: each update from the one chat becomes a letter on the line, an answer to a letter, or a bridge command.
import tgaos as A
import tgbot as T
import tgcmd as TC
import tghold as TH
import tginbox as TI
import tgline as TL

POLL_S = 50             # longest long poll, seconds
GONE = 'no received letter'     # what `mail send --re` says when the letter is no longer in the mailbox


def head(ctx):
    return ctx.head.replace('{user}', ctx.user or '?')


def title_of(text):
    lines = [x for x in text.splitlines() if x.strip()]
    return T.one_line(lines[0] if lines else text, 60) or 'tg'


def on_line(ctx, text):
    """Ordinary text -> one letter from the user on the current line (the butler, or the connected agent with the head)."""
    line = TL.read_line(ctx.st)
    if line['to']:
        to, body = line['to'], head(ctx) + '\n---\n' + text
    elif ctx.butler_up():
        to, body = ctx.butler, text
    else:
        ctx.st.log('text: %d chars refused: no butler' % len(text))
        return ctx.tell(T.w('no_butler'))
    ok, said = A.mail_send(ctx.user, ['--to', to, '--status', 'REQUEST', '--topic', 'tg'], {'title': title_of(text), 'text': body})
    ctx.st.log('text: %d chars to %s: %s' % (len(text), A.short_name(to), 'sent' if ok else said))
    if not ok:
        ctx.tell(T.w('send_failed', why=T.one_line(said, 160)))
    elif line['to'] and not ctx.line_up(line):       # it waits in the mailbox: say so, every time
        ctx.tell(T.w('line_down', name=line['name']))


def answer(ctx, row, text):
    """Telegram's reply to a message that carried a letter -> the answer to that letter's sender; False when it is
    not one (then it is ordinary text on the line)."""
    if row.get('kind') == 'butler':
        n = row.get('orig')
        orig = TI.copy_row(ctx, n) if isinstance(n, int) and ctx.user else None
        if not orig:
            return False
        to, rid, topic = orig.get('from'), None, None
    elif row.get('kind') in ('line', 'raw'):
        n, rid, topic = row.get('n'), row.get('id'), row.get('topic')
        to = row.get('reply_to') if isinstance(row.get('reply_to'), str) else row.get('from')
    else:
        return False
    line = TL.read_line(ctx.st)
    on = bool(line['to']) and to == line['to']
    status, body = ('REQUEST', head(ctx) + '\n---\n' + text) if on else ('DONE', text)
    letter = {'title': title_of(text), 'text': body}
    ok, said = A.mail_send(ctx.user, ['--re', str(n), '--status', status], letter)
    if not ok and GONE in said and isinstance(to, str) and to.startswith('/'):
        ctx.st.log('answer: letter %s no longer there, sending with --to' % n)
        if rid is not None:
            letter['re'] = rid
        letter['topic'] = topic if isinstance(topic, str) and topic else 'tg'
        ok, said = A.mail_send(ctx.user, ['--to', to, '--status', status], letter)
    name = A.short_name(to)
    ctx.st.log('answer: letter %s to %s: %s' % (n, name, 'sent' if ok else said))
    ctx.tell(T.w('replied', name=name) if ok else T.w('reply_failed', name=name, why=T.one_line(said, 160)))
    return True


def handle(ctx, u):
    m = u.get('message')
    if not isinstance(m, dict):
        return
    if str((m.get('chat') or {}).get('id')) != str(ctx.chat):
        ctx.st.log('poll: ignored a message from another chat')
        return
    TH.check_line(ctx)          # a switch made elsewhere is announced before anything typed goes on the new line
    text = m.get('text')
    if not isinstance(text, str) or not text.strip():
        ctx.st.log('poll: not text, answered so')
        return ctx.tell(T.w('text_only'))
    if text.startswith('/'):
        return TC.command(ctx, text)
    rm = m.get('reply_to_message')
    if isinstance(rm, dict):
        rows = [r for r in ctx.sent_rows() if r.get('message_id') == rm.get('message_id')]
        if rows and answer(ctx, rows[-1], text):
            return
    on_line(ctx, text)


def poll_once(ctx, timeout):
    """One getUpdates (long poll up to timeout s) and what came -> how many updates; raises TgError."""
    off = ctx.st.get('offset', 0)
    ups = ctx.bot.call('getUpdates', _http=timeout + 15, offset=off or None, timeout=timeout, allowed_updates=['message'])
    n = 0
    with ctx.busy:                                    # a stop waits for the update in hand, not for the long poll
        for u in ups:
            if ctx.stop.is_set():                     # the rest come again at the next start (offset not moved)
                break
            ctx.st.put('offset', u['update_id'] + 1)     # first: a crash below must not replay the same update for ever
            n += 1
            try:
                handle(ctx, u)
            except Exception as e:
                ctx.st.log('poll: handling update %s failed: %s' % (u.get('update_id'), type(e).__name__))
                if isinstance(u.get('message'), dict) and str(u['message'].get('chat', {}).get('id')) == str(ctx.chat):
                    ctx.tell(T.w('send_failed', why='tg: %s' % type(e).__name__))
    return n
