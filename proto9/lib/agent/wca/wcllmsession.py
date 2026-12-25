# wcllmsession.py: webchat-llm going on in the same session (answer, shape, send), for a wca (AOS_AGENT_SELF=X and a "round" on stdin).
# "One wca, one conversation" and the sections after it in aos-spec/agent/wca. The record X/wca/session.json (which session on which W,
# what was sent and answered in it, as fingerprints), whether this call still fits it (a changed tools list does: a new
# tools note goes first; else send --new and the whole paste, in at most half of W's limit; W takes the old one off the
# page once the new one answered, unless --keep; the transfer never calls rm), send --session with only the new messages (and a one-line
# reminder of the tools) when it does, --from X always, and over the page limit (what is to be sent, or W's 6: the
# session is full): exit 6 once a round (the agent compacts and retries in a new session), the cut after that.
import json
import os

import wcllmcall as C
import wcllmtext as T
from wcbase import chars
from wcllmrecord import Record, fits, fp, norm, tools_fp      # moved to wcllmrecord (job: the record and the fit)

OVER = 6
NEW_TAIL = '---\nReply to the last message above, as the assistant, going on from this conversation.'


def new_tail(tools):
    """The closing note after the new messages; with tools, a reminder of them (wcllmtext.reminder)."""
    r = T.reminder(tools)
    return NEW_TAIL + ('\n' + r if r else '')


def answer(req, args, budget, x):
    """-> (rc, reply dict or message), like webchat-llm's answer_once."""
    rec = Record(x)
    d, w, hist = rec.d, args.w, req['history']
    sysfp, tfp = fp(req.get('system') or ''), tools_fp(req.get('tools'))
    fps = [fp(norm(m)) for m in hist]
    ids = [r.get('id') for r in req.get('round') or [] if isinstance(r, dict)]
    rc, lim = C.page_limit(w, budget)
    if rc:
        return rc, lim
    k = fits(d, w, args, sysfp, fps, hist, os.path.exists(rec.newmark))
    sid = d.get('session') if k is not None else None
    warnings, keep = [], dict(d)
    note = T.tools_note(req.get('tools') or [], True) if k is not None and d.get('tools') != tfp else ''
    rc, text = shape(req, hist, k, lim, ids, rec, warnings, note)
    if rc:
        return rc, text
    if text is None:      # cut: in a new session ("Forced cutting from the front" in aos-spec/agent/wca/long; the cut one counts as sent)
        sid, text = None, warnings[-1][1]
        warnings[-1] = warnings[-1][0]
    d.update(state='pending', webchat=w, model=args.model, effort=args.effort)
    if sid is None:
        d.update(session=None, sys=sysfp, tools=tfp, fp=[])
    rec.save()
    rc, got, said, went = send(w, sid, text, args, budget, x)
    if rc == 4 and sid is not None:           # "Four reasons to switch": the session is not on the page any more: a new one, at once
        keep['session'] = sid = None          # (W forgot it: nothing to take off)
        d.update(session=None, sys=sysfp, tools=tfp, fp=[])
        rec.save()
        rc, text = shape(req, hist, None, lim, ids, rec, warnings)
        if rc:
            return rc, text
        if text is None:
            text = warnings[-1][1]
            warnings[-1] = warnings[-1][0]
        rc, got, said, went = send(w, None, text, args, budget, x)
    if rc and not went:                       # nothing went in (W's 1, 2, 5, 6; or it could not be called): as it was
        rec.d = keep
        if rc == OVER:                        # "Forced compacting" in aos-spec/agent/wca/long: the session is full: compact, and the retry is in a new one
            rec.d['over'] = ids               # (X/wca/new, as X wca new); once a round, then the cut (shape)
            open(rec.newmark, 'w').close()
        rec.save()
        return 1 if rc == 4 else rc, got
    if rc:                                    # it went in, no whole answer (W's 7): pending stays, so the next call
        if sid is None:                       # opens a new one; W still has the one this wca had as its current one
            d['session'] = keep.get('session') if keep.get('webchat') == w else None    # (a new one that got no
        rec.save()                            # answer W takes off itself, "Old conversations are not kept")
        return 1, got
    out, calls, bad = T.read_calls(got, req.get('tools'), int(d.get('n') or 0) + 1)
    warnings += [bad] if bad else []
    entry = {'role': 'assistant', 'text': out}
    if calls:
        entry['calls'] = calls
    d.update(state='answered', session=said, fp=fps + [fp(norm(entry))], over=None, n=int(d.get('n') or 0) + len(calls),
             tools=tfp)
    rec.save()
    if sid is None:
        rec.drop_newmark()
    reply = {'text': out, 'calls': calls}
    if warnings:
        reply['warnings'] = warnings
    return 0, reply


def shape(req, hist, k, lim, ids, rec, warnings, note=''):
    """What to send: the new ones (k sent before) or the whole paste, which has half of W's limit ("Forced compacting" in aos-spec/agent/wca/long: a new
    session keeps half for what follows). Over: 6 the first time in this round (over = its ids), else the whole paste cut
    to half the limit in a new session ("Forced cutting from the front"; 5 when even the system text and the tools note do not fit).
    note: a new tools note before the new ones ("When the tool description is sent": the list changed, the session goes on).
    -> (0, text) | (0, None) with (warning, cut text) put last in warnings | (rc, message)."""
    text = '\n\n'.join([note] * bool(note) + [T.render(m) for m in hist[k:]] + [new_tail(req.get('tools'))]) if k is not None else T.paste(req)
    room = lim if lim is None or k is not None else lim // 2
    if lim is None or chars(text) <= room:
        return 0, text
    over = rec.d.get('over')
    if not (isinstance(over, list) and over and set(over) <= set(ids)):     # once a round, then the cut
        rec.d['over'] = ids
        rec.save()
        return OVER, (f'what is to be sent is {chars(text)} chars, over {"the page limit" if room == lim else "half the page limit"} '
                      f'of {lim}: compact first, then retry ("Forced compacting" in aos-spec/agent/wca/long)')
    try:
        cut, warn = T.fit(req, lim // 2)
    except T.TooBig as e:
        return 5, str(e)
    warnings.append((warn, cut))      # in the reply only, never on stderr (the agent joins it to stdout)
    return 0, None


def send(w, sid, text, args, budget, x):
    """-> (rc, answer text or reason, session id, went): rc is the llm's (0, 1, 2, 5, 6) or 4 (W does not know sid); went
    = it went into the page (W's 7: no whole answer); the session it went into (a new one's id; None when W's 7 left
    it unnamed). --from X always ("Give a name when sending to W" in aos-spec/agent/wca): W's current session of this wca is the one --new replaces."""
    if sid is None:
        rc, new, got, went = C.send_open(w, text, '--new', budget, x, args.model, args.effort, args.keep)
        return rc, got, new, went
    argv = ['webchat', 'send', '-j', '--session', sid, '--from', x, '-t', f'{min(max(budget.left() - 1, 1), 1e9):.1f}']
    rc, got = C.call(w, argv, text.encode('utf-8'), budget)
    if rc == 0:
        try:
            return 0, str(json.loads(got.splitlines()[-1])['text']), sid, True
        except (ValueError, KeyError, IndexError, TypeError):
            return 1, 'webchat send gave an answer that is not {"session", "text"}', sid, True
    if rc in (7, 4):
        return (1 if rc == 7 else 4), got, sid, rc == 7
    return {2: 2, 5: 5, 6: 6}.get(rc, 1), got, sid, False
