# mailgatetell.py: what mail_gate says to the agent: on new_mail, and the summary when the agent turns free.
# The words are mail_notify's ("mail_notify" in aos-spec/agent/mail); each letter goes through the rules (mailgaterules),
# "hold" ones wait while the agent is not free or its context is over the line (mailgatefree).
import json, os, unicodedata

from mailgatefree import context, free, req, say
from mailgaterules import CTX_KEY, decide, load_rules, log


# ---------- the words (the same as builtin/mail_notify) ----------
def short(r):
    """The short name ("mail_notify" in aos-spec/agent/mail): the segment before the first kernel/procs, then the one after each kernel/procs; else the last two."""
    p = [x for x in r.split('/') if x]
    out, i = [], 0
    while i < len(p):
        if p[i] == 'kernel' and i + 1 < len(p) and p[i + 1] == 'procs':
            if not out and i > 0:
                out.append(p[i - 1])
            if i + 2 < len(p):
                out.append(p[i + 2])
            i += 3
        else:
            i += 1
    return '/'.join(out or p[-2:])


def who(f):
    f = ' '.join(str(f if f is not None else '').split())
    return '%s (%s)' % (short(f), f) if f.startswith('/') else f


def flat(s):
    """As mail_notify ("mail_notify" in aos-spec/agent/mail): a control character as a blank, blanks run together."""
    return ' '.join(''.join(' ' if unicodedata.category(c) == 'Cc' else c for c in str(s)).split())


def item(l):
    t = l.get('topic')
    top = ' [%s]' % flat(t) if isinstance(t, str) and flat(t) else ''
    return '#%s from %s%s: %s' % (l.get('n'), who(l.get('from')), top, flat(l.get('title', '')))


def part(xs, more):
    s = '; '.join(item(l) for l in xs[:5])
    return s + (' (and %d more: %s)' % (len(xs) - 5, more) if len(xs) > 5 else '')


def how(agent, xs, reply=True):
    """How to read and reply, as mail_notify says it: in the tools' words when the agent has mail_show and mail_send, else in the commands'."""
    rc, out = req(agent, ['agent', 'tools', 'ls'])
    n = xs[0].get('n') if len(xs) == 1 else '<n>'
    if rc == 0 and {'mail_show', 'mail_send'} <= {x.split('\t')[0] for x in out.splitlines()}:
        return f'Read: call mail_show with n = {n} and keep = true' + (f' (without keep it is gone after reading). Reply: call mail_send with re = {n}.' if reply else '')
    return 'Read: mail show <n>' + (' (gone after reading; add --keep to keep it). Reply: mail send --re <n>.' if reply else '')


def sender(agent, xs):
    """mail_notify's --from: the one sender of all the letters when it is a root, else the agent itself."""
    froms = {str(l.get('from')) for l in xs}
    f = froms.pop() if len(froms) == 1 else None
    return f if isinstance(f, str) and f.startswith('/') and f == ' '.join(f.split()) else agent


# ---------- the events ----------
def ctx_hold(agent, st, xs, cfg, ctx=None):
    """hold_when_context_over: -> the letters of xs to tell now; the hold ones are kept when the context is over the
    line (one line in X's log, when it keeps one, for each new set of letters kept). ctx: the context already looked at,
    if it was."""
    rules, default, limit = cfg
    hold = [l for l in xs if decide(rules, default, l) == 'hold']
    n = None
    if limit and hold:
        n = context(agent) if ctx is None else ctx
    if n is None or n <= limit:
        st['ctxheld'] = []
        return xs
    ns = sorted(l['n'] for l in hold if isinstance(l.get('n'), int))
    if ns != st['ctxheld']:
        log(agent, 'context %d tokens is over %s %d: %d letter(s) held until it is not (%s); "now" letters are told '
                   'all the same' % (n, CTX_KEY, limit, len(ns), ' '.join('#%d' % x for x in ns)))
    st['ctxheld'] = ns
    return [l for l in xs if l not in hold]


def summary(agent, cfg, st, ctx=None):
    """Say one line of the unread letters not dropped and not told yet (not the hold ones while the context is over
    the line); nothing when there is none."""
    rules, default, _ = cfg
    rc, out = req(agent, ['agent', 'mail', 'ls', '--new', '-a', '-j'])
    if rc != 0:
        log(agent, 'mail ls --new failed (exit %d); no summary this time' % rc)
        return
    new = []
    for line in out.splitlines():
        try:
            l = json.loads(line)
        except ValueError:
            continue
        if isinstance(l, dict) and isinstance(l.get('n'), int):
            new.append(l)
    st['told'] &= {l['n'] for l in new}      # read ones are gone from --new: forget them
    xs = [l for l in new if l['n'] not in st['told'] and decide(rules, default, l) != 'drop']
    xs = ctx_hold(agent, st, xs, cfg, ctx)
    if not xs:
        return
    text = '[mail] %d unread: %s. %s' % (len(xs), part(xs, 'mail ls --new'), how(agent, xs, reply=False))
    if say(agent, sender(agent, xs), text) == 0:
        st['told'] |= {l['n'] for l in xs}


def on_new_mail(agent, e, st, screen_open):
    cfg = load_rules(agent, st)
    rules, default, limit = cfg
    ls = [l for l in e.get('letters') or [] if isinstance(l, dict)]
    un = [l for l in e.get('unread') or [] if isinstance(l, dict)]
    st['told'] -= {l.get('n') for l in un}       # at start: what was not read before is told again
    now = free(agent, screen_open)
    tell = []
    for l in ls:
        if l.get('n') in st['told']:
            continue
        d = decide(rules, default, l)
        if d == 'now' or (d == 'hold' and now):
            tell.append(l)
    ctx, kept = None, False
    if limit and any(decide(rules, default, l) == 'hold' for l in tell):
        ctx = context(agent)
        if ctx is not None and ctx > limit:      # the hold ones wait; summary() below logs them
            tell = [l for l in tell if decide(rules, default, l) != 'hold']
            kept = True
    if tell:
        text = '[mail] %d new: %s. %s' % (len(tell), part(tell, 'mail ls --new'), how(agent, tell))
        if say(agent, sender(agent, tell), text) == 0:
            st['told'] |= {l.get('n') for l in tell}
    if kept or (un and (now or any(decide(rules, default, l) == 'now' for l in un))):
        summary(agent, cfg, st, ctx)


def on_idle(agent, e, st, screen_open):
    """status ("to": "idle") and eca_stop: the summary when the agent is free now."""
    if (os.environ.get('AOS_HOOK_EVENT') or e.get('event')) == 'status' and e.get('to') != 'idle':
        return
    if not free(agent, screen_open):
        return
    summary(agent, load_rules(agent, st), st)
