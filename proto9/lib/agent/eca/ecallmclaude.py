# ecallmclaude.py: eca-llm's Claude Code run for a turn without the screen: the run (and its fallback), the usage kept, the reply.
# The run: `claude -p --output-format json` (ecaargv.turn_argv), the prompt on stdin. A --resume of a conversation the
# CLI does not have ("No conversation found") starts it again under the same id, or with claude a new one with a recap
# (ecaclaudellm.lost). Usage: the reply's "usage" is in and out (in = input + cache read + cache write, all the API
# round trips of the turn added up) plus cache_read, cache_write, fresh (input not from the cache), turns (the CLI's
# num_turns) and ctx (the prefix of the last round trip: the CLI's usage.iterations holds that last one only); every
# JSON the CLI gives back with a usage is kept in X/eca/usage.jsonl (ecallmusage.py). With --cli-compact, compact's call
# (no "round") is the CLI's own /compact and the answer is the summary its PostCompact hook kept (ecaclaudellm.py).
import json
import time

import ecaclaudellm as CL
import ecalib as E
import ecallmrun as R
import ecamedia as M
from ecallmusage import claude_usage, keep_usage


def first_run(cmd, env, root, req, sid, text, plain, cl, comp):
    """Run the CLI; a --resume it cannot do is run again as a new conversation. -> (exit code, stdout, stderr, the
    conversation id it ran on or None when unchanged). OSError: not started."""
    rc, out, err = R.run(cmd, text.encode(), env)
    if not (sid and rc != 0 and CL.NOT_FOUND in out + err and not comp):
        return rc, out, err, None
    # the id was taken when the screen opened and nothing was typed there: no such conversation yet, so start it under
    # the same id ("Same conversation" in aos-spec/agent/eca); with claude, one it had saved is lost: a new one with a
    # recap (session.md)
    cur = sid
    if cl:
        cur, text = CL.lost(root, sid, req, text, plain, req.get('system') or '')
        if cur != sid:
            E.write_session(root, 'claude', cur)
    rc, out, err = R.run(CL.new_argv(cmd, cur), text.encode(), env)
    return rc, out, err, cur


def turn(cmd, env, root, req, sid, keep, text, plain, cl, comp):
    """One turn of Claude Code (cmd: its whole argv, text: the prompt) -> (0, the reply) or (1, why in English)."""
    cur = sid or keep
    t0 = time.time()
    try:
        rc, out, err, new = first_run(cmd, env, root, req, sid, text, plain, cl, comp)
    except OSError as e:
        return 1, f'cannot run claude: {e}'
    cur = new or cur
    try:
        d = json.loads(out)
    except ValueError:
        d = None
    # aos-spec/agent/eca/ledger: kept whether or not the turn went well (a turn that failed may have used tokens too);
    # a round carries "round", compact's call for the summary does not ("Writing the summary" in aos-spec/agent/compact)
    keep_usage(root, d, round(time.time() - t0, 3), 'round' if 'round' in req else 'compact')
    summary = CL.compact_end(root) if comp else None      # compact.md details: from its PostCompact hook
    if rc != 0 or not isinstance(d, dict) or d.get('is_error'):
        why = d.get('result') if isinstance(d, dict) else R.tail(err or out)
        return 1, f'claude exited {rc}: {str(why)[:1500]}'
    if comp:
        if summary is None:
            return 1, ('the CLI did not compact (no PostCompact hook ran: this version does not take '
                       f'/compact here): {str(d.get("result"))[:300]}')
        return 0, {'text': summary}
    return reply(root, req, cur, cl, d)


def reply(root, req, cur, cl, d):
    """A turn that went well (d: the CLI's result JSON) -> (0, the reply), or (1, why) when it was refused a picture."""
    if cl:
        CL.answered(root, cur)
    lost = M.denied(req, d)      # the CLI was not allowed to read a picture of this round (not always told)
    if lost:
        n = M.entry_of(req, lost.get('path'))
        return 1, 'claude was not allowed to read an image' + (f' (history entry {n})' if n else '')
    r = {'text': str(d.get('result') or '')}
    u = d.get('usage')
    if isinstance(u, dict) and isinstance(u.get('input_tokens'), int):
        r['usage'] = claude_usage(u, d.get('num_turns'))
    return 0, r
