# aoscost.py: `aos cost X [WORDS...]` -- find X's .cost, answer from the table or run the program with the words; no .cost at all, the "cost" of X's declaration; never calls X.
# base/cost.md (".cost", "The cost table", "One cost", "Which entry answers", "The cost lines", "A .cost program") and
# base/cmd/cost.md ("aos cost", "aos cost calls nothing", "Exit codes of aos cost"). A table is only read; a program
# is run as the asker, stdin empty, AOS_OBJ=X, AOS_OP=cost, no recursion guard, given up after aosquick.WAIT seconds.
# Without a .cost, X's .decl (aosdeclload, aosdecl) answers: the entry "Which entry answers" in base/decl.md picks, its "cost" field.
import json
import os

import aosdecl
import aosdeclload
import aosmt
from aosdeclfields import is_cost      # "One cost": the same check where a declaration's "cost" is read
from aosquick import TIMED_OUT, WAIT, run_quick

OK, NONE, WRONG = 0, 1, 2      # answered; X declares nothing for these words; no X, or X is not there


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


def from_decl(x, words, env, none, warn):
    """X has no .cost but a .decl: the entry that answers the words, its "cost"; no words, every entry that has one.
    What is written wrong in the declaration: a warning each."""
    d = aosdeclload.load(x, env)
    for p in d.problems:
        warn(p)
    if not words:
        keys = [k for k in aosdecl.starting(d, []) if 'cost' in d.entries[k][0]]
        if not keys:
            return none('%s has no .cost, and no entry of its declaration %s has a "cost"' % (x, d.where))
    else:
        k = '.' if words == ['.'] and '.' in d.entries else None
        if k is None and words[0] in aosdecl.SIDES:
            k = aosdecl.answer(d, words[0], words[1:])
        if k is None:
            return none('%s has no .cost, and no entry of its declaration %s answers for them' % (x, d.where))
        if 'cost' not in d.entries[k][0]:
            return none('%s has no .cost, and the entry "%s" of its declaration %s has no "cost"' % (x, k, d.entries[k][1]))
        keys = [k]
    print(''.join('%s\t%s\n' % (k, json.dumps(d.entries[k][0]['cost'], ensure_ascii=False)) for k in keys), end='')
    return OK


def main(x, words, env, say, warn=None):
    """aos cost X [WORDS...] -> exit code; the answer on stdout, aos's own sentence through say (stderr), what a
    declaration has written wrong through warn."""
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
        if aosdeclload.find(x, env) is not None:      # side by side: the declaration only when there is no .cost at all
            return from_decl(x, words, env, none, warn or (lambda s: say('warning: ' + s)))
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
