# aoschecker.py: `aos decl --check X --spec Y [--test] [-v]` -- runs the declaration checker (lib/base/decl-check) on X against the spec folder Y; any other use is a usage error.
# aos-spec/base/cmd/decl ("aos decl"); what the checker does and prints: decl-check. The checker is found by this file's real path.
import os
import sys

USAGE = 'usage: aos decl --check X --spec Y [--test] [-v]'
CHECKER = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'decl-check')      # lib/base/decl-check


def valid(args):
    """True when args are `--check` once, one X, `--spec Y` once, and --test and -v at most once each, in any order."""
    if args.count('--check') != 1:
        return False
    rest, pos, spec, i = [a for a in args if a != '--check'], [], 0, 0
    while i < len(rest):
        if rest[i] == '--spec':
            if i + 1 >= len(rest) or rest[i + 1].startswith('-') or not rest[i + 1]:
                return False
            spec += 1
            i += 1
        elif rest[i].startswith('-'):
            if rest[i] not in ('--test', '-v') or rest.count(rest[i]) > 1:
                return False
        else:
            pos.append(rest[i])
        i += 1
    return spec == 1 and len(pos) == 1 and bool(pos[0])


def main(args, env, say):
    """aos decl ARGS -> 2 after one usage line on stderr when ARGS are not a --check call; else the checker takes over
    this process (exec) and its exit code is aos's: 0 fits, 1 does not fit, 2 its own usage error; 127 when it cannot be started."""
    if not valid(args):
        say(USAGE)
        return 2
    sys.stdout.flush()
    try:
        os.execve(CHECKER, [CHECKER] + [a for a in args if a != '--check'], env)
    except OSError as e:
        say('decl: cannot run %s: %s' % (CHECKER, e.strerror or e))
        return 127
