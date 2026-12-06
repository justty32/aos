# tool_lib: the half shared by the tool interface (proto9/iface/tool), tool-ls and tool-call -- where a tool's JSON description is, what a good one looks like, and JSON Schema checks (the jsonschema package when there, else a small builtin subset); not a program.
"""A tool is TOOLS/NAME (anything aos-call can run) plus its description TOOLS/NAME.json, shaped like an MCP tool:
{"name": NAME, "description": "...", "inputSchema": {"type": "object", ...JSON Schema 2020-12...}}; other keys are kept.
Its arguments are one JSON object, given to it as one argv string: TOOLS/NAME '{"text": "hi"}'."""
import json, os, re

try:
    import jsonschema
except ImportError:                       # PYTHONNOUSERSITE=1 or python3 -s hides a user-site jsonschema: builtin then
    jsonschema = None

NAME_RE = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")     # what model APIs take as a tool name
DESC_MAX = 1024                                    # characters of "description"
JSON_MAX = 64 * 1024                               # bytes of NAME.json


class CantTell(Exception):
    """the builtin checker met a keyword it does not know: neither fits nor does not."""


def desc_path(tool):
    """where TOOL's description is: next to it, TOOL.json. The one place that knows it."""
    return tool.rstrip("/") + ".json"


def callable_why(p):
    """None if aos-call can run p, else why not (the rules in py/aos-call's head)."""
    if os.path.isdir(p):
        if os.path.lexists(f"{p}/.aos") and not os.path.isdir(f"{p}/.aos"):
            return ".aos is not a folder"
        for n in (".aos/.exec", ".exec"):
            e = f"{p}/{n}"
            if os.path.lexists(e):
                return None if os.path.isfile(e) and os.access(e, os.X_OK) else f"its entry {n} is not an executable file"
        return "a folder with no entry (.aos/.exec or .exec)"
    if not os.path.lexists(p):
        return "missing"
    if not os.path.exists(p):
        return "a broken link"
    if not os.path.isfile(p):
        return "not a plain file or a folder"
    return None if os.access(p, os.X_OK) else "not executable"


def read_desc(tool):
    """(description dict, None) or (None, why): TOOL.json read as one JSON object, nothing else checked."""
    j = desc_path(tool)
    try:
        if not os.path.isfile(j):
            return None, "missing" if not os.path.lexists(j) else "not a plain file"
        if os.path.getsize(j) > JSON_MAX:
            return None, f"bigger than {JSON_MAX} bytes"
        with open(j, "rb") as f:
            d = json.loads(f.read().decode("utf-8"))
    except UnicodeDecodeError:
        return None, "not UTF-8"
    except ValueError as e:
        return None, f"not JSON ({e})"
    except OSError as e:
        return None, f"cannot read: {e.strerror}"
    return (d, None) if isinstance(d, dict) else (None, "not a JSON object")


def check_tool(tool):
    """the tool interface: a list of "path: reason" lines, empty = fits. CantTell when the builtin checker cannot judge."""
    tool = tool.rstrip("/")
    name, j, out = os.path.basename(tool), desc_path(tool), []
    if not NAME_RE.match(name):
        out.append(f"{tool}: the name is not 1-64 of A-Z a-z 0-9 _ -")
    why = callable_why(tool)
    if why:
        out.append(f"{tool}: {why}")
    d, why = read_desc(tool)
    if why:
        return out + [f"{j}: {why}"]
    if d.get("name") != name:
        out.append(f"{j}: \"name\" is {json.dumps(d.get('name'))}, want \"{name}\" (the file name)")
    s = d.get("description")
    if not isinstance(s, str) or not s.strip():
        out.append(f"{j}: \"description\" is not a non-empty string")
    elif len(s) > DESC_MAX:
        out.append(f"{j}: \"description\" is longer than {DESC_MAX} characters")
    s = d.get("inputSchema")
    if not isinstance(s, dict):
        out.append(f"{j}: \"inputSchema\" is not a JSON object")
    else:
        if s.get("type") != "object":
            out.append(f"{j}: \"inputSchema\" has no \"type\": \"object\" (the arguments are one JSON object)")
        out += [f"{j}: inputSchema{w}" for w in schema_errors(s)]
    return out


# ---- JSON Schema: is it one, does a value fit it -------------------------------------------------------------
def schema_errors(s):
    """why s is not a JSON Schema (2020-12): a list of "/where: message"."""
    if jsonschema:
        v = jsonschema.Draft202012Validator(jsonschema.Draft202012Validator.META_SCHEMA)
        return sorted(f"{at(e.absolute_path)}: {e.message}" for e in v.iter_errors(s))
    out = []
    meta(s, "", out)
    return out


def validate(schema, value):
    """why value does not fit schema: a sorted list of "args/where: message", empty = fits."""
    if jsonschema:
        v = jsonschema.Draft202012Validator(schema)
        return sorted(f"args{at(e.absolute_path)}: {e.message}" for e in v.iter_errors(value))
    out = []
    walk(value, schema, "args", out)
    return sorted(out)


def at(path):
    return "".join(f"/{p}" for p in path) or ""


# the builtin subset: enough for tools' arguments. A keyword not here = CantTell ("install jsonschema").
NOTES = {"$schema", "$id", "$comment", "title", "description", "default", "examples", "deprecated", "readOnly",
         "writeOnly", "format"}                    # annotations: never decide anything (format too, as in 2020-12)
TYPES = {"object", "array", "string", "number", "integer", "boolean", "null"}
KIDS = ("properties",)                             # {name: schema}
ONE = ("additionalProperties", "items", "not")    # schema
MANY = ("allOf", "anyOf", "oneOf")                # [schema, ...]
COUNTS = ("minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties")
NUMS = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum")
KNOWN = NOTES | set(KIDS) | set(ONE) | set(MANY) | set(COUNTS) | set(NUMS) | {"type", "enum", "const", "required", "pattern"}


def meta(s, w, out):
    if isinstance(s, bool):
        return
    if not isinstance(s, dict):
        out.append(f"{w or '/'}: {s!r} is not of type 'object', 'boolean'")
        return
    for k in sorted(set(s) - KNOWN):
        raise CantTell(f"the builtin checker does not know the keyword {k!r} (at {w or '/'}); install the jsonschema package")
    t = s.get("type")
    if t is not None and not (t in TYPES if isinstance(t, str) else isinstance(t, list) and t and all(x in TYPES for x in t)):
        out.append(f"{w}/type: {t!r} is not a JSON Schema type")
    for k in KIDS:
        if k in s:
            if isinstance(s[k], dict):
                for n, sub in s[k].items():
                    meta(sub, f"{w}/{k}/{n}", out)
            else:
                out.append(f"{w}/{k}: {s[k]!r} is not of type 'object'")
    for k in ONE:
        if k in s:
            meta(s[k], f"{w}/{k}", out)
    for k in MANY:
        if k in s:
            if isinstance(s[k], list) and s[k]:
                for i, sub in enumerate(s[k]):
                    meta(sub, f"{w}/{k}/{i}", out)
            else:
                out.append(f"{w}/{k}: {s[k]!r} should be a non-empty array")
    r = s.get("required")
    if r is not None and not (isinstance(r, list) and all(isinstance(x, str) for x in r) and len(set(r)) == len(r)):
        out.append(f"{w}/required: {r!r} is not an array of different strings")
    if "enum" in s and not isinstance(s["enum"], list):
        out.append(f"{w}/enum: {s['enum']!r} is not of type 'array'")
    for k in COUNTS:
        if k in s and not (isinstance(s[k], int) and not isinstance(s[k], bool) and s[k] >= 0):
            out.append(f"{w}/{k}: {s[k]!r} is not a non-negative integer")
    for k in NUMS:
        if k in s and not is_num(s[k]):
            out.append(f"{w}/{k}: {s[k]!r} is not of type 'number'")
    if "pattern" in s:
        try:
            re.compile(s["pattern"])
        except (re.error, TypeError):
            out.append(f"{w}/pattern: {s['pattern']!r} is not a 'regex'")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_type(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
            "number": is_num(v), "integer": is_num(v) and float(v).is_integer(), "boolean": isinstance(v, bool),
            "null": v is None}[t]


def walk(v, s, w, out):
    if s is True:
        return
    if s is False:
        out.append(f"{w}: False schema does not allow {v!r}")
        return
    t = s.get("type")
    if t is not None:
        ts = [t] if isinstance(t, str) else t
        if not any(is_type(v, x) for x in ts):
            out.append(f"{w}: {v!r} is not of type {', '.join(repr(x) for x in ts)}")
            return
    if "enum" in s and v not in s["enum"]:
        out.append(f"{w}: {v!r} is not one of {s['enum']!r}")
    if "const" in s and v != s["const"]:
        out.append(f"{w}: {s['const']!r} was expected")
    if isinstance(v, str):
        if len(v) < s.get("minLength", 0):
            out.append(f"{w}: {v!r} is too short")
        if "maxLength" in s and len(v) > s["maxLength"]:
            out.append(f"{w}: {v!r} is too long")
        if "pattern" in s and not re.search(s["pattern"], v):
            out.append(f"{w}: {v!r} does not match {s['pattern']!r}")
    if is_num(v):
        for k, bad, say in (("minimum", lambda m: v < m, "is less than the minimum of"),
                            ("maximum", lambda m: v > m, "is greater than the maximum of"),
                            ("exclusiveMinimum", lambda m: v <= m, "is less than or equal to the minimum of"),
                            ("exclusiveMaximum", lambda m: v >= m, "is greater than or equal to the maximum of")):
            if k in s and bad(s[k]):
                out.append(f"{w}: {v!r} {say} {s[k]!r}")
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0):
            out.append(f"{w}: {v!r} is too short")
        if "maxItems" in s and len(v) > s["maxItems"]:
            out.append(f"{w}: {v!r} is too long")
        if "items" in s:
            for i, x in enumerate(v):
                walk(x, s["items"], f"{w}/{i}", out)
    if isinstance(v, dict):
        for n in s.get("required", []):
            if n not in v:
                out.append(f"{w}: {n!r} is a required property")
        if len(v) < s.get("minProperties", 0):
            out.append(f"{w}: {v!r} does not have enough properties")
        if "maxProperties" in s and len(v) > s["maxProperties"]:
            out.append(f"{w}: {v!r} has too many properties")
        props, extra = s.get("properties", {}), []
        for n, x in v.items():
            if n in props:
                walk(x, props[n], f"{w}/{n}", out)
            elif s.get("additionalProperties", True) is False:
                extra.append(n)
            elif "additionalProperties" in s:
                walk(x, s["additionalProperties"], f"{w}/{n}", out)
        if extra:
            out.append(f"{w}: Additional properties are not allowed ({', '.join(repr(n) for n in extra)} "
                       f"{'was' if len(extra) == 1 else 'were'} unexpected)")
    for k in ("allOf", "anyOf", "oneOf"):
        if k in s:
            ok = sum(not sub_errors(v, sub) for sub in s[k])
            if k == "allOf" and ok < len(s[k]):
                for sub in s[k]:
                    walk(v, sub, w, out)
            elif k == "anyOf" and not ok:
                out.append(f"{w}: {v!r} is not valid under any of the given schemas")
            elif k == "oneOf" and ok != 1:
                out.append(f"{w}: {v!r} is " + ("not valid under any of the given schemas" if not ok else "valid under each of more than one schema"))
    if "not" in s and not sub_errors(v, s["not"]):
        out.append(f"{w}: {v!r} should not be valid under {s['not']!r}")


def sub_errors(v, s):
    out = []
    walk(v, s, "", out)
    return out
