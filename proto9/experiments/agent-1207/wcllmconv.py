# wcllmconv.py: webchat-llm going on in the same conversation (wca 0.1.0 rules 4, 5, 8, 10, 11; 04b "原型怎麼做") -- for a wca (AOS_AGENT_SELF=X and a "round" on stdin): the record X/wca/conv.json (which conversation on which W, what was sent and answered in it, as fingerprints), whether this call still fits it (else a new conversation, the whole paste, and the old one taken off once the new one answered), only the new messages sent when it does, and over the page limit: exit 6 once a round (the agent compacts and retries), the cut after that.
import hashlib
import json
import os
import sys

import wcllmcall as C
import wcllmtext as T
from wcbase import chars

OVER = 6
NEW_TAIL = '---\nReply to the last message above, as the assistant, going on from this conversation.'


def fp(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:32]


def norm(m):
    """One history entry as compared (04b): role and text; an assistant's calls (id, name, args); a tool result's id; a
    user's from. ids, ok and the tool result's name do not count."""
    n = {'role': m.get('role'), 'text': m.get('text', '')}
    if m.get('role') == 'assistant' and m.get('calls'):
        n['calls'] = [{k: c.get(k) for k in ('id', 'name', 'args')} for c in m['calls'] if isinstance(c, dict)]
    if m.get('role') == 'tool':
        n['id'] = m.get('id', '')
    if m.get('role') == 'user' and m.get('from'):
        n['from'] = m['from']
    return n


def tools_fp(tools):
    return fp(sorted(tools or [], key=lambda t: str(t.get('name'))))


class Record:
    """X/wca/conv.json (written whole: a temp file, then renamed) and X/wca/new (X wca new; taken away here)."""

    def __init__(self, x):
        self.dir = os.path.join(x, 'wca')
        self.path, self.newmark = os.path.join(self.dir, 'conv.json'), os.path.join(self.dir, 'new')
        try:
            with open(self.path, encoding='utf-8') as fh:
                d = json.load(fh)
            self.d = d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            self.d = {}

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(self.d, fh, ensure_ascii=False)
        os.replace(tmp, self.path)

    def drop_newmark(self):
        try:
            os.remove(self.newmark)
        except OSError:
            pass


def fits(d, w, args, sysfp, tfp, fps, hist, newmark):
    """-> how many history entries were sent and answered already (the new ones follow), or None: a new conversation
    (rule 5; when in doubt, a new one)."""
    old = d.get('fp')
    if (newmark or d.get('state') != 'answered' or not d.get('conv') or d.get('webchat') != w
            or d.get('model') != args.model or d.get('effort') != args.effort
            or d.get('sys') != sysfp or d.get('tools') != tfp or not isinstance(old, list)):
        return None
    if len(old) >= len(fps) or fps[:len(old)] != old:
        return None
    if any(m.get('role') == 'assistant' for m in hist[len(old):]):     # an assistant entry put in by hand: not ours
        return None
    return len(old)


def answer(req, args, budget, x):
    """-> (rc, reply dict or message), like webchat-llm's answer_once."""
    rec = Record(x)
    d, w, hist = rec.d, args.w, req['history']
    sysfp, tfp = fp(req.get('system', '')), tools_fp(req.get('tools'))
    fps = [fp(norm(m)) for m in hist]
    ids = [r.get('id') for r in req.get('round') or [] if isinstance(r, dict)]
    rc, lim = C.page_limit(w, budget)
    if rc:
        return rc, lim
    k = fits(d, w, args, sysfp, tfp, fps, hist, os.path.exists(rec.newmark))
    conv = d.get('conv') if k is not None else None
    warnings, keep = [], dict(d)
    rc, text = shape(req, hist, k, lim, ids, rec, warnings)
    if rc:
        return rc, text
    if text is None:      # cut: in a new conversation (rule 11; the cut one counts as sent, rule 5)
        conv, text = None, warnings[-1][1]
        warnings[-1] = warnings[-1][0]
    d.update(state='pending', webchat=w, model=args.model, effort=args.effort)
    if conv is None:
        d.update(conv=None, sys=sysfp, tools=tfp, fp=[])
    rec.save()
    rc, got, said, went = send(w, conv, text, args, budget)
    if rc == 4 and conv is not None:          # rule 5: the conversation is not on the page any more: a new one, at once
        keep['conv'] = conv = None            # (W forgot it: nothing to take off)
        d.update(conv=None, sys=sysfp, tools=tfp, fp=[])
        rec.save()
        rc, text = shape(req, hist, None, lim, ids, rec, warnings)
        if rc:
            return rc, text
        if text is None:
            text = warnings[-1][1]
            warnings[-1] = warnings[-1][0]
        rc, got, said, went = send(w, None, text, args, budget)
    if rc and not went:                       # nothing went in (W's 1, 2, 5; or it could not be called): as it was
        rec.d = keep
        rec.save()
        return 1 if rc == 4 else rc, got
    if rc:                                    # it went in, no whole answer (W's 3): pending stays, so the next call
        d['conv'] = said                      # opens a new one, and this one goes after that one answered (rule 8)
        rec.save()
        return 1, got
    old = keep.get('conv') if conv is None else None
    out, calls = T.read_calls(got, req.get('tools'), int(d.get('n') or 0) + 1)
    entry = {'role': 'assistant', 'text': out}
    if calls:
        entry['calls'] = calls
    d.update(state='answered', conv=said, fp=fps + [fp(norm(entry))], over=None, n=int(d.get('n') or 0) + len(calls))
    rec.save()
    if conv is None:
        rec.drop_newmark()
    if old and (old != said or keep.get('webchat') != w):
        bad = C.rm(keep.get('webchat') or w, old, budget)
        if bad:
            warn = f'the old conversation {old} on {keep.get("webchat") or w} was not taken off the page ({bad}); W still knows it'
            warnings.append(warn)
            sys.stderr.write(f'webchat-llm: {warn}\n')
    reply = {'text': out, 'calls': calls}
    if warnings:
        reply['warnings'] = warnings
    return 0, reply


def shape(req, hist, k, lim, ids, rec, warnings):
    """What to send: the new ones (k sent before) or the whole paste. Over the limit: 6 the first time in this round
    (rule 10, over = its ids), else cut (rule 11; 5 when even the system text and the tools note do not fit).
    -> (0, text) | (0, None) with (warning, cut text) put last in warnings | (rc, message)."""
    text = '\n\n'.join([T.render(m) for m in hist[k:]] + [NEW_TAIL]) if k is not None else T.paste(req)
    if lim is None or chars(text) <= lim:
        return 0, text
    over = rec.d.get('over')
    if not (isinstance(over, list) and over and set(over) <= set(ids)):     # rule 10: once a round, then the cut
        rec.d['over'] = ids
        rec.save()
        return OVER, f'what is to be sent is {chars(text)} chars, over the page limit of {lim}: compact first, then retry (wca rule 10)'
    try:
        cut, warn = T.fit(req, lim)
    except T.TooBig as e:
        return 5, str(e)
    sys.stderr.write(f'webchat-llm: {warn}\n')
    warnings.append((warn, cut))
    return 0, None


def send(w, conv, text, args, budget):
    """-> (rc, answer text or reason, conv id, sent): rc is the llm's (0, 1, 2, 5) or 4 (W does not know conv); sent =
    it went into the page (W's 3: no whole answer); conv = the conversation it went into (a new one's id)."""
    if conv is None:
        rc, cid, got = C.send_new(w, text, args.model, args.effort, budget, rm_half=False)
        return rc, got, cid, bool(cid)
    argv = ['webchat', 'send', '-j', '--conv', conv, '-t', f'{max(budget.left() - 1, 1):.1f}']
    rc, got = C.call(w, argv, text.encode('utf-8'), budget)
    if rc == 0:
        try:
            return 0, str(json.loads(got.splitlines()[-1])['text']), conv, True
        except (ValueError, KeyError, IndexError, TypeError):
            return 1, 'webchat send gave an answer that is not {"conv", "text"}', conv, True
    if rc in (3, 4):
        return (1 if rc == 3 else 4), got, conv, rc == 3
    return {2: 2, 5: 5}.get(rc, 1), got, conv, False
