"""Name what a cost type is made of: its constants and errors, and the reading and validating of type.json."""

import json
import os
import re

KINDS = ('counter', 'gauge', 'peak', 'last', 'floor', 'label')
OPS = ('add', 'sub', 'merge', 'compare', 'scalar', 'convert')

OK, UNANSWERED, INVALID = 0, 1, 2
REASONS = {UNANSWERED: ('missing', 'unsupported', 'no_conversion'), INVALID: ('invalid',)}
_FORMAT = re.compile(r'[a-z][a-z0-9_]*(\.[a-z0-9_]+)+/v[0-9]+')
_INF = float('inf')


class OpError(Exception):
    """An operation refusal with a reason and optional missing paths, formats and detail."""

    def __init__(self, reason, missing=None, frm=None, to=None, detail=None):
        super().__init__(detail or reason)
        self.reason = reason
        self.missing = list(missing) if missing is not None else []
        self.frm = frm
        self.to = to
        self.detail = detail
        self.code = INVALID if reason == 'invalid' else UNANSWERED

    def reply(self):
        """Return the refusal as JSON, omitting unset keys and an empty missing list."""
        reply = {'reason': self.reason}
        if self.missing:
            reply['missing'] = self.missing
        for key, value in (('from', self.frm), ('to', self.to), ('detail', self.detail)):
            if value is not None:
                reply[key] = value
        return reply


class Broken(Exception):
    """A cost-type program failed to give a protocol reply; detail explains why."""

    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


def invalid(detail):
    """Raise OpError invalid with detail."""
    raise OpError('invalid', detail=detail)


def has_keys(obj, required, optional=()):
    """Return whether obj is a dict with all required keys and no keys outside required and optional."""
    return isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional)


def is_format(name):
    """Return whether name is a format name such as cost.money/v1."""
    return isinstance(name, str) and _FORMAT.fullmatch(name) is not None


def is_number(value):
    """Return whether value is a finite int or float, not a bool."""
    return type(value) is int or (type(value) is float and -_INF < value < _INF)


def _input_decls(decls, path):
    if not isinstance(decls, dict):
        invalid(f'{path} must be an object')
    for name, decl in decls.items():
        if not (isinstance(name, str) and has_keys(decl, ('required',), ('format',))
                and type(decl['required']) is bool and isinstance(decl.get('format', ''), str)):
            invalid(f'{path}.{name} needs boolean required and may have a string format')


def check_type(t):
    """Validate descriptor t; return None or raise OpError invalid."""
    if not has_keys(t, ('format', 'fields'), ('compare', 'scalar', 'inputs', 'to')):
        invalid('type.json needs format and fields and allows only compare, scalar, inputs and to besides them')
    if not is_format(t['format']):
        invalid('format must be a dotted name followed by /v and a version number')
    fields = t['fields']
    if not isinstance(fields, dict) or not fields:
        invalid('fields must be a non-empty object')
    for name, field in fields.items():
        if not (isinstance(name, str) and has_keys(field, ('kind',), ('unit', 'keep', 'decimal', 'enum'))
                and field['kind'] in KINDS):
            invalid(f'fields.{name} needs a valid kind and allows only unit, keep, decimal and enum besides it')
        label = field['kind'] == 'label'
        if not isinstance(field.get('unit', ''), str):
            invalid(f'fields.{name}.unit must be a string')
        if 'keep' in field and not (label and field['keep'] is True):
            invalid(f'fields.{name}.keep is allowed only as true on a label')
        if 'decimal' in field and not (not label and type(field['decimal']) is int and 0 <= field['decimal'] <= 18):
            invalid(f'fields.{name}.decimal needs an integer in 0..18 on a non-label field')
        enum = field.get('enum')
        if 'enum' in field and not (label and isinstance(enum, list) and enum and all(isinstance(v, str) for v in enum) and len(set(enum)) == len(enum)):
            invalid(f'fields.{name}.enum needs a non-empty list of distinct strings on a label')
    for op, names in (('compare', ('fields',)), ('scalar', ('sum', 'unit'))):
        if op not in t:
            continue
        rule, key = t[op], names[0]
        if not has_keys(rule, names) or not isinstance(rule.get('unit', ''), str):
            invalid(f'{op} must declare {", ".join(names)}; unit, if required, is a string')
        if not isinstance(rule[key], list) or any(
            not isinstance(name, str) or name not in fields or fields[name]['kind'] == 'label' for name in rule[key]
        ):
            invalid(f'{op}.{key} must list non-label fields')
    for key in ('inputs', 'to'):
        if not isinstance(t.get(key, {}), dict):
            invalid(f'{key} must be an object')
    for op, decls in t.get('inputs', {}).items():
        if op not in OPS:
            invalid(f'inputs.{op} is not a cost operation')
        _input_decls(decls, f'inputs.{op}')
    for target, rule in t.get('to', {}).items():
        if not is_format(target) or not has_keys(rule, (), ('inputs',)):
            invalid(f'to.{target} must name a target format and allow only inputs')
        _input_decls(rule.get('inputs', {}), f'to.{target}.inputs')


def _read_float(text):
    value = float(text)
    if not is_number(value):
        raise ValueError('number is out of range')
    return value


def _reject_constant(text):
    raise ValueError(f'{text} is not a JSON number')


def read_json(text):
    """Parse text as JSON with finite numbers only; raise ValueError or RecursionError."""
    return json.loads(text, parse_float=_read_float, parse_constant=_reject_constant)


def load(type_dir):
    """Read and return validated type.json from type_dir, or raise OpError invalid."""
    path = os.path.join(type_dir, 'type.json')
    try:
        with open(path, encoding='utf-8') as stream:
            t = read_json(stream.read())
    except (OSError, ValueError, RecursionError) as exc:
        raise OpError('invalid', detail=f'{path}: cannot read JSON ({exc})') from exc
    check_type(t)
    return t
