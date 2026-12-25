#!/usr/bin/env python3
# Tests for commit_queue.py claims: folder and file overlap, path spellings, and submit under another line's or one's own folder claim.
import json, os, sys, unittest

from test_commit_queue_book import CQ, Base, run

LONG = "x/one.md x/two.md " + "x/" + "y" * 250       # 舊版留下的鍵：一個字串裡好幾個路徑


class T(Base):
    def cq(self, *a):
        p = run(sys.executable, CQ, "--repo", self.repo, "--cache", self.cache, "--wait", "5", *a)   # claims 不收寫在後面的
        return json.loads(p.stdout.strip().splitlines()[-1]), p.returncode

    def claim(self, line, *paths):
        return self.cq("claim", "--line", line, *paths)

    def table(self):
        return self.cq("claims")[0]["claims"]

    def setUp(self):
        super().setUp()
        self.put({"sub/x.md": "x\n", "sub2/x.md": "x\n"})

    def refused(self, r, c, asked, key, line):
        self.assertEqual((c, r["code"]), (2, "Claimed"), r)
        self.assertEqual((r["files"], list(r["holder"]), r["holder"][key]["asked"]), ([asked], [key], asked))
        self.assertIn(f"{asked} overlaps {key}, claimed by {line} since " if asked != key else f"{key} is claimed by {line} since ", r["error"])

    def test_folder_then_file(self):
        self.assertEqual(self.claim("a", "sub")[1], 0)
        r, c = self.claim("b", "free.md", "sub/x.md")
        self.refused(r, c, "sub/x.md", "sub", "a")
        self.assertEqual(list(self.table()), ["sub"])

    def test_file_then_folder(self):
        self.claim("a", "sub/x.md")
        self.refused(*self.claim("b", "sub"), "sub", "sub/x.md", "a")
        self.refused(*self.claim("b", "sub/x.md"), "sub/x.md", "sub/x.md", "a")

    def test_sibling_prefix_and_own_overlap(self):
        self.claim("a", "sub")
        self.assertEqual(self.claim("b", "sub2")[1], 0)
        self.assertEqual(self.claim("a", "sub/x.md")[1], 0)
        self.assertEqual(self.claim("a", "sub")[1], 0)

    def test_spellings(self):
        for p in ("sub/", "./sub", "sub/.", "sub/./", "sub/x.md/..", self.repo + "/sub", self.repo + "/sub/"):
            r, c = self.claim("a", p)
            self.assertEqual((c, r.get("files")), (0, ["sub"]), p)

    def test_symlink_not_resolved(self):
        os.symlink("sub", self.repo + "/ln")
        self.assertEqual(self.claim("a", "ln")[0]["files"], ["ln"])

    def test_whole_repo_and_outside_refused(self):
        for p in (".", "./", "sub/../..", "sub/..", "..", self.repo, self.repo + "/"):
            r, c = self.claim("a", p)
            self.assertEqual((c, r["code"]), (3, "PathBad"), p)
            outside = p in ("sub/../..", "..")
            self.assertEqual(r["error"], f"{p}: " + ("outside the repo" if outside else "the whole repo; name files or a folder"))
        self.assertEqual(self.table(), {})

    def test_submit_blocked_by_folder_claim(self):
        self.claim("a", "sub")
        r, c = self.sub(files=["sub/x.md"])
        self.refused(r, c, "sub/x.md", "sub", "a")

    def test_submit_under_own_folder_claim(self):
        self.claim("t", "sub")
        r = self.ok((), files=["sub/x.md"])
        self.assertFalse(any("not claimed" in w for w in r.get("warnings", [])), r)
        self.assertEqual(list(self.table()), ["sub"])

    def test_long_list_is_cut(self):
        self.claim("a", *[f"sub/f{i}" for i in range(13)])
        r, c = self.claim("b", "sub")
        self.assertEqual((c, len(r["holder"])), (2, 13))
        self.assertEqual(r["error"].count("claimed by a"), 10)
        self.assertTrue(r["error"].endswith("… and 3 more (see `commit-request claims`)"), r["error"])

    def test_old_joined_key(self):
        os.makedirs(self.cache)
        with open(self.cache + "/claims.json", "w") as f:
            json.dump({LONG: {"line": "old", "at": "2026-01-01T00:00:00+00:00"}}, f)
        self.assertEqual(self.claim("a", "other.md")[1], 0)
        self.ok((), files=["sub/x.md"])
        self.assertIn(LONG, self.table())
        r, c = self.claim("a", "x")          # 鍵開頭是 x/，所以算在 x 底下
        self.assertEqual((c, list(r["holder"])), (2, [LONG]))
        self.assertIn(LONG[:200] + "…", r["error"])
        self.assertNotIn(LONG[:201], r["error"])
        r, c = self.cq("release", "--force", LONG)
        self.assertEqual((c, r["files"]), (0, [LONG]), r)
        self.assertEqual(list(self.table()), ["other.md"])

    def test_glued_paths_refused(self):
        self.put({"dir a/x y.md": "x\n", "z.md": "z\n"})
        for p in ("sub/x.md\nsub2/x.md", "sub/x.md\n", "sub/x.md sub2/x.md", "new/a.md new/b.md", "z.md sub/x.md",
                  "sub/x.md z.md", self.repo + "/sub/x.md " + self.repo + "/z.md"):
            r, c = self.claim("a", "sub2/x.md", p)
            self.assertEqual((c, r["code"]), (3, "PathBad"), p)
            self.assertIn("${=VAR}", r["error"])
            self.assertNotIn("\n", r["error"])
        self.assertEqual(self.table(), {})
        for p in ("dir a/x y.md", "dir a", "dir a/", "sub/new name.md", "dir a/new one.md", "new/none.md"):       # 真的有空白的名字
            self.assertEqual(self.claim("a", p)[1], 0, p)

    def test_release_old_glued_keys(self):
        keys = ["sub/x.md\nsub2/x.md", "sub/x.md sub2/x.md"]
        os.makedirs(self.cache)
        for args in (["--line", "old", *keys], ["--line", "old", "--all"]):
            with open(self.cache + "/claims.json", "w") as f:
                json.dump({k: {"line": "old", "at": "2026-01-01T00:00:00+00:00"} for k in keys}, f)
            r, c = self.cq("release", *args)
            self.assertEqual((c, r["files"], self.table()), (0, keys, {}))


if __name__ == "__main__":
    unittest.main()
