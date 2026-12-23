# test_tree_prose.py: step 2 on test_tree.py's scratch tree: the fake translator, a program translator, refusals, prose back.
import json
import os
import stat
import sys

sys.dont_write_bytecode = True
import build  # noqa: E402
import callrow  # noqa: E402
import canned  # noqa: E402
import common  # noqa: E402
import scratchenv  # noqa: E402

PROGRAM = """#!/usr/bin/env python3
import os, shutil
for name in ('tree.py', 'answer.json'):
    shutil.copy(os.path.join(os.environ['C2_CANNED'], name), name)
"""


def _rows_after(count):
    return callrow.rows(path=common.CALLS)[count:]


def _program(folder):
    path = os.path.join(folder, "by-program")
    common.write_text(path=path, text=PROGRAM)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def run_checks(folder, *, tree, check):
    """tree(*words) -> (exit code, output); check(name, ok, got)."""
    def run(pair, *words, name):
        os.environ["C2_CANNED"] = canned.put(folder=os.path.join(folder, name), pair=pair)
        before = len(callrow.rows(path=common.CALLS))
        code, out = tree(*words)
        return code, out, _rows_after(before)

    build_words = ("build", "team", "--fake", "--seconds", "90")
    code, out, rows = run(canned.GOOD, *build_words, "--fresh", name="good")
    check("prose build: translated, built, every exam line ok", code == 0 and out.count("  ok ") == 6, out)
    check("build prints short lines, the raw ones are in build.log", "started notes/clerk" in out and "sent notes/lead -> notes/clerk" in out
          and "aos req" not in out and "kernel exec --name clerk" in common.read_text(
              path=os.path.join(common.load_current()["folder"], "build.log")), out)
    record = common.load_current()
    claim = common.read_json(path=os.path.join(record["folder"], "claim.json"))
    check("claim: limits and from", claim["limits"] == {"model_calls": 40, "seconds": 90} and claim["from"]["worked"] == "assumed", claim)
    whole, call = rows[-1], rows[0]
    check("rows: the translator call, then the run row with the total", len(rows) == 2 and call["by"] == "worker@1"
          and call["parent"] == whole["id"] and whole["parent"] is None and call["origins"][0]["text"] == call["input"][0]
          and whole["spent"]["model_calls"] == call["spent"]["model_calls"] + whole["spent_by_node"]["notes/clerk"]["model_calls"]
          and "the name" not in str(whole["assumed"]), rows)
    code, out = tree("show")
    check("show: by the worker, what translating spent, what was assumed", code == 0 and "by worker@1 (fake)" in out
          and "translated     2 calls" in out and "assumed 1: each works in the working folder" in out, out)
    for lang, part in (("en", "lead, under notes, is a person without a model; it works in the working folder."),
                       ("zh", "lead 在 notes 底下，是 person without a model，在 working folder 裡工作。")):
        code, out = tree("back", "--as", "prose", "--lang", lang)
        named = common.read_text(path=os.path.join(record["folder"], "back", "names.json"))
        check(f"back --as prose {lang}: sentences, no path of this scratch aos", code == 0 and part in out
              and scratchenv.ENVDIR not in out.split("--- not in this text ---")[0] + named, out + named)
    code, out, rows = run(canned.BACK, "check", "--as", "prose", name="back")
    check("check --as prose: same shape; the translation is a run of its own, its row last and holding the total",
          code == 0 and "same shape: 3 nodes" in out and [r["job"] for r in rows] == ["back", "check", "check"]
          and rows[1]["parent"] == rows[2]["id"] and rows[2]["parent"] is None
          and rows[2]["spent"]["model_calls"] == rows[1]["spent"]["model_calls"] == 2, (out, rows))
    _check_tree_cannot_spend(check=check)
    code, out, rows = run(canned.GOOD, "check", "--as", "prose", "--by", os.path.relpath(_program(folder)), name="relative")
    check("check --by with a relative path runs the program", rows[1:] and rows[1]["by"] == "by-program@1"
          and rows[1]["outcome"] == "done", (out, rows))
    code, out, _ = run(canned.INVENTED, "check", "--as", "prose", name="invented")
    check("check --as prose: an invented letter is a difference", code == 1 and "a letter not in the source" in out, out)
    program = _program(folder)
    code, out, rows = run(canned.GOOD, "build", "team", "--by", program, "--fake", "--seconds", "90", name="program")
    check("--by PROGRAM: same build; its model calls are unknown, not 0", code == 0 and rows[0]["by"] == "by-program@1"
          and rows[0]["spent"]["model_calls"] is None and rows[-1]["spent"]["model_calls"] is None, (out, rows))
    for pair, name, parts in ((canned.EMPTY, "empty", ["refused: what the letter from notes/lead to notes/clerk says"]),
                              (canned.REFUSED, "refused", ["refused: what clerk is", "refused: what the letter says"]),
                              (canned.UNKNOWN, "unknown", ["refused: missing from the names file: printer"])):
        code, out, rows = run(pair, *build_words, name=name)
        check(f"{name}: exit 3, each missing thing on a line, no repair", code == 3 and all(x in out for x in parts)
              and [r["outcome"] for r in rows] == ["refused", "refused"] and rows[-1]["refused"], (out, rows))
    code, out, rows = run(canned.LEFT_OUT, *build_words, name="leftout")
    check("a child left out: lines 3-4 led to nothing, 3 tries, nothing built", code == 1 and "lines 3-4 led to nothing" in out
          and [r["outcome"] for r in rows] == ["done", "done", "done", "failed"] and rows[0]["exam"]["passed"] is False,
          (out, rows))
    canned.put(folder=os.path.join(folder, "repair", "1"), pair=canned.LEFT_OUT)
    canned.put(folder=os.path.join(folder, "repair", "2"), pair=canned.GOOD)
    os.environ["C2_CANNED"] = os.path.join(folder, "repair")
    before = len(callrow.rows(path=common.CALLS))
    code, out = tree(*build_words)
    check("repair: the second try is good", code == 0 and len(_rows_after(before)) == 3, out)
    code, out, _ = run(canned.HIDDEN, *build_words, "--fresh", name="hidden")
    check("lines given to lead to hide the loss: the control catches it", code == 1 and "shape = control/team.py: - notes/clerk" in out,
          out)


def _check_tree_cannot_spend(*, check):
    env = scratchenv.Env()
    with open(os.path.join(env.llm, "llm", "limits.json"), encoding="utf-8") as f:
        rows = [x for x in json.load(f) if "/check-" in x["who"]]
    who = build.node_root(out_root=os.path.join(env.root, "kernel", "procs", "check-1"), path="notes/clerk")
    r = env.run(argv=["aos", "req", env.llm, "llm", "call", "--model", "fake", "--from", who],
                stdin='{"history":[{"role":"user","text":"hello"}]}\n', timeout=30)
    check("check tree: its nodes are capped at 0, a call from one is refused",
          rows and all(x["max"] == 0 for x in rows) and r.returncode == 5, (rows, r.returncode, r.stdout))
