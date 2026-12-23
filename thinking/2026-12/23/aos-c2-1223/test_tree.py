#!/usr/bin/env python3
# test_tree.py: one scratch tree, every model fake: build, show, hand changes, back, check, broken inputs, cap, down. Under 5 minutes.
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
os.environ["C2_NAME"] = "test"      # its own scratch aos and results, so the user's are not touched
import build  # noqa: E402
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import scratchenv  # noqa: E402
import test_tree_prose  # noqa: E402

failed = []


def check(name, ok, got=""):
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        failed.append(name)
        print("  got: " + str(got)[-2500:], flush=True)


def tree(*words):
    r = subprocess.run([os.path.join(HERE, "tree"), *words], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def write(folder, name, text):
    path = os.path.join(folder, name)
    common.write_text(path=path, text=text)
    return path


def run_checks(folder):
    names = ("--names", os.path.join(HERE, "texts", "names.json"), "--fake", "--seconds", "60")
    control = common.read_text(path=os.path.join(HERE, "control", "team.py"))
    # the fake model does what a line "use NAME {json}" tells it: here the title makes the clerk answer
    answering = write(folder, "team-fake.py",
                      control.replace("'title': 'List what was not done'", """'title': 'use mail_send {"re": 1, "title": "done"}'"""))
    code, out = tree("build", answering, *names)
    check("build: every exam line ok", code == 0 and out.count("  ok ") == 6 and "FAIL " not in out, out)
    code, out = tree("show")
    check("show: three nodes, nothing changed", code == 0 and "since the last build: nothing" in out and "notes/clerk" in out
          and "team-fake.py 12-13" in out and "calls" in out, out)
    code, out = tree("check")
    check("check: same shape", code == 0 and "same shape: 3 nodes" in out, out)
    code, out = tree("back")
    check("back: the letter is a gap", code == 0 and "notes/clerk: a letter from notes/lead" in out.split("not in this text")[1], out)
    hand_changes(folder)
    broken_inputs(folder, names=names, control=control, answering=answering)
    rows = callrow.rows(path=common.CALLS)
    check("call rows: a run row per build, the refused one too",
          [r["outcome"] for r in rows if r["parent"] is None][-4:] == ["done", "done", "refused", "done"], rows[-4:])


def hand_changes(folder):
    env = scratchenv.Env()
    out_root = common.load_current()["out_root"]
    notes, work = build.node_root(out_root=out_root, path="notes"), common.load_current()["work"]
    env.req(words=[notes, "kernel", "exec", "--name", "dana", "--cwd", work, env.home + "/src/human"])
    env.req(words=[notes, "kernel", "add", env.llm])      # kernel add takes a proc that runs elsewhere; its id is "llm"
    code, out = tree("show")
    check("show: nodes added by exec and by add", code == 0 and "+ notes/dana (in the tree, not in the text" in out
          and "+ notes/llm (in the tree, not in the text" in out, out)
    code, out = tree("back")
    check("back: dana in the text, the added one a gap", "'dana'" in out and "notes/llm: added with kernel add" in out, out)
    code, out = tree("check")
    check("check: a tree with hand-added nodes", code == 0 and "same shape: 4 nodes" in out, out)
    env.req(words=[notes, "kernel", "rm", "--kill", "lead"])
    env.req(words=[notes, "kernel", "exec", "--name", "lead", "--cwd", env.dir, env.home + "/src/human"])
    env.req(words=[notes, "kernel", "rm", "--kill", "clerk"])
    code, out = tree("show")
    check("show: a changed cwd and a node gone", "~ notes/lead cwd" in out and "- notes/clerk (in the text, not in the tree)" in out,
          out)
    lead = build.node_root(out_root=out_root, path="notes/lead")
    tool = os.path.join(env.repo, "proto9", "test", "decl", "checker", "decl-check")
    r = env.run(argv=[tool, lead, "--spec", env.home + "/spec/proc/kernel"])
    check("decl-check: a node that is no kernel does not fit the kernel spec", r.returncode == 1, r.stdout)


def broken_inputs(folder, *, names, control, answering):
    wrong = control.split("        'clerk'")[0].replace("'lead': proc(var('person_without_a_model'), cwd=WORK)",
                                                        "'lead': proc(var('person_without_a_model'), cwd='/tmp')") + "    }),\n})\n"
    code, out = tree("build", write(folder, "team-short.py", wrong), *names, "--fresh")
    check("exam: a child left out and a changed cwd fail the control", code == 1 and "FAIL     shape = control/team.py" in out
          and "- notes/clerk; ~ notes/lead cwd" in out, out)
    code, out = tree("build", write(folder, "team-bad.py", "import os\n" + control), *names)
    check("guard: an import is refused with exit 3", code == 3 and "is not loaded" in out, out)
    code, out = tree("build", answering, *names, "--fresh", "--cap", "1")
    env, record = scratchenv.Env(), common.load_current()
    clerk = build.node_root(out_root=record["out_root"], path="notes/clerk")
    time.sleep(3)
    check("cap 1: the clerk gets exactly one call", len(env.ledger(who=clerk)) == 1, (env.ledger(who=clerk), out))
    box, notices = exam.mail_seen(env=env, root=clerk)
    check("the clerk's letter is found", len(exam.arrivals(box=box, notices=notices, sender=build.node_root(
        out_root=record["out_root"], path="notes/lead"), title='use mail_send {"re": 1, "title": "done"}')) == 1, notices)


def main():
    began = time.monotonic()
    if os.path.exists(common.RESULTS):
        shutil.rmtree(common.RESULTS)      # results-test, left by a run that failed
    if os.path.exists(scratchenv.ENVDIR):
        print(f"a scratch aos is up at {scratchenv.ENVDIR}: run ./tree down first")
        return 2
    code, out = tree("build", os.path.join(HERE, "control", "team.py"), "--names", os.path.join(HERE, "texts", "names.json"),
                     "--cap", "0")
    check("cap 0 starts nothing", code == 3 and not os.path.exists(scratchenv.ENVDIR), out)
    try:
        with tempfile.TemporaryDirectory() as folder:
            run_checks(folder)
            test_tree_prose.run_checks(folder, tree=tree, check=check)
    finally:
        code, out = tree("down")
        check("down: the scratch aos is gone", code == 0 and not os.path.exists(scratchenv.ENVDIR), out)
    if not failed:
        shutil.rmtree(common.RESULTS)
    print(f"{len(failed)} failed, {round(time.monotonic() - began)} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
