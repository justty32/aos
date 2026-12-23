#!/usr/bin/env python3
# Judges an out.csv against a want.csv: check(out=, want=) says passed or lists the wrong rows.
import csv, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path


def _read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [[c.strip() for c in r] for r in csv.reader(f, strict=True) if r]
    return (rows[0], rows[1:]) if rows else ([], [])


def _number(text):
    try:
        n = Decimal(text)
    except InvalidOperation:
        return None
    return n if n.is_finite() else None


def _same(*, got, want):
    w = _number(want)
    return got == want if w is None else _number(got) == w


def _compare(*, head, rows, want_head, want_rows):
    if head != want_head:
        return [f"header want {','.join(want_head)} got {','.join(head) or '(empty)'}"]
    wrong, got = [], {}
    for r in rows:
        if r[0] in got:
            wrong.append(f"duplicate row {r[0]}")
        got[r[0]] = r
    for w in want_rows:
        r = got.pop(w[0], None)
        if r is None:
            wrong.append(f"missing row {w[0]}")
        elif len(r) != len(w):
            wrong.append(f"{w[0]}: want {len(w)} fields got {len(r)}")
        else:
            wrong += [f"{w[0]}: {name} want {b} got {a}"
                      for name, a, b in zip(head[1:], r[1:], w[1:]) if not _same(got=a, want=b)]
    return wrong + [f"extra row {key}" for key in got]


def check(*, out, want):
    want_head, want_rows = _read(want)
    if not Path(out).is_file():
        return {"passed": False, "wrong": ["no out.csv"]}
    try:
        head, rows = _read(out)
    except (OSError, UnicodeError, csv.Error) as e:
        return {"passed": False, "wrong": [f"out.csv unreadable: {e}"]}
    wrong = _compare(head=head, rows=rows, want_head=want_head, want_rows=want_rows)
    wrong = [" ".join(w.split()) for w in wrong]      # one line each
    return {"passed": not wrong, "wrong": wrong}


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        print("usage: check_rows.py out.csv want.csv   (exit 0 passed, 1 wrong, 2 usage)")
        sys.exit(2)
    result = check(out=sys.argv[1], want=sys.argv[2])
    print("\n".join(result["wrong"]) or "passed")
    sys.exit(0 if result["passed"] else 1)
