# aosdeclcheck.py: `aos decl --check X [WORDS...]`, the linker of X's declaration: which findings in which order, the summary line and the exit code, for an object and for an interface file.
# aos-spec/base/cmd/decl-check ("aos decl --check", its exit codes and details). One finding a line on stdout, "KIND TAB
# KEY TAB WHAT" (KIND: mismatch, not declared, skipped, unresolved, clash), then one "summary" line. An exec or req entry
# is compared with X's help (aosdeclcmp, asking through aosdeclask); an operation key, the includes and the clashes are
# the link findings (aosdecllink). An interface file is asked nothing live. X taking no requests when a request entry
# is to be asked: stop as aos req does (126, 127), nothing on stdout.
import os

import aosdecl
import aosdecllink
from aosdeclask import Asker, Gone
from aosdeclcmp import check_entry, levels_of, undeclared

OK, FOUND = 0, 1      # nothing mismatches, nothing unresolved, no clash; something does
BAD = ('mismatch', 'unresolved', 'clash')
KINDS = ('mismatch', 'not declared') + BAD[1:]      # the counts on the summary line, in its order


def came_from(d, k, found):
    """The findings of the entry k; a mismatch of an entry X includes names the declaration it was written in."""
    name = d.entries[k][1]
    if name == d.where or os.path.dirname(name) == d.where:      # X's own file, or a file of its .decl folder
        return found
    return [(kind, key, what + '; the entry comes from %s' % name if kind == 'mismatch' else what)
            for kind, key, what in found]


def entries(x, d, keys, words, env):
    """Each entry of keys checked, then the words a help lists that no entry covers -> (findings, how many skipped).
    Raises Gone when X takes no requests and a request entry is to be asked."""
    asker = Asker(x, env)
    found, skipped = [], 0
    for k in keys:
        side = k.split(' ')[0]
        if side in aosdecl.OPS:
            got = aosdecllink.op_key(x, k, env)
        else:
            checked, got = check_entry(k, d.entries[k][0], aosdecl.side_keys(d, side), asker)
            skipped += not checked
        found += came_from(d, k, got)
    return found + undeclared(levels_of(keys, words), d, asker), skipped


def run(x, d, keys, words, env, say, iface=False):
    """Check the entries keys of d (X's declaration), then list its includes not resolved and its clashes -> exit code:
    0 none of mismatch, unresolved, clash; 1 some; 126 / 127 X takes no requests when a request entry is to be asked
    (said through say, nothing on stdout). iface: X is an interface file; no entry is asked, each counts as skipped."""
    if iface:
        found, skipped = [], len(keys)
    else:
        try:
            found, skipped = entries(x, d, keys, words, env)
        except Gone as g:
            say('%s (aos decl --check asks its help)' % g.args[1])
            return g.args[0]
    found += aosdecllink.unresolved(d) + aosdecllink.clashes(d)
    n = [sum(f[0] == kind for f in found) for kind in KINDS]
    print(''.join('%s\t%s\t%s\n' % f for f in found), end='')
    print('summary\t%d entries, %d checked, %d skipped\t%s'
          % (len(keys), len(keys) - skipped, skipped, ', '.join('%d %s' % (c, kind) for c, kind in zip(n, KINDS))))
    return FOUND if any(f[0] in BAD for f in found) else OK
