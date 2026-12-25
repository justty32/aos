# ecallmclaude.py: eca-llm's Claude Code run for a turn without the screen: the run (and its fallback), the usage kept, the reply.
# A round with a root runs in stream-json with stdin open (ecallmstream.py: sentences said meanwhile join it, "Joining a
# running turn" in aos-spec/agent/eca); compact's /compact, a round with no root and a prompt starting with "/" run as
# `claude -p --output-format json`, the prompt on stdin (ecaargv.turn_argv). A --resume of a conversation the CLI does
# not have ("No conversation found") starts it again under the same id, or with claude a new one with a recap
# (ecaclaudellm.lost). Usage: the reply's "usage" is in and out (in = input + cache read + cache write, all the API
# round trips of the turn added up) plus cache_read, cache_write, fresh (input not from the cache), turns (the CLI's
# num_turns) and ctx (the prefix of the last round trip: the CLI's usage.iterations holds that last one only), added up
# over the results of a run; every JSON the CLI gives back with a usage is kept in X/eca/usage.jsonl (ecallmusage.py).
# With --cli-compact, compact's call (no "round") is the answer its PostCompact hook kept (ecaclaudellm.py).
import json
import time

import ecaclaudellm as CL
import ecalib as E
import ecallmrun as R
import ecallmslot as SL
import ecallmstream as S
import ecamedia as M
from ecallmusage import added, claude_usage, keep_usage


def once(cmd, env, text):
    """One `--output-format json` run -> (exit code, [(the time it ended, its JSON)] or [], stdout, stderr)."""
    rc, out, err = R.run(cmd, text.encode(), env, 'claude')
    try:
        d = json.loads(out)
    except ValueError:
        d = None
    return rc, [(time.time(), d)] if isinstance(d, dict) else [], out, err


def first_run(go, cmd, root, req, sid, text, plain, cl, comp):
    """go(cmd, text) runs the CLI; a --resume it cannot do is run again as a new conversation (only that run's results
    count). -> (go's result, the conversation id it ran on or None when unchanged). OSError: not started."""
    res = go(cmd, text)
    if not (sid and res[0] != 0 and CL.NOT_FOUND in res[2] + res[3] + str(res[1]) and not comp):
        return res, None
    # the id was taken when the screen opened and nothing was typed there: no such conversation yet, so start it under
    # the same id ("Same conversation" in aos-spec/agent/eca); with claude, one it had saved is lost: a new one with a
    # recap (session.md)
    cur = sid
    if cl:
        cur, text = CL.lost(root, sid, req, text, plain, req.get('system') or '')
        if cur != sid:
            E.write_session(root, 'claude', cur)
    return go(CL.new_argv(cmd, cur), text), cur


def why_of(d, out, err):
    """What the CLI said of a run that failed: its result text, else its errors (stream-json), else the tail of its output;
    '' when it is in err alone (R.ended)."""
    if not isinstance(d, dict):
        return '' if err.strip() else R.tail(out)
    if d.get('result') is None and isinstance(d.get('errors'), list):
        return '; '.join(str(x) for x in d['errors'])
    return d.get('result')


def turn(cmd, env, root, req, sid, keep, text, plain, cl, comp, stream=False, stay=None):
    """One turn of Claude Code (cmd: its whole argv, text: the prompt) -> (0, the reply) or (1, why in English). stay
    (stream): what decides whether it goes into a CLI that stays, ecallmstream.run's added, dirs, anew."""
    t0 = time.time()
    go = (lambda c, x: S.run(c, env, root, x, **(stay or {}))) if stream else (lambda c, x: once(c, env, x))
    try:
        (rc, res, out, err), new = first_run(go, cmd, root, req, sid, text, plain, cl, comp)
    except OSError as e:
        return 1, f'cannot run claude: {e}'
    why = SL.refused(rc, err)      # no slot at the eca kernel: the CLI never started (a failed llm call, no retry)
    if why:
        return 1, why
    ds = [d for _, d in res]
    # aos-spec/agent/eca/ledger: one line a result, kept whether or not the turn went well (a turn that failed may have
    # used tokens too); a round carries "round", compact's call for the summary does not ("Writing the summary" in
    # aos-spec/agent/compact)
    for at, d in res:
        keep_usage(root, d, round(at - t0, 3), 'round' if 'round' in req else 'compact')
    summary = CL.compact_end(root) if comp else None      # compact.md details: from its PostCompact hook
    bad = [d for d in ds if d.get('is_error')]
    if rc != 0 or not ds or bad:
        return 1, f'claude exited {rc}: {R.ended(rc, why_of((bad or ds or [None])[-1], out, err), err)}'
    if comp:
        if summary is None:
            return 1, ('the CLI did not compact (no PostCompact hook ran: this version does not take '
                       f'/compact here): {str(ds[-1].get("result"))[:300]}')
        return 0, {'text': summary}
    return reply(root, req, new or sid or keep, cl, ds)


def reply(root, req, cur, cl, ds):
    """A turn that went well (ds: its results, in order) -> (0, the reply: their texts joined by a blank line, their
    usage added up), or (1, why) when it was refused a picture."""
    if cl:
        CL.answered(root, cur)
    lost = next((x for x in (M.denied(req, d) for d in ds) if x), None)      # a picture of this round (not always told)
    if lost:
        n = M.entry_of(req, lost.get('path'))
        return 1, 'claude was not allowed to read an image' + (f' (history entry {n})' if n else '')
    r = {'text': '\n\n'.join(t for t in (str(d.get('result') or '') for d in ds) if t)}
    us = [claude_usage(d['usage'], d.get('num_turns')) for d in ds
          if isinstance(d.get('usage'), dict) and isinstance(d['usage'].get('input_tokens'), int)]
    if us:
        r['usage'] = added(us)
    return 0, r
