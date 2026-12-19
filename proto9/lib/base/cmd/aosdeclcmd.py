# aosdeclcmd.py: `aos decl [--check | --claims] X [WORDS...]` -- print what X declares it takes, one entry a line, calling nothing; --check compares it with X's help, --claims prints its includes.
# aos-spec/base/cmd/decl ("aos decl", "aos decl calls nothing", "Exit codes of aos decl", "aos decl --claims", "aos decl
# --check"); the format in aos-spec/base/decl and decl-include. Any other flag before X is refused (exit 2). X a regular
# file whose name ends in .json is read as one declaration (an interface file); --check does not take one yet.
import json
import os

import aosaspect
import aosdecl
import aosdeclcheck
import aosdeclload

OK, NONE, WRONG = 0, 1, 2      # printed; X declares (or includes) nothing for these words; wrong use, or X is not there
FLAGS = ('--check', '--claims')
USAGE = 'usage: aos decl [--check | --claims] X [WORDS...]'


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


def parse(args, say):
    """args -> (the flag or None, X, words), or None once the wrong use is said."""
    flag = args[0] if args[:1] and args[0] in FLAGS else None
    args = args[1:] if flag else args
    if flag and args[:1] and args[0] in FLAGS and args[0] != flag:
        say('decl: --check and --claims do not go together (%s)' % USAGE)
        return None
    if args[:1] == ['--']:
        args = args[1:]
    elif args and args[0].startswith('-'):
        say('decl: unknown flag %s (%s)' % (args[0], USAGE))
        return None
    if not args:
        say('decl needs X')
        return None
    if flag == '--claims' and args[1:]:
        say('decl --claims takes X alone, no words after it (%s)' % USAGE)
        return None
    return flag, args[0], args[1:]


def is_iface(x):
    """X is an interface file: a regular file (links followed) whose name ends in .json."""
    return x.endswith('.json') and os.path.isfile(x)


def claims(x, d, say):
    """aos decl --claims: each include met, (address, at) once, in the order met; one a line, TAB and the at words when
    mounted ("aos decl --claims")."""
    if not d.claims:
        say('%s: includes nothing (%s writes no include)' % (x, d.where))
        return NONE
    print(''.join(c['address'] + ('\t' + c['at'] if c['at'] else '') + '\n' for c in d.claims), end='')
    return OK


def main(args, env, say, warn):
    """aos decl [--check | --claims] [--] X [WORDS...] -> exit code; the entries (what --check finds, the includes) on
    stdout, what is written wrong as warnings (warn), aos's own sentence through say."""
    got = parse(args, say)
    if got is None:
        return WRONG
    flag, x, words = got
    if not os.path.lexists(x):
        say('%s: no such file or folder' % x)
        return WRONG
    iface = is_iface(x)
    if iface and flag == '--check':
        say('%s: an interface file is not checked yet; aos decl --check takes an object (nothing asked)' % x)
        return WRONG
    d = aosdeclload.load_file(x, env) if iface else aosdeclload.load(x, env)
    for p in d.problems if d else ():
        warn(p)
    asked = '%s%s' % (x, ' ' + ' '.join(words) if words else '')
    if d is None:
        what = 'a file' if os.path.exists(x) else 'a link to nothing'      # lexists: a dangling link is there, as for aos cost
        why = '%s has no .decl' % x if os.path.isdir(x) else '%s is %s, and only a folder has a .decl' % (x, what)
        if flag == '--claims':
            say('%s: includes nothing (%s)' % (x, why))
            return NONE
        say('%s: nothing declared (%s)' % (asked, why))
        h = aosaspect.hint('decl', x, words)
        if h:
            say(h)
        return NONE
    if flag == '--claims':
        return claims(x, d, say)
    keys = keys_for(d, words)
    if not keys:
        say('%s: nothing declared (no entry of %s answers for them)' % (asked, d.where))
        return NONE
    if flag == '--check':      # an operation key is not asked for help: as before operation keys were read
        keys = [k for k in keys if k == '.' or k.split(' ')[0] in aosdecl.SIDES]
        return aosdeclcheck.run(x, d, keys, words, env, say)
    print(''.join('%s\t%s\n' % (k, json.dumps(d.entries[k][0], ensure_ascii=False)) for k in keys), end='')
    return OK
