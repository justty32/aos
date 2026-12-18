# aosdeclcmd.py: `aos decl [--check] X [WORDS...]` -- print what X declares it takes (aosdecl), one entry a line, calling nothing; with --check, compare it with X's help (aosdeclcheck).
# aos-spec/base/cmd/decl ("aos decl", "aos decl calls nothing", "Exit codes of aos decl", "aos decl --check"); the
# format in aos-spec/base/decl. Any other flag before X is refused (exit 2).
import json
import os

import aosaspect
import aosdecl
import aosdeclcheck

OK, NONE, WRONG = 0, 1, 2      # printed; X declares nothing for these words; no X, a flag, or X is not there


def keys_for(d, words):
    """The keys to print: those starting with the words (aosdecl.starting); none, the entry that answers them
    ("Which entry answers"): on the side the first word names, else on each side."""
    keys = aosdecl.starting(d, words)
    if keys or not words:
        return keys
    if words[0] in aosdecl.SIDES:
        k = aosdecl.answer(d, words[0], words[1:])
        return [k] if k else []
    return sorted(k for k in aosdecl.answers(d, words).values() if k)


def main(args, env, say, warn):
    """aos decl [--check] [--] X [WORDS...] -> exit code; the entries (or what --check finds) on stdout, what is written
    wrong as warnings (warn), aos's own sentence through say."""
    check = args[:1] == ['--check']
    args = args[1:] if check else args
    if args[:1] == ['--']:
        args = args[1:]
    elif args and args[0].startswith('-'):
        say('decl: unknown flag %s (usage: aos decl [--check] X [WORDS...])' % args[0])
        return WRONG
    if not args:
        say('decl needs X')
        return WRONG
    x, words = args[0], args[1:]
    if not os.path.lexists(x):
        say('%s: no such file or folder' % x)
        return WRONG
    d = aosdecl.load(x, env)
    for p in d.problems if d else ():
        warn(p)
    asked = '%s%s' % (x, ' ' + ' '.join(words) if words else '')
    if d is None:
        what = 'a file' if os.path.exists(x) else 'a link to nothing'      # lexists: a dangling link is there, as for aos cost
        why = '%s has no .decl' % x if os.path.isdir(x) else '%s is %s, and only a folder has a .decl' % (x, what)
        say('%s: nothing declared (%s)' % (asked, why))
        h = aosaspect.hint('decl', x, words)
        if h:
            say(h)
        return NONE
    keys = keys_for(d, words)
    if not keys:
        say('%s: nothing declared (no entry of %s answers for them)' % (asked, d.where))
        return NONE
    if check:
        return aosdeclcheck.run(x, d, keys, words, env, say)
    print(''.join('%s\t%s\n' % (k, json.dumps(d.entries[k][0], ensure_ascii=False)) for k in keys), end='')
    return OK
