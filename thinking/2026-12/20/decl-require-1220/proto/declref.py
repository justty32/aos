# declref.py: resolves {"$ref": ...} objects (file#/pointer, array merge, $path/$prefix) in decl JSON for decl-check.
import json, os, sys
sys.dont_write_bytecode = True

_cache = {}


def load(path):
    if not path.endswith(".json"):
        raise ValueError("target is not a .json file: " + path)
    if path not in _cache:
        try:
            with open(path, encoding="utf-8") as f:
                _cache[path] = json.load(f)
        except (OSError, ValueError) as e:
            raise ValueError("cannot read %s: %s" % (path, e))
    return _cache[path]


def point(doc, ptr, where):
    if ptr == "":
        return doc
    if not ptr.startswith("/"):
        raise ValueError("bad pointer '%s' in %s" % (ptr, where))
    for tok in ptr[1:].split("/"):
        tok = tok.replace("~1", "/").replace("~0", "~")
        if isinstance(doc, dict) and tok in doc:
            doc = doc[tok]
        elif isinstance(doc, list) and tok.isdigit() and int(tok) < len(doc):
            doc = doc[int(tok)]
        else:
            raise ValueError("pointer '%s' not found in %s" % (ptr, where))
    return doc


def text(v):
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return "".join(v)
    if isinstance(v, str):
        return v
    raise ValueError("expected a string or an array of strings")


def one(ref, file, chain):
    fpart, _, ptr = ref.partition("#")
    target = file if fpart == "" else os.path.normpath(os.path.join(os.path.dirname(file), fpart))
    key = (target, ptr)
    if key in chain:
        raise ValueError("cycle at %s#%s" % key)
    return resolve(point(load(target), ptr, target), target, chain + (key,))


def merge(parts):
    if all(isinstance(p, dict) for p in parts):
        out = {}
        for p in parts:
            out.update(p)
        return out
    if all(isinstance(p, list) for p in parts):
        return [x for p in parts for x in p]
    raise ValueError("$ref array must be all objects or all arrays")


def resolve(v, file, chain=()):
    if isinstance(v, list):
        return [resolve(x, file, chain) for x in v]
    if not isinstance(v, dict):
        return v
    if "$ref" not in v:
        return {k: resolve(x, file, chain) for k, x in v.items()}
    ref = v["$ref"]
    refs = [ref] if isinstance(ref, str) else ref
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) for r in refs):
        raise ValueError("$ref must be a string or a non-empty array of strings")
    res = [one(r, file, chain) for r in refs]
    out = res[0] if isinstance(ref, str) else merge(res)
    if "$path" in v or "$prefix" in v:
        if not isinstance(out, str):
            raise ValueError("$path/$prefix need a string result")
        if "$path" in v:
            p = text(resolve(v["$path"], file, chain))
            out = out + p if p.startswith("#") else out.rstrip("/") + "/" + p.lstrip("/")
        if "$prefix" in v:
            out = text(resolve(v["$prefix"], file, chain)) + out
    return out
