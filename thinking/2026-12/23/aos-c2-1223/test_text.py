#!/usr/bin/env python3
# test_text.py: the parts that need no aos: the ast guard, lines that led to nothing, names, compare, limits, mail counting, rows.
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "proto9", "tool", "blueprint"))
import aos_blueprint  # noqa: E402
import build  # noqa: E402
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import guard  # noqa: E402
import names  # noqa: E402
import prose  # noqa: E402
import translate  # noqa: E402
import shape  # noqa: E402
import show  # noqa: E402

HEAD = "from aos_blueprint import blueprint, proc, ref, var\n"
GOOD = HEAD + """W = var('working_folder')
blueprint({'notes': proc(var('kernel'), cwd=W, procs={
    'lead': proc(var('person'), cwd=W),
    'clerk': proc(var('agent'), cwd=W, mail=[{'from': ref('notes/lead'), 'title': 'T', 'text': f"in {var('kernel')}"}]),
})})
"""


def guarded(source, *, literal_paths=False):
    return guard.check_source(source=source, literal_paths=literal_paths, text="")


class Guard(unittest.TestCase):
    def test_good_and_control_pass(self):
        self.assertEqual(guarded(GOOD), [])
        control = common.read_text(path=os.path.join(HERE, "control", "team.py"))
        self.assertEqual(guarded(control), [])

    def test_refused(self):
        bad = ["__import__('os').system('true')", "open('/etc/passwd').read()", "x = ''.join", "x = ().__class__",
               "import os", "from os import system", "from aos_blueprint import src", "x = [a for a in 'ab']",
               "x = lambda: 1", "x = {}['a']", "x = y", "x = f'{open}'", "x = f'{1!r}'", "var = 'a'",
               "proc('/a', env_set={'A': 'b'})", "proc(**{'target': '/a'})", "for x in 'a': pass",
               "x = {**{}}", "eval('1')", "def f(): pass"]
        for line in bad:
            with self.subTest(line=line):
                self.assertTrue(guarded(HEAD + line + "\n", literal_paths=True), line)

    def test_only_var_targets_for_a_translation(self):
        for line in ["proc('/bin/x')", "proc(var('k'), cwd='/tmp')", "proc(var('k'), mail=[{'from': '/a', 'title': 't'}])",
                     "proc(var('k'), env=['SECRET_KEY'])"]:
            with self.subTest(line=line):
                self.assertTrue(guarded(HEAD + line + "\n"))
        self.assertEqual(guarded(HEAD + "proc('/bin/x', cwd='/tmp')\n", literal_paths=True), [])

    def test_rules_on_the_loaded_blueprint(self):
        """The + forms pass the ast rules' shape tests for letters; the loaded Blueprint cannot hide them."""
        def judged(body):
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "t.py")
                common.write_text(path=path, text=HEAD + "blueprint({'n': proc(var('k'), " + body + ")})\n")
                bp, why = aos_blueprint.load(path, {"k": "/src/k"} if "var('w')" not in body else {"k": "/src/k", "w": "/w"})
            self.assertEqual(why, "")
            return guard.loaded_problems(bp=bp, targets={"/src/k"}, folders={"/w"}, text="the key")
        self.assertEqual(judged("cwd=var('w')"), [])
        for body, part in [("mail=[] + [{'from': '/a', 'title': 't'}]", "sender"), ("env=[] + ['SECRET_KEY']", "env name"),
                           ("cwd='/t' + 'mp'", "cwd"), ("cwd=var('k')", "cwd"),
                           ("procs={'c': proc(var('w'))}, cwd=var('w')", "target")]:
            with self.subTest(body=body):
                found = judged(body)
                self.assertTrue(found and part in found[0], found)
        self.assertTrue(guarded(HEAD + "proc(var('k'), env=[] + ['SECRET_KEY'])\n"))

    def test_origins(self):
        found = {o["thing"]: o["lines"] for o in guard.origins_of(source=GOOD)}
        self.assertEqual(found, {"notes": "3", "notes/lead": "4", "notes/clerk": "5"})


class Coverage(unittest.TestCase):
    def test_lines_that_led_to_nothing(self):
        text = "a\nb\n\nc\nd\n"
        self.assertEqual(guard.coverage_problems(text=text, origins=[{"thing": "x", "lines": "1-2"}],
                                                 unused=[{"lines": "4-5"}]), [])
        self.assertEqual(guard.coverage_problems(text=text, origins=[{"thing": "x", "lines": "1-2"}], unused=[]),
                         ["lines 4-5 led to nothing"])
        self.assertEqual(len(guard.coverage_problems(text=text, origins=[{"thing": "x", "lines": "1-9"}], unused=[])), 3)


class Names(unittest.TestCase):
    def test_slug_and_missing_name(self):
        self.assertEqual(names.slug("today's READMEs"), "today_s_readmes")
        table = names.load(path=os.path.join(HERE, "texts", "names.json"))
        self.assertIn("cheap_text_agent", table)
        with self.assertRaisesRegex(common.Refused, "printer"):
            names.check_known(names=table, wanted=["kernel", "printer"])


class Shape(unittest.TestCase):
    def shape_of(self, source):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.py")
            common.write_text(path=path, text=source)
            bp, why = aos_blueprint.load(path, {})
        self.assertEqual(why, "")
        return shape.of_blueprint(bp=bp, home="/h")

    def test_a_child_left_out_and_a_changed_cwd_are_seen(self):
        head = "from aos_blueprint import blueprint, proc\n"
        whole = self.shape_of(head + "blueprint({'n': proc('$AOS_HOME/k', procs={'a': proc('/a', cwd='/w'), 'b': proc('/b')})})")
        short = self.shape_of(head + "blueprint({'n': proc('/h/k', procs={'a': proc('/a', cwd='/other')})})")
        self.assertEqual(shape.compare(whole, whole), [])
        self.assertEqual(shape.compare(whole, short), ["- n/b", "~ n/a cwd: /w -> /other"])
        self.assertEqual(shape.compare(short, whole)[0], "+ n/b")

    def test_read_comments(self):
        text = ("blueprint({\n    'n': proc('/k', procs={\n"
                "        # dana: added with kernel add (/x/y); a blueprint does not write it\n"
                "        # c: its llm line was changed after start; a blueprint does not write it ('aos req')\n"
                "        'c': proc('/a'),\n    }),\n})\n")
        got = shape.read_comments(text=text)
        self.assertEqual((got["added"], got["llm_changed"]), ({"n/dana": "/x/y"}, ["n/c"]))
        found = show.changes(built={"n": {}}, now={"n": {}}, comments=got)
        self.assertTrue(found[0].startswith("+ n/dana (in the tree, not in the text"), found)


class AfterTheRealRun(unittest.TestCase):
    def test_known_bad_check_is_named_only_when_its_cause_is_there(self):
        known = "fail\tdecl/tokens.json#/requires/0\texit 1\t\t\nsummary\tdoes not fit\t/x\n"
        cached, plain = "last\t1\t2\ntotal\t3\t4\t5\tcache read 6\n", "last\t1\t2\ntotal\t3\t4\t5\n"
        word, why = exam.judge_decl(code=1, output=known, tokens=cached)
        self.assertEqual(word, "ok")
        self.assertTrue(why.startswith("(except decl/tokens.json#/requires/0: "), why)
        self.assertEqual(exam.judge_decl(code=1, output=known, tokens=plain), ("FAIL", "decl/tokens.json#/requires/0"))

    def test_any_other_failure_stays(self):
        cached = "total\t3\t4\t5\tcache read 6\n"
        two = "fail\tdecl/tokens.json#/requires/0\texit 1\nfail\tdecl/detail.json#/requires/4\texit 1\t/long/path\n"
        word, why = exam.judge_decl(code=1, output=two, tokens=cached)
        self.assertEqual((word, why), ("FAIL", "decl/tokens.json#/requires/0, decl/detail.json#/requires/4"))
        self.assertEqual(exam.judge_decl(code=2, output="", tokens=cached), ("FAIL", "decl-check exit 2"))

    def test_short_build_lines(self):
        root = "/e/r/kernel/procs/out-1"
        raw = (f"done aos req {root} kernel exec --name notes --cwd /w /src\n"
               f"there aos req {root}/kernel/procs/notes kernel exec --name clerk /src\n"
               f"done aos req {root}/kernel/procs/notes/kernel/procs/lead agent mail send --to "
               f"{root}/kernel/procs/notes/kernel/procs/clerk -- Do it <<< \"long\"\n"
               f"done aos req {root}/kernel/procs/notes ext add x\ndiffers {root}/x: cwd is /a\n")
        self.assertEqual(build.short_lines(output=raw, out_root=root),
                         ["started notes", "there notes/clerk", 'sent notes/lead -> notes/clerk "Do it"', f"differs {root}/x: cwd is /a"])

    def test_a_letter_that_says_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.py")
            common.write_text(path=path, text=GOOD.replace("f\"in {var('kernel')}\"", "' '"))
            bp, why = aos_blueprint.load(path, {"working_folder": "/w", "kernel": "/k", "person": "/p", "agent": "/a"})
        self.assertEqual(why, "")
        self.assertEqual(guard.empty_letters(bp=bp), ["what the letter from notes/lead to notes/clerk says"])


class Prose(unittest.TestCase):
    def test_prose_holds_the_shape_in_the_words_of_the_names(self):
        table = names.load(path=os.path.join(HERE, "texts", "names.json"))
        values = {"kernel": "/h/src/kernel", "cheap_text_agent": "/e/src-own/cheap_text_agent-luna", "working_folder": "/e/w"}
        node = {"env": [], "ext_add": {}, "ext_rm": {}, "cwd": "/e/w"}
        tree = {"notes": dict(node, target="/h/src/kernel"),
                "notes/clerk": dict(node, target="/e/src-own/cheap_text_agent-luna", env=["A_KEY"], ext_add={"agent": ["image"]}),
                "notes/dana": dict(node, target="/h/src/human", cwd=None),
                "notes/erin": dict(node, target="/h/src/eca-claude", cwd="/e/w/sub")}
        text, named = prose.write(shape=tree, table=table, values=values, home="/h", work="/e/w", lang="en")
        for part in ["top kernel notes", "notes is a kernel; it works in the working folder.",
                     "clerk, under notes, is a cheap text agent", "notes/clerk takes the env names: A_KEY.",
                     "notes/clerk adds at level agent the extensions: image.",
                     "dana, under notes, is a person without a model; it works in its own folder.",
                     "erin, under notes, is an eca-claude; it works in the folder sub."]:
            self.assertIn(part, text)
        self.assertNotIn("/h/", text + str(named))
        self.assertNotIn("/e/", text + str(named))
        self.assertEqual(named["names"]["eca-claude"], {"source": "$AOS_HOME/src/eca-claude"})
        self.assertEqual(named["names"]["folder sub"], {"folder": "sub"})
        zh, _ = prose.write(shape=tree, table=table, values=values, home="/h", work="/e/w", lang="zh")
        self.assertIn("notes 是一個 kernel，在 working folder 裡工作。", zh)
        self.assertIn("clerk 在 notes 底下，是 cheap text agent，在 working folder 裡工作。", zh)


class Answer(unittest.TestCase):
    def test_form_of_answer_json(self):
        good = {"refused": None, "assumed": [], "origins": [], "unused": [],
                "claim": {"worked": {"value": "v", "from": "text"}, "model_calls": None, "seconds": None}}
        self.assertEqual(translate.answer_problems(good), [])
        self.assertEqual(translate.answer_problems({"refused": ["who sends it"]}), [])
        self.assertTrue(translate.answer_problems(dict(good, origins=[{"thing": "a"}])))
        self.assertTrue(translate.answer_problems(dict(good, claim={"model_calls": "12"})))


class Rest(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(guard.limit(stated=12, granted=40), (12, "text"))
        self.assertEqual(guard.limit(stated=90, granted=40), (40, "default"))
        self.assertEqual(guard.limit(stated=None, granted=40), (40, "default"))

    def test_mail_counting(self):
        notices = "[mail] 1 new: #1 from n/lead (/r/lead) [x]: Go. Read: mail show <n>."
        self.assertEqual(exam.arrivals(box=[], notices=notices, sender="/r/lead", title="Go"), {1})
        twice = [{"n": 2, "dir": "in", "from": "/r/lead", "title": "Go"}]
        self.assertEqual(len(exam.arrivals(box=twice, notices=notices, sender="/r/lead", title="Go")), 2)
        self.assertEqual(exam.arrivals(box=[], notices=notices, sender="/r/other", title="Go"), set())
        self.assertEqual(exam.answers(box=[], notices=notices, receiver="/r/clerk"), 0)
        self.assertEqual(exam.answers(box=[{"n": 3, "dir": "in", "from": "/r/clerk"}], notices="", receiver="/r/clerk"), 1)

    def test_call_row(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "calls.jsonl")
            callrow.write_row(path=path, id="1", parent=None, by="program@1", at=callrow.now(), input=[("t.py", "x")],
                              output=[], outcome="refused", assumed=[], refused=["a", "b"], touched=[],
                              spent={"model_calls": 0}, origins=[{"thing": "n", "lines": "1"}], gaps=[], extra={"job": "t"})
            row = callrow.rows(path=path)[0]
        self.assertEqual(row["refused"], "a; b")
        self.assertIsNone(row["spent"]["tokens_in"])
        self.assertEqual(row["origins"][0]["text"], row["input"][0])
        self.assertRegex(row["input"][0], r"^t\.py#[0-9a-f]{8}$")


if __name__ == "__main__":
    unittest.main()
