# aosdeclfields.py: the fields of one call in a declaration (aos-spec/base/decl-fields): what each field's value must be, and "One cost"; a value not as written there -> the entry is not declared.
# "The fields of a call" in decl-detail.md: unknown fields are ignored; the first field that does not fit is named.
import math
import numbers

ARG_TYPES = ('string', 'integer', 'number', 'bool', 'path', 'json')
IN_TYPES = ('text', 'json', 'bytes')
OUT_TYPES = IN_TYPES + ('lines', 'none')


def finite(n):      # JSON has no NaN or Infinity, though Python's reader takes them; an integer is finite however long
    return isinstance(n, numbers.Integral) or math.isfinite(n)


def is_cost(v):
    """One cost ("One cost" in aos-spec/base/cost): a number, [low, high] with low not above high, null, a string, or an object of costs."""
    if isinstance(v, bool):
        return False
    if v is None or isinstance(v, str):
        return True
    if isinstance(v, numbers.Real):
        return finite(v)
    if isinstance(v, list):
        return (len(v) == 2 and all(isinstance(n, numbers.Real) and not isinstance(n, bool) and finite(n) for n in v)
                and v[0] <= v[1])
    return isinstance(v, dict) and all(is_cost(c) for c in v.values())


_str = lambda v: isinstance(v, str)      # noqa: E731 (the checks of a field's value)
_bool = lambda v: isinstance(v, bool)      # noqa: E731
_strs = lambda v: isinstance(v, list) and all(isinstance(s, str) for s in v)      # noqa: E731
_schema = lambda v: isinstance(v, (dict, bool))      # noqa: E731


def _fields(v, checks):
    """None when every known field of the object v has a value its check takes, else the first field that does not."""
    if not isinstance(v, dict):
        return '(not an object)'
    return next((k for k, ok in checks.items() if k in v and not ok(v[k])), None)


ARG = {'name': _str, 'flag': _str, 'type': lambda v: v in ARG_TYPES, 'required': _bool, 'many': _bool,
       'enum': lambda v: isinstance(v, list), 'value': lambda v: v == 'optional', 'dashdash': _bool,
       'help': _str, 'usage': _str}
STDIN = {'type': lambda v: v in IN_TYPES, 'schema': _schema, 'required': _bool, 'help': _str}
STDOUT = {'type': lambda v: v in OUT_TYPES, 'schema': _schema, 'last': _str, 'help': _str}


def _args(v):
    return isinstance(v, list) and all(_fields(a, ARG) is None for a in v)


def _exit(v):
    return isinstance(v, dict) and all(k.isascii() and k.isdigit() and isinstance(s, str) for k, s in v.items())


FIELDS = {'help': _str, 'usage': _str, 'args': _args, 'stdin': lambda v: v is None or _fields(v, STDIN) is None,
          'stdout': lambda v: _fields(v, STDOUT) is None, 'exit': _exit, 'changes': _bool, 'needs': _strs,
          'cost': is_cost, 'example': _str, 'spec': _str, 'name': _str}


def bad_field(v):
    """None when the entry v is as decl-fields.md writes it; else which field is not ('(not an object)' for v itself)."""
    return _fields(v, FIELDS)
