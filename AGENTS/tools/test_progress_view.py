#!/usr/bin/env python3
# Unit tests for progress-view and progress_lib: they build a temp repo with a new-format hub and an old-format category file.
import json, os, subprocess, sys, tempfile, unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import progress_lib as L  # noqa: E402

VIEW = os.path.join(HERE, "progress-view")


def put(root, rel, data):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))


def make_repo(root):
    put(root, "AGENTS/progress.json", {
        "_description": ["x"],
        "categories": {"doing": {"$ref": "progress/doing.json"}, "user-ask": {"$ref": "progress/user-ask.json"},
                       "legacy": {"$ref": "progress/legacy.json"}},
        "freeze": {"later": {"$ref": "progress/later.json"}}})
    put(root, "AGENTS/progress/doing.json", {
        "_title": "進行中", "_note": "ignored",
        "str-multi": "\n\nfirst line\nsecond",
        "path-str": "thinking/a/README.md",
        "ref-ent": {"$ref": "note.md"},
        "ref-missing": {"$ref": "nope.md"},
        "obj-full": {"status": "等使用者", "title": "Title here", "since": "2026-12-01", "what": "w"},
        "obj-open": {"status": "open", "what": ["one", "two", "three"], "date": "2026-12-02"},
        "list-ent": ["alpha", "beta", "gamma"], "empty-list": [], "num": 42, "flag": True, "nothing": None,
        "long": "x" * 300})
    put(root, "AGENTS/progress/user-ask.json", {"ask-one": "need a decision"})
    put(root, "AGENTS/progress/legacy.json", {"_title": "舊", "open": {"old-ent": {"title": "Old one", "status": "open"}}})
    put(root, "AGENTS/progress/later.json", {"_title": "遠期", "far": "much later"})
    put(root, "thinking/a/README.md", "# Line README title\n\nbody\n")
    put(root, "AGENTS/progress/note.md", "Ref note first line\nmore\n")


def run(repo, *args):
    p = subprocess.run([sys.executable, VIEW, "--repo", repo, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout, p.stderr


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        make_repo(self.repo)

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_view(self):
        rc, out, _ = run(self.repo)
        self.assertEqual(rc, 0)
        lines = out.splitlines()
        self.assertEqual(lines[0], "doing — 進行中 (12)")
        self.assertIn("  str-multi  first line", lines)
        self.assertIn("  path-str  Line README title", lines)
        self.assertIn("  ref-ent  Ref note first line", lines)
        self.assertIn("  ref-missing  (missing: nope.md)", lines)
        self.assertIn("  obj-full  [等使用者] Title here (since 2026-12-01)", lines)
        self.assertIn("  obj-open  one (+2) (since 2026-12-02)", lines)
        self.assertIn("  list-ent  alpha (+2)", lines)
        self.assertIn("  empty-list  []", lines)
        self.assertIn("  num  42", lines)
        self.assertIn("  flag  true", lines)
        self.assertIn("  nothing  null", lines)
        self.assertIn("user-ask (1)", lines)
        self.assertIn("legacy — 舊 (1)", lines)
        self.assertIn("  old-ent  Old one", lines)
        self.assertNotIn("_note", out)
        self.assertNotIn("far", out)

    def test_truncation(self):
        _, out, _ = run(self.repo)
        line = [x for x in out.splitlines() if x.startswith("  long  ")][0]
        self.assertEqual(line, "  long  " + "x" * 159 + "…")

    def test_freeze(self):
        rc, out, _ = run(self.repo, "freeze")
        self.assertEqual((rc, out), (0, "later — 遠期 (1)\n  far  much later\n"))

    def test_category_either_group(self):
        self.assertEqual(run(self.repo, "user-ask")[1], "user-ask (1)\n  ask-one  need a decision\n")
        self.assertEqual(run(self.repo, "later")[1], "later — 遠期 (1)\n  far  much later\n")

    def test_key_full(self):
        rc, out, _ = run(self.repo, "obj-full", "far")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("obj-full (doing)\n{\n  \"status\": \"等使用者\""))
        self.assertIn("far (later)\n\"much later\"", out)

    def test_unknown_word(self):
        rc, out, err = run(self.repo, "nosuch")
        self.assertEqual((rc, err), (2, "progress-view: unknown category or key: nosuch\n"))

    def test_errors_exit_1(self):
        os.remove(os.path.join(self.repo, "AGENTS/progress/later.json"))
        self.assertEqual(run(self.repo)[0], 1)
        put(self.repo, "AGENTS/progress/later.json", "{bad")
        rc, _, err = run(self.repo)
        self.assertEqual(rc, 1)
        self.assertIn("bad JSON", err)
        os.remove(os.path.join(self.repo, "AGENTS/progress.json"))
        self.assertEqual(run(self.repo)[0], 1)

    def test_old_hub_without_freeze(self):
        put(self.repo, "AGENTS/progress.json", {"categories": {"legacy": {"$ref": "progress/legacy.json"}}})
        rc, out, _ = run(self.repo)
        self.assertEqual((rc, out), (0, "legacy — 舊 (1)\n  old-ent  Old one\n"))
        self.assertEqual(run(self.repo, "freeze")[1], "")

    def test_lib(self):
        data = L.load(self.repo)
        self.assertEqual(set(data), {"categories", "freeze"})
        keys = [k for _g, c, k, _v in L.entries(data) if c == "later"]
        self.assertEqual(keys, ["far"])
        self.assertEqual(L.summary({"status": "x", "note": "n"}, self.repo), "[x] n")
        self.assertEqual(L.summary("a\nb", self.repo), "a")
        self.assertEqual(L.summary({}, self.repo), "")


if __name__ == "__main__":
    unittest.main()
