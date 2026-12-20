#!/usr/bin/env python3
# Unit tests for tree-draw and tree_draw_html; they need no running aos.
import importlib.machinery, importlib.util, os, sys, unittest
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("AOS_HOME", "/nonexistent")
ldr = importlib.machinery.SourceFileLoader("tree_draw", os.path.join(HERE, "tree-draw"))
td = importlib.util.module_from_spec(importlib.util.spec_from_loader("tree_draw", ldr))
ldr.exec_module(td)
import tree_draw_html as H  # noqa: E402


def node(name, state="running", ext=("agent",), status="idle", timers=(), warnings=(), children=(), src="x"):
    return {"name": name, "path": "/r/" + name, "state": state, "src": src, "ext": list(ext), "status": status,
            "timers": list(timers), "warnings": list(warnings), "children": list(children)}


def fake():
    inner = node("inner", ext=("kernel", "agent"), status="busy", timers=[{"name": "t", "last": 1, "cannot_call": False}],
                 warnings=["timer t last exit 1"], children=[node("deep", src="coder")])
    stopped = node("a<b", state="stopped", ext=("agent",), status=None, warnings=["state stopped (not asked)"])
    return node("main", ext=("kernel", "agent"), children=[inner, stopped], src="")


CANNED = {
    "/r": {("ext", "ls"): "kernel agent\n", ("agent", "status"): "idle\n", ("agent", "timer", "ls", "-j"): "",
           ("kernel", "ls", "-l"): "w1\trunning\t/s/coder\nw2\tstopped\t/s/old\n"},
    "/r/kernel/procs/w1": {("ext", "ls"): "agent\n", ("agent", "status"): "paused\nextra\n",
                           ("agent", "timer", "ls", "-j"): '{"name":"tk","target":"/x","argv":[],"last":1}\n'},
}


def stub(root, *words):
    if root.endswith("w2"):
        raise AssertionError("stopped proc must not be asked")
    v = CANNED.get(root, {}).get(words)
    return (0, v) if v is not None else (1, "no such thing")


class T(unittest.TestCase):
    def test_ascii(self):
        text = td.ascii(fake(), "/r")
        self.assertTrue(text.isascii())
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith("tree-draw /r at "))
        procs = [l for l in lines if l.startswith(("main", "|-- ", "`-- ", "|   "))]
        self.assertEqual(len(procs), 4)
        self.assertTrue(procs[1].startswith("|-- inner"))
        self.assertTrue(procs[2].startswith("|   `-- deep"))
        self.assertTrue(procs[3].startswith("`-- a<b"))
        self.assertEqual(len({l.index("running" if "running" in l else "stopped") for l in procs}), 1)
        self.assertIn("timers 1, 1 failing", procs[1])
        self.assertIn("kernels 2, procs 3 (running 2, stopped 1), agents 4", text)
        self.assertIn("warnings: 2", text)
        self.assertIn("- inner: timer t last exit 1", text)
        self.assertIn("- a<b: state stopped (not asked)", text)

    def test_collect(self):
        td.aos = stub
        t = td.collect("/r")
        self.assertEqual((t["name"], t["status"], t["ext"]), ("r", "idle", ["kernel", "agent"]))
        w1, w2 = t["children"]
        self.assertEqual((w1["name"], w1["src"], w1["status"]), ("w1", "coder", "paused"))
        self.assertEqual(w1["timers"], [{"name": "tk", "last": 1, "cannot_call": False}])
        self.assertIn("agent status paused", w1["warnings"])
        self.assertIn("status says: extra", w1["warnings"])
        self.assertIn("timer tk last exit 1", w1["warnings"])
        self.assertEqual(w2["state"], "stopped")
        self.assertTrue(w2["warnings"])
        self.assertEqual(w2["children"], [])

    def test_failed_request(self):
        td.aos = lambda root, *w: (None, "timed out")
        t = td.collect("/r")
        self.assertTrue(t["warnings"][0].startswith("unknown: ext ls: timed out"))

    def test_html(self):
        tree = fake()
        s = H.page(tree, td.ascii(tree, "/r"))
        self.assertTrue(s.startswith("<!DOCTYPE html>"))
        self.assertIn('<meta charset="utf-8">', s)
        self.assertIn("<svg", s)
        self.assertIn("<details><summary>ASCII</summary><pre>", s)
        self.assertNotIn("a<b", s)
        self.assertIn("a&lt;b", s)
        self.assertEqual(s.replace("http://www.w3.org/2000/svg", "").count("http"), 0)
        self.assertNotIn("https://", s)


if __name__ == "__main__":
    unittest.main()
