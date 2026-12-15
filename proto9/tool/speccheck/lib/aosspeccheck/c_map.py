"""map: map/<spec>.md (map/<spec>/ with its README.md for a spec in parts, map/ext-<short>.md for an extension; <spec> is the file name, wherever the spec sits), or <folder>/map.md next to the spec's README.md, keys its 每條的出處 section by current rule numbers only; no section, file name or table is laid out by old versions (those go to map/history/); every map/history/ file says 凍結 at its top. Warnings unless --strict."""
import os
import re

from .c_cites import Finder
from .model import MAP_FILE
from .text import ZH_NUMS, expand_marked, lines, sections, tables

SOURCE_SECTION = re.compile(r"每一?條的出處")
OLD_AXIS = re.compile(r"(?:\bv\d+\.\d+|\d+\.\d+\.\d+|UA\s?版|舊版)")
FROZEN = "凍結"
BARE = re.compile(r"第\s?(" + ZH_NUMS + r")\s?條")
SUBHEAD_FILE = re.compile(r"(?:[A-Za-z0-9_\-]+/)*([A-Za-z0-9_\-]+)\.md")   # a heading may name the file by an old path (ext/goal.md): the file name is the spec


def map_files(m):
    base = m.abspath("map")
    out = []
    for d, ds, fs in os.walk(base):
        ds.sort()
        for f in sorted(fs):
            if f.endswith(".md"):
                out.append(os.path.relpath(os.path.join(d, f), m.root))
    return out + sorted(m.folder_maps)


def spec_of_map(m, rel):
    if rel in m.folder_maps:
        return m.folder_maps[rel] or False
    parts = rel.split(os.sep)[1:]
    if parts[0] == "history" or parts == ["README.md"]:
        return None
    stem = parts[0][:-3] if len(parts) == 1 else parts[0]
    if stem in m.specs:
        return stem
    if stem.startswith("ext-") and stem[4:] in m.specs:
        return stem[4:]
    return False


def check(m, rep):
    fd = Finder(m)
    has_section = {}
    for rel in map_files(m):
        path = m.abspath(rel)
        lns = lines(path)
        if rel.split(os.sep)[0] == "map" and rel.split(os.sep)[1] == "history":
            top = " ".join(t for _, t, _ in lns[:6])
            if FROZEN not in top:
                rep.add("map.history-not-frozen", path, 1, "a map/history/ file must say %s in its first lines" % FROZEN)
            continue
        sid = spec_of_map(m, rel)
        if sid is None:
            continue
        if sid is False:
            rep.add("map.orphan", path, 1, "no spec matches this map file (want map/<spec>.md, map/<spec>/, map/ext-<short>.md, or <folder>/map.md)")
            continue
        has_section.setdefault(sid, False)
        if OLD_AXIS.search(os.path.basename(rel)):
            rep.add("map.old-axis", path, 1, "the file name carries a version; old-version tables belong in map/history/")
        for n, t, f in lns:
            if not f and t.startswith("#") and OLD_AXIS.search(t):
                rep.add("map.old-axis", path, n, "heading %r is laid out by an old version; move it to map/history/" % t.strip())
        for tb in tables(lns):
            if tb["head"] and re.search(r"版", tb["head"][0]):
                rep.add("map.old-axis", path, tb["head_line"], "table keyed by %r (an old version); key it by the current 第N條, the old one goes to map/history/" % tb["head"][0])
        for head, hl, body in sections(lns, 2):
            if not SOURCE_SECTION.search(head):
                continue
            has_section[sid] = True
            _keys(m, rep, fd, path, sid, body)
    for sid, ok in sorted(has_section.items()):
        s = m.specs[sid]
        if not ok and not s.removed:
            rep.add("map.no-source-section", m.abspath(_main_map(m, sid)), 1, "no '## 每條的出處' section for %s" % sid)


def _main_map(m, sid):
    entry = m.specs[sid].entry
    near = os.path.dirname(entry) if os.path.basename(entry) == "README.md" else None
    near = (os.path.join(near, MAP_FILE), os.path.join(near, "map", "README.md")) if near is not None else ()
    for cand in near + ("map/%s.md" % sid, "map/%s/README.md" % sid, "map/ext-%s.md" % sid):
        if os.path.isfile(m.abspath(cand)):
            return cand
    return "map/%s" % sid


def _keys(m, rep, fd, path, sid, body):
    cur = sid
    sub = {}
    for n, t, f in body:
        if not f and t.startswith("### "):
            mf = SUBHEAD_FILE.search(t)
            cur = sid
            if mf:
                cand = mf.group(1)
                cur = cand if cand in m.specs else sid
            if "已拿掉" in t:      # a "### 已拿掉的條" subsection records where removed rules went: its keys are not checked
                cur = None
        sub[n] = cur
    for tb in tables(body):
        for n, c in tb["rows"]:
            target = sub.get(n, sid)
            if target is None:
                continue
            cell = c[0] if c else ""
            spans = [(s, e) for s, e, _, _ in fd.find(cell)]
            u = m.unit_for(target)
            if u is None:
                continue
            for mt in BARE.finditer(cell):
                if any(s <= mt.start() < e for s, e in spans):
                    continue
                for k, written in expand_marked(mt.group(1)):
                    st = u.status(k)
                    if st == "missing":
                        rep.add("map.bad-key", path, n, "key %r: %s has no rule %d" % (mt.group(0), u.id, k))
                    elif st == "removed" and written:
                        rep.add("map.removed-key", path, n, "key %r: rule %d of %s is removed (keep its source only if the map says so on purpose)" % (mt.group(0), k, u.id))
