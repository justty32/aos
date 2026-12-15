"""citations: rule citations anywhere under the scan folder (proto9/) -- '<spec> rule N', '<spec> 第N條', '<spec> x.y.z rule N', old names such as 'call rule N' / '呼叫第N條' (names.tsv 'old' lines) -- must name a rule that is there and not removed; an old version or an old name is a warning."""
import fnmatch
import os
import re

from .text import EN_NUMS, VER, ZH_NUMS, expand_marked

SKIP_DIRS = {"archive", ".git", "__pycache__", "node_modules", "aos-原話", "user-advice", ".aos"}
SKIP_FILES = ["*out*.txt", "*.log"]
SKIP_EXT = {".o", ".d", ".a", ".so", ".pyc", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".gz", ".zip", ".tar", ".db", ".sqlite"}


class Finder:
    def __init__(self, m):
        a = m.alias_regex() or r"(?!x)x"
        self.zh = re.compile(r"(?<![A-Za-z0-9_\-])(?P<name>" + a + r")\s?(?:(?P<v>v)?(?P<ver>" + VER + r")\s?)?(?:的)?第\s?(?P<nums>" + ZH_NUMS + r")\s?條", re.I)
        self.en = re.compile(r"(?<![A-Za-z0-9_\-])(?P<name>" + a + r")(?:\s+(?:spec|interface))?(?:\s+(?P<v>v)?(?P<ver>" + VER + r"))?\s+rules?\s+(?P<nums>" + EN_NUMS + r")(?!\d)", re.I)
        self.legacy = re.compile(r"(?P<name>agent|llm)舊第\s?(?P<nums>" + ZH_NUMS + r")\s?條")

    def find(self, t):
        """[(start, end, kind, match)]; kind zh, en or legacy."""
        out = []
        for kind, rx in (("legacy", self.legacy), ("zh", self.zh), ("en", self.en)):
            for mt in rx.finditer(t):
                if any(s < mt.end() and mt.start() < e for s, e, _, _ in out):
                    continue
                out.append((mt.start(), mt.end(), kind, mt))
        return sorted(out, key=lambda x: x[0])


def scan_files(scan, root, extra_skip=()):
    here = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))
    history = os.path.realpath(os.path.join(root, "map", "history"))
    for d, ds, fs in os.walk(scan):
        ds[:] = sorted(x for x in ds if x not in SKIP_DIRS and not x.startswith("scratch")
                       and os.path.realpath(os.path.join(d, x)) not in (here, history)
                       and not any(fnmatch.fnmatch(os.path.relpath(os.path.join(d, x), scan), g) for g in extra_skip))
        for f in sorted(fs):
            p = os.path.join(d, f)
            if os.path.splitext(f)[1].lower() in SKIP_EXT or any(fnmatch.fnmatch(f, g) for g in SKIP_FILES):
                continue
            if any(fnmatch.fnmatch(os.path.relpath(p, scan), g) for g in extra_skip) or not os.path.isfile(p) or os.path.islink(p):
                continue
            try:
                if os.path.getsize(p) > 4 << 20:
                    continue
                with open(p, "rb") as fh:
                    if b"\0" in fh.read(4096):
                        continue
            except OSError:
                continue
            yield p


def check(m, rep, scan, extra_skip=()):
    """Returns (files read, citations found)."""
    fd = Finder(m)
    files = found = 0
    mapdir = os.path.realpath(os.path.join(m.root, "map")) + os.sep
    for p in scan_files(scan, m.root, extra_skip):
        try:
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        files += 1
        rp = os.path.realpath(p)
        citing = os.path.relpath(rp, os.path.realpath(m.root)) if rp.startswith(os.path.realpath(m.root) + os.sep) else None
        for n, t in enumerate(text.splitlines(), 1):
            if "條" not in t and "rule" not in t.lower():
                continue
            for _, _, kind, mt in fd.find(t):
                found += one(m, rep, p, n, kind, mt, citing, rp.startswith(mapdir) or citing in m.folder_maps)
    return files, found


def one(m, rep, p, n, kind, mt, citing, in_map=False):
    """Check one citation; 1 when it counts as a citation of a spec here, else 0. In map/ (which records where rules came from) every problem is a warning."""
    said = mt.group(0).strip()

    def add(code, msg, warning=False):
        rep.add(code, p, n, "%r: %s" % (said, msg), warning=warning or in_map)
    if kind == "legacy":
        add("citations.legacy-number", "numbering from before %s was split into parts; cite the current rule" % mt.group("name"), True)
        return 1
    if mt.group("v"):
        return 0                    # 'proc v0.1.4 第3條': a UA version, numbered in UA, not here
    r = m.resolve(mt.group("name"))
    if r is None:
        return 0
    kind_, target, note = r
    if kind_ == "ambiguous":
        add("citations.ambiguous", "more than one spec goes by %r" % mt.group("name"), True)
        return 1
    s = m.spec_of_target(target)
    if s.removed:
        add("citations.removed-spec", "%s is removed (last version %s)" % (s.id, s.version))
        return 1
    plural = kind == "zh" or re.search(r"rules\s", said, re.I)
    nums = expand_marked(mt.group("nums")) if plural else [(int(re.match(r"\d+", mt.group("nums")).group()), True)]
    if kind_ == "old":
        add("citations.old-name", "%r is an old name; now %s" % (mt.group("name"), note or s.label()), True)
    ver = mt.group("ver")
    if ver and s.version and ver != s.version:
        add("citations.old-version", "%s is %s now" % (s.id, s.version), True)
    u = m.unit_for(target, citing)
    if u is None:
        add("citations.ambiguous", "%s numbers each part on its own; say which part (%s)" % (s.id, ", ".join(sorted(x.id for x in m.units.values() if x.spec == s.id and x.defs))), True)
        return 1
    for k, written in nums:
        st = u.status(k)
        if st == "missing":
            add("citations.missing", "%s has no rule %d" % (u.id, k))
        elif st == "removed" and written:
            add("citations.removed", "rule %d of %s is removed" % (k, u.id))
    return 1
