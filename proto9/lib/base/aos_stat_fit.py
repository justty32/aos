"""Check whether a cost type folder fits a cost concept and whether a stat fits a type."""

import json
import math
import os
from decimal import Decimal
from fractions import Fraction

import aos_stat

_OK = 0
_SUM_KINDS = ('counter', 'gauge')
_MIRROR = {'smaller': 'bigger', 'bigger': 'smaller', 'equal': 'equal', 'incomparable': 'incomparable'}


def _one_line(text):
    return ' '.join(str(text).splitlines())


def _problem(op, exc):
    if isinstance(exc, aos_stat.Broken):
        return f'broken: {_one_line(exc.detail)}'
    extra = exc.detail or ', '.join(exc.missing)
    return f'{op}: {exc.reason}' + (f': {_one_line(extra)}' if extra else '')


def _read_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('number is out of range')
    return value


def _reject_constant(text):
    raise ValueError(f'{text} is not a JSON number')


def _read_json(path):
    with open(path, encoding='utf-8') as stream:
        return json.load(stream, parse_float=_read_float, parse_constant=_reject_constant)


def read_samples(type_dir):
    """Read samples.json from type_dir; return (list of objects, '') or ([], problem)."""
    path = os.path.join(type_dir, 'samples.json')
    try:
        samples = _read_json(path)
    except (OSError, ValueError, RecursionError) as exc:
        return [], f'samples.json: cannot read JSON ({_one_line(exc)})'
    if not isinstance(samples, list) or not all(isinstance(sample, dict) for sample in samples):
        return [], 'samples.json: expected an array of objects'
    return samples, ''


def has_op(bound, op):
    """Return whether the bound type declares op or has a dot program for it, even a broken link."""
    return op in bound.t or os.path.lexists(os.path.join(bound.dir, '.' + op))


def _successes(samples, *ops):
    for sample in samples:
        code = sample.get('exit')
        if type(code) is int and code == _OK and sample.get('op') in ops:
            yield sample


def _request(sample, *keys):
    request = sample.get('request')
    if not isinstance(request, dict) or any(key not in request for key in keys):
        raise aos_stat.OpError('invalid', detail=f'sample request must contain {", ".join(keys)}')
    return request


def comparable(bound, samples):
    """Check a bound type's compare support, successful samples and compare laws; return '' or a problem."""
    if not has_op(bound, 'compare'):
        return 'compare: no rule or program'
    cases = list(_successes(samples, 'compare'))
    if not cases:
        return 'compare: need an exit-0 sample'
    for sample in cases:
        try:
            request = _request(sample, 'a', 'b')
            a, b, inputs = request['a'], request['b'], request.get('inputs')
            order = bound.compare(a, b, inputs)
            reverse = bound.compare(b, a, inputs)
            if reverse != _MIRROR[order]:
                return f'compare: swapping operands gave {reverse}, expected {_MIRROR[order]}'
            for key, stat in (('a', a), ('b', b)):
                try:
                    same = bound.compare(stat, stat, inputs)
                except aos_stat.OpError as exc:
                    if exc.reason == 'missing':
                        continue
                    raise
                if same != 'equal':
                    return f'compare: operand {key} compared with itself gave {same}, expected equal'
        except (aos_stat.OpError, aos_stat.Broken) as exc:
            return _problem('compare', exc)
    return ''


def _json_equal(a, b):
    if type(a) is bool or type(b) is bool:
        return a is b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[key], b[key]) for key in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    return a == b


def addable(bound, samples):
    """Check for a sum field and an exit-0 add or merge sample, and test merge order; return '' or a problem."""
    if not any(field['kind'] in _SUM_KINDS for field in bound.t['fields'].values()):
        return 'addable: need a counter or gauge field'
    cases = list(_successes(samples, 'add', 'merge'))
    if not cases:
        return 'addable: need an exit-0 add or merge sample'
    for sample in cases:
        op = sample['op']
        try:
            if op == 'add':
                request = _request(sample, 'a', 'b')
                items = [request['a'], request['b']]
            else:
                request = _request(sample, 'items')
                items = request['items']
            op = 'merge'
            inputs = request.get('inputs')
            forward = bound.merge(items, inputs)
            backward = bound.merge(list(reversed(items)), inputs)
        except (aos_stat.OpError, aos_stat.Broken) as exc:
            return _problem(op, exc)
        if not _json_equal(forward, backward):
            return 'merge: reversing the items changed the result'
    return ''


def _number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _equal_value(actual, expected, places):
    if not _number(actual):
        return False
    if places is None:
        return actual == expected
    # Fractions preserve the full decimal difference regardless of the Decimal context.
    actual = Fraction(Decimal(str(actual)))
    expected = Fraction(Decimal(str(expected)))
    return abs(actual - expected) <= Fraction(1, 2 * 10**places)


def subtractable(bound, samples):
    """Require an exit-0 sub sample and test that sub undoes add on sum fields; return '' or a problem."""
    if not any(_successes(samples, 'sub')):
        return 'sub: need an exit-0 sample'
    for sample in _successes(samples, 'add'):
        op = 'add'
        try:
            request = _request(sample, 'a', 'b')
            a, b, inputs = request['a'], request['b'], request.get('inputs')
            c = bound.add(a, b, inputs)
            op = 'sub'
            d = bound.sub(a, c, inputs)
        except (aos_stat.OpError, aos_stat.Broken) as exc:
            return _problem(op, exc)
        for name, field in bound.t['fields'].items():
            if field['kind'] not in _SUM_KINDS:
                continue
            av, bv, cv = (stat['value'].get(name) for stat in (a, b, c))
            if all(map(_number, (av, bv, cv))) and not _equal_value(d['value'].get(name), bv, field.get('decimal')):
                return f'sub: value.{_one_line(name)} did not recover the second add operand'
    return ''


def scalar(bound, samples):
    """Check scalar support, an exit-0 scalar sample and the scalar law; return '' or a problem."""
    if not has_op(bound, 'scalar'):
        return 'scalar: no rule or program'
    if not any(_successes(samples, 'scalar')):
        return 'scalar: need an exit-0 sample'
    for sample in samples:
        try:
            problem = aos_stat.scalar_law(bound, sample)
        except (aos_stat.OpError, aos_stat.Broken) as exc:
            return _problem('scalar', exc)
        if problem:
            return _one_line(problem)
    return ''


def reaches(bound, samples, target_dir):
    """Check whether the bound type is or can convert to target_dir on its samples; return '' or a problem."""
    try:
        target_t = aos_stat.load(target_dir)
    except (aos_stat.OpError, aos_stat.Broken) as exc:
        return _problem('target type', exc)
    target = target_t['format']
    if bound.t['format'] == target:
        return ''
    if target not in bound.t.get('to', {}):
        return f'convert: no declaration for {target}'
    found = False
    for sample in _successes(samples, 'convert'):
        try:
            request = _request(sample, 'to')
            if request['to'] != target:
                continue
            found = True
            _request(sample, 'a')
            reply = bound.convert(request['a'], target, request.get('inputs'))
            aos_stat.check(target_t, reply)
        except (aos_stat.OpError, aos_stat.Broken) as exc:
            return _problem('convert', exc)
    return '' if found else f'convert: need an exit-0 sample to {target}'


def value_fits(type_dir, stat_path):
    """Read stat_path and check it against type_dir; return '' or a read or validation problem."""
    try:
        stat = _read_json(stat_path)
    except (OSError, ValueError, RecursionError) as exc:
        return f'stat: cannot read JSON ({_one_line(exc)})'
    try:
        aos_stat.check(aos_stat.load(type_dir), stat)
    except (aos_stat.OpError, aos_stat.Broken) as exc:
        return _problem('stat', exc)
    return ''
