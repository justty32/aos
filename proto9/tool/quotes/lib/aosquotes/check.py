"""check: look over all the quotes for duplicate or out-of-order segment numbers (a 第 N 段補 is a supplement to segment N, not a duplicate; numbers left empty by segments taken out are allowed, only noted), a table in the entry that does not match the parts, broken navigation lines, and parts written past 10240 bytes; reports, never changes anything."""
import re

from .store import LIMIT, PART_RE

NAV_PREV = re.compile(r"上一份 \[[^\]]*\]\(([^)]*)\)")
NAV_NEXT = re.compile(r"下一份 \[[^\]]*\]\(([^)]*)\)")
OPEN = "（還在寫）"


def check(q):
    """(problems, notes): each a list of one-line strings. Problems make `quotes check` exit 1; notes do not."""
    probs, notes = [], []
    seen = {}
    prev = None
    for s in q.segments:
        if s.n in seen:
            probs.append("dup: segment %d at %s:%d and %s:%d" % (s.n, seen[s.n].file, seen[s.n].line, s.file, s.line))
        else:
            seen[s.n] = s
        if prev is not None and s.n < prev.n:
            probs.append("order: segment %d at %s:%d comes after %d at %s:%d" % (s.n, s.file, s.line, prev.n, prev.file, prev.line))
        prev = s
    for x in q.orphans:
        probs.append("supplement: 第 %d 段補 at %s:%d, but there is no segment %d" % (x.n, x.file, x.line, x.n))
    nums = sorted(seen)
    empty = nums[-1] - nums[0] + 1 - len(nums) if nums else 0
    if empty:                                      # segments taken out leave their numbers empty (never renumbered): allowed
        notes.append("note: %d numbers between segment %d and %d hold no segment (taken out; allowed)" % (empty, nums[0], nums[-1]))
    for i, p in enumerate(q.parts):
        if not p.segments:
            probs.append("empty: %s holds no segment" % p.name)
        elif p.segments[0].n < p.start:            # above the name's number is fine: the first segments were taken out
            probs.append("name: %s starts with segment %d, below %d" % (p.name, p.segments[0].n, p.start))
        probs.extend(_nav(q.parts, i))
        probs.extend(_size(p, notes))
    probs.extend(_table(q))
    return probs, notes


def _nav(parts, i):
    """Line 2 of a part: 上一份 must lead to the part before; 下一份, if there, to the part after (the last part has none)."""
    p = parts[i]
    nav = p.lines[1] if len(p.lines) > 1 else ""
    out = []
    if not nav.startswith("←"):
        return ["nav: %s line 2 is not a navigation line (← …)" % p.name]
    m = NAV_PREV.search(nav)
    want = parts[i - 1].name if i > 0 else None
    if (m.group(1) if m else None) != want:
        out.append("nav: %s line 2 上一份 is %s, should be %s" % (p.name, m.group(1) if m else "missing", want or "missing (it is the first part)"))
    m = NAV_NEXT.search(nav)
    want = parts[i + 1].name if i + 1 < len(parts) else None
    got = m.group(1) if m else None
    if got != want:
        out.append("nav: %s line 2 下一份 is %s, should be %s" % (p.name, got or "missing", want or "missing (it is the last part)"))
    return out


def _size(p, notes):
    """Over LIMIT is fine when the last segment is what took it over (rule 2: look at the size before writing);
    segments written while it was already over are a problem."""
    if p.size <= LIMIT:
        return []
    late, size = [], len(p.raw.encode("utf-8"))
    for s in reversed(p.entries):
        size -= len(s.own_text().encode("utf-8"))
        if size > LIMIT and not s.supp:
            late.append(s.n)
        else:
            break
    if not late:
        notes.append("note: %s is %d bytes, over %d only by its last segment (allowed)" % (p.name, p.size, LIMIT))
        return []
    late.reverse()
    return ["size: %s is %d bytes; segments %s were written after it was over %d (should have gone to a new part)"
            % (p.name, p.size, _span(late), LIMIT)]


def _span(ns):
    return "%d" % ns[0] if len(ns) == 1 else "%d-%d" % (ns[0], ns[-1])


def _table(q):
    """The rows of the entry's table against the parts on disk: every part listed once, in order, with its real range."""
    out = []
    rows = [r for r in q.rows if PART_RE.match(r[2])]
    by_name = {p.name: p for p in q.parts}
    listed = [r[2] for r in rows]
    for p in q.parts:
        if p.name not in listed:
            out.append("table: %s is not in the table of %s" % (p.name, "aos-原話.md"))
    for k, (li, label, name, rng, date) in enumerate(rows):
        where = "aos-原話.md:%d" % (li + 1)
        if listed.count(name) > 1 and listed.index(name) != k:
            out.append("table: %s %s is listed twice" % (where, name))
            continue
        p = by_name.get(name)
        if p is None:
            out.append("table: %s lists %s, which is not in aos-原話/" % (where, name))
            continue
        if label != name[:-3]:
            out.append("table: %s link text %s does not match %s" % (where, label, name))
        if not p.segments:
            continue
        first, last = p.segments[0].n, p.segments[-1].n
        m = re.match(r"^(\d+)～(\d+|%s)$" % re.escape(OPEN), rng)
        if not m:
            out.append("table: %s range %r of %s is not N～M or N～%s (it holds %d-%d)" % (where, rng, name, OPEN, first, last))
            continue
        if int(m.group(1)) != first:
            out.append("table: %s says %s starts at %s, it starts at %d" % (where, name, m.group(1), first))
        if m.group(2) == OPEN:
            if k != len(rows) - 1:
                out.append("table: %s says %s is still open (%s) but it is not the last part; it ends at %d" % (where, name, OPEN, last))
        elif int(m.group(2)) != last:
            out.append("table: %s says %s ends at %s, it ends at %d" % (where, name, m.group(2), last))
    order = [r[2] for r in rows if r[2] in by_name]
    if order != [p.name for p in q.parts if p.name in order]:
        out.append("table: the rows of aos-原話.md are not in the order of the parts")
    return out
