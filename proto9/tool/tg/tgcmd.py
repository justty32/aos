# tgcmd.py: the bridge commands typed in Telegram (/connect /over /who /list /help): one table, a handler each; no letter, no model.
import calendar
import os
import stat
import threading
import time

import tgaos as A
import tgbot as T
import tghold as TH
import tgline as TL

LIST_MAX = 50           # entries shown by /list before "… N more"
LIST_S = 5              # seconds /list waits for the mount (FUSE may hang)


def names_text(ctx):
    names = [c[0] for c in TL.agents(ctx.user) if c[2]] if ctx.user else []
    return ', '.join(names) or T.w('names_none')


def c_connect(ctx, arg):
    if not arg:
        return ctx.tell(T.w('connect_usage'))
    if not ctx.user:
        return ctx.tell(T.w('send_failed', why='AOS_TG_FROM not set'))
    cur = TL.read_line(ctx.st)
    rc, said, short = TL.connect(ctx.st, ctx.user, arg, 'user')
    ctx.st.log('command: /connect: %s' % said)
    if rc == 0:
        if cur['to'] and TL.read_line(ctx.st)['to'] == cur['to']:
            return ctx.tell(T.w('connect_same', name=short))
        return TH.check_line(ctx)       # announces it (once) and remembers that it did
    if said.startswith('not running'):
        return ctx.tell(T.w('connect_not_running', name=short))
    if said.startswith('several'):
        hit = TL.resolve(arg, [c for c in TL.agents(ctx.user) if c[2]])
        return ctx.tell(T.w('connect_many', name=T.one_line(arg, 80), names=', '.join(c[0] for c in hit)))
    return ctx.tell(T.w('connect_none', name=T.one_line(arg, 80), names=names_text(ctx)))


def c_over(ctx, arg):
    rc, said = TL.over(ctx.st, ctx.user)
    ctx.st.log('command: /over: %s' % said)
    if said.startswith('already'):
        return ctx.tell(T.w('over_already'))
    return TH.check_line(ctx)           # announces, then sends the held letters in order


def local(ts):
    """2026-12-19T04:19:39Z -> 12-19 12:19 (this machine's time zone); as it is when not that shape."""
    try:
        return time.strftime('%m-%d %H:%M', time.localtime(calendar.timegm(time.strptime(ts, '%Y-%m-%dT%H:%M:%SZ'))))
    except (TypeError, ValueError):
        return str(ts)


def c_who(ctx, arg):
    cur = TL.read_line(ctx.st)
    if cur['to'] is None:
        head = T.w('who_default')
    else:
        by = T.w('by_butler') if cur.get('by') == 'butler' else T.w('by_user')
        if cur['since']:
            head = T.w('who_line', name=cur['name'], since=local(cur['since']), by=by)
        else:
            head = T.w('who_line_nosince', name=cur['name'], by=by)
        if not ctx.line_up(cur):
            head += T.w('who_down')
    lines = [head, T.w('who_names', names=names_text(ctx))]
    n = len(TH.held_items(ctx))
    if n:
        lines.append(T.w('who_held', n=n))
    return ctx.tell('\n'.join(lines))


def c_help(ctx, arg, first=None):
    lines = ([first] if first else []) + [T.w('help_head')]
    lines += [T.w('help_line', cmd='/' + c[0], hint=T.w(c[1]) if c[1] else '', text=T.w(c[2])) for c in COMMANDS]
    return ctx.tell('\n'.join(lines))


def c_start(ctx, arg):
    return None


def list_path(mnt, arg):
    """The folder /list looks in -> (path, shown name, None) or (None, None, why). Never through a link."""
    arg = (arg or '').strip()
    if arg.startswith('/') or arg.startswith('~'):
        return None, None, T.w('list_abs')
    segs = [s for s in arg.split('/') if s not in ('', '.')]
    if '..' in segs:
        return None, None, T.w('list_dotdot')
    p = mnt
    for s in segs:
        p = os.path.join(p, s)
        try:
            m = os.lstat(p).st_mode
        except OSError:
            return None, None, T.w('list_missing', name=s)
        if stat.S_ISLNK(m) or s == '@real':
            return None, None, T.w('list_link', name=s)
        if not stat.S_ISDIR(m):
            return None, None, T.w('list_notdir', name=s)
    real, top = os.path.realpath(p), os.path.realpath(mnt)
    if real != top and not real.startswith(top.rstrip('/') + '/'):
        return None, None, T.w('list_out')
    return p, '/'.join(segs), None


def entry(folder, name):
    """One line for an entry: folders end with /, a proc folder (it has a state or @state file) with its state's first
    word, a link as "name -> where" (not followed)."""
    p = os.path.join(folder, name)
    try:
        m = os.lstat(p).st_mode
    except OSError:
        return name + ' ?'
    if stat.S_ISLNK(m):
        try:
            return '%s -> %s' % (name, os.readlink(p))
        except OSError:
            return name + ' -> ?'
    if stat.S_ISDIR(m) and name != '@real':
        for f in ('state', '@state'):
            word = A.first_line(os.path.join(p, f))
            if word is not None:
                return '%s/  %s' % (name, word or '?')
        return name + '/'
    if stat.S_ISFIFO(m):
        return name + '|'
    if stat.S_ISSOCK(m):
        return name + '='
    return name


def look(mnt, arg):
    """Everything /list does on the mount (run in a thread: FUSE may hang) -> the message."""
    if not os.path.isdir(mnt):
        return T.w('list_nomnt', path=mnt)
    p, shown, why = list_path(mnt, arg)
    if why:
        return T.w('list_bad', why=why)
    try:
        names = sorted(n for n in os.listdir(p) if not n.startswith('.'))      # .sock in every folder: not shown
        lines = [entry(p, n) for n in names[:LIST_MAX]]
    except OSError as e:
        return T.w('list_error', path=shown, why=e.strerror or type(e).__name__)
    out = [T.w('list_head', path=shown)] + (lines or [T.w('list_empty')])
    if len(names) > LIST_MAX:
        out.append(T.w('list_more', n=len(names) - LIST_MAX))
    return '\n'.join(out)


def c_list(ctx, arg):
    mnt, box = os.path.expanduser(ctx.env.get('AOS_TG_MNT') or '~/aos/mnt'), {}

    def run():
        try:
            box['r'] = look(mnt, arg)
        except Exception as e:
            box['r'] = T.w('list_error', path=T.one_line(arg, 80), why=type(e).__name__)

    t = threading.Thread(target=run, daemon=True)       # a hung FUSE call leaves only this thread behind
    t.start()
    t.join(LIST_S)
    if t.is_alive():
        ctx.st.log('command: /list: no answer in %d s' % LIST_S)
        return ctx.tell(T.w('list_slow', path=T.one_line(arg, 80), s=LIST_S))
    return ctx.tell(box['r'])


# The bridge commands: (name, the words key of its argument hint or None, the words key of its help line, handler).
# A new command is one more row here.
COMMANDS = [
    ('connect', 'hint_connect', 'h_connect', c_connect),
    ('over', None, 'h_over', c_over),
    ('who', None, 'h_who', c_who),
    ('list', 'hint_list', 'h_list', c_list),
    ('help', None, 'h_help', c_help),
]
QUIET = {'start': c_start}      # taken, not listed in /help


def command(ctx, text):
    """Text starting with / -> handled here (a command or the help); /word@bot is taken as /word."""
    word, _, arg = text.strip().partition(' ')
    name = word[1:].split('@', 1)[0].lower()
    arg = arg.strip()
    for c in COMMANDS:
        if c[0] == name:
            ctx.st.log('command: /%s' % name)
            return c[3](ctx, arg)
    if name in QUIET:
        return QUIET[name](ctx, arg)
    ctx.st.log('command: unknown /%s' % T.one_line(name, 30))
    return c_help(ctx, '', T.w('unknown', cmd='/' + T.one_line(name, 30)))
