# Small helpers of the spec-zh entry: option parsing, the pairing check run, and the walk over the English pages.
import os
import subprocess

import spec_zh_rec as zrec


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


def walk_md(top):
    for folder, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for n in names:
            if n.endswith('.md'):
                yield os.path.relpath(os.path.join(folder, n), top)


def status(root, spec, zh, rows):
    """Print the missing and stale pages and the summary line; -> 0."""
    top = os.path.join(root, spec)
    rels = sorted(p for p in walk_md(top) if p != 'readme.md')
    blob = zrec.blobs(root, [os.path.join(spec, r) for r in rels])
    cur = stale = hand = missing = 0
    for rel in rels:
        if not os.path.isfile(os.path.join(root, zh, rel)):
            missing += 1
            print(f'missing {rel}')
        elif rel not in rows:
            hand += 1
        elif rows[rel][0] != blob[os.path.join(spec, rel)]:
            stale += 1
            print(f'stale {rel}')
        else:
            cur += 1
    print(f'{len(rels)} pages: {cur} generated and current, {stale} stale, {hand} hand-written, {missing} missing')
    return 0
