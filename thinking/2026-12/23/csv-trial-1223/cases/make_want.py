#!/usr/bin/env python3
# Reference program of the rules in README.md: writes want.csv beside each case's in.csv.
import csv, sys
from decimal import Decimal
from pathlib import Path


def summarize(*, rows):
    seen, people = set(), {}
    for r in rows:
        email = r["email"].strip().lower()
        p = people.setdefault(email, {"customer": r["customer"], "orders": 0, "total": Decimal(0)})
        key = (r["order_id"], r["type"])
        if key in seen:
            continue
        seen.add(key)
        if r["type"] == "order":
            p["orders"] += 1
            p["total"] += Decimal(r["amount"])
        else:
            p["total"] -= Decimal(r["amount"])
    return people


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    for src in sorted(root.glob("*/in.csv")):
        with src.open(newline="", encoding="utf-8") as f:
            people = summarize(rows=csv.DictReader(f))
        with src.with_name("want.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["email", "customer", "orders", "total"])
            for email, p in sorted(people.items()):
                w.writerow([email, p["customer"], p["orders"], f"{p['total']:.2f}"])


if __name__ == "__main__":
    main()
