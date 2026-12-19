# aosdeclclaim.py: which interfaces a running body's entries claim (aos-spec/base/decl-include): the include items, and the extras left once what each gives is dropped.
# The writer claims what its rows cover. For each interface in KNOWN, mounted where its row says: when every key it gives
# (flattened as any reader does, aosdeclflat; keys whose last word is help aside) is among the file's entries, the file
# includes it, and each entry whose every field the included entry already has, equal, is dropped; the rest stay as
# the extras, laid over by the reader (own fields win). An interface that cannot be found or read is not claimed (the
# reader's lines about it are not said here), and nothing is claimed when the file read back would not give every key
# and field the full rows give: then the declaration is written in full, as it was before interfaces.
import aosdeclflat
from aosdeclload import Decl

HELP = 'help'
NAME = 'the declaration being written'      # how the reader's lines would name it (they are compared, never said)


def fixed(at):
    """Mounted at the words at ('' unmounted), whatever the file holds."""
    return lambda calls: [at]


def ending(word):
    """Mounted at each level that the file has a request key ending in word for: the words after "req", in the order
    the keys come (ext, agent ext, eca claude ext, ...)."""
    def levels(calls):
        out = []
        for k in calls:
            w = k.split(' ')
            if len(w) > 1 and w[0] == 'req' and w[-1] == word and ' '.join(w[1:]) not in out:
                out.append(' '.join(w[1:]))
        return out
    return levels


# The interfaces a writer knows: (address, where it is mounted in a file), one row an interface, in the order the
# file's "include" lists them.
KNOWN = (
    ('aos-spec/proc', fixed('')),
    ('aos-spec/base/ext', ending('ext')),
    ('aos-spec/agent/timer', fixed('agent timer')),
)


def flat(d, env):
    """The declaration d as a reader flattens it -> ({key: fields}, [the reader's lines about it])."""
    out = Decl(None)
    got = aosdeclflat.flatten(d, NAME, '/', env, [], [], out)
    return {k: v[0] for k, v in got.items()}, out.problems


def gives(item, env):
    """The include item -> {key: fields} it brings in, or None when it cannot be found or read as it is written."""
    got, probs = flat({'decl': 1, 'calls': {}, 'include': [item]}, env)
    return None if probs else got


def has(big, small):
    """Every field of small is in big, with an equal value."""
    return all(f in big and aosdeclflat.same(small[f], big[f]) for f in small)


def superset(old, new, env):
    """new, read back, gives every key old gives, each with every field of old's and the same value, and the reader
    says nothing of new it would not say of old."""
    a, pa = flat(old, env)
    b, pb = flat(new, env)
    return all(p in pa for p in pb) and all(k in b and has(b[k], e) for k, e in a.items())


def claimed(d, env):
    """The declaration d written in full ({"decl", "from", "calls"}) -> the same with "include" (after "from") and only
    the extras in "calls"; d itself when it claims nothing, already includes, or claiming would lose something.
    env: where aos-spec/ addresses are looked up (AOS_IFACE_DEFS, AOS_HOME)."""
    calls = d.get('calls', {})
    if 'include' in d:
        return d
    items, given = [], {}
    for addr, where in KNOWN:
        for at in where(calls):
            it = {'path': addr, 'at': at} if at else addr
            got = gives(it, env)
            if got is None or not all(k in calls for k in got if k.split(' ')[-1] != HELP):
                continue
            items.append(it)
            for k, e in got.items():
                given.setdefault(k, []).append(e)
    if not items:
        return d
    extras = {k: e for k, e in calls.items() if not any(has(g, e) for g in given.get(k, ()))}
    new = {k: v for k, v in d.items() if k != 'calls'}
    new.update({'include': items, 'calls': extras})
    return new if superset(d, new, env) else d
