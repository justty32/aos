"""numbering: the rules of each spec ("N." at the rule indent, see model.RULE_RE) run 1, 2, 3 ... without a gap; a missing number must be listed as removed ('N.（已拿掉…' in place, or in a 已拿掉的條 section); a number twice is an error unless allow-dup.tsv lists it with a reason; a part's first line ('第a～b條') says what it holds."""


def check(m, rep):
    used = set()
    for u in sorted(m.units.values(), key=lambda x: x.id):
        seen, prev = {}, None
        for n, f, line, removed in u.defs:
            if n in seen:
                if (f, n) in m.allow_dup:
                    used.add((f, n))
                else:
                    pf, pl = seen[n]
                    rep.add("numbering.dup", m.abspath(f), line, "%s: rule %d again (first at %s:%d)" % (u.id, n, pf, pl))
                continue
            if prev is not None and n < prev:
                rep.add("numbering.order", m.abspath(f), line, "%s: rule %d comes after rule %d" % (u.id, n, prev))
            seen[n] = (f, line)
            prev = n
        if seen:
            top = max(seen)
            for k in range(1, top + 1):
                if k in seen or k in u.listed:
                    continue
                nxt = min((x for x in seen if x > k), default=None)
                f, line = seen[nxt] if nxt else (u.files[0], 1)
                rep.add("numbering.gap", m.abspath(f), line, "%s: no rule %d, and it is not listed as removed (write 'N.（已拿掉…' or list it under 已拿掉的條)" % (u.id, k))
        for f, (line, said) in sorted(u.range_lines.items()):
            have = {d[0] for d in u.defs if d[1] == f}
            if said != have:
                rep.add("numbering.part-range", m.abspath(f), line, "the first line says rules %s, the file holds %s" % (_span(said), _span(have)))
    for (f, n), reason in sorted(m.allow_dup.items()):
        if (f, n) not in used:
            rep.add("numbering.allow-unused", m.abspath(f), 0, "allow-dup.tsv lets rule %d repeat in %s, but it does not repeat there (%s)" % (n, f, reason), warning=True)


def _span(nums):
    if not nums:
        return "none"
    s = sorted(nums)
    runs, a, b = [], s[0], s[0]
    for x in s[1:]:
        if x == b + 1:
            b = x
        else:
            runs.append((a, b))
            a = b = x
    runs.append((a, b))
    return ",".join(str(a) if a == b else "%d-%d" % (a, b) for a, b in runs)
