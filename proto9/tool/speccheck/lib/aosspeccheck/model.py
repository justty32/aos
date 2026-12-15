"""model: the spec folder read once -- each spec (an entry file -- <name>.md, or <name>/README.md for a subdomain -- and its split parts beside it in <name>/), its header (name, version, needs), the names it goes by, and its numbering units (the rules "N." with what is removed)."""
import os
import re

from .text import VER, ZH_NUMS, expand, lines, sections

HEAD_RE = re.compile(r"^aos(?P<sp>\s?)(?P<name>.+?)\s?(?P<ver>" + VER + r")(?:（(?P<paren>.*)）)?\s*[：:]?\s*$")
REMOVED_RE = re.compile(r"^aos(?P<sp>\s?)(?P<name>.+?)（已拿掉；最後一版是\s?(?P<ver>" + VER + r")）")
HEAD_LINES = 15
MAP_FILE = "map.md"          # a spec folder's own map (where each rule came from): not a spec, not a part
MAP_DIR = "map"              # the same grown into a folder: map/README.md and its parts
RULE_RE = r"^(?P<indent> +)(?P<n>\d+)\.(?!\d)"
REMOVED_MARK = "（已拿掉"
REMOVED_SECTION = "已拿掉的條"
PART_RANGE_RE = re.compile(r"第(" + ZH_NUMS + r")條")


def norm(name):
    """The lookup key of a name: no blanks, lower case."""
    return re.sub(r"\s+", "", name).lower()


def strip_parens(s):
    prev = None
    while prev != s:
        prev, s = s, re.sub(r"（[^（）]*）", "", s)
    return s


def parse_needs(text):
    """'需要 A ≥ 0.1.0、B ≥ 0.2.0；擴充 c、d 各 ≥ 0.1.0' -> [(name, version, is_ext)]; parentheses and parts without ≥ are left out."""
    out = []
    for seg in strip_parens(text).split("；"):
        if "≥" not in seg:
            continue
        i = seg.find("需要")
        seg = (seg[i + 2:] if i >= 0 else seg).strip()
        ext = bool(re.match(r"擴充\s", seg))
        if ext:
            seg = re.sub(r"^擴充\s+", "", seg)
        m = re.search(r"各\s?≥\s?(" + VER + r")", seg)
        if m:
            for nm in seg[:m.start()].split("、"):
                if nm.strip():
                    out.append((nm.strip(), m.group(1), ext))
            continue
        for item in seg.split("、"):
            m = re.fullmatch(r"\s*(.*?)\s*≥\s*(" + VER + r")\s*", item)
            if m and m.group(1):
                out.append((m.group(1), m.group(2), ext))
    return out


class Spec:
    def __init__(self, sid, entry, parts):
        self.id, self.entry, self.parts = sid, entry, parts      # paths relative to the root
        self.name = self.version = None
        self.removed = False
        self.head_line = 0
        self.needs = []                                          # [(name, version, is_ext)]
        self.aliases = set()

    @property
    def files(self):
        return [self.entry] + self.parts

    def label(self):
        return self.name or self.id


class Unit:
    """One run of rule numbers: a whole spec, or one part file when names.tsv says so (base: 概念, 操作, 版本號)."""
    def __init__(self, uid, spec, files):
        self.id, self.spec, self.files = uid, spec, files
        self.defs = []          # [(n, file, line, removed)]
        self.listed = {}        # n -> (file, line): in a 已拿掉的條 section
        self.range_lines = {}   # file -> (line, set of numbers its first line says)

    def numbers(self):
        return {d[0] for d in self.defs}

    def removed(self):
        return {d[0] for d in self.defs if d[3]} | set(self.listed)

    def status(self, n):
        """'ok', 'removed' or 'missing'."""
        if n in self.removed():
            return "removed"
        return "ok" if n in self.numbers() else "missing"


def read_tsv(path):
    out = []
    if not path or not os.path.isfile(path):
        return out
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        out.append((i, [x.strip() for x in line.rstrip("\n").split("\t")]))
    return out


class Model:
    def __init__(self, root, names=None, allow_dup=None, rule_re=RULE_RE):
        self.root = os.path.abspath(root)
        self.rule_re = re.compile(rule_re)
        self.specs, self.units = {}, {}
        self.folder_maps = {}    # relpath of <folder>/map.md -> id of the spec whose folder it is in (None: no spec there)
        self.alias = {}          # norm(name) -> (kind, target, note); kind alias|old
        self.alias_raw = {}      # norm(name) -> the name as written (for the regex)
        self.unit_of_file = {}   # relpath -> unit id
        self.allow_dup = {}      # (file, n) -> reason
        self.config_problems = []
        self._find()
        conf = read_tsv(names)
        for _, f in conf:
            if f[0] == "unit" and len(f) >= 3:
                self.unit_of_file[f[1]] = f[2]
        for s in self.specs.values():
            self._header(s)
            self._units(s)
        self._aliases(conf, names)
        for ln, f in read_tsv(allow_dup):
            if len(f) >= 2 and f[1].isdigit():
                self.allow_dup[(f[0], int(f[1]))] = f[2] if len(f) > 2 else ""
            else:
                self.config_problems.append((allow_dup, ln, "want FILE<TAB>NUMBER<TAB>REASON"))

    def abspath(self, rel):
        return os.path.join(self.root, rel)

    def _has_header(self, rel):
        for _, t, fence in lines(self.abspath(rel))[:HEAD_LINES]:
            if not fence and (REMOVED_RE.match(t) or HEAD_RE.match(t)):
                return True
        return False

    def _add_spec(self, sid, rel):
        if sid in self.specs:
            self.config_problems.append((self.abspath(rel), 1, "%s: spec id %r is taken by %s; short names must be unique in the whole folder" % (rel, sid, self.specs[sid].entry)))
            return None
        self.specs[sid] = Spec(sid, rel, [])
        return self.specs[sid]

    def _find(self, d=""):
        """Every .md at the top (not README.md) is a spec; a <name>/README.md with its own header is a spec (id <name>),
        and a folder whose README.md has none is only a box (like other/); deeper, an .md with its own header is a spec
        (id the file name); an .md without one is a part of its folder's README.md. The top map/, a folder's map.md and a
        folder's map/ (a map.md grown into a folder) are no spec."""
        full = os.path.join(self.root, d)
        owner = None
        names = sorted(os.listdir(full))
        if d and "README.md" in names:
            rel = os.path.join(d, "README.md")
            if self._has_header(rel):
                owner = self._add_spec(os.path.basename(d), rel)
        subdirs = []
        for f in names:
            rel = os.path.join(d, f) if d else f
            if os.path.isdir(os.path.join(full, f)):
                if d and f == MAP_DIR:
                    for r, ds, fs in os.walk(os.path.join(full, f)):
                        ds.sort()
                        for x in sorted(fs):
                            if x.endswith(".md"):
                                self.folder_maps[os.path.relpath(os.path.join(r, x), self.root)] = owner.id if owner is not None else None
                elif not (not d and f == "map"):
                    subdirs.append(rel)
                continue
            if not f.endswith(".md") or f == "README.md":
                continue
            if d and f == MAP_FILE:
                self.folder_maps[rel] = owner.id if owner is not None else None
                continue
            if not d or self._has_header(rel):
                self._add_spec(f[:-3], rel)
            elif owner is not None:
                owner.parts.append(rel)
        for sd in subdirs:
            self._find(sd)

    def _header(self, s):
        for n, t, fence in lines(self.abspath(s.entry))[:HEAD_LINES]:
            if fence:
                continue
            m = REMOVED_RE.match(t)
            if m:
                s.removed = True
            else:
                m = HEAD_RE.match(t)
            if m:
                s.name, s.version, s.head_line = m.group("name").strip(), m.group("ver"), n
                s.space = bool(m.group("sp"))
                if not s.removed and m.group("paren"):
                    s.needs = parse_needs(m.group("paren"))
                return

    def _units(self, s):
        groups = {}
        for f in s.files:
            uid = self.unit_of_file.get(f, s.id)
            groups.setdefault(uid, []).append(f)
        for uid, files in groups.items():
            u = Unit(uid, s.id, files)
            raw = []
            for f in files:
                lns = lines(self.abspath(f))
                if f in s.parts and lns and lns[0][1].startswith("aos"):
                    m = PART_RANGE_RE.search(lns[0][1])
                    if m:
                        u.range_lines[f] = (1, set(expand(m.group(1))))
                for n, t, fence in lns:
                    m = None if fence else self.rule_re.match(t)
                    if m:
                        rest = t[m.end():]
                        raw.append((len(m.group("indent")) if "indent" in m.groupdict() else 0, int(m.group("n")), f, n, rest.startswith(REMOVED_MARK)))
                for head, hl, body in sections(lns, 2):
                    if REMOVED_SECTION in head:
                        for n, t, fence in body:
                            for m in PART_RANGE_RE.finditer(t):
                                for k in expand(m.group(1)):
                                    u.listed.setdefault(k, (f, n))
            if raw:
                low = min(r[0] for r in raw)
                u.defs = [r[1:] for r in raw if r[0] == low]
            self.units[uid] = u

    def _add_alias(self, name, kind, target, note="", forced=False):
        k = norm(name)
        if not k:
            return
        if k in self.alias and not forced and self.alias[k][1] != target:
            self.alias[k] = ("ambiguous", None, "")
            return
        self.alias[k] = (kind, target, note)
        self.alias_raw[k] = name

    def _aliases(self, conf, names_path):
        for s in self.specs.values():
            stem = s.id.split("/")[-1]
            names = {s.id, stem, stem + ".md", s.entry}
            if s.name and re.search(r"擴充\s?" + re.escape(stem) + r"$", s.name):
                names |= {"擴充 " + stem, "擴充" + stem, "extension " + stem}
            if s.name:
                n = s.name
                names.add(n)
                if not s.space:
                    names.add("aos" + n)
                m = re.match(r"(.+?)（.*）$", n)
                if m and len(m.group(1)) >= 3:
                    names.add(m.group(1))
                for pat in (r"擴充\s?(\S+)$", r"子領域\s?(\S+)$"):
                    m = re.search(pat, n)
                    if m:
                        names |= {m.group(1), "擴充 " + m.group(1), "擴充" + m.group(1)}
            for nm in names:
                self._add_alias(nm, "alias", s.id)
            s.aliases = names
        for ln, f in conf:
            if f[0] in ("alias", "old") and len(f) >= 3:
                if f[2] not in self.specs and f[2] not in self.units:
                    self.config_problems.append((names_path, ln, "%s %r points at %r, which is no spec or unit here" % (f[0], f[1], f[2])))
                    continue
                self._add_alias(f[1], f[0], f[2], f[3] if len(f) > 3 else "", forced=True)

    def resolve(self, name, ext=False):
        """(kind, target, note) for a name, or None. kind: alias, old or ambiguous."""
        keys = [norm(name)]
        if ext:
            keys = [norm("擴充" + name)] + keys
        for k in keys:
            if k in self.alias:
                return self.alias[k]
        return None

    def unit_for(self, target, citing_file=None):
        """The numbering unit a citation of target (spec or unit id) means; None when the spec has several units and the citing file is none of them."""
        if target in self.units and (target not in self.specs or len([u for u in self.units.values() if u.spec == target]) == 1):
            return self.units[target]
        us = [u for u in self.units.values() if u.spec == target]
        if len(us) == 1:
            return us[0]
        for u in us:
            if citing_file in u.files:
                return u
        return None

    def spec_of_target(self, target):
        if target in self.specs:
            return self.specs[target]
        if target in self.units:
            return self.specs[self.units[target].spec]
        return None

    def alias_regex(self):
        """An alternation of every name, longest first, blanks matching any run of blanks."""
        names = sorted(set(self.alias_raw.values()), key=lambda x: -len(x))
        return "|".join(r"\s*".join(re.escape(p) for p in re.split(r"\s+", n.strip())) for n in names if n.strip())

