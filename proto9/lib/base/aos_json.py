# aos_json.py: reading JSON that comes from outside aos, refused when it is nested more than 100 deep: "JSON from outside is at most 100 deep" in aos-spec/impl.
# Python itself reads 100000 levels; written back with an indent such a value grows with the square of its depth, and what walks or copies it by recursion fails.
# Not for what aos wrote itself (save.json, the event a hook gets, the request a llm gets). Imports nothing of aos.
import json

DEEP = 100


class TooDeep(ValueError):
    """The text is JSON, but nested more than DEEP levels (or too deep for Python to read at all)."""

    def __init__(self):
        super().__init__(f'nested more than {DEEP} deep')


def too_deep(v, around=0):
    """True when v, as json.loads gives it, is nested more than DEEP + around levels (each dict and list is one). No recursion."""
    level = [v] if isinstance(v, (dict, list)) else []
    for _ in range(DEEP + around):
        if not level:
            return False
        level = [x for c in level for x in (c.values() if isinstance(c, dict) else c) if isinstance(x, (dict, list))]
    return bool(level)


def loads(text, around=0, **kw):
    """json.loads(text, **kw), and TooDeep (a ValueError) for a value nested more than DEEP levels. around: the levels a program
    of ours puts around the outside part (a call's "args" in a llm's reply are 3 down), so what one door took the next takes too."""
    try:
        v = json.loads(text, **kw)
    except RecursionError:
        raise TooDeep from None
    if too_deep(v, around):
        raise TooDeep
    return v


def load(fh, around=0, **kw):
    """loads of what the open file fh holds."""
    return loads(fh.read(), around, **kw)


def copy(v):
    """A copy of the JSON value v, however deep (copy.deepcopy fails at some hundred levels: one entry an older version had taken
    into the history made every round fail)."""
    return json.loads(json.dumps(v))
