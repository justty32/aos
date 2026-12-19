# tgcli.py: tg's one-shot commands: me, setup, send, and `tg line` (see or set the line by its files).
import argparse
import os
import sys
import time

import tgaos as A
import tgbot as T
import tgctx as TX
import tgline as TL
import tgpoll as TP
import tgstate as S


def state_dir(a, env):
    """--state, else the user's default (tgstate.default_dir of AOS_TG_FROM); None when neither."""
    if a.state:
        return a.state
    return S.default_dir(env['AOS_TG_FROM'].rstrip('/')) if env.get('AOS_TG_FROM') else None


def cmd_me(a, env):
    r = T.bot_from(env).call('getMe')
    T.out('bot: %s (@%s)' % (r.get('first_name'), r.get('username')))
    T.out('chat: %s' % ('set' if env.get('AOS_TG_CHAT') else 'not set yet (run: tg setup, then press Start in the bot)'))
    return 0


def cmd_setup(a, env):
    if env.get('AOS_TG_CHAT'):
        T.die('AOS_TG_CHAT is already in %s; take that line out first to set up again' % a.env, 2)
    bot, sd = T.bot_from(env), state_dir(a, env)
    st = S.State(sd) if sd else None
    off = st.get('offset', 0) if st else 0
    end = time.time() + a.wait
    T.out('waiting up to %d s for /start in the bot ...' % a.wait)
    while time.time() < end:
        ups = bot.call('getUpdates', _http=TP.POLL_S + 15, offset=off or None,
                       timeout=min(TP.POLL_S, max(1, int(end - time.time()))))
        for u in ups:
            off = u['update_id'] + 1
            if st:
                st.put('offset', off)
            m = u.get('message') or {}
            chat = m.get('chat') or {}
            if chat.get('type') == 'private' and (m.get('text') or '').startswith('/start'):
                with open(a.env, 'rb') as f:        # a file not ending in a newline: one first, the token line stays whole
                    data = f.read()
                nl = b'\n' if data and not data.endswith(b'\n') else b''
                with open(a.env, 'ab') as f:
                    f.write(nl + b'AOS_TG_CHAT=%d\n' % int(chat['id']))
                T.out('chat set: %s' % ' '.join(x for x in (chat.get('first_name'), chat.get('last_name')) if x))
                bot.say(chat['id'], T.w('setup_ok'))
                if st:
                    st.log('setup: chat set')
                return 0
    T.die('nobody sent /start in time')


def cmd_send(a, env):
    chat = env.get('AOS_TG_CHAT') or T.die('AOS_TG_CHAT not set (run: tg setup)', 2)
    body = sys.stdin.read().strip()
    text = (a.title.strip() + '\n\n' + body) if a.title else body
    if not text:
        T.die('nothing to send (the text comes on stdin)', 2)
    if len(text) > T.LIMIT and not a.long:
        T.die('the message is %d characters, over %d; make it shorter (or --long)' % (len(text), T.LIMIT), 2)
    if len(text) > T.TG_HARD:
        T.die("the message is %d characters, over Telegram's %d" % (len(text), T.TG_HARD), 2)
    mid = T.bot_from(env).say(chat, text)
    sd = state_dir(a, env)
    if sd:
        ctx = TX.Ctx(env, sd)
        ctx.record({'message_id': mid, 'kind': 'send'})
        ctx.st.log('send: %d chars' % len(text))
    T.out('sent (%d characters)' % len(text))
    return 0


def line_args(argv):
    p = argparse.ArgumentParser(prog='tg line', description='See or set the Telegram line (no env file, token or network needed).')
    p.add_argument('--state', help='the state folder (default: <user>/kernel/procs/tg/tg)')
    p.add_argument('--user', help="the user's root (default: the one of a state folder named tg, else AOS_TG_FROM)")
    sub = p.add_subparsers(dest='op', metavar='[names | connect NAME | over]')
    sub.add_parser('names', help='the agents that can be connected, one "short<TAB>root" a line')
    c = sub.add_parser('connect', help='put the line through to NAME')
    c.add_argument('name')
    c.add_argument('--by', choices=('user', 'butler'), default='user')
    sub.add_parser('over', help='back to the butler')
    for s in sub.choices.values():          # the flags after the word too
        s.add_argument('--state', dest='state2', help=argparse.SUPPRESS)
        s.add_argument('--user', dest='user2', help=argparse.SUPPRESS)
    return p.parse_args(argv)


def cmd_line(argv, env_path, state=None):
    """`tg line ...`: --state, else the default of --user, else of AOS_TG_FROM in the env file (which need not exist)."""
    a = line_args(argv)
    given = getattr(a, 'user2', None) or a.user
    st_dir = getattr(a, 'state2', None) or a.state or state
    if not st_dir:
        frm = given or T.read_env(os.path.expanduser(env_path), must=False).get('AOS_TG_FROM')
        if not frm:
            T.die('give --state DIR or --user ROOT (no AOS_TG_FROM in %s)' % env_path, 2)
        st_dir = S.default_dir(os.path.abspath(frm).rstrip('/'))
    st = S.State(st_dir)
    user = os.path.abspath(given).rstrip('/') if given else S.user_of(st_dir)
    if a.op is None:
        T.out(TL.describe(TL.read_line(st)))
        return 0
    if a.op == 'over':
        rc, said = TL.over(st, user)
        T.out(said)
        return rc
    if not user or A.tree_root(user) is None:
        T.die('give --user ROOT (the user\'s root, under some kernel/procs/)', 2)
    if a.op == 'names':
        sys.stdout.write(TL.names_text(user))
        return 0
    if not a.name.strip() or '\n' in a.name or len(a.name) > 80:
        T.die('a name is one line, 1 to 80 characters', 2)
    rc, said, _ = TL.connect(st, user, a.name, a.by)
    T.out(said)
    return rc
