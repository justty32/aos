# Small helpers of the spec-zh entry: option parsing, the pairing check run, and the status report.
import subprocess

import spec_zh_sync as zsync


class UsageError(Exception):
    """A wrong argument; the message is printed and the exit code is 2."""


def parse(argv, flags, rest):
    """-> (options dict, positional list); flags maps '--name' to a converter."""
    opts, pos, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a in flags:
            if i + 1 >= len(argv):
                raise UsageError(f'{a} needs a value')
            try:
                opts[a] = flags[a](argv[i + 1])
            except ValueError:
                raise UsageError(f'{a}: bad value {argv[i + 1]}') from None
            i += 2
        elif a.startswith('--'):
            raise UsageError(f'unknown option {a}')
        else:
            pos.append(a)
            i += 1
    return opts, pos


def pairing(root, folders):
    """Run the spec checker's pairing check per folder; -> True when every one says ok."""
    zh, spec = "proto9/spec-zh", "proto9/spec"
    good = True
    for folder in sorted(folders):
        sub = f'/{folder}' if folder else ''
        p = subprocess.run(['python3', 'proto9/spec/spec/.exec', zh + sub, '--same-as', spec + sub], cwd=root, capture_output=True, text=True)
        print(f'pairing {folder or "."}:')
        for line in (p.stdout + p.stderr).rstrip('\n').split('\n'):
            print('  ' + line)
        good = good and p.returncode == 0 and p.stdout.startswith('ok')
    return good


def status(root, spec, zh, rows):
    """Print the pages that are not current and the summary line; -> 0."""
    cls = zsync.classify(root, spec, zh, rows)
    for key, word in (('missing', 'missing'), ('gen_stale', 'stale'), ('hand_stale', 'hand-stale'), ('orphan', 'orphan')):
        for rel in cls[key]:
            print(f'{word} {rel}')
    n = {k: len(v) for k, v in cls.items() if k != 'old'}
    total = sum(n.values()) - n['orphan']
    print(f'{total} pages: {n["gen_cur"]} generated and current, {n["gen_stale"]} generated stale, {n["hand_cur"]} hand-written current, '
          f'{n["hand_stale"]} hand-written stale, {n["missing"]} missing, {n["orphan"]} orphan (Chinese page without English)')
    return 0
