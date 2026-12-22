"""Apply cost-type operations to stats, raising OpError for refusals and Broken for program failures."""

import decimal
import json
import os
import re
import signal
import subprocess

KINDS = ('counter', 'gauge', 'peak', 'last', 'floor', 'label')
OPS = ('add', 'sub', 'merge', 'compare', 'scalar', 'convert')
ORDERS = ('smaller', 'equal', 'bigger', 'incomparable')
PROGRAMS = tuple('.' + op for op in OPS)

_OK, _UNANSWERED, _INVALID = 0, 1, 2
_REASONS = {_UNANSWERED: ('missing', 'unsupported', 'no_conversion'), _INVALID: ('invalid',)}
_FORMAT = re.compile(r'[a-z][a-z0-9_]*(\.[a-z0-9_]+)+/v[0-9]+')
_AT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{3})?Z')
_ARGS = {'add': ('a', 'b'), 'sub': ('earlier', 'later'), 'merge': ('items',),
         'compare': ('a', 'b'), 'scalar': ('a',), 'convert': ('a', 'to')}
_ABSENT = object()
_INF = float('inf')
_TIMEOUT = 5  # seconds


class OpError(Exception):
    """An operation refusal with a reason and optional missing paths, formats and detail."""

    def __init__(self, reason, missing=None, frm=None, to=None, detail=None):
        super().__init__(detail or reason)
        self.reason = reason
        self.missing = list(missing) if missing is not None else []
        self.frm = frm
        self.to = to
        self.detail = detail
        self.code = _INVALID if reason == 'invalid' else _UNANSWERED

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


def _invalid(detail):
    raise OpError('invalid', detail=detail)


def _keys(obj, required, optional=()):
    return isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional)


def _format(name):
    return isinstance(name, str) and _FORMAT.fullmatch(name) is not None


def _number(value):
    return type(value) is int or (type(value) is float and -_INF < value < _INF)


def _input_decls(decls, path):
    if not isinstance(decls, dict):
        _invalid(f'{path} must be an object')
    for name, decl in decls.items():
        if not (isinstance(name, str) and _keys(decl, ('required',), ('format',))
                and type(decl['required']) is bool and isinstance(decl.get('format', ''), str)):
            _invalid(f'{path}.{name} needs boolean required and may have a string format')


def check_type(t):
    """Validate descriptor t; return None or raise OpError invalid."""
    if not _keys(t, ('format', 'fields'), ('compare', 'scalar', 'inputs', 'to')):
        _invalid('type.json needs format and fields and allows only compare, scalar, inputs and to besides them')
    if not _format(t['format']):
        _invalid('format must be a dotted name followed by /v and a version number')
    fields = t['fields']
    if not isinstance(fields, dict) or not fields:
        _invalid('fields must be a non-empty object')
    for name, field in fields.items():
        if not (isinstance(name, str) and _keys(field, ('kind',), ('unit', 'keep', 'decimal'))
                and field['kind'] in KINDS):
            _invalid(f'fields.{name} needs a valid kind and allows only unit, keep and decimal besides it')
        label = field['kind'] == 'label'
        if not isinstance(field.get('unit', ''), str):
            _invalid(f'fields.{name}.unit must be a string')
        if 'keep' in field and not (label and field['keep'] is True):
            _invalid(f'fields.{name}.keep is allowed only as true on a label')
        if 'decimal' in field and not (not label and type(field['decimal']) is int and 0 <= field['decimal'] <= 18):
            _invalid(f'fields.{name}.decimal needs an integer in 0..18 on a non-label field')
    for op, names in (('compare', ('fields',)), ('scalar', ('sum', 'unit'))):
        if op not in t:
            continue
        rule, key = t[op], names[0]
        if not _keys(rule, names) or not isinstance(rule.get('unit', ''), str):
            _invalid(f'{op} must declare {", ".join(names)}; unit, if required, is a string')
        if not isinstance(rule[key], list) or any(
            not isinstance(name, str) or name not in fields or fields[name]['kind'] == 'label' for name in rule[key]
        ):
            _invalid(f'{op}.{key} must list non-label fields')
    for key in ('inputs', 'to'):
        if not isinstance(t.get(key, {}), dict):
            _invalid(f'{key} must be an object')
    for op, decls in t.get('inputs', {}).items():
        if op not in OPS:
            _invalid(f'inputs.{op} is not a cost operation')
        _input_decls(decls, f'inputs.{op}')
    for target, rule in t.get('to', {}).items():
        if not _format(target) or not _keys(rule, (), ('inputs',)):
            _invalid(f'to.{target} must name a target format and allow only inputs')
        _input_decls(rule.get('inputs', {}), f'to.{target}.inputs')


def _read_float(text):
    value = float(text)
    if not _number(value):
        raise ValueError('number is out of range')
    return value


def _reject_constant(text):
    raise ValueError(f'{text} is not a JSON number')


def _read_json(text):
    return json.loads(text, parse_float=_read_float, parse_constant=_reject_constant)


def load(type_dir):
    """Read and return validated type.json from type_dir, or raise OpError invalid."""
    path = os.path.join(type_dir, 'type.json')
    try:
        with open(path, encoding='utf-8') as stream:
            t = _read_json(stream.read())
    except (OSError, ValueError, RecursionError) as exc:
        raise OpError('invalid', detail=f'{path}: cannot read JSON ({exc})') from exc
    check_type(t)
    return t


def check(t, stat):
    """Check a stat against validated descriptor t; return None or raise OpError invalid."""
    if not isinstance(stat, dict) or stat.get('format') != t['format']:
        _invalid(f'stat must have format {t["format"]}')
    value = stat.get('value')
    if not isinstance(value, dict):
        _invalid('stat.value must be an object')
    for name, field in t['fields'].items():
        entry = value.get(name)
        label = field['kind'] == 'label'
        if entry is not None and not (isinstance(entry, str) if label else _number(entry)):
            _invalid(f'stat.value.{name} must be a {"string" if label else "number"} or null')


def _decimal(value):
    return decimal.Decimal(value if type(value) is int else repr(value))


def _calculate(op, values):
    if op in ('add', 'merge'):
        return sum(values)
    if op == 'sub':
        return values[1] - values[0]
    if op == 'peak':
        return max(values)
    if op == 'floor':
        return min(values)
    return values[-1]


def _arithmetic(op, values, places, path):
    try:
        if places is None:
            result = _calculate(op, values)
        else:
            values = [_decimal(value) for value in values]
            # Keep all digits through arithmetic, then round only the final result.
            high = max(value.adjusted() for value in values)
            low = min(-places, *(value.as_tuple().exponent for value in values))
            precision = max(1, high - low + len(str(len(values))) + 1)
            with decimal.localcontext(decimal.Context(prec=precision, rounding=decimal.ROUND_HALF_EVEN)):
                result = float(_calculate(op, values).quantize(decimal.Decimal(f'1e-{places}')))
    except (OverflowError, decimal.DecimalException) as exc:
        raise OpError('invalid', detail=f'{path}: result is out of range') from exc
    if not _number(result):
        _invalid(f'{path}: result is not a finite number')
    return result


def _combine(t, op, items):
    value = {}
    for name, field in t['fields'].items():
        kind = field['kind']
        if (op == 'sub' and kind in ('peak', 'floor')) or (op == 'merge' and kind == 'last'):
            continue
        entries = [item['value'].get(name, _ABSENT) for item in items]
        if all(entry is _ABSENT for entry in entries):
            continue
        if kind == 'label':
            if any(entry != entries[0] for entry in entries[1:]):
                _invalid(f'label {name} must be equal in all operands')
            value[name] = entries[0]
        elif any(entry is _ABSENT or entry is None for entry in entries):
            value[name] = None
        else:
            action = kind if kind in ('peak', 'floor', 'last') else op
            value[name] = _arithmetic(action, entries, field.get('decimal'), f'value.{name}')
    return {'format': t['format'], 'value': value}


def _check_items(t, items, allow_empty=False):
    if not isinstance(items, list):
        _invalid('items must be an array of stats')
    if not items and not allow_empty:
        _invalid('merge needs at least one stat')
    for item in items:
        check(t, item)


def add(t, a, b):
    """Add stats a and b in sequence by kind; return a stat or raise OpError invalid."""
    check(t, a)
    check(t, b)
    return _combine(t, 'add', [a, b])


def sub(t, earlier, later):
    """Subtract earlier from later by kind; return a stat or raise OpError invalid."""
    check(t, earlier)
    check(t, later)
    return _combine(t, 'sub', [earlier, later])


def merge(t, items):
    """Merge a non-empty list of stats by kind; return a stat or raise OpError invalid."""
    _check_items(t, items)
    return _combine(t, 'merge', items)


def merge_by(t, items, by):
    """Group stats by labels in by; return merged stats in first-seen order, or raise OpError invalid."""
    _check_items(t, items, allow_empty=True)
    labels = {name for name, field in t['fields'].items() if field['kind'] == 'label'}
    if not isinstance(by, (list, tuple)) or any(not isinstance(name, str) or name not in labels for name in by):
        _invalid('by must list label fields')
    drop = labels.difference(by)
    for name, field in t['fields'].items():
        if name in drop and field.get('keep'):
            _invalid(f'label {name} must be kept in by')
    groups = {}
    for item in items:
        value = item['value']
        key = tuple(value.get(name, _ABSENT) for name in by)
        projected = {name: entry for name, entry in value.items() if name not in drop}
        groups.setdefault(key, []).append({'value': projected})
    return [_combine(t, 'merge', group) for group in groups.values()]


def _check_inputs(t, op, inputs, target=None):
    inputs = {} if inputs is None else inputs
    if not isinstance(inputs, dict):
        _invalid('inputs must be an object')
    decls = list(t.get('inputs', {}).get(op, {}).items())
    if op == 'convert':
        decls += list(t['to'][target].get('inputs', {}).items())
    missing = dict.fromkeys(f'inputs.{name}' for name, decl in decls if decl['required'] and name not in inputs)
    if missing:
        raise OpError('missing', missing=missing)
    for name, decl in decls:
        if 'format' in decl and name in inputs:
            reading = inputs[name]
            if not (_keys(reading, ('format', 'value')) and reading['format'] == decl['format']
                    and isinstance(reading['value'], dict)):
                _invalid(f'inputs.{name} must have format {decl["format"]} and an object value')
    return inputs


def _holes(operands):
    missing = dict.fromkeys(f'{key}.value.{n}' for key, stat, fields in operands for n in fields if stat['value'].get(n) is None)
    if missing:
        raise OpError('missing', missing=missing)


def _compare(t, a, b):
    fields = t['compare']['fields']
    labels = [name for name, field in t['fields'].items() if field['kind'] == 'label' and (name in a['value'] or name in b['value'])]
    _holes((('a', a, fields + labels), ('b', b, fields + labels)))
    av, bv = a['value'], b['value']
    if any(av[name] != bv[name] for name in labels):
        return 'incomparable'
    smaller = bigger = False
    for name in fields:
        x, y = av[name], bv[name]
        if 'decimal' in t['fields'][name]:
            x, y = _decimal(x), _decimal(y)
        smaller = smaller or x < y
        bigger = bigger or x > y
    if smaller and bigger:
        return 'incomparable'
    return 'smaller' if smaller else 'bigger' if bigger else 'equal'


def _scalar(t, a):
    fields = t['scalar']['sum']
    _holes((('a', a, fields),))
    places = max((t['fields'][n].get('decimal', -1) for n in fields), default=-1)
    number = _arithmetic('add', [a['value'][n] for n in fields], None if places < 0 else places, 'scalar.number')
    return {'number': number, 'unit': t['scalar']['unit']}


def compare(t, a, b, inputs=None):
    """Return the declared order of a and b with inputs, or raise OpError invalid, unsupported or missing."""
    check(t, a)
    check(t, b)
    if 'compare' not in t:
        raise OpError('unsupported')
    _check_inputs(t, 'compare', inputs)
    return _compare(t, a, b)


def scalar(t, a, inputs=None):
    """Return the declared number and unit for a with inputs, or raise OpError invalid, unsupported or missing."""
    check(t, a)
    if 'scalar' not in t:
        raise OpError('unsupported')
    _check_inputs(t, 'scalar', inputs)
    return _scalar(t, a)


def _at_key(at):
    # Equal widths keep UTC timestamps in chronological order.
    return at[:19] + (at[19:-1] or '.000')


def diff(t, earlier, later, sub_fn=None):
    """Return a diff via sub or sub_fn, None on a continuity break, or raise an operand or sub failure."""
    for snap in (earlier, later):
        if not (isinstance(snap, dict) and _format(snap.get('format')) and isinstance(snap.get('value'), dict)):
            _invalid('snapshots need a format and an object value')
        if not all(isinstance(snap.get(k), str) for k in ('series', 'epoch', 'at')) or not _AT.fullmatch(snap['at']):
            _invalid('snapshots need string series and epoch and a UTC at time')
    if earlier['format'] != later['format']:
        return None
    for snap in (earlier, later):
        check(t, snap)
    if any(earlier[k] != later[k] for k in ('series', 'epoch')) or _at_key(earlier['at']) > _at_key(later['at']):
        return None
    holes, absent = {}, set()
    for name, field in t['fields'].items():
        if field['kind'] != 'counter':
            continue
        a = earlier['value'].get(name, _ABSENT)
        b = later['value'].get(name, _ABSENT)
        if a is b is _ABSENT:
            absent.add(name)
        elif a in (_ABSENT, None) or b in (_ABSENT, None):
            holes[name] = None
        elif (_decimal(a) > _decimal(b) if 'decimal' in field else a > b):
            return None
    a, b = ({'format': snap['format'], 'value': snap['value']} for snap in (earlier, later))
    stat = sub(t, a, b) if sub_fn is None else sub_fn(a, b)
    value = {name: entry for name, entry in stat['value'].items() if name not in absent}
    value.update(holes)
    return {'format': stat['format'], 'from': earlier['at'], 'to': later['at'], 'value': value}


def _refuse(name, code, reply):
    if not (_keys(reply, ('reason',), ('missing', 'from', 'to', 'detail')) and reply['reason'] in _REASONS[code]
            and all(isinstance(reply.get(key, ''), str) for key in ('from', 'to', 'detail'))):
        raise Broken(f'{name}: invalid refusal reply for exit {code}')
    missing = reply.get('missing', [])
    if not isinstance(missing, list) or not all(isinstance(key, str) for key in missing):
        raise Broken(f'{name}: missing must be an array of paths')
    raise OpError(reply['reason'], missing, reply.get('from'), reply.get('to'), reply.get('detail'))


def _program_reply(t, op, target, code, reply, name):
    if not isinstance(reply, dict):
        raise Broken(f'{name}: stdout must be one JSON object')
    if code != _OK:
        _refuse(name, code, reply)
    if op == 'compare':
        if _keys(reply, ('order',)) and reply['order'] in ORDERS:
            return reply['order']
    elif op == 'scalar':
        if _keys(reply, ('number', 'unit')) and _number(reply['number']) and isinstance(reply['unit'], str):
            return reply
    elif (_keys(reply, ('format', 'value')) and reply['format'] == (target if op == 'convert' else t['format'])
          and isinstance(reply['value'], dict)):
        if reply['format'] == t['format']:
            try:
                check(t, reply)
            except OpError as exc:
                raise Broken(f'{name}: {exc.detail}') from exc
        elif any(v is not None and not isinstance(v, str) and not _number(v) for v in reply['value'].values()):
            raise Broken(f'{name}: converted fields must be strings, numbers or null')
        return reply
    raise Broken(f'{name}: invalid success reply for {op}')


def _run(bound, op, path, request):
    name = '.' + op
    try:
        data = json.dumps(request, allow_nan=False).encode('utf-8')
    except (TypeError, ValueError, RecursionError) as exc:
        raise OpError('invalid', detail=f'{name}: request must be JSON ({exc})') from exc
    try:
        pipe = subprocess.PIPE
        with subprocess.Popen([path], stdin=pipe, stdout=pipe, stderr=pipe, cwd=bound.dir, start_new_session=True) as proc:
            try:
                stdout, _ = proc.communicate(data, timeout=bound.timeout)
            except subprocess.TimeoutExpired as exc:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass  # The group already exited.
                proc.communicate()
                raise Broken(f'{name}: timed out after {bound.timeout} seconds') from exc
        code = proc.returncode
    except (OSError, ValueError) as exc:
        raise Broken(f'{name}: cannot run program ({exc})') from exc
    if code != _OK and code not in _REASONS:
        raise Broken(f'{name}: unexpected exit {code}')
    try:
        reply = _read_json(stdout.decode('utf-8'))
    except (ValueError, RecursionError) as exc:
        raise Broken(f'{name}: stdout is not one JSON object ({exc})') from exc
    return _program_reply(bound.t, op, request.get('to'), code, reply, name)


class Bound:
    """Operations bound to a type folder, raising OpError or Broken on failure."""

    def __init__(self, type_dir, timeout=_TIMEOUT):
        self.dir = os.path.abspath(type_dir)
        self.t = load(self.dir)
        self.timeout = timeout

    def _call(self, op, *operands, inputs):
        t = self.t
        target = None
        if op == 'merge':
            _check_items(t, operands[0])
        elif op == 'convert':
            a, target = operands
            check(t, a)
            if not isinstance(target, str):
                _invalid('to must be a format string')
            if target not in t.get('to', {}):
                raise OpError('no_conversion', frm=t['format'], to=target)
        else:
            for stat in operands:
                check(t, stat)
        path = os.path.join(self.dir, '.' + op)
        program = os.path.lexists(path)
        if not program and op not in ('add', 'sub', 'merge') and op not in t:
            raise OpError('unsupported')
        inputs = _check_inputs(t, op, inputs, target)
        if program:
            return _run(self, op, path, dict(zip(_ARGS[op], operands), inputs=inputs))
        if op == 'compare':
            return _compare(t, *operands)
        if op == 'scalar':
            return _scalar(t, *operands)
        return _combine(t, op, operands[0] if op == 'merge' else operands)

    def add(self, a, b, inputs=None):
        """Add stats a and b with inputs; return a stat or raise OpError or Broken."""
        return self._call('add', a, b, inputs=inputs)

    def sub(self, earlier, later, inputs=None):
        """Subtract earlier from later with inputs; return a stat or raise OpError or Broken."""
        return self._call('sub', earlier, later, inputs=inputs)

    def merge(self, items, inputs=None):
        """Merge a list of stats with inputs; return a stat or raise OpError or Broken."""
        return self._call('merge', items, inputs=inputs)

    def compare(self, a, b, inputs=None):
        """Return the order of a and b with inputs, or raise OpError or Broken."""
        return self._call('compare', a, b, inputs=inputs)

    def scalar(self, a, inputs=None):
        """Return a number and unit for a with inputs, or raise OpError or Broken."""
        return self._call('scalar', a, inputs=inputs)

    def convert(self, a, to, inputs=None):
        """Return stat a in format to using inputs, or raise OpError or Broken."""
        return self._call('convert', a, to, inputs=inputs)

    def diff(self, earlier, later, inputs=None):
        """Diff snapshots via bound sub with inputs; return a diff, None on a break, or raise OpError or Broken."""
        return diff(self.t, earlier, later, lambda a, b: self.sub(a, b, inputs))


def ops(type_dir, timeout=_TIMEOUT):
    """Bind type_dir with a timeout in seconds; return Bound or raise OpError invalid."""
    return Bound(type_dir, timeout)


def _sample_request(sample):
    if not _keys(sample, ('op', 'request', 'exit', 'reply'), ('note',)) or sample['op'] not in OPS:
        _invalid('sample must name an operation, request, exit and reply')
    op, request, code, reply = (sample[k] for k in ('op', 'request', 'exit', 'reply'))
    if type(code) is not int or code not in (_OK, _UNANSWERED, _INVALID) or not isinstance(reply, dict):
        _invalid('sample needs exit 0, 1 or 2 and an object reply')
    if not _keys(request, _ARGS[op], ('inputs',)):
        _invalid(f'{op} request needs {", ".join(_ARGS[op])} and may include inputs')
    return op, request


def _json_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    return a == b


def run_sample(bound, sample):
    """Run one sample through bound; return an empty string on match or a failure explanation."""
    try:
        op, request = _sample_request(sample)
    except OpError as exc:
        return exc.detail
    try:
        reply = getattr(bound, op)(**request)
        if op == 'compare':
            reply = {'order': reply}
        code = _OK
    except OpError as exc:
        code, reply = exc.code, exc.reply()
    except Broken as exc:
        return f'broken: {exc.detail}'
    if code != sample['exit']:
        return f'{op}: expected exit {sample["exit"]}, got {code}'
    expected = sample['reply']
    actual = reply if code == _OK else {k: reply[k] for k in expected if k in reply}
    return '' if _json_equal(expected, actual) else f'{op}: expected {expected!r}, got {reply!r}'


def scalar_law(bound, sample):
    """Check an ordered compare sample via bound; return an empty string or a law or program failure."""
    try:
        op, request = _sample_request(sample)
    except OpError as exc:
        return exc.detail
    if op != 'compare':
        return ''
    try:
        order = bound.compare(**request)
    except OpError:
        return ''
    except Broken as exc:
        return f'broken: {exc.detail}'
    if order not in ('smaller', 'bigger'):
        return ''
    try:
        a, b = (bound.scalar(request[k], request.get('inputs')) for k in ('a', 'b'))
    except OpError as exc:
        return '' if exc.reason in ('unsupported', 'missing') else f'scalar: {exc}'
    except Broken as exc:
        return f'broken: {exc.detail}'
    if order == 'smaller':
        a, b = b, a
    return 'scalar contradicts compare' if a['unit'] == b['unit'] and a['number'] < b['number'] else ''
