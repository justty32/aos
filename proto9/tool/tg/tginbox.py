# tginbox.py: the user's mailbox -> Telegram: who a letter is from decides how it goes (butler, the line, raw), holding while connected, announcing line changes.
import time

import tgbot as T
import tgline as TL

NOROW_S = 30            # a letter with no row in copies.jsonl after this long (or AOS_TG_WAIT, if shorter) goes raw


class Ctx:
    """One run of tg: the env, the state folder, the bot, who is who."""

    def __init__(self, env, state_dir, bot=None):
        self.env, self.st, self.bot = env, T.State(state_dir), bot
        self.chat = env.get('AOS_TG_CHAT')
        self.user = (env.get('AOS_TG_FROM') or '').rstrip('/') or None
        self.butler = (env.get('AOS_TG_TO') or '').rstrip('/') or None
        self.wait = float(env.get('AOS_TG_WAIT') or 300)
        self.quiet = env.get('AOS_TG_HELD') == 'quiet'
        self.last_err, self.told = None, set()
        T.load_words()                      # both read once: an edit while serve runs changes nothing
        self.head = read_head()

    def line_up(self, line):
        return bool(line['to']) and T.is_running(line['to'])

    def butler_up(self):
        return bool(self.butler) and T.is_running(self.butler)

    def tell(self, text):
        """The program's own words to the chat (〔tg〕…); logged, never raised."""
        try:
            mid = self.bot.say(self.chat, cut(text))
            self.record({'message_id': mid, 'kind': 'tg'})
            return True
        except Exception as e:             # a Telegram error, or the state folder not writable
            self.st.log('tell: %s' % (e if isinstance(e, T.TgError) else type(e).__name__))
            return False

    def record(self, row):
        row = dict(row, at=T.now_ts())
        self.st.append('sent.jsonl', T.json.dumps(row, ensure_ascii=False), T.SENT_MAX)

    def sent_rows(self):
        return self.st.lines('sent.jsonl')


def read_head():
    """letter-head.txt without its # lines; not readable: a short English head of our own."""
    try:
        with open(T.os.path.join(T.HERE, 'letter-head.txt'), encoding='utf-8') as f:
            text = ''.join(x for x in f if not x.startswith('#')).strip()
    except (OSError, UnicodeDecodeError):
        text = ''
    return text or '[tg] The user typed this on a phone, in Telegram. Answer by mail to {user}.'


def held_items(ctx):
    """held.json: the items of the right shape (others logged and left out)."""
    out = []
    for it in ctx.st.get('held.json', []):
        if isinstance(it, dict) and isinstance(it.get('text'), str) and isinstance(it.get('meta'), dict):
            out.append(it)
        else:
            ctx.st.log('inbox: held.json: an item that is not a held letter, left out')
    return out


def load_seen(ctx):
    """seen.json normalized; a file of another shape is as if not there (the next round is a first run)."""
    s = ctx.st.get('seen.json', {})
    if not isinstance(s.get('floor'), int):
        return {}
    num = (int, float)
    return {'floor': s['floor'], 'done': [x for x in s.get('done', []) if isinstance(x, int)] if isinstance(s.get('done'), list) else [],
            'first': {k: v for k, v in s['first'].items() if isinstance(v, num)} if isinstance(s.get('first'), dict) else {},
            'bad': {k: v for k, v in s['bad'].items() if isinstance(v, int)} if isinstance(s.get('bad'), dict) else {}}


def cut(text):
    if len(text) <= T.LIMIT:
        return text
    shown = T.LIMIT - 40
    return text[:shown].rstrip() + '\n' + T.w('cut', total=len(text), shown=shown)


def render(tag, l):
    """A letter as one message: the tag, the title on its own first line (unless the text starts with it), the text."""
    title = T.one_line(l.get('title'), 200)
    text = l.get('text') if isinstance(l.get('text'), str) else ''
    text = text.strip()
    body = text if title and text.startswith(title) else title + ('\n\n' + text if text else '')
    return cut(tag + body)


def tag_of(kind, l, line_name=None):
    if kind == 'butler':
        return T.w('tag_butler')
    if kind == 'line':
        return T.w('tag_agent', name=(line_name or T.short_name(l.get('from'))).split('/')[-1])
    return T.w('tag_raw', name=T.short_name(l.get('from')), status=T.one_line(l.get('status'), 20))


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


def hold(ctx, text, tag, m):
    held = held_items(ctx)
    held.append({'text': text, 'meta': m})
    ctx.st.put('held.json', held)
    ctx.st.log('inbox: letter %s held (%s)' % (m['n'], m['kind']))
    if not ctx.quiet:
        try:
            mid = ctx.bot.say(ctx.chat, cut(T.w('held_line', tag=tag.strip(), title=m['title'])))
            ctx.record(dict(m, message_id=mid, notice=True))
        except T.TgError as e:
            ctx.st.log('inbox: notice for letter %s not sent: %s' % (m['n'], e))
    return 'done'


def flush_held(ctx):
    """On the default line: the held letters, in order; stops at a network error (the rest next round)."""
    held = held_items(ctx)
    while held:
        it = held[0]
        r = send(ctx, it['text'], it['meta'], it)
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


def orig_of(ctx, note):
    """A butler note's original: note "re" -> the copy's row in copies.jsonl -> "orig" (None when not known)."""
    re_ = note.get('re')
    if not isinstance(re_, int) or not ctx.user:
        return None
    for r in reversed(T.State(T.os.path.join(ctx.user, 'agent', 'mail_copy')).lines('copies.jsonl')):
        if r.get('copy') == re_:
            return r.get('orig')
    return None


def copy_row(ctx, n):
    rows = [r for r in T.State(T.os.path.join(ctx.user, 'agent', 'mail_copy')).lines('copies.jsonl') if r.get('orig') == n]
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
            cache['new'] = T.mail_ls(ctx.butler, ['--in', '--new', '-a'])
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
    tag = tag_of(kind, l, line.get('name') if kind == 'line' else None)
    text, m = render(tag, l), meta(l, kind, orig)
    if line['to'] and kind != 'line':
        return hold(ctx, text, tag, m)
    return send(ctx, text, m, seen)


def inbox_round(ctx):
    """One look at the user's mailbox (only `mail ls`); returns how many letters were handled."""
    line = check_line(ctx)
    if line['to'] is None:
        flush_held(ctx)
    try:
        rows = T.mail_ls(ctx.user, ['--in', '-n', '200'])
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
