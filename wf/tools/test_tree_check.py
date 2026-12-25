#!/usr/bin/env python3
# Unit tests for tree-check's handling of the user-node status line (tree-draw's too); they need no running aos.
import importlib.machinery, importlib.util, os, sys, tempfile, unittest
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("AOS_HOME", "/nonexistent")


def load(name, script):
    ldr = importlib.machinery.SourceFileLoader(name, os.path.join(HERE, script))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ldr))
    ldr.exec_module(m)
    return m


tc = load("tree_check", "tree-check")
td = load("tree_draw", "tree-draw")
import tree_check_walk as W  # noqa: E402

ENV, NEAR = "AOS_USER_KERNEL", "nearest kernel/procs/user"


class T(unittest.TestCase):
    def setUp(self):
        saved = tc.aos, W.aos, td.aos
        self.addCleanup(lambda: (setattr(tc, "aos", saved[0]), setattr(W, "aos", saved[1]), setattr(td, "aos", saved[2])))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = os.path.join(tmp.name, "user node")
        os.mkdir(self.dir)

    def stub(self, status, reply=(0, "ok\n"), extra=""):
        """Stub both `aos` names; returns the list of attention requests made."""
        calls = []

        def aos(root, *words):
            if words == ("attention", "status"):
                calls.append(root)
                return reply
            if words == ("ext", "ls"):
                return 0, "agent kernel\n" if root == "/r" else "agent\n"
            if words == ("kernel", "ls", "-l"):
                return 0, "w1\trunning\t/s/a\n"
            if words == ("agent", "status"):
                return 0, "idle\n" + status + extra
            return 0, ""
        tc.aos = W.aos = td.aos = aos
        return calls

    def run_report(self, path, how=ENV, **kw):
        calls = self.stub("user-node %s (%s)\n" % (path, how), **kw)
        text, problems = tc.report("/r", [])
        return text.splitlines(), problems, calls

    def test_parse(self):
        for how in (ENV, NEAR):
            self.assertEqual(W.user_node("  user-node /a b/c (%s)\n" % how), ("/a b/c", how))
        for bad in ("user-node a/b (%s)" % ENV, "user-node /a (other)", "user-node /a %s" % ENV,
                    "user-node /a", "user-node /a (%s) x" % ENV, "warning: x"):
            self.assertIsNone(W.user_node(bad), bad)

    def test_one_request_and_other_lines_stay(self):
        lines, problems, calls = self.run_report(self.dir, extra="warning: x\nuser-node rel (%s)\n" % ENV)
        self.assertEqual(calls, [self.dir])
        self.assertEqual(problems, ["%s: status says: %s" % (w, s) for w in ("/", "w1")
                                    for s in ("warning: x", "user-node rel (%s)" % ENV)])
        i = lines.index("user nodes: 1")
        self.assertEqual(lines[i + 1], "- %s (%s): 2 agents, attention answers" % (self.dir, ENV))
        self.assertEqual(lines[i + 2], "problems: 4")

    def test_two_hows_one_path(self):
        calls = self.stub("", reply=(126, "no"))
        page = W.Page()
        page.user_nodes = {(self.dir, ENV): ["a"], (self.dir, NEAR): ["b"]}
        lines = W.check_user_nodes(page)
        self.assertEqual(calls, [self.dir])
        self.assertEqual(page.problems, ["user node %s: no (named by a, 2 agents)" % self.dir])
        self.assertEqual([l.endswith("1 agents, NOT reachable") for l in lines[1:]], [True, True])

    def test_missing_path(self):
        gone = os.path.join(self.dir, "gone")
        lines, problems, calls = self.run_report(gone, NEAR)
        self.assertEqual(calls, [])
        self.assertEqual(problems, ["user node %s: not found (named by /, 2 agents)" % gone])
        self.assertIn("- %s (%s): 2 agents, NOT reachable" % (gone, NEAR), lines)

    def test_return_codes(self):
        cases = [(0, "attention answers", 0, 0), (2, "reachable, takes no attention calls", 0, 0),
                 (None, "unknown", 0, 1)] + [(rc, "NOT reachable", 1, 0) for rc in (125, 126, 127)]
        for rc, verdict, nproblems, nunknown in cases:
            with self.subTest(rc=rc):
                lines, problems, calls = self.run_report(self.dir, reply=(rc, "why"))
                self.assertEqual(calls, [self.dir])
                self.assertIn("- %s (%s): 2 agents, %s" % (self.dir, ENV, verdict), lines)
                self.assertEqual(len(problems), nproblems)
                self.assertIn("unknown: %d" % nunknown, lines)
                if nproblems:
                    self.assertEqual(problems, ["user node %s: why (named by /, 2 agents)" % self.dir])

    def test_tree_draw(self):
        self.stub("user-node %s (%s)\n" % (self.dir, ENV))
        self.assertEqual(td.collect("/r")["warnings"], [])
        self.stub("user-node %s (%s)\n" % (self.dir, NEAR), extra="warning: x\n")
        self.assertEqual(td.collect("/r")["warnings"], ["status says: warning: x"])


if __name__ == "__main__":
    unittest.main()
