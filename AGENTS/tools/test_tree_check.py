#!/usr/bin/env python3
# Unit tests for tree-check's handling of agent status: user-node and the other normal lines (tree-draw's too); they need no running aos.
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
AT, TO = "2026-12-25T01:02:03Z", "2026-12-25T01:07:03Z"
YIELD = "(a person has the screen"


class T(unittest.TestCase):
    def setUp(self):
        saved = tc.aos, W.aos, td.aos
        self.addCleanup(lambda: (setattr(tc, "aos", saved[0]), setattr(W, "aos", saved[1]), setattr(td, "aos", saved[2])))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = os.path.join(tmp.name, "user node")
        os.mkdir(self.dir)

    def stub(self, status, reply=(0, "ok\n"), extra="", first="idle"):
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
                return 0, first + "\n" + status + extra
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

    def check_forms(self, goods, bads):
        for good in goods:
            self.assertEqual(W.odd_status(["busy", "  %s " % good]), (None, []), good)
        for bad in bads:
            self.assertEqual(W.odd_status(["busy", bad]), (None, [bad]), bad)

    def test_round_forms(self):
        at, to = "since " + AT, "deadline " + TO
        goods = ("m1 llm %s step 1" % at, "m1,m2,m3 llm %s step 12 %s" % (at, to), "m1 tool read file %s step 2" % at,
                 "m1 tool ? %s step 3 %s" % (at, to), "m1 hook before_llm %s step 4" % at)
        bads = ("m1 llm %s" % at, "m1 llm %s step 0" % at, "m1, m2 llm %s step 1" % at, "m1 m2 llm %s step 1" % at,
                "m1 think %s step 1" % at, "m1 hook a b %s step 1" % at, "m1 llm since 2026-12-25 01:02:03 step 1",
                "m1 llm %s step 1 deadline soon" % at, "m1 llm %s step 1 %s x" % (at, to))
        self.check_forms(["round: " + g for g in goods], ["round: " + b for b in bads])

    def test_compacting_forms(self):
        head, up = "since %s, asked %s" % (AT, AT), ", gives up at " + TO
        phases = ("waiting for a stop between steps", "before_llm hooks", "waiting for the screen", "model call")
        goods = ["compacting: %s %s%s" % (p, head, up) for p in phases] + ["compacting: replacing history " + head]
        bads = ["compacting: %s %s" % (p, head) for p in phases] + [
            "compacting: replacing history %s%s" % (head, up), "compacting: thinking %s%s" % (head, up),
            "compacting: model call since now, asked %s%s" % (AT, up), "compacting: model call %s%s x" % (head, up)]
        self.check_forms(goods, bads)

    def test_background_forms(self):
        at = "since " + AT
        goods = ["background: %s %s%s" % (w, at, t) for w in ("only background work left", "a turn of the CLI's own", "waiting on CI")
                 for t in ("", ": 1 (bash make (all); x)", ": 5 (a b; c d; e f; and 2 more)")] + ["background: a CLI stays " + at]
        bads = ["background: " + at, "background: x since now", "background: x %s: tasks" % at, "background: x %s: 1" % at,
                "background: x %s (1)" % at]
        self.check_forms(goods, bads)

    def test_yielded_forms(self):
        tail = "they run after the screen is left"
        goods = ["yielded: m1 m2 since %s %s; cut after 312 s), 7 messages wait; %s or 10 min quiet" % (AT, YIELD, tail),
                 "yielded: no round since %s %s), 1 message waits; it runs after the screen is left or 10 min quiet" % (AT, YIELD),
                 "yielded: m1 since %s %s), 2 messages wait; %s or 90 s quiet" % (AT, YIELD, tail),
                 "yielded: m1 since %s %s), 2 messages wait; %s or 1.5 s quiet" % (AT, YIELD, tail),
                 "yielded: m1 since %s %s; cut after 3 s); it runs after the screen is left" % (AT, YIELD)]
        bads = ["yielded: m1,m2 since %s %s); %s" % (AT, YIELD, tail), "yielded: m1 since now %s); %s" % (YIELD, tail),
                "yielded: m1 since %s %s); %s soon" % (AT, YIELD, tail), "yielded: m1 since %s; %s" % (AT, tail),
                "yielded: the agent gave up"]
        self.check_forms(goods, bads)

    def test_user_state_forms(self):
        goods = ["user-state afk (never set)", "user-state afk since %s (set by user)" % AT,
                 "user-state back since %s (set by butler: in (5) min)" % AT]
        bads = ["user-state back (never set)", "user-state gone since %s (set by user)" % AT, "user-state afk since %s" % AT,
                "user-state afk since now (set by user)"]
        self.check_forms(goods, bads)

    def test_first_line(self):
        good = "compacting: replacing history since %s, asked %s" % (AT, AT)
        bad = "compacting: replacing history"
        for first in ("idle", "busy"):
            self.assertEqual(W.odd_status([first]), (None, []))
        self.assertEqual(W.odd_status(["paused"]), ("paused", []))
        self.assertEqual(W.odd_status(["paused", good]), (None, []))
        self.assertEqual(W.odd_status(["paused", bad]), ("paused", [bad]))
        self.assertEqual(W.odd_status(["stopping", good]), ("stopping", []))
        self.assertEqual(W.odd_status(["(empty)"]), ("(empty)", []))

    def both(self, first, lines):
        """-> (tree-check problems, tree-draw warnings) for a status of these lines."""
        self.stub("".join(l + "\n" for l in lines), first=first)
        return tc.report("/r", [])[1], td.collect("/r")["warnings"]

    def test_report_and_draw(self):
        kinds = ["round: m1,m2 tool read file since %s step 2" % AT, "compacting: replacing history since %s, asked %s" % (AT, AT),
                 "background: a CLI stays since " + AT, "yielded: no round since %s %s); it runs after the screen is left" % (AT, YIELD),
                 "user-state afk (never set)"]
        for line in kinds:
            self.assertEqual(self.both("busy", [line]), ([], []), line)
        self.assertEqual(self.both("paused", [kinds[1]]), ([], []))
        self.assertEqual(self.both("paused", []), (["/: state paused", "w1: state paused"], ["agent status paused"]))
        others = ["round: m1 llm since now step 1", "waiting: m1", "parked: m1 (x)", "warning: x"]
        problems, warnings = self.both("busy", kinds + others)
        self.assertEqual(problems, ["%s: status says: %s" % (w, l) for w in ("/", "w1") for l in others])
        self.assertEqual(warnings, ["status says: %s" % l for l in others])

if __name__ == "__main__":
    unittest.main()
