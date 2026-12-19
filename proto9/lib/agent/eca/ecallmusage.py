# ecallmusage.py: what eca-llm keeps and reports of a CLI's usage: the reply's "usage" from Claude Code's, and X/eca/usage.jsonl.
# "usage.jsonl" in aos-spec/agent/eca/ledger: every JSON the CLI gives back with a usage is kept, without its "result",
# as one line {"at", "sec", "kind": round|compact, "cli"} (over 1 MiB: moved to usage.jsonl.1 first; a write that fails
# is one warning line in X's log when it keeps one, never made here; the round goes on).
import json
import os
import time

USAGE_FILE = 'usage.jsonl'      # X/eca/usage.jsonl: every JSON of the CLI with a usage, without "result" (aos-spec/agent/eca/ledger)
USAGE_MAX = 1 << 20             # over 1 MiB: moved to usage.jsonl.1 (only one kept) before the next line


def num(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0


def claude_usage(u, turns=None):
    """Claude Code's usage -> the reply's "usage" ("agent reads usage" in aos-spec/agent/tokens): in and out as before (in = input + cache read + cache
    write, every API round trip of the turn added up), plus cache_read, cache_write, fresh; turns (the JSON's num_turns,
    given as turns) only when it is a whole number 0 or more; ctx (the prefix of the last round trip: its input + cache
    read + cache write) only when the CLI gives its iterations -- which hold the last round trip only (as seen), so
    their count is not the number of round trips and is not given."""
    fresh, cr, cw = num(u.get('input_tokens')), num(u.get('cache_read_input_tokens')), \
        num(u.get('cache_creation_input_tokens'))
    r = {'in': fresh + cr + cw, 'out': num(u.get('output_tokens')), 'cache_read': cr, 'cache_write': cw, 'fresh': fresh}
    if isinstance(turns, int) and not isinstance(turns, bool) and turns >= 0:
        r['turns'] = turns
    its = u.get('iterations')
    if isinstance(its, list) and its:
        last = its[-1]
        keys = ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')
        # ctx only when the last round trip is readable: not known is not 0
        if isinstance(last, dict) and any(isinstance(last.get(k), int) and not isinstance(last.get(k), bool)
                                          and last.get(k) >= 0 for k in keys):
            r['ctx'] = sum(num(last.get(k)) for k in keys)
    return r


def added(us):
    """The reply's usage of one run from claude_usage of each of its results, in order: every key added up but ctx,
    which is the last one's (one run, several results: "Joining a running turn" in aos-spec/agent/eca)."""
    r = {}
    for u in us:
        for k, v in u.items():
            r[k] = v if k == 'ctx' else r.get(k, 0) + v
    return r


def keep_usage(root, d, sec, kind):
    """"usage.jsonl" in aos-spec/agent/eca/ledger: one line in X/eca/usage.jsonl for a JSON of the CLI that has a usage (its "result", the answer, left
    out). A write that fails does not fail the call: one warning line in X's log instead, when there is one."""
    if not root or not isinstance(d, dict) or not isinstance(d.get('usage'), dict):
        return
    line = json.dumps({'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'sec': sec, 'kind': kind,
                       'cli': {k: v for k, v in d.items() if k != 'result'}}, ensure_ascii=False) + '\n'
    f = os.path.join(root, 'eca', USAGE_FILE)
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if os.path.isfile(f) and os.path.getsize(f) > USAGE_MAX:
            os.replace(f, f + '.1')
        with open(f, 'a', encoding='utf-8') as fh:
            fh.write(line)
    except OSError as e:
        # not on stderr: the agent reads this program's stdout and stderr joined as the reply. Only into a log that is
        # there ("Finding the file" in aos-spec/proc/log: X/log, X/log.*; none unless asked with --log): never made here
        import aoslog
        aoslog.append_log(root, f'{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())} eca-llm: warning: the usage of '
                                f'this call was not kept in {f} ({e.strerror or e})\n')
