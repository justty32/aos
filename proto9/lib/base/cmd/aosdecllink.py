# aosdecllink.py: the link findings of aos decl --check: an operation key's metatable file, includes not resolved, keys that clash.
# aos-spec/base/cmd/decl-check ("aos decl --check" and its details). The includes and clashes come from what the reader
# recorded on the loaded declaration (aosdeclload.Decl: unresolved, clashes), never from its warning lines. A finding
# is (kind, key, sentence), as in aosdeclcmp. Reads files only; runs nothing.
import os

import aosmt
from aosdeclflat import mount


def op_key(x, k, env):
    """The operation key k (its first word one of aosdecl.OPS) -> [] when X has that operation's metatable, executable,
    found as aos finds it (aosmt.candidates, the first usable); else one mismatch naming what was looked for."""
    op = k.split(' ')[0]
    looked = list(dict.fromkeys(aosmt.candidates(x, op, env)))
    if any(aosmt.usable(f) for f in looked):
        return []
    there = [f for f in looked if os.path.isfile(f)]
    if there:
        return [('mismatch', k, 'declared, but its %s metatable %s is not executable' % (op, there[0]))]
    return [('mismatch', k, 'declared, but %s has no %s metatable (looked for %s)' % (x, op, ', '.join(looked)))]


def unresolved(d):
    """Each include not resolved (a loop too) -> findings: the key column is the address as aos decl --claims prints it,
    with " (at WORDS)" when mounted; the sentence says who includes it and why it is not reached."""
    out = []
    for u in d.unresolved:
        key = u['address'] + (' (at %s)' % u['at'] if u['at'] else '')
        out.append(('unresolved', key, 'included by %s: %s' % (u['by'], u['why'])))
    return out


def clashes(d):
    """Each key two declarations disagree on -> findings: the key as X has it (mounted under the at words it sits
    under; one that would not come in under them is left out), the declarations that disagree and where they met."""
    out = []
    for c in d.clashes:
        got = list(mount({c['key']: None}, c['at'].split(' ') if c['at'] else []))
        if got:
            what = '%s disagree on it (met in %s); it is not declared' % (' and '.join(c['from']), c['in'])
            out.append(('clash', got[0], what))
    return out
