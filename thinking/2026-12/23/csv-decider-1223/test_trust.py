#!/usr/bin/env python3
"""Checks the trust keeper through its command, in a temp folder: every command, every bad-change rule, and many at once."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
TRUST = str(HERE / "trust")
FAILED = []


def check(name, ok, got=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  got {got}"))
    if not ok:
        FAILED.append(name)


def start(dir, *args):
    return subprocess.Popen([sys.executable, TRUST, "--dir", str(dir), *args], stdout=subprocess.PIPE, text=True)


def done(p):
    out = p.communicate(timeout=60)[0]
    return p.returncode, json.loads(out) if out.strip() else {}


def run(dir, *args):
    return done(start(dir, *args))


def log(dir):
    return [json.loads(x) for x in (dir / "log.jsonl").read_text().splitlines()]


def expect(name, dir, args, code, **want):
    got_code, got = run(dir, *args.split())
    check(name, got_code == code and all(got.get(k, "(none)") == v for k, v in want.items()), (got_code, got))
    return got


def commands(tmp):
    d = tmp / "cmd"
    expect("show: starts at 0", d, "show", 0, balance=0, in_use=None, pending=None, asks=0)
    check("policy written when missing", json.loads((d / "policy.json").read_text())["on_bad_change"] == "as-usual")
    expect("price: sum", d, "price task model", 0, price=2)
    expect("price: first", d, "price first", 0, price=0)
    expect("price: no key", d, "price", 0, price=0)
    expect("price: unknown key", d, "price colour", 2)
    expect("refuse: nothing pending", d, "refuse", 1)
    expect("bad: nothing in use", d, "bad", 1)
    expect("adopt: first version at balance 0", d, "adopt r1 --price-of first", 0, in_use="r1", balance=0)
    expect("bad: nothing before the first", d, "bad", 1)
    expect("adopt: too little", d, "adopt r2 --price-of task --over r1", 4)
    expect("adopt: stale --over", d, "adopt r2 --price-of task --over r0", 6)
    expect("adopt: no --over while one is in use", d, "adopt r2 --price-of task", 6)
    expect("adopt: 'first' cannot buy a change", d, "adopt r2 --price-of first --over r1", 2)
    expect("adopt: unknown key", d, "adopt r2 --price-of colour --over r1", 2)
    expect("adopt: nothing moved", d, "show", 0, balance=0, in_use="r1")
    expect("ask", d, "ask r2 --price-of task model --over r1", 0, asks=1, price=2)
    expect("grant: only adds", d, "grant 1", 0, adopted=None, balance=1, waiting="r2")
    check("grant: not an answer yet", "answered_after_s" not in log(d)[-1], log(d)[-1])
    expect("grant without --for never adopts, even when it covers", d, "grant 0", 0, adopted=None, balance=1)
    expect("grant --for: not enough changes nothing", d, "grant 0 --for r2", 6)
    expect("grant --for: another run changes nothing", d, "grant 9 --for r9", 6)
    expect("grant --for: nothing moved", d, "show", 0, balance=1, in_use="r1")
    expect("grant --for: covers, adopts", d, "grant 2 --for r2", 0, adopted="r2", balance=1)
    check("grant: log has answered_after_s", log(d)[-1].get("answered_after_s", -1) >= 0, log(d)[-1])
    expect("grant --for pasted twice changes nothing", d, "grant 2 --for r2", 6)
    expect("show: after adopting", d, "show", 0, in_use="r2", pending=None, asks=1, balance=1)
    expect("adopt: same version, price 0", d, "adopt r2b --price-of --over r2", 0, balance=1, in_use="r2b")
    expect("bad: skips newer numbers of the same version", d, "bad", 0, in_use="r1", balance=1)
    expect("no refund on bad", d, "show", 0, balance=1)
    run(d, "ask", "r3", "--price-of", "task", "model", "--over", "r1")
    expect("ask: replaces the pending one", d, "ask r4 --price-of task model --over r1", 0, asks=3)
    expect("refuse --for: not the pending one", d, "refuse --for r3", 1)
    expect("refuse", d, "refuse --for r4", 0, refused="r4", in_use="r1", balance=1)
    expect("refuse --for pasted twice", d, "refuse --for r4", 1)
    expect("ask: stale --over", d, "ask r4 --price-of task --over r0", 6)
    expect("ask: stale counts nothing", d, "show", 0, pending=None, asks=3)
    check("refuse: log has answered_after_s", log(d)[-1].get("answered_after_s", -1) >= 0, log(d)[-1])
    run(d, "ask", "r5", "--price-of", "task", "--over", "r1")
    expect("adopt drops the pending question", d, "adopt r6 --price-of task --over r1", 0, balance=0)
    expect("adopt drops pending: shown", d, "show", 0, pending=None)
    run(d, "ask", "r7", "--price-of", "task", "--over", "r6")
    run(d, "bad")
    expect("grant --for: stale question not adopted", d, "grant 3 --for r7", 6)
    expect("grant: stale question leaves the balance", d, "show", 0, in_use="r1", balance=0)
    expect("grant: stale question, plain grant only adds", d, "grant 3", 0, adopted=None, balance=3, waiting="r7")
    expect("refuse: bare drops whatever waits", d, "refuse", 0, refused="r7")
    run(d, "ask", "r8", "--price-of", "task", "--over", "r1")
    expect("newer numbers keep the question", d, "adopt r1b --price-of --over r1", 0, in_use="r1b")
    pending = run(d, "show")[1]["pending"]
    check("newer numbers move the question's over", (pending["run"], pending["over"]) == ("r8", "r1b"), pending)
    expect("the moved question can be granted", d, "grant 0 --for r8", 0, adopted="r8", balance=2)
    expect("grant: negative", d, "grant -1", 2)
    check("another worker has its own balance", run(d, "--who", "other", "show")[1].get("balance") == 0)


def bad_rules(tmp):
    for rule, balance, adopt_code, suspended in (
            ("as-usual", 4, 0, False), ("suspend", 4, 5, True), ("zero", 0, 4, False)):
        d = tmp / rule
        d.mkdir()
        policy = {"prices": {"first": 0, "task": 1, "tools": 0}, "on_bad_change": rule}
        (d / "policy.json").write_text(json.dumps(policy))
        for line in ("adopt a --price-of first", "grant 5", "adopt b --price-of task --over a"):
            run(d, *line.split())
        expect(f"{rule}: bad rolls back", d, "bad", 0, in_use="a", balance=balance, suspended=suspended)
        expect(f"{rule}: next change", d, "adopt c --price-of task --over a", adopt_code)
        if rule == "suspend":
            expect("suspend: a change that costs 0 is stopped too", d, "adopt z --price-of tools --over a", 5)
            expect("suspend: same settings, newer numbers, is not blocked", d, "adopt a2 --price-of --over a", 0,
                   in_use="a2")
            expect("suspend: still on after that", d, "show", 0, suspended=True, before=[])
            run(d, "ask", "c", "--price-of", "task", "--over", "a2")
            expect("suspend: grant 0 --for lifts and adopts", d, "grant 0 --for c", 0, adopted="c", balance=3)
            expect("suspend: lifted", d, "show", 0, suspended=False)


def broken(tmp):
    d = tmp / "broken"
    run(d, "grant", "2")
    before = (d / "state.json").read_text()
    for what in ("{", "[]", '{"prices": {"task": -1}, "on_bad_change": "zero"}',
                 '{"prices": {"task": 1.5}, "on_bad_change": "zero"}', '{"prices": {}, "on_bad_change": "never"}'):
        (d / "policy.json").write_text(what)
        codes = [run(d, *x.split())[0] for x in ("grant 1", "adopt r --price-of first", "show")]
        kept = (d / "state.json").read_text() == before and (d / "policy.json").read_text() == what
        check(f"broken policy {what[:50]}", codes == [3, 3, 3] and kept, codes)


def damaged(tmp):
    d = tmp / "damaged"
    run(d, "grant", "2")
    good = json.loads((d / "state.json").read_text())["workers"]["csv-worker"]
    for entry in ({}, None, [], {**good, "balance": "2"}, {**good, "pending": {"run": "x"}}, {**good, "before": 1}):
        (d / "state.json").write_text(json.dumps({"workers": {"csv-worker": entry}}))
        p = subprocess.run([sys.executable, TRUST, "--dir", str(d), "grant", "1"], capture_output=True, text=True)
        check(f"damaged worker entry {str(entry)[:50]}", p.returncode == 3 and "Traceback" not in p.stderr
              and "damaged" in p.stdout, (p.returncode, p.stdout, p.stderr))


def log_trouble(tmp):
    d = tmp / "nolog"
    run(d, "grant", "2")
    before = (d / "state.json").read_text()
    (d / "log.jsonl").unlink()
    (d / "log.jsonl").mkdir()
    code = run(d, "grant", "1")[0]
    check("a log that cannot be opened: exit 3, nothing changes",
          code == 3 and (d / "state.json").read_text() == before, code)
    (d / "log.jsonl").rmdir()
    (d / "log.jsonl").symlink_to("/dev/full")
    p = subprocess.run([sys.executable, TRUST, "--dir", str(d), "grant", "1"], capture_output=True, text=True)
    check("a log write that fails after the act: a warning, not a failure", p.returncode == 0
          and json.loads(p.stdout)["balance"] == 3 and "warning" in p.stderr, (p.returncode, p.stdout, p.stderr))


def at_once(tmp):
    d = tmp / "grants"
    codes = [done(p)[0] for p in [start(d, "grant", "1") for _ in range(20)]]
    check("20 grants at once = 20", codes == [0] * 20 and run(d, "show")[1]["balance"] == 20, codes)
    d = tmp / "adopts"
    run(d, "adopt", "base", "--price-of", "first")
    run(d, "grant", "1")
    ps = [start(d, "adopt", f"r{i}", "--price-of", "task", "--over", "base") for i in range(20)]
    codes = [done(p)[0] for p in ps]
    state = run(d, "show")[1]
    check("20 adopts at once, balance 1: exactly one", codes.count(0) == 1 and set(codes) <= {0, 4, 6}
          and state["balance"] == 0 and state["before"] == ["base"], (codes, state))


def main():
    os.environ.pop("CSV_DECIDER_RESULTS", None)
    with tempfile.TemporaryDirectory(prefix="trust-test-") as t:
        tmp = pathlib.Path(t)
        for part in (commands, bad_rules, broken, damaged, log_trouble, at_once):
            part(tmp)
        os.environ["CSV_DECIDER_RESULTS"] = t
        p = subprocess.run([sys.executable, TRUST, "show"], capture_output=True, text=True)
        check("default folder is $CSV_DECIDER_RESULTS/keeper", p.returncode == 0 and (tmp / "keeper/policy.json").exists(),
              p.stdout + p.stderr)
    print(f"{len(FAILED)} failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
