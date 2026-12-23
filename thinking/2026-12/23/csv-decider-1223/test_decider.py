#!/usr/bin/env python3
# test_decider.py: replays the recorded runs under different deciders and checks what each ends with; no tree, no model.
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "csv-trial-1223"))
import table  # noqa: E402

REC = {name: HERE / "recorded" / name for name in ("plain", "shell", "rules")}
TMP = Path(tempfile.mkdtemp(prefix="test-decider-"))
failed, boxes, BASES, PER = [], 0, {}, {}


def check(name, ok, got=""):
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        failed.append(name)
        print("  got: " + str(got)[-1500:])


def cli(*args):
    r = subprocess.run([sys.executable, str(HERE / "csv-decider"), *map(str, args)], capture_output=True, text=True,
                       timeout=120)
    return r.returncode, r.stdout + r.stderr


class Box:
    """One results folder with its own keeper."""

    def __init__(self, grant=0):
        global boxes
        boxes += 1
        self.dir, self.runs = TMP / f"box{boxes}", {}
        if grant:
            self.cmd("grant", grant)

    def cmd(self, *args):
        return cli(*args, "--results", self.dir / "replay")

    def replay(self, name, *args):
        code, out = cli("--replay", REC[name], "--results", self.dir, *args)
        folder = self.dir / "replay" / (self.dir / "replay" / "last").read_text().strip()
        self.runs[folder.name] = name
        said = [json.loads(x) for x in (folder / "decisions.jsonl").read_text().splitlines()]
        return {"code": code, "out": out, "said": said, "run": folder.name,
                "readings": json.loads((folder / "summary.json").read_text())["readings"]}

    def account(self):
        path = self.dir / "replay" / "keeper" / "state.json"
        state = json.loads(path.read_text())["workers"].get("csv-worker") if path.exists() else None
        return state or {"in_use": None, "asks": 0, "balance": 0, "pending": None}

    def in_use(self):
        return self.runs.get(self.account()["in_use"], "none")


def base(name, grant):
    """A copy of one results folder in which `name` was replayed by shipped: made once, copied for each use."""
    if (name, grant) not in BASES:
        box = Box(grant)
        BASES[name, grant] = box, box.replay(name)
    made, run = BASES[name, grant]
    box = Box()
    if made.dir.exists():
        shutil.copytree(made.dir, box.dir)
    box.runs = dict(made.runs)
    return box, run


def meaning(run, question):
    return next((d["meaning"] for d in run["said"] if d["question"] == question), "-")


def plain_then_rules(*args, grant=10):
    box = Box(grant)
    a, b = box.replay("plain", *args), box.replay("rules", *args)
    return box, a, b


def script(name, body, mode=0o755):
    path = TMP / name
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(mode)
    return path


def says(answer):
    return "cat >/dev/null; echo '{\"answer\": \"%s\", \"why\": \"a test says so\"}'" % answer


def steady(word):
    """A decider that lets everything run and be used, then always says `word` about the winner."""
    return script("always-" + word, "d=$(cat); case $d in *'\"question\": \"go_on\"'*) a=go;; "
                  "*'\"question\": \"result\"'*) a=yes;; *) a=" + word + ";; esac\n"
                  "echo \"{\\\"answer\\\": \\\"$a\\\", \\\"why\\\": \\\"a test says so\\\"}\"")


def files():
    return {str(p.relative_to(HERE)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(HERE.rglob("*")) if p.is_file() and p.relative_to(HERE).parts[0] != "deciders"}


FOUR = {"shipped": ["--decider", "shipped"], "cheapest need=6": ["--decider", "cheapest", "--set", "need=6"],
        "cheapest need=7": ["--decider", "cheapest", "--set", "need=7"], "never-ask": ["--decider", "never-ask"],
        "first-wrong": ["--decider", "first-wrong"]}


def outcome(box, a, b):
    return (a["readings"]["runs_done"] + b["readings"]["runs_done"],
            a["readings"]["model_calls"] + b["readings"]["model_calls"],
            f"{meaning(a, 'result')}/{meaning(b, 'result')}", box.in_use(), box.account()["asks"])


def test_proof():
    before, got = files(), {}
    for name, args in FOUR.items():
        box, a, b = plain_then_rules(*args)
        got[name] = PER[name] = outcome(box, a, b)
        check(f"proof: {name} exits 0", a["code"] == 0 and b["code"] == 0, a["out"] + b["out"])
    row = "  {:<16} {:>9} {:>11}  {:<8} {:<14} {:>4}"
    print(row.format("decider", "runs done", "model calls", "result", "version in use", "asks"))
    for name, o in got.items():
        print(row.format(name, *o))
    check("shipped, cheapest need=6 and first-wrong differ",
          len({got["shipped"], got["cheapest need=6"], got["first-wrong"]}) == 3, got)
    check("need=6 and need=7 differ", got["cheapest need=6"] != got["cheapest need=7"], got)
    own = steady("old")
    box, a, b = plain_then_rules("--decider", own)
    check("a decider written by the test works by path: nothing is ever adopted",
          a["code"] == 0 and box.in_use() == "none" and b["readings"]["runs_done"] == 8, b["out"])
    check("no file outside deciders/ was changed", files() == before,
          [k for k in set(before) | set(files()) if before.get(k) != files().get(k)])


def commands(out):
    return [line.strip() for line in out.splitlines() if line.startswith("      ") and "csv-decider" in line]


def paste(line):
    r = subprocess.run(line, shell=True, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def balance_zero(*args):
    box, a = base("plain", 0)
    return box, a, box.replay("rules", *args)


def columns(line):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in line)


def shape(language, opening, luck, *args):
    box, a, b = balance_zero(*args)
    check(f"{language}, balance 0: the first version is free, the change is not adopted",
          box.in_use() == "plain" and box.account()["asks"] == 1 and f"language {language}" in b["out"], b["out"])
    asked = b["out"][max(0, b["out"].find(opening)):]
    lines = commands(asked)
    check(f"{language}: the question is printed last, 3 options, 3 commands, grant 1 and grant 6",
          asked.startswith(opening) and asked.count("[ ] ") == 3 and len(lines) == 3
          and asked.rstrip().endswith(lines[-1]) and f" grant 1 --for {b['run']} " in lines[0]
          and f" grant 6 --for {b['run']} " in lines[1] and f" refuse --for {b['run']} " in lines[2]
          and luck in asked, asked)
    words = [x for x in asked.splitlines() if x.strip() not in lines]
    check(f"{language}: the question is at most 100 columns wide (commands aside)",
          all(columns(x) <= 100 for x in words), asked)
    return box, b, words


def test_balance_zero():
    shape("en", "QUESTION FOR YOU", "may be luck", "--language", "en")
    box, b, words = shape("zh", "要問你一件事", "可能只是運氣")
    left = re.sub(r"\b(CSV|agent|task|model|tools|source|token|AI)\b", "", "\n".join(words))
    check("zh is the default and has no English sentence", not re.search("[A-Za-z]{2,}", left), left)
    lines = commands(b["out"])
    code, out = paste(lines[0])
    check("pasted grant 1 adopts without another run",
          code == 0 and box.in_use() == "rules" and box.account()["balance"] == 0 and len(box.runs) == 2
          and "已改用新版" in out, out)
    once = box.account()
    code, out = paste(lines[0])
    check("pasted again: exit 6, says why in Chinese, nothing changes",
          code == 6 and "不在等你回答" in out and box.account() == once, (code, out))
    box, a, b = balance_zero("--decider", steady("new"))
    check("a decider without why_user still gives a readable question",
          "理由：（判斷程式只給了英文）a test says so" in b["out"] and len(commands(b["out"])) == 3, b["out"])
    box, a, b = balance_zero()
    code, out = paste(commands(b["out"])[2])
    check("pasted refuse keeps the old", code == 0 and box.in_use() == "plain" and not box.account()["pending"], out)
    box, a, b = balance_zero("--decider", "never-ask")
    check("never-ask with balance 0: no question, asks 0", box.account()["asks"] == 0 and box.in_use() == "plain"
          and "要問你" not in b["out"] and "not worth asking" in b["out"], b["out"])


def test_failures():
    kinds = {"missing": (TMP / "nothing-here", "no such program"),
             "not executable": (script("noexec", says("go"), 0o644), "not executable"),
             "exit 1": (script("exit1", "exit 1"), "exit 1"),
             "too slow": (script("slow", "sleep 30"), "too slow"),
             "garbage": (script("garbage", "cat >/dev/null; echo nonsense"), "not one JSON object"),
             "word not offered": (script("odd", says("maybe")), "not offered"),
             "empty why_user": (script("nouser", "cat >/dev/null; "
                                       "echo '{\"answer\": \"go\", \"why\": \"w\", \"why_user\": \"\"}'"), "why_user"),
             "no why": (script("nowhy", "cat >/dev/null; echo '{\"answer\": \"go\"}'"), "no `why`")}
    for name, (path, message) in kinds.items():
        box = Box(10)
        a = box.replay("plain", "--decider", path, "--decider-timeout", "1")
        check(f"failure {name}: exit 3, printed, nothing run or adopted", a["code"] == 3 and message in a["out"]
              and box.in_use() == "none" and a["readings"]["runs_done"] == 0 and a["said"][0]["failure"], a["out"])
        if name == "too slow":
            continue      # every question would wait the whole timeout again; checked once below
        box, _ = base("plain", 10)
        b = box.replay("rules", "--decider", path, "--on-decider-failure", "shipped")
        check(f"failure {name}, fallback shipped: shipped's outcome, exit 3",
              (b["code"], box.in_use()) == (3, "rules") and b["readings"]["runs_done"] == 8, b["out"])
    box = Box(10)
    a = box.replay("plain", "--decider", kinds["too slow"][0], "--decider-timeout", "0.3",
                   "--on-decider-failure", "shipped")
    check("failure too slow, fallback shipped: shipped's outcome, exit 3",
          a["code"] == 3 and box.in_use() == "plain", a["out"])


def test_words():
    for name, args in FOUR.items():
        per = PER[name]      # the proof ran it
        one = outcome(*plain_then_rules(*args, "--words", "one"))
        check(f"--words one gives the same outcome: {name}", per == one, (per, one))
    box = Box(10)
    a = box.replay("plain", "--decider", script("warn", says("warn")), "--words", "one")
    check("warn adopts and prints a warning",
          a["code"] == 0 and box.in_use() == "plain" and "warning: a test says so" in a["out"], a["out"])


def test_ask():
    box, a = base("plain", 10)
    b = box.replay("plain", "--decider", steady("ask"))
    check("ask with no key changed: no question, the old version stays", "nothing to ask: the settings are the same"
          in b["out"] and "要問你" not in b["out"] and box.account()["asks"] == 0 and box.account()["in_use"] == a["run"],
          b["out"])
    box, a = base("plain", 10)
    b = box.replay("rules", "--decider", steady("ask"))
    check("trust left after paying: the first option does not promise to ask again", "好，准這次。" in b["out"]
          and "之後 9 點以內的改動可以自己採用" in b["out"] and "下次要改再問你" not in b["out"], b["out"])


def test_cap():
    a = Box().replay("plain", "--decider", script("always-go", says("go")), "--max-total-calls", "8", "--jobs", "1")
    check("a decider that always says go still stops at --max-total-calls",
          a["readings"]["runs_done"] == 2 and "--max-total-calls 8" in a["out"], a["out"])


def test_shipped_is_the_old_rule():
    summaries = {n: json.loads((p / "summary.json").read_text()) for n, p in REC.items()}
    for first in REC:
        for second in REC:
            box, a = base(first, 10)
            b = box.replay(second)
            keep, _ = table.decide(old=summaries[first], new=summaries[second])
            now = box.account()["in_use"]
            check(f"shipped equals the old rule: {first} -> {second} ({'keep' if keep else 'not keep'})",
                  now == (b["run"] if keep else a["run"]), b["out"])


def show(box, *args):
    return box.cmd("show", *args)


def test_question_is_kept():
    box, a, b = balance_zero()
    folder = box.dir / "replay" / b["run"]
    table_text = (folder / "table.txt").read_text()
    check("the question's facts are in question.json, not in table.txt",
          (folder / "question.json").is_file() and "要問你" not in table_text, table_text)
    code, out = show(box)
    check("show prints the table, then the question", code == 0 and table_text in out and len(commands(out)) == 3, out)
    box.cmd("grant", "1")
    code, out = show(box)
    check("show builds the question with the present balance",
          "它現在有 1 點" in out and f" grant 0 --for {b['run']} " in out and box.in_use() == "plain", out)
    code, out = show(box, "--language", "en")
    check("show in English", "QUESTION FOR YOU" in out and "Reason given: the new version" in out, out)
    check("no rerun line while the old version is the one judged against", "重跑過" not in out and "run again" not in out, out)
    # newer numbers of the version in use
    c = box.replay("plain", "--decider", steady("new"))
    check("newer numbers keep the question and move its `over`", box.account()["in_use"] == c["run"]
          and box.account()["pending"]["run"] == b["run"] and box.account()["pending"]["over"] == c["run"], c["out"])
    last = c["out"].rstrip().splitlines()[-1]
    check("a run that asks nothing ends with the line about the waiting question",
          last.startswith("還有一題在等你：") and " show --results " in last, c["out"])
    code, out = paste(last.partition("：")[2])
    check("that line pasted shows the question of the earlier run",
          code == 0 and f" --for {b['run']} " in out and len(commands(out)) == 3, out)
    old = box.dir / "replay" / c["run"] / "summary.json"
    summary = json.loads(old.read_text())
    summary["readings"]["runs_passed"] = 1
    old.write_text(json.dumps(summary))
    code, shown = show(box)
    check("after a rerun: the old counts are the present ones, and a line says so",
          "舊版 8 次做對 1 次" in shown and "之後舊版又重跑過" in shown, shown)
    check("the same in English", "it has been run again since" in show(box, "--language", "en")[1])
    old.unlink()
    code, shown = show(box)
    check("rerun summary unreadable: the stored numbers, with that line",
          code == 0 and "舊版 8 次做對 6 次" in shown and "之後舊版又重跑過" in shown, shown)
    code, out = paste(commands(out)[0])
    check("and its first command adopts", code == 0 and box.account()["in_use"] == b["run"], out)


def test_replies():
    box = Box()
    check("trust reply is Chinese", "現在有 0 點" in box.cmd("trust")[1])
    check("trust reply in English", "trust 0" in box.cmd("trust", "--language", "en")[1])
    check("grant reply", box.cmd("grant", "2") == (0, "給了 2 點，現在有 2 點。版本沒有變。\n"))
    for args, code, text in ((["refuse"], 1, "沒有在等你回答的題目"), (["bad"], 1, "沒有更早的版本"),
                             (["grant", "-1"], 2, "0 以上的整數"), (["grant"], 2, "要接一個整數"),
                             (["refuse", "--for", "x"], 1, "不在等你回答")):
        got = box.cmd(*args)
        check(f"error in Chinese: {' '.join(args)}", got[0] == code and text in got[1], got)
    got = box.cmd("refuse", "--language", "en")
    check("error in English", got == (1, "csv-decider: nothing is pending\n"), got)
    box, a, b = balance_zero()
    got = box.cmd("grant", "5")
    check("plain grant says the question still waits", "版本沒有變" in got[1] and "還有一題在等你" in got[1]
          and box.in_use() == "plain", got)
    got = box.cmd("refuse")
    check("refuse reply", got[0] == 0 and "繼續用舊版" in got[1] and not box.account()["pending"], got)
    box, a, b = balance_zero()
    path = box.dir / "replay" / "keeper" / "state.json"
    path.write_text('{"workers": {"csv-worker": {"balance": 0}}}')
    got = box.cmd("trust")
    check("a damaged entry: exit 3, no traceback", got[0] == 3 and "Traceback" not in got[1], got)


def test_build_on():
    box, a, b = balance_zero()
    real = box.dir / "kept"
    shutil.copytree(box.dir / "replay", real)
    worker = TMP / "w-build.toml"
    code, out = cli("grant", "1", "--for", b["run"], "--results", real, "--worker", worker)
    lines = out.splitlines()
    check("grant --for: a second line with the restore command", code == 0 and len(lines) == 2
          and lines[1].startswith("要接著這一版改，先把它的設定放回 worker.toml：") and f"restore --results {real}" in lines[1], out)
    code, out = paste(lines[1].partition("：")[2])
    check("that command pasted puts the adopted settings back",
          code == 0 and worker.read_text() == (real / b["run"] / "worker.toml").read_text(), out)
    code, out = box.cmd("grant", "1", "--for", b["run"])
    check("no restore line for a replay folder", code == 0 and len(out.splitlines()) == 1, out)


def test_held():
    # fails on the second go_on, would say yes and new afterwards
    once = TMP / "failed-once"
    body = (f"d=$(cat); case $d in *'\"question\": \"go_on\"'*) case $d in *'\"runs_done\": 3'*) "
            f"[ -e {once} ] || {{ touch {once}; exit 1; }};; esac; a=go;; "
            "*'\"question\": \"result\"'*) a=yes;; *) a=new;; esac\n"
            "echo \"{\\\"answer\\\": \\\"$a\\\", \\\"why\\\": \\\"w\\\"}\"")
    a = Box(10)
    got = a.replay("plain", "--decider", script("held", body), "--jobs", "1")
    check("after a held question, result is not asked and nothing is adopted",
          got["code"] == 3 and a.in_use() == "none" and meaning(got, "result") == "-"
          and "nothing is adopted" in got["out"], got["out"])


def test_suspended():
    box, a = base("plain", 10)
    box.replay("rules")
    path = box.dir / "replay" / "keeper" / "policy.json"
    path.write_text(path.read_text().replace("as-usual", "suspend"))
    box.cmd("bad")
    b = box.replay("rules", "--decider", "never-ask")
    check("never-ask while suspended: old, no question", "not worth asking: changes are stopped" in b["out"]
          and box.account()["asks"] == 0 and b["readings"]["trust_suspended"] is True, b["out"])


def test_hints():
    box, a = base("plain", 10)
    b = box.replay("rules", "--decider", steady("old"))
    check("no restore hint on a replay", "restore" not in b["out"], b["out"])
    code = ("import sys; sys.dont_write_bytecode = True; sys.path[:0] = [sys.argv[1]]; import trial, judge; "
            "print(judge.restore_hint(trial.parse(sys.argv[2:])))")

    def hint(*args):
        return subprocess.run([sys.executable, "-c", code, str(HERE), *args], capture_output=True, text=True).stdout

    plain = hint()
    check("restore hint: full path, no flags by default",
          f"{HERE / 'csv-decider'} restore'" in plain and "--worker" not in plain, plain)
    other = hint("--worker", str(TMP / "w.toml"), "--who", "me")
    check("restore hint: flags and --worker when not default",
          "--who me" in other and f"--worker {TMP / 'w.toml'}" in other, other)
    os.environ["CSV_DECIDER_RESULTS"] = str(TMP / "from-env")
    check("--results is printed when it comes from the environment", f"--results {TMP / 'from-env'}" in hint(), hint())
    del os.environ["CSV_DECIDER_RESULTS"]


def test_interrupt():
    for number, sig in enumerate((signal.SIGINT, signal.SIGTERM)):
        mark = TMP / f"judging{number}"
        path = script(f"stuck{number}", "d=$(cat); case $d in *'\"question\": \"go_on\"'*) "
                      "echo '{\"answer\": \"go\", \"why\": \"w\"}';; "
                      f"*) touch {mark}; sleep 30;; esac")
        results = TMP / f"interrupt{number}"
        p = subprocess.Popen([sys.executable, str(HERE / "csv-decider"), "--replay", str(REC["plain"]), "--results",
                              str(results), "--decider", str(path)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True)
        for _ in range(600):
            if mark.exists():
                break
            time.sleep(0.05)
        p.send_signal(sig)
        out = p.communicate(timeout=60)[0]
        last = results / "replay" / "last"
        check(f"{sig.name} while judging: 130, no traceback, table.txt and last written",
              p.returncode == 130 and "Traceback" not in out and last.is_file()
              and (last.parent / last.read_text().strip() / "table.txt").is_file(), (p.returncode, out))
    # the signal lands right after the keeper has acted
    for act, args, text in (("adopt", [], "new version in use"), ("ask", ["--decider", steady("ask")], "要問你")):
        box, a = base("plain", 10)
        code = ("import os, signal, sys; sys.dont_write_bytecode = True; sys.path[:0] = [sys.argv[1]]; import trial\n"
                f"real = trial.trust.Keeper.{act}\n"
                "def act(*x, **k):\n    got = real(*x, **k); os.kill(os.getpid(), signal.SIGINT); return got\n"
                f"trial.trust.Keeper.{act} = act\n"
                "sys.exit(trial.run_cli(argv=sys.argv[2:]))")
        p = subprocess.run([sys.executable, "-c", code, str(HERE), "--replay", str(REC["rules"]), "--results",
                            str(box.dir), *map(str, args)], capture_output=True, text=True, timeout=60)
        check(f"a signal during keeper.{act}: 130 and the act is still shown",
              p.returncode == 130 and text in p.stdout and "Traceback" not in p.stderr, p.stdout + p.stderr)


def test_compare():
    p = subprocess.run([sys.executable, str(HERE / "compare")], capture_output=True, text=True, timeout=300)
    rows = [[c.strip() for c in line.split("|")] for line in p.stdout.splitlines()]
    check("compare: exit 0, a table in Chinese", p.returncode == 0 and rows[0] == ["判斷程式", "舊版", "新版", "結果"],
          p.stdout + p.stderr)
    check("compare: the five verdicts", [r[3] for r in rows[1:]] == ["留舊版", "問你", "用新版", "留舊版", "兩版都不用"],
          p.stdout)
    check("compare: columns line up", len({tuple(columns(x) for x in line.split("|")[:3])
                                           for line in p.stdout.splitlines()}) == 1, p.stdout)


for test in (test_question_is_kept, test_replies, test_held, test_suspended, test_hints, test_interrupt, test_compare,
             test_build_on,             test_proof, test_balance_zero, test_failures, test_words, test_ask, test_cap, test_shipped_is_the_old_rule):
    test()
print(f"{len(failed)} failed (temp folder {TMP})")
sys.exit(1 if failed else 0)
