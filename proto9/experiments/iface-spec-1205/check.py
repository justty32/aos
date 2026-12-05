# Draft 12-05: put a .schema.json interface together ($ref/$env via aos-directive, then $override) and check it against meta.schema.json.
# usage: python3 check.py [--print] FILE.schema.json   -> 0 good; 2 directive error or the interface is written wrong (one reason per line)
import json, os, subprocess, sys
from jsonschema import Draft202012Validator

HERE = os.path.dirname(os.path.abspath(__file__))
META = Draft202012Validator(json.load(open(os.path.join(HERE, "meta.schema.json"), encoding="utf-8")))
KEEP_WITH_REF = {"$ref", "$path", "$prefix"}

class Bad(Exception): pass

def lint(node, where, out):
    """warn (do not fail) when keys sit next to $ref: N-45 drops them, JSON Schema would have used them."""
    if isinstance(node, dict):
        if "$ref" in node and set(node) - KEEP_WITH_REF:
            out.append("%s: warning: keys next to $ref are dropped (N-45): %s" % (where or "/", ", ".join(sorted(set(node) - KEEP_WITH_REF))))
        for k, v in node.items(): lint(v, "%s/%s" % (where, k), out)
    elif isinstance(node, list):
        for i, v in enumerate(node): lint(v, "%s/%d" % (where, i), out)

def merge(base, top):
    """$override: objects merge key by key, all the way down; anything else (string, array, number, null) replaces."""
    if isinstance(base, dict) and isinstance(top, dict):
        out = dict(base)
        for k, v in top.items(): out[k] = merge(base[k], v) if k in base else v
        return out
    return top

def assemble(path, chain, warns):
    real = os.path.realpath(path)
    if real in chain: raise Bad("%s: $override goes round in a loop" % path)
    try:
        raw = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Bad("%s: cannot read as JSON: %s" % (path, e))
    lint(raw, "", warns)
    r = subprocess.run(["aos-directive", "--file", real], input=json.dumps(raw), capture_output=True, text=True,
                       cwd=os.path.dirname(real))
    if r.returncode != 0: raise Bad("%s: %s" % (path, r.stderr.strip()))
    return over(json.loads(r.stdout), os.path.dirname(real), chain + (real,), warns)

def over(node, base_dir, chain, warns):
    if isinstance(node, list): return [over(v, base_dir, chain, warns) for v in node]
    if not isinstance(node, dict): return node
    bases = node.get("$override")
    items = bases if isinstance(bases, list) else [bases]
    if "$override" not in node or not items or not all(isinstance(b, str) and b for b in items):
        return {k: over(v, base_dir, chain, warns) for k, v in node.items()}   # not there, or written so it cannot be used: left as it is
    acc = {}
    for b in items: acc = merge(acc, assemble(os.path.join(base_dir, b), chain, warns))
    own = {k: over(v, base_dir, chain, warns) for k, v in node.items() if k != "$override"}
    return merge(acc, own)

def main(argv):
    show = argv[:1] == ["--print"]
    args = argv[1:] if show else argv
    if len(args) != 1: print("usage: check.py [--print] FILE.schema.json", file=sys.stderr); return 2
    warns = []
    try:
        doc = assemble(args[0], (), warns)
    except Bad as e:
        print(e); return 2
    for w in warns: print(w)
    errs = sorted(META.iter_errors(doc), key=lambda e: list(e.absolute_path))
    for e in errs: print("/%s: %s" % ("/".join(map(str, e.absolute_path)), e.message))
    if show and not errs: print(json.dumps(doc, ensure_ascii=False, indent=1))
    return 2 if errs else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
