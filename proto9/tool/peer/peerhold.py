# peerhold.py: the hold on a port's sending (N/peer/hold.json): placing it, releasing it, and what a sync sees of it.
""""hold" and "go" in aos-spec/other/peer. hold.json:

  {"chain_at": "<when the first hold since a ship last sailed was placed>",
   "hold": {"by": "<who>", "at": "<when>", "until": "<when it ends by itself>" or null, "why": "<words>"} or null}

A hold ends at "until", and never later than chain_at + hold_max: that limit is counted from the first hold and starts
over only when a ship sails (sailed()). hold and go do not take the sync's lock; they replace this one small file, and
a sync reads it just before it loads.
place() and release() return (exit code, [lines to print], report or None); the report is (title, text) for the
window."""
import datetime
import os
import re

import peerconf
import peerfile

OK, REFUSED = 0, 1
UNITS = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
SPAN_RE = re.compile(r'([1-9][0-9]{0,8})([smhd]?)')
WHY_MAX = 300      # characters of the reason kept
SHELL = 'a shell'  # who placed it when the caller has no AOS_AGENT_SELF (a person or a script at a shell)


def span(word):
    """'30m' -> 1800; None when word is not a whole number with an optional unit s, m, h, d."""
    m = SPAN_RE.fullmatch(word)
    return int(m.group(1)) * UNITS[m.group(2) or 's'] if m else None


def caller(conf, env):
    """-> (who the caller is, True when it is the port's own agent). The caller is the agent named by AOS_AGENT_SELF,
    as "Calling a tool" in aos-spec/agent gives it to what an agent runs; nobody vouches for it."""
    who = env.get('AOS_AGENT_SELF', '')
    if not who:
        return SHELL, False
    try:
        same = os.path.realpath(who) == os.path.realpath(conf.node)
    except OSError:
        same = False
    return who, same


def _read(conf):
    d = peerfile.read_json(conf.path('hold.json'), {})
    h = d.get('hold')
    if not isinstance(h, dict) or not isinstance(h.get('by'), str) or peerconf.parse_stamp(h.get('at')) is None:
        h = None
    return {'chain_at': d.get('chain_at') if peerconf.parse_stamp(d.get('chain_at')) else None, 'hold': h}


def _limit(conf, d):
    """When the limit of the chain is reached, or None when no hold was placed since a ship sailed."""
    t = peerconf.parse_stamp(d['chain_at'])
    return t + datetime.timedelta(seconds=conf.hold_max) if t else None


def _end(conf, d):
    """When the hold in d ends: its own "until", but never later than the limit."""
    limit, until = _limit(conf, d), peerconf.parse_stamp(d['hold'].get('until'))
    return min(until, limit) if until and limit else until or limit


def look(conf, now, clear=True):
    """What a sync sees. -> ('free', None, None), ('held', hold, end), ('over', hold, end) when a delay ran out, or
    ('limit', hold, end) when the limit was reached. With clear, 'over' and 'limit' also take the hold away (the chain
    stays)."""
    d = _read(conf)
    if d['hold'] is None:
        return 'free', None, None
    end = _end(conf, d)
    if end is not None and now < end:
        return 'held', d['hold'], end
    hold, d['hold'] = d['hold'], None
    if clear:
        peerfile.write_json(conf.path('hold.json'), d)
    until = peerconf.parse_stamp(hold.get('until'))
    return ('over' if until is not None and until == end else 'limit'), hold, end


def sailed(conf):
    """A ship sailed with sending free: the limit starts over. A hold placed while that ship was loading stays, and
    is the first of a new chain."""
    d = _read(conf)
    if d['hold'] is None:
        try:
            os.unlink(conf.path('hold.json'))
        except OSError:
            pass
    elif d['chain_at'] != d['hold']['at']:
        d['chain_at'] = d['hold']['at']
        peerfile.write_json(conf.path('hold.json'), d)


def describe(hold, end):
    return f'held by {hold["by"]} until {peerconf.stamp(end)}' + (f' ({hold["why"]})' if hold.get('why') else '')


def place(conf, env, seconds, why, now):
    """hold: delay sending for `seconds`, or pause it (seconds None) until go or the limit."""
    who, is_port = caller(conf, env)
    d = _read(conf)
    cur = d['hold']
    if cur and (_end(conf, d) is None or now >= _end(conf, d)):
        cur = None
    if cur and is_port and cur['by'] != who:
        return REFUSED, [f'hold: refused: sending to {conf.peer} is already {describe(cur, _end(conf, d))}; the port\'s '
                         'agent cannot shorten or replace a hold someone else placed. Nothing changed.'], None
    if d['chain_at'] is None:
        d['chain_at'] = peerconf.stamp(now)
    limit = _limit(conf, d)
    if now >= limit:
        return REFUSED, [f'hold: refused: sending to {conf.peer} has been held for {conf.hold_max} s in all since a ship '
                         'last sailed, which is the limit; the next ship sails. Nothing changed.'], None
    until = now + datetime.timedelta(seconds=seconds) if seconds is not None else None
    d['hold'] = {'by': who, 'at': peerconf.stamp(now), 'until': peerconf.stamp(until) if until else None,
                 'why': why[:WHY_MAX]}
    peerfile.write_json(conf.path('hold.json'), d)
    end = _end(conf, d)
    lines = [f'hold: sending to {conf.peer} is {describe(d["hold"], end)}; receiving goes on. Release: go']
    if until and until > limit:
        lines.append(f'hold: the limit of {conf.hold_max} s since the first hold ends it at {peerconf.stamp(end)}')
    if peerconf.phase(conf) == 'loading':
        lines.append('hold: a ship is loading or pushing right now: that one sails; this hold stops the next ones')
    text = f'by: {who}\nuntil: {peerconf.stamp(end)}\nwhy: {d["hold"]["why"] or "(none given)"}\n'
    return OK, lines, (f'sending to {conf.peer} is held until {peerconf.stamp(end)}', text)


def release(conf, env, now):
    """go: take the hold away. The next ship sails as scheduled; go itself sails nothing."""
    who, is_port = caller(conf, env)
    d = _read(conf)
    cur = d['hold']
    if cur is None or _end(conf, d) is None or now >= _end(conf, d):
        return OK, [f'go: sending to {conf.peer} is not held; nothing to release'], None
    if is_port and cur['by'] != who:
        return REFUSED, [f'go: refused: sending to {conf.peer} is {describe(cur, _end(conf, d))}; the port\'s agent '
                         'releases only a hold it placed itself. Whoever placed it, the user or the window can release '
                         'it. Nothing changed.'], None
    d['hold'] = None
    peerfile.write_json(conf.path('hold.json'), d)
    lines = [f'go: released the hold {cur["by"]} placed on sending to {conf.peer}. No ship sails now: the next one sails '
             'as scheduled; to sail at once run sync']
    return OK, lines, (f'sending to {conf.peer} is released', f'by: {who}\nplaced by: {cur["by"]}\n')
