# aoscost.py: `aos cost X [WORDS...]` -- find X's .cost, answer from the table or run the program with the words; never calls X.
# base/cost.md (".cost", "The cost table", "One cost", "Which entry answers", "The cost lines", "A .cost program") and
# base/cmd/cost.md ("aos cost", "aos cost calls nothing", "Exit codes of aos cost"). A table is only read; a program
# is run as the asker, stdin empty, AOS_OBJ=X, AOS_OP=cost, no recursion guard, given up after aosquick.WAIT seconds.
import json
import math
import numbers
import os

import aosmt
from aosquick import TIMED_OUT, WAIT, run_quick

OK, NONE, WRONG = 0, 1, 2      # answered; X declares nothing for these words; no X, or X is not there


def finite(n):      # JSON has no NaN or Infinity, though Python's reader takes them; an integer is finite however long
    return isinstance(n, numbers.Integral) or math.isfinite(n)


def is_cost(v):
    """One cost ("One cost" in aos-spec/base/cost): a number, [low, high] with low not above high, null, a string, or an object of costs."""
    if isinstance(v, bool):
        return False
    if v is None or isinstance(v, str):
        return True
    if isinstance(v, numbers.Real):
        return finite(v)
    if isinstance(v, list):
        return (len(v) == 2 and all(isinstance(n, numbers.Real) and not isinstance(n, bool) and finite(n) for n in v)
                and v[0] <= v[1])
    return isinstance(v, dict) and all(is_cost(c) for c in v.values())


def read_table(f):
    """-> (the table, '') or (None, why): a table that cannot be read, is no JSON object, or holds a value that is no
    cost declares nothing at all (the details of "The cost table")."""
    try:
        t = aosmt.json_file(f)
    except (OSError, ValueError) as e:
        return None, 'it cannot be read as JSON (%s)' % ' '.join(str(e).split())
    if not isinstance(t, dict):
        return None, 'it is not a JSON object'
    bad = sorted(k for k, v in t.items() if not is_cost(v))
    if bad:
        return None, 'the entry "%s" is not a cost (a number, [low, high], null, a string, or an object of these)' % bad[0]
    return t, ''


def entries(t, words):
    """"Which entry answers": no words, all ("." first, then by key); else the whole words, then one word fewer from the
    end, down to the first; "." answers only for itself."""
    if not words:
        return [k for k in ('.',) if k in t] + sorted(k for k in t if k != '.')
    for n in range(len(words), 0, -1):
        k = ' '.join(words[:n])
        if k in t and (k != '.' or len(words) == 1):
            return [k]
    return []


def lines(t, keys):
    """"The cost lines": the key, a TAB, the cost as one line of JSON."""
    return ''.join('%s\t%s\n' % (k, json.dumps(t[k], ensure_ascii=False)) for k in keys)


def main(x, words, env, say):
    """aos cost X [WORDS...] -> exit code; the answer on stdout, aos's own sentence through say (stderr)."""
    if not os.path.lexists(x):
        say('%s: no such file or folder' % x)
        return WRONG
    asked = '%s%s' % (x, ' ' + ' '.join(words) if words else '')

    def none(why):      # "Exit codes of aos cost": one sentence naming X and the words; stdout empty
        say('%s: no cost declared (%s)' % (asked, why))
        return NONE
    if not os.path.isdir(x):
        return none('%s is a file, and only a folder has a .cost' % x)
    f = aosmt.find_cost(x, env)
    if f is None:
        return none('%s has no .cost' % x)
    if aosmt.usable(f):      # "A .cost program": run with the words, as the asker
        e = dict(env, AOS_OBJ=os.path.abspath(x), AOS_OP='cost')
        rc, out = run_quick([f] + list(words), e)
        if rc is TIMED_OUT:
            return none('its .cost program %s gave no answer within %g s' % (f, WAIT))
        if rc == 126 and out.startswith('cannot run '):      # it could not be started at all (aosquick)
            say(out)
            return rc
        if rc == NONE:
            return none('its .cost program %s declares nothing for them' % f)
        print(out, end='')
        return rc
    t, why = read_table(f)
    if t is None:
        return none('its .cost table %s: %s' % (f, why))
    keys = entries(t, words)
    if not keys:
        return none('no entry of %s answers for them' % f)
    print(lines(t, keys), end='')
    return OK
