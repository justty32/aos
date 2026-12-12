"""versions and needs: the header of each spec is the only source of its version; the tables in README.md and ext/README.md, and any other place that copies a version, must match it. needs: each '需要 X ≥ a.b.c' names a spec that is there and at least that new; cycles are warnings."""
import os
import re

from .model import parse_needs
from .text import VER, cells, lines, tables, vtuple

TABLE_FILES = ["README.md", "ext/README.md"]
LINK_RE = re.compile(r"\]\(([^)#\s]+)")
# a copied version is history (or a versioned citation, which the citations check reads), not a copy, when these come right before the name or right after the version
HIST_BEFORE = ("承襲自", "最後一版", "從", "自", "到", "→", "由")
HIST_AFTER = re.compile(r"^\s?(?:起|以前|之前|以後|之後|前|後|時|那|到|～|~|→|->|的|版|改|升|加|拿|開始|拆|爲止|為止|就|才|已|第|rules?\b)", re.I)


def check_versions(m, rep):
    for s in m.specs.values():
        if s.version is None:
            rep.add("versions.no-header", m.abspath(s.entry), 1, "%s: no header line 'aos <name> x.y.z（需要 ...）' in the first lines" % s.id)
    listed = {f: set() for f in TABLE_FILES}
    for tf in TABLE_FILES:
        path = m.abspath(tf)
        if not os.path.isfile(path):
            continue
        for tb in tables(lines(path)):
            head = tb["head"]
            if not head or head[0] != "檔":
                continue
            vcol = next((i for i, h in enumerate(head) if h in ("版號", "最後一版")), None)
            ncol = next((i for i, h in enumerate(head) if h == "需要"), None)
            for n, c in tb["rows"]:
                lk = LINK_RE.search(c[0])
                if not lk:
                    continue
                rel = os.path.normpath(os.path.join(os.path.dirname(tf), lk.group(1)))
                s = next((x for x in m.specs.values() if x.entry == rel), None)
                if s is None:
                    rep.add("versions.table-unknown", path, n, "row links %s, which is no spec file here" % lk.group(1))
                    continue
                listed[tf].add(s.id)
                if vcol is not None and vcol < len(c) and s.version and c[vcol] != s.version:
                    rep.add("versions.table", path, n, "%s: table says %s, header (%s:%d) says %s" % (s.id, c[vcol], s.entry, s.head_line, s.version))
                if ncol is not None and ncol < len(c) and not s.removed:
                    _needs_row(m, rep, path, n, s, c[ncol])
    for s in m.specs.values():
        for tf in TABLE_FILES:
            if s.removed or s.id in listed[tf] or not os.path.isfile(m.abspath(tf)) or (tf != "README.md" and not s.id.startswith("ext/")):
                continue
            rep.add("versions.not-in-table", m.abspath(tf), 1, "%s (%s) is in no table of %s" % (s.id, s.version or "no version", tf), warning=True)
    _copies(m, rep)


def _resolved(m, needs):
    out, bad = {}, []
    for name, ver, ext in needs:
        r = m.resolve(name, ext)
        if r is None or r[0] == "ambiguous":
            bad.append(name)
        else:
            out[m.spec_of_target(r[1]).id] = ver
    return out, bad


def _needs_row(m, rep, path, n, s, cell):
    t, tbad = _resolved(m, parse_needs("需要 " + cell))
    h, _ = _resolved(m, s.needs)
    if t != h or tbad:
        diff = []
        for k in sorted(set(t) | set(h)):
            if t.get(k) != h.get(k):
                diff.append("%s: table %s, header %s" % (k, ("≥ " + t[k]) if k in t else "-", ("≥ " + h[k]) if k in h else "-"))
        diff += ["table names %r, which is no spec" % b for b in tbad]
        rep.add("versions.table-needs", path, n, "%s: 需要 differs from the header (%s:%d): %s" % (s.id, s.entry, s.head_line, "; ".join(diff)))


def _copies(m, rep):
    """Any '<name> x.y.z' in the folder (outside map/history/, the headers and the README tables) that is not the current version."""
    alias = m.alias_regex()
    if not alias:
        return
    rx = re.compile(r"(?<![A-Za-z0-9_\-./])(" + alias + r")\s?(" + VER + r")(?![\d.])", re.I)
    heads = {(s.entry, s.head_line) for s in m.specs.values()}
    for d, ds, fs in os.walk(m.root):
        ds[:] = sorted(x for x in ds if not (os.path.relpath(os.path.join(d, x), m.root) == os.path.join("map", "history")))
        for f in sorted(fs):
            if not f.endswith(".md"):
                continue
            path = os.path.join(d, f)
            rel = os.path.relpath(path, m.root)
            in_map = rel.startswith("map" + os.sep)
            for n, t, fence in lines(path):
                if fence or (rel, n) in heads or (rel in TABLE_FILES and cells(t) is not None):
                    continue
                for mt in rx.finditer(t):
                    before = t[max(0, mt.start() - 6):mt.start()]
                    if any(b in before for b in HIST_BEFORE) or HIST_AFTER.match(t[mt.end():]):
                        continue
                    r = m.resolve(mt.group(1))
                    if not r or r[0] == "ambiguous":
                        continue
                    s = m.spec_of_target(r[1])
                    if not s or not s.version:
                        continue
                    if mt.group(2) != s.version:
                        rep.add("versions.stale-copy", path, n, "%r: %s is %s now (header %s:%d)" % (mt.group(0), s.id, s.version, s.entry, s.head_line))
                    elif in_map:
                        rep.add("map.copies-version", path, n, "%r copies the version of %s; the map should point at the header (%s) instead" % (mt.group(0), s.id, s.entry))


def check_needs(m, rep):
    graph = {}
    for s in m.specs.values():
        if s.removed or not s.version:
            continue
        graph[s.id] = set()
        path = m.abspath(s.entry)
        for name, ver, ext in s.needs:
            r = m.resolve(name, ext)
            if r is None or r[0] == "ambiguous":
                rep.add("needs.unknown", path, s.head_line, "%s needs %r ≥ %s: no spec goes by that name%s" % (s.id, name, ver, " (more than one does)" if r else ""))
                continue
            t = m.spec_of_target(r[1])
            if t.id == s.id:
                continue
            graph[s.id].add(t.id)
            if t.removed:
                rep.add("needs.removed", path, s.head_line, "%s needs %s ≥ %s, which is removed (last version %s)" % (s.id, t.id, ver, t.version))
            elif t.version and vtuple(t.version) < vtuple(ver):
                rep.add("needs.unmet", path, s.head_line, "%s needs %s ≥ %s, but %s is %s (%s:%d)" % (s.id, t.id, ver, t.id, t.version, t.entry, t.head_line))
    for cyc in cycles(graph):
        s = m.specs[cyc[0]]
        rep.add("needs.cycle", m.abspath(s.entry), s.head_line, "needs go round: %s" % " -> ".join(cyc + [cyc[0]]), warning=True)


def cycles(graph, limit=200):
    """Simple cycles, each once (starting at its smallest node), shortest first; at most limit."""
    out = []
    nodes = sorted(graph)
    for start in nodes:
        stack = [(start, [start])]
        while stack and len(out) < limit * 4:
            node, path = stack.pop()
            for nx in sorted(graph.get(node, ()), reverse=True):
                if nx == start and len(path) > 1:
                    out.append(path[:])
                elif nx > start and nx not in path and len(path) < 8:
                    stack.append((nx, path + [nx]))
    out.sort(key=lambda c: (len(c), c))
    return out[:limit]
