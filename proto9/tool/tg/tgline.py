# tgline.py: the line: line.json, which agents can be put through and by what name, connect and over, skip.json, and `tg line`.
import argparse
import os
import stat

import tgbot as T

SKIP = os.path.join('agent', 'mail_copy', 'skip.json')


def read_line(st):
    """line.json -> {"to": root or None, "name", "since", "by"}; missing or broken = the default line."""
    d = st.get('line.json', {})
    since = d.get('since') if isinstance(d.get('since'), str) else None
    by = d.get('by') if d.get('by') in ('user', 'butler') else 'user'
    if not isinstance(d.get('to'), str) or not d['to'].startswith('/'):
        return {'to': None, 'name': None, 'since': since, 'by': by}
    name = d.get('name') if isinstance(d.get('name'), str) and d['name'] else T.short_name(d['to'])
    return {'to': d['to'], 'name': name, 'since': since, 'by': by}


def line_key(d):
    return [d.get('to'), d.get('since')]


def _dir(p):
    try:
        return stat.S_ISDIR(os.lstat(p).st_mode)
    except OSError:
        return False


def agents(user):
    """Every agent of user's tree (a folder under some kernel/procs/ with an agent/ folder) but user and what is under
    it -> [(short name, root, running)], sorted. Files only, no request; links are not followed."""
    top = T.tree_root(user)
    if not top:
        return []
    found, todo = [], [top]
    while todo:
        k = todo.pop()
        procs = os.path.join(k, 'kernel', 'procs')
        try:
            ids = sorted(os.listdir(procs))
        except OSError:
            continue
        for i in ids:
            r = os.path.join(procs, i)
            if not _dir(r) or r == user or r.startswith(user + '/'):
                continue
            if _dir(os.path.join(r, 'agent')):
                found.append((T.short_name(r), r, T.is_running(r)))
            todo.append(r)
    return sorted(found)


def resolve(name, cands):
    """name against [(short, root, running)]: the whole short name, else every one whose segments end with name's
    (case-insensitive) -> the list that matches."""
    n = name.strip().strip('/').lower()
    if not n:
        return []
    exact = [c for c in cands if c[0].lower() == n]
    if exact:
        return exact
    want = n.split('/')
    return [c for c in cands if c[0].lower().split('/')[-len(want):] == want]


def connect(st, user, name, by):
    """Put the line through to the agent called name -> (exit code, the English line, the agent's short name or None)."""
    every = agents(user)
    running = [c for c in every if c[2]]
    hit = resolve(name, running) or resolve(name, every)
    if not hit:
        names = ', '.join(c[0] for c in running) or '(none)'
        return 1, 'no agent named "%s"; names: %s' % (T.one_line(name, 80), names), None
    if len(hit) > 1:
        return 1, 'several agents match "%s": %s; say which' % (T.one_line(name, 80), ', '.join(c[0] for c in hit)), None
    short, root, run = hit[0]
    if not run:
        return 1, 'not running: %s (%s)' % (short, root), short
    if read_line(st)['to'] == root:          # already: nothing written, nothing announced again
        return 0, 'connected: %s (%s)' % (short, root), short
    st.put('line.json', {'to': root, 'name': short, 'since': T.now_ts(), 'by': by})
    skip_set(user, root)
    st.log('line: connected to %s by %s' % (short, by))
    return 0, 'connected: %s (%s)' % (short, root), short


def over(st, user, by='user'):
    """Back to the butler -> (exit code, the English line)."""
    if read_line(st)['to'] is None:
        return 0, 'already on the default line'
    st.put('line.json', {'to': None, 'name': None, 'since': T.now_ts(), 'by': by})
    skip_set(user, None)
    st.log('line: back to the butler, by %s' % by)
    return 0, 'back to the butler'


def skip_set(user, root):
    """<user>/agent/mail_copy/skip.json: the connected agent's root (mail_copy does not copy its letters), or none."""
    if not user:
        return
    folder = os.path.join(user, 'agent', 'mail_copy')
    if not _dir(folder):
        return
    st = T.State(folder)
    if root:
        st.put('skip.json', {'from': [root]})
    else:
        st.remove('skip.json')


def describe(d):
    if d['to'] is None:
        return 'butler'
    return '%s\t%s\tsince %s\tby %s' % (d.get('name') or T.short_name(d['to']), d['to'], d.get('since'), d.get('by'))


def user_of(state_dir, given):
    if given:
        return os.path.abspath(given).rstrip('/')
    sd = os.path.abspath(state_dir).rstrip('/')
    return os.path.dirname(sd) if os.path.basename(sd) == 'tg' else None


def state_of(given, env_path):
    """--state, else <AOS_TG_FROM>/tg from the env file when there is one; the env file is not needed."""
    if given:
        return given
    frm = T.read_env(os.path.expanduser(env_path), must=False).get('AOS_TG_FROM')
    if not frm:
        T.die('give --state DIR (no AOS_TG_FROM in %s)' % env_path, 2)
    return os.path.join(frm, 'tg')


def cmd_line(argv, env_path, state=None):
    p = argparse.ArgumentParser(prog='tg line', description='See or set the Telegram line (no env file, token or network needed).')
    p.add_argument('--state', help='the state folder (default <AOS_TG_FROM>/tg)')
    p.add_argument('--user', help="the user's root (default: the parent of a state folder named tg)")
    sub = p.add_subparsers(dest='op', metavar='[names | connect NAME | over]')
    sub.add_parser('names', help='the agents that can be connected, one "short<TAB>root" a line')
    c = sub.add_parser('connect', help='put the line through to NAME')
    c.add_argument('name')
    c.add_argument('--by', choices=('user', 'butler'), default='user')
    sub.add_parser('over', help='back to the butler')
    for s in sub.choices.values():          # the flags after the word too
        s.add_argument('--state', dest='state2', help=argparse.SUPPRESS)
        s.add_argument('--user', dest='user2', help=argparse.SUPPRESS)
    a = p.parse_args(argv)
    st_dir = state_of(getattr(a, 'state2', None) or a.state or state, env_path)
    st = T.State(st_dir)
    user = user_of(st_dir, getattr(a, 'user2', None) or a.user)
    if a.op is None:
        T.out(describe(read_line(st)))
        return 0
    if a.op == 'over':
        rc, said = over(st, user)
        T.out(said)
        return rc
    if not user or T.tree_root(user) is None:
        T.die('give --user ROOT (the user\'s root, under some kernel/procs/)', 2)
    if a.op == 'names':
        for short, root, run in agents(user):
            if run:
                T.out('%s\t%s' % (short, root))
        return 0
    name = a.name
    if not name.strip() or '\n' in name or len(name) > 80:
        T.die('a name is one line, 1 to 80 characters', 2)
    rc, said, _ = connect(st, user, name, a.by)
    T.out(said)
    return rc
