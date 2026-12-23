# readings.py: the flat object a decider is given about one run, built from the call records and the wanted row counts.
import csv
import sys

sys.dont_write_bytecode = True
import table  # noqa: E402  (from the old trial's folder)

TOKENS = ("tokens_in", "tokens_out", "tokens")


def want_keys(*, want):
    """The first column of every wanted row."""
    with open(want, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f, strict=True) if r]
    return [r[0].strip() for r in rows[1:]]


def judge_rows(*, rec, keys):
    """(wanted rows right, wanted rows wrong, extra rows), read out of check_rows' lines."""
    check = rec.get("check") or {}
    if check.get("passed") is True:
        return len(keys), 0, 0
    lines = check.get("wrong") or []
    wanted, bad, extra, unknown = set(keys), set(), 0, not lines
    for line in lines:
        head, _, key = line.partition(" row ")
        mine = [k for k in wanted if line.startswith(k + ": ")]
        if head == "extra":
            extra += 1
        elif head == "missing" and key in wanted:
            bad.add(key)
        elif head == "duplicate" and key:
            bad.update(wanted & {key})
        elif mine:
            bad.update(mine)
        else:
            unknown = True
    wrong = len(keys) if unknown else len(bad)
    return len(keys) - wrong, wrong, extra


def _sum(quantities):
    """(value or None, exact) of a sum; of nothing it is 0."""
    return table.combine(parts=quantities, fn=sum) if quantities else [0, True]


def build(*, cases, wants, results, runs, running, wall, interrupted, asks, balance, suspended, caps):
    """cases: [(name, sha, unseen)]; wants: {name: [keys]}; results: {(case, run): record}."""
    listed, records, rows = [], [], [0, 0, 0]
    for name, _, unseen in cases:
        mine = [results[(name, n)] for n in range(1, runs + 1) if (name, n) in results]
        judged = [judge_rows(rec=r, keys=wants[name]) for r in mine]
        right, wrong, extra = (sum(j[i] for j in judged) for i in range(3))
        rows = [rows[0] + right, rows[1] + wrong, rows[2] + extra]
        records += mine
        listed.append({"name": name, "unseen": unseen, "planned": runs, "done": len(mine), "passed": _passed(mine),
                       "rows_right": right, "rows_wrong": wrong,
                       "tokens": _sum([table._per_run(r)[2] for r in mine])[0],
                       "seconds": round(sum(r["seconds"] for r in mine), 1)})
    per_run = [table._per_run(r) for r in records]
    sums = {name: _sum([p[i] for p in per_run]) for i, name in enumerate((*TOKENS, "model_calls"))}
    return {"runs_planned": runs * len(cases), "runs_done": len(records), "runs_running": running,
            "runs_passed": _passed(records),
            "runs_failed": sum(r["outcome"] in ("start_failed", "model_failed") for r in records),
            "rows_right": rows[0], "rows_wrong": rows[1], "rows_extra": rows[2],
            **{name: value for name, (value, _) in sums.items()},
            "seconds_wall": round(wall, 1), "seconds_agents": round(sum(r["seconds"] for r in records), 1),
            "interrupted": interrupted, "asks_to_user": asks, "trust_balance": balance, "trust_suspended": suspended,
            "cap_total_calls": caps["max_total_calls"], "cap_model_calls": caps["max_model_calls"],
            "cap_deadline": caps["deadline"],
            "at_least": [name for name, (value, exact) in sums.items() if value is not None and not exact],
            "cases": listed}


def _passed(records):
    return sum((r.get("check") or {}).get("passed") is True for r in records)
