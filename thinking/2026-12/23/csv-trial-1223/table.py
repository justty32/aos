# Sums up the call records of one run, prints its table, and judges it against the kept run.
import difflib, math, statistics, textwrap

WIDTH = 100
# A quantity is [value or None, exact]: None = nothing known, exact False = a lower bound.


def quantity(*, value, exact):
    return [value, value is not None and exact]


def combine(*, parts, fn):
    if all(v is None for v, _ in parts):
        return [None, False]
    return [int(fn([v or 0 for v, _ in parts])), all(e for _, e in parts)]


def show(q):
    value, exact = q
    return "-" if value is None else f"{value}" if exact else f">={value}"


def wilson(*, passed, ran):
    z = 1.96
    p, d = passed / ran, 1 + z * z / ran
    mid = (p + z * z / (2 * ran)) / d
    half = z * math.sqrt(p * (1 - p) / ran + z * z / (4 * ran * ran)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def success(t):
    if not t["ran"]:
        return "success -"
    low, high = wilson(passed=t["pass"], ran=t["ran"])
    return f"success {t['pass'] / t['ran']:.0%} (95% range {low * 100:.0f}-{high:.0%})"


def _per_run(rec):
    full = rec.get("calls_without_usage") == 0
    tin = quantity(value=rec.get("tokens_in"), exact=full)
    tout = quantity(value=rec.get("tokens_out"), exact=full)
    calls = quantity(value=rec.get("model_calls"), exact=True)
    return tin, tout, combine(parts=[tin, tout], fn=sum), calls


def _case(*, records, planned, sha, unseen):
    cols = list(zip(*[_per_run(r) for r in records])) or [[], [], [], []]
    median = {k: combine(parts=c, fn=statistics.median) for k, c in zip(("tok_in", "tok_out", "tok", "calls"), cols)}
    ends, fails, reasons = {}, {}, {}
    for r in records:
        if r["outcome"] != "answered":
            ends[r["outcome"]] = ends.get(r["outcome"], 0) + 1
            reasons[r["ended"]] = reasons.get(r["ended"], 0) + 1
        check = r.get("check") or {}
        lines = check.get("wrong") or []
        if check.get("passed") is not True and check.get("error"):
            lines = [f"check error: {check['error']}"]
        for line in lines if not unseen else []:
            fails[line] = fails.get(line, 0) + 1
    return {"sha": sha, "unseen": unseen, "ran": len(records), "not_run": planned - len(records),
            "pass": sum((r.get("check") or {}).get("passed") is True for r in records),
            "seconds": round(statistics.median([r["seconds"] for r in records]), 1) if records else None,
            **median, "ends": ends, "fails": list(fails.items()), "reasons": list(reasons.items())}


def summarize(*, cases, results, runs, caps, wall, interrupted):
    """cases: [(name, sha, unseen)] in table order; results: {(case, run): record}."""
    out, records = {}, []
    for name, sha, unseen in cases:
        mine = [results[(name, n)] for n in range(1, runs + 1) if (name, n) in results]
        records += mine
        out[name] = _case(records=mine, planned=runs, sha=sha, unseen=unseen)
    cols = list(zip(*[_per_run(r) for r in records])) or [[], [], [], []]
    totals = {k: combine(parts=c, fn=sum) for k, c in zip(("tok_in", "tok_out", "tok", "calls"), cols)}
    totals.update({"pass": sum(c["pass"] for c in out.values()), "ran": len(records),
                   "not_run": sum(c["not_run"] for c in out.values()), "wall": round(wall, 1),
                   "failed_calls": sum(r["outcome"] in ("start_failed", "model_failed") for r in records)})
    return {"runs": runs, "caps": caps, "cases": out, "totals": totals, "interrupted": interrupted}


def _clip(line):
    return line if len(line) <= WIDTH else line[:WIDTH - 3] + "..."


def _row(*cells):
    return _clip("{:<12} {:>5} {:>17} {:>8} {:>7}  {}".format(*cells).rstrip())


def render(s):
    lines = [_row("case", "pass", "tokens in/out", "sec/run", "calls", "per run: median")]
    for name, c in s["cases"].items():
        notes = [f"{k} x{n}" for k, n in c["ends"].items()]
        notes += [f"not run x{c['not_run']}"] if c["not_run"] else []
        lines.append(_row(name, f"{c['pass']}/{c['ran']}", f"{show(c['tok_in'])}/{show(c['tok_out'])}",
                          "-" if c["seconds"] is None else c["seconds"], show(c["calls"]), ", ".join(notes)))
    t = s["totals"]
    lines.append(f"total: pass {t['pass']}/{t['ran']}, {success(t)}")
    lines.append(f"       tokens in/out {show(t['tok_in'])}/{show(t['tok_out'])}, model calls {show(t['calls'])}, "
                 f"wall {t['wall']}s" + (f", not run {t['not_run']}" if t["not_run"] else ""))
    bad = []
    for name, c in s["cases"].items():
        if c["pass"] == c["ran"] and not c["ends"]:
            continue
        bad.append(f"  {name}: {c['ran'] - c['pass']} of {c['ran']} runs failed")
        if c["unseen"]:
            bad.append("    (rows not shown)")
        else:
            bad += [_clip(f"    x{n} {line}") for line, n in c["fails"][:6]]
            if len(c["fails"]) > 6:
                bad.append(f"    ... {len(c['fails']) - 6} more different lines")
        bad += [_clip(f"    ended x{n}: {line}") for line, n in c["reasons"][:2]]
    return "\n".join(lines + (["failing rows"] + bad if bad else []))


def unusable(s):
    """Why this run says nothing about the worker, or None."""
    t = s["totals"]
    if s["interrupted"]:
        return "the run was interrupted"
    if t["not_run"]:
        return f"{t['not_run']} runs were not run"
    if not t["ran"] or t["failed_calls"] * 2 > t["ran"]:
        return f"{t['failed_calls']} of {t['ran']} calls failed to start or failed in the model"
    return None


def not_comparable(*, old, new):
    a, b = old["cases"], new["cases"]
    if sorted(a) != sorted(b):
        return "the case names differ"
    changed = [n for n in a if (a[n]["sha"], a[n]["unseen"]) != (b[n]["sha"], b[n]["unseen"])]
    if changed:
        return f"case content or unseen mark differs: {', '.join(changed)}"
    if old["runs"] != new["runs"]:
        return f"--runs differs ({old['runs']} before, {new['runs']} now)"
    if old["caps"] != new["caps"]:
        return "the caps differ: " + ", ".join(f"{k} {old['caps'].get(k)} -> {v}" for k, v in new["caps"].items()
                                               if old["caps"].get(k) != v)
    return None


def decide(*, old, new):
    """(keep, one line with the reason)."""
    def count(s, unseen):
        return sum(c["pass"] for c in s["cases"].values() if c["unseen"] == unseen)

    seen, hidden = (count(old, False), count(new, False)), (count(old, True), count(new, True))
    words = f"seen passes {seen[0]} -> {seen[1]}, unseen passes {hidden[0]} -> {hidden[1]}"
    if seen[1] > seen[0] and hidden[1] >= hidden[0]:
        return True, f"kept: the new version passes more ({words})"
    if all(old["cases"][n]["pass"] == c["pass"] for n, c in new["cases"].items()):
        (a, a_exact), (b, b_exact) = old["totals"]["tok"], new["totals"]["tok"]
        if not (a_exact and b_exact):
            why = "same passes, tokens not fully known"
        elif b * 10 <= a * 9 and a > 0:
            return True, f"kept: same passes, {1 - b / a:.0%} fewer tokens ({a} -> {b})"
        else:
            why = f"same passes, tokens {a} -> {b} is not 10% less"
    else:
        why = words
    return False, f"not better: the old version stays ({why}); `csv-trial restore` puts it back"


def overlap(*, old, new):
    a, b = old["totals"], new["totals"]
    x, y = wilson(passed=a["pass"], ran=a["ran"]), wilson(passed=b["pass"], ran=b["ran"])
    return x[0] <= y[1] and y[0] <= x[1]


def toml_diff(*, old, new):
    diff = [d for d in difflib.unified_diff(old.splitlines(), new.splitlines(), n=0, lineterm="")][2:]
    lines = []
    for d in diff:
        if not d.startswith("@@"):
            lines += textwrap.wrap(d, WIDTH - 4, subsequent_indent=d[0] + "   ", drop_whitespace=True) or [d]
    if len(lines) > 12:
        lines = lines[:11] + [f"... {len(lines) - 11} more lines"]
    return ["  " + d for d in lines]


def render_compare(*, old, new, old_toml, new_toml):
    def row(name, a, b, ta, tb):
        return _clip("{:<12} {:>14} {:>24}  {:>16}".format(
            name, f"{a['pass']}/{a['ran']} -> {b['pass']}/{b['ran']}", f"{show(ta)} -> {show(tb)}",
            "" if "seconds" not in a else f"{a['seconds']} -> {b['seconds']}").rstrip())

    lines = [f"before (kept {old['run']}) -> after (this run {new['run']})",
             "{:<12} {:>14} {:>24}  {:>16}".format("case", "pass", "tokens in+out", "sec/run")]
    for name, b in new["cases"].items():
        a = old["cases"][name]
        lines.append(row(name, a, b, a["tok"], b["tok"]))
    a, b = old["totals"], new["totals"]
    lines.append(row("total", a, b, a["tok"], b["tok"]))
    lines.append("(tokens and seconds per case are medians of one run; the total is the sum of all runs)")
    diff = toml_diff(old=old_toml, new=new_toml)
    return lines + (["worker.toml diff:"] + diff if diff else ["worker.toml: unchanged"])
