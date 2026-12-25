# aos_data.py: reading what a source folder and a tool hold -- the find-a-file rule and role JSON (agent source), a small JSON Schema subset (validate), tooldef reading (read_tooldef, TOOL_NAME).
import json, os, re, subprocess

import aos_json
import aos_path
from aos_caller import run_capture
from aos_mt import runnable


# ---------- agent source (aos-spec/agent/source): find-a-file rule, role JSON ----------

def find_named(d, name):
    """N > N.json > N.md > N.txt > other N.* (sorted). Only regular files count."""
    try:
        names = os.listdir(d)
    except OSError:
        return None

    def f(n):
        return n in names and os.path.isfile(os.path.join(d, n))
    for c in (name, name + '.json', name + '.md', name + '.txt'):
        if f(c):
            return os.path.join(d, c)
    rest = sorted(n for n in names if n.startswith(name + '.') and f(n))
    return os.path.join(d, rest[0]) if rest else None


def is_entry(v):
    return isinstance(v, dict) and isinstance(v.get('role'), str) and isinstance(v.get('text'), str)


def read_named(d, name):
    """(path, text, entries): entries is a list when the file is .json holding one entry or a list of entries, else None."""
    p = find_named(d, name)
    if not p:
        return None, '', None
    with open(p, encoding='utf-8', errors='replace') as fh:
        raw = fh.read()
    if p.endswith('.json'):
        try:
            v = aos_json.loads(raw)
        except ValueError:
            return p, raw, None
        if is_entry(v):
            return p, raw, [v]
        if isinstance(v, list) and v and all(is_entry(x) for x in v):
            return p, raw, v
    return p, raw, None


# ---------- JSON Schema, a small subset ----------

def _type_ok(v, t):
    return {
        'object': lambda: isinstance(v, dict),
        'array': lambda: isinstance(v, list),
        'string': lambda: isinstance(v, str),
        'boolean': lambda: isinstance(v, bool),
        'null': lambda: v is None,
        'integer': lambda: isinstance(v, int) and not isinstance(v, bool),
        'number': lambda: isinstance(v, (int, float)) and not isinstance(v, bool),
    }.get(t, lambda: True)()


def validate(v, s, path='$'):
    """Supported: type (one or a list), enum, const, properties, required, additionalProperties (false or a schema),
    items (one schema), minimum, maximum, minLength, maxLength, minItems, maxItems. Everything else is ignored."""
    if not isinstance(s, dict):
        return []
    t = s.get('type')
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(v, x) for x in ts):
            return [f'{path}: expected {"/".join(ts)}']
    errs = []
    if 'enum' in s and v not in s['enum']:
        errs.append(f'{path}: must be one of {json.dumps(s["enum"])}')
    if 'const' in s and v != s['const']:
        errs.append(f'{path}: must be {json.dumps(s["const"])}')
    if isinstance(v, dict):
        props = s.get('properties') or {}
        for r in s.get('required') or []:
            if r not in v:
                errs.append(f'{path}: missing required "{r}"')
        ap = s.get('additionalProperties', True)
        for k, x in v.items():
            if k in props:
                errs += validate(x, props[k], f'{path}.{k}')
            elif ap is False:
                errs.append(f'{path}: unexpected "{k}"')
            elif isinstance(ap, dict):
                errs += validate(x, ap, f'{path}.{k}')
    if isinstance(v, list):
        if isinstance(s.get('items'), dict):
            for i, x in enumerate(v):
                errs += validate(x, s['items'], f'{path}[{i}]')
        if 'minItems' in s and len(v) < s['minItems']:
            errs.append(f'{path}: fewer than {s["minItems"]} items')
        if 'maxItems' in s and len(v) > s['maxItems']:
            errs.append(f'{path}: more than {s["maxItems"]} items')
    if _type_ok(v, 'number'):
        if 'minimum' in s and v < s['minimum']:
            errs.append(f'{path}: less than {s["minimum"]}')
        if 'maximum' in s and v > s['maximum']:
            errs.append(f'{path}: more than {s["maximum"]}')
    if isinstance(v, str):
        if 'minLength' in s and len(v) < s['minLength']:
            errs.append(f'{path}: shorter than {s["minLength"]}')
        if 'maxLength' in s and len(v) > s['maxLength']:
            errs.append(f'{path}: longer than {s["maxLength"]}')
    return errs


# ---------- tooldef (aos-spec/llm/tooldef) ----------

def read_tooldef(target, timeout=10, argv=()):
    """A tool's tooldef ("Description" in aos-spec/llm/tooldef). Folder: X/tooldef.json and X itself callable. File:
    callable (a plain file that cannot be run is no tool), `X [argv...] tooldef` prints the JSON on stdout (stderr apart;
    argv: the tool's registered argv, "tools" in aos-spec/agent/main/detail). Raises ValueError."""
    if os.path.isdir(target):
        if not runnable(target):
            raise ValueError(f'{target}: folder has no exec metatable (cannot be run)')
        try:
            with open(os.path.join(target, 'tooldef.json'), encoding='utf-8') as fh:
                td = aos_json.load(fh)
        except (OSError, ValueError) as e:
            raise ValueError(f'{target}/tooldef.json: {e}')
    else:
        if not runnable(target):
            raise ValueError(f'{target}: not executable (cannot be run)')
        rc, out = run_capture(target, list(argv) + ['tooldef'], b'', timeout=timeout, stderr=subprocess.DEVNULL)   # stdout only ("Only stdout is the result" in aos-spec/llm/tooldef)
        cmd = ' '.join([target] + list(argv) + ['tooldef'])
        if rc != 0:
            raise ValueError(f'`{cmd}` exited {rc}: {out.strip()[:200]}')
        try:
            td = aos_json.loads(out)
        except ValueError as e:
            raise ValueError(f'`{cmd}` did not print JSON: {e}')
    if not isinstance(td, dict) or not isinstance(td.get('name'), str) or not td['name'] \
            or not isinstance(td.get('description'), str) or not isinstance(td.get('inputSchema'), dict):
        raise ValueError(f'{target}: tooldef needs "name" (string), "description" (string, may be empty), '
                         f'"inputSchema" (object)')
    if not TOOL_NAME.fullmatch(td['name']):
        raise ValueError(f'{target}: tooldef "name" is 1-64 of A-Z a-z 0-9 _ - ("What the description holds" in aos-spec/llm/tooldef), not '
                         f'{json.dumps(td["name"])[:80]}')
    return td


TOOL_NAME = re.compile(r'[A-Za-z0-9_-]{1,64}')     # "What the description holds" in aos-spec/llm/tooldef
