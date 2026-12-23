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
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import guard  # noqa: E402
import names  # noqa: E402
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
