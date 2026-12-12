"""text: small helpers shared by the checks -- reading a file, walking its lines outside code fences, versions, number lists and Markdown tables."""
import os
import re

VER = r"\d+\.\d+\.\d+"
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
# a list of rule numbers after 第 / rule: 1、2、5～7 / 1-3, 9 and 10
ZH_NUMS = r"\d+(?:\s?(?:[～~\-–、,，至到和與及])\s?(?:第\s?)?\d+)*"
EN_NUMS = r"\d+[a-z]?(?:\s?(?:-|–|,|and|to|/)\s?\d+[a-z]?)*"
RANGE_SEPS = "～~-–至到to"


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def lines(path):
    """[(line number, text, in_fence)] for a text file; a fence line itself counts as in the fence."""
    out, fence = [], None
    for i, line in enumerate(read(path).splitlines(), 1):
        m = FENCE_RE.match(line)
        if m:
            mark = m.group(1)[0] * 3
            if fence is None:
                fence = mark
            elif mark == fence:
                fence = None
            out.append((i, line, True))
            continue
        out.append((i, line, fence is not None))
    return out


def expand_marked(nums, limit=400):
    """'5～7、9' -> [(5, True), (6, False), (7, True), (9, True)]: True for a number written out, False for one inside a range; a range wider than limit gives just its two ends."""
    toks = re.findall(r"\d+|[～~\-–至到]|\bto\b", nums)
    out, rng = [], False
    for t in toks:
        if t.isdigit():
            n = int(t)
            if rng and out and out[-1][0] < n and n - out[-1][0] <= limit:
                out.extend((k, False) for k in range(out[-1][0] + 1, n))
            out.append((n, True))
            rng = False
        else:
            rng = True
    return out


def expand(nums, limit=400):
    """'5～7、9' -> [5, 6, 7, 9]."""
    return [n for n, _ in expand_marked(nums, limit)]


def cells(line):
    """The cells of a Markdown table row ('| a | b |' -> ['a', 'b']), or None when the line is not a row."""
    s = line.strip()
    if not s.startswith("|"):
        return None
    s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    parts, cur, code = [], "", False
    for ch in s:
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return parts


def is_sep(c):
    return c is not None and all(re.fullmatch(r":?-{2,}:?", x or "--") for x in c)


def tables(lns):
    """Tables in [(n, text, fence)]: each a dict {head: [cells], head_line, rows: [(n, cells)]}."""
    out, i = [], 0
    while i < len(lns):
        n, t, f = lns[i]
        c = None if f else cells(t)
        nxt = cells(lns[i + 1][1]) if i + 1 < len(lns) and not lns[i + 1][2] else None
        if c is not None and is_sep(nxt):
            tb = {"head": c, "head_line": n, "rows": []}
            i += 2
            while i < len(lns) and not lns[i][2] and cells(lns[i][1]) is not None:
                tb["rows"].append((lns[i][0], cells(lns[i][1])))
                i += 1
            out.append(tb)
            continue
        i += 1
    return out


def sections(lns, level=2):
    """[(heading text, heading line, [(n, text, fence)])] split at headings of exactly this level; the part before the first heading has heading ''."""
    out = [("", 0, [])]
    pre = "#" * level + " "
    for n, t, f in lns:
        if not f and t.startswith(pre):
            out.append((t[len(pre):].strip(), n, []))
        else:
            out[-1][2].append((n, t, f))
    return out


def rel(path, base):
    return os.path.relpath(path, base)
