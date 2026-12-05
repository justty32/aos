# Draft 12-05: check a file tree against a put-together .schema.json interface (trimmed copy of fable's aos-schema-fits from 12-05, no type, no name lookup).
# usage: python3 fits.py OBJECT FILE.schema.json   -> 0 fits; 1 does not (one reason per line); 2 bad usage or bad interface
import json, os, re, stat, sys, pwd, grp
from jsonschema import Draft202012Validator, validators
from jsonschema.exceptions import ValidationError, SchemaError

class Lazy(dict):
    """a folder: names are listed at once, members are looked at only when the validator asks (broken link = absent)"""
    def __init__(self, path, st, seen):
        self.path, self.st, self.seen = path, st, seen + ((st.st_dev, st.st_ino),)
        if (st.st_dev, st.st_ino) in seen: return            # a link loop: stop here, as an empty folder
        try: names = os.listdir(path)
        except OSError: names = []
        for name in sorted(names):
            if os.path.exists(os.path.join(path, name)): dict.__setitem__(self, name, None)
    def __getitem__(self, k):
        v = dict.__getitem__(self, k)
        if v is None: v = node(os.path.join(self.path, k), self.seen); dict.__setitem__(self, k, v)
        return v
    def get(self, k, d=None): return self[k] if k in self else d
    def values(self): return [self[k] for k in self]
    def items(self): return [(k, self[k]) for k in self]

class File(str):   # anything that is not a folder; content is NOT read (always "")
    st = None

def node(path, seen=()):
    st = os.stat(path)
    if stat.S_ISDIR(st.st_mode): return Lazy(path, st, seen)
    n = File(""); n.st = st; return n

# all_required: a pass over the schema before validating
MAPS = ("properties", "patternProperties", "$defs", "dependentSchemas")
ONE = ("additionalProperties", "unevaluatedProperties", "propertyNames", "not", "if", "then", "else", "items", "contains")
MANY = ("allOf", "anyOf", "oneOf", "prefixItems")

def fill_required(s, on=False):
    if not isinstance(s, dict): return s
    a = s.get(".aos")
    if isinstance(a, dict) and isinstance(a.get("all_required"), bool): on = a["all_required"]
    if on and isinstance(s.get("properties"), dict):
        s["type"] = "object"                                 # all_required: a level with properties is a folder (12-05 seg. 54)
        if "required" not in s: s["required"] = list(s["properties"])
    for k in MAPS:
        if isinstance(s.get(k), dict):
            for v in s[k].values(): fill_required(v, on)
    for k in ONE: fill_required(s.get(k), on)
    for k in MANY:
        for v in s.get(k) or []: fill_required(v, on)
    return s

# the ".aos" keyword: mode (its first letter says folder d / file -; a = do not care), owner, group (not written = do not care)
def name_of(db, i):
    try: return db(i)[0]
    except KeyError: return str(i)

def aos_keyword(validator, value, instance, schema):
    st = getattr(instance, "st", None)
    if not isinstance(value, dict) or st is None: return
    if "mode" in value:
        want, have = value["mode"], stat.filemode(st.st_mode)
        if len(want) != 10 or any(w not in ("a", h) for w, h in zip(want, have)):
            yield ValidationError("mode is %s, want %s" % (have, want))
    for k, db, i in (("owner", pwd.getpwuid, st.st_uid), ("group", grp.getgrgid, st.st_gid)):
        if k in value and name_of(db, i) != value[k]:
            yield ValidationError("%s is %s, want %s" % (k, name_of(db, i), value[k]))

AosValidator = validators.extend(Draft202012Validator, {".aos": aos_keyword})

def at(base, *names):
    """a member's path: the object's path as given on the command line, then the member names"""
    return base.rstrip("/") + "/" + "/".join(map(str, names)) if names else base

def check(obj, iface):
    try:
        schema = fill_required(json.load(open(iface, encoding="utf-8")))
        AosValidator.check_schema(schema)
        out = []
        errs = sorted(AosValidator(schema).iter_errors(node(obj)), key=lambda e: list(map(str, e.absolute_path)))
        folder = {tuple(e.absolute_path) for e in errs if e.validator == "type"}   # is a file, want a folder: say only that
        for e in errs:
            where = at(obj, *e.absolute_path)                    # every line starts with the object's path as given (12-05 "都按照推薦")
            if e.validator == ".aos" and tuple(e.absolute_path) in folder and e.message.startswith("mode is"): continue
            if e.validator == "required":
                line = "\n".join(at(where, m) + ": missing"
                                 for m in e.validator_value if m not in e.instance and repr(m) in e.message)
            elif e.validator == "additionalProperties" and e.validator_value is False:   # name each member that is not allowed
                known, pats = e.schema.get("properties", {}), e.schema.get("patternProperties", {})
                line = "\n".join(at(where, m) + ": not allowed (not in the interface)"
                                 for m in e.instance if m not in known and not any(re.search(p, m) for p in pats))
            else:
                line = "%s: %s" % (where, e.message if e.validator == ".aos" else
                                   "is a file, want a folder" if e.validator == "type" else e.validator + " failed")
            if line not in out: out.append(line)
        return (1 if out else 0), out
    except (OSError, ValueError, SchemaError) as e:
        return 2, ["fits: %s" % str(e).split("\n")[0]]

if __name__ == "__main__":
    if len(sys.argv) != 3: print("usage: fits.py OBJECT FILE.schema.json", file=sys.stderr); sys.exit(2)
    code, lines = check(sys.argv[1], sys.argv[2])
    for l in lines: print(l, file=sys.stderr if code == 2 else sys.stdout)
    sys.exit(code)
