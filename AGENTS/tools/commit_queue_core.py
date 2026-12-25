#!/usr/bin/env python3
"""commit_queue_core — commit 排隊的 Queue：快取夾、claim、HEAD 檢查、補回工作樹與共用 index、中斷後修復、claim／release／doctor；交件的那段在 commit_queue_submit。"""
import datetime
import json
import os
import subprocess
import time

from commit_queue_base import EXIT, PROGRESS, REF, STALE_MIN, Git, Lock, Stop, default_cache, now, read_json, write_file, write_json
from commit_queue_ops import apply_ops
from commit_queue_submit import Submit

# ---------------------------------------------------------------- 處理

def overlap(a, b):
    """同一個路徑，或一個是另一個的上層夾。"""
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


class Queue(Submit):
    def __init__(self, repo, cache):
        self.repo = os.path.realpath(repo)
        self.cache = os.path.realpath(cache or default_cache(self.repo))
        os.makedirs(self.cache, exist_ok=True)
        if self.cache == self.repo or self.cache.startswith(self.repo + os.sep):
            raise Stop("FAILED", "CacheBad", EXIT["invalid"], "cache folder must be outside the repo")
        self.git = Git(self.repo, self.cache)
        self.journal = os.path.join(self.cache, "journal.json")
        self.claims_path = os.path.join(self.cache, "claims.json")
        self.warnings = []

    # -- 共用
    def claims(self):
        return read_json(self.claims_path, {})

    def head(self):
        g = self.git
        sym = g.run(["symbolic-ref", "-q", "HEAD"], check=False).stdout.decode().strip()
        if sym != REF:
            raise Stop("FAILED", "RepoState", EXIT["repo"], f"HEAD is {sym or 'detached'}, not {REF}")
        for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "BISECT_LOG"):
            if os.path.exists(os.path.join(g.gitdir, marker)):
                raise Stop("FAILED", "RepoState", EXIT["repo"], f"{marker} present: finish or abort it first")
        return g.out(["rev-parse", REF]).strip()

    def norm(self, p):
        """相對路徑一律從 repo 根算（不管 cwd 在哪，例如 temp/<線>）；連結本身不解開。"""
        ab = p if os.path.isabs(p) else os.path.join(self.repo, p)
        head, base = os.path.split(ab)
        while base in ("", ".") and head != ab:       # sub/、sub/.
            ab, (head, base) = head, os.path.split(head)
        if base == "..":
            full = os.path.realpath(ab)
        else:
            full = os.path.join(os.path.realpath(head), base)     # 最後一段是連結也不解開
        if full == self.repo:
            raise Stop("FAILED", "PathBad", EXIT["invalid"], f"{p}: the whole repo; name files or a folder")
        if not full.startswith(self.repo + os.sep):
            raise Stop("FAILED", "PathBad", EXIT["invalid"], f"{p}: outside the repo")
        rel = os.path.relpath(full, self.repo)
        if rel.startswith(".git" + os.sep) or rel == ".git":
            raise Stop("FAILED", "PathBad", EXIT["invalid"], f"{p}: inside .git")
        return rel

    # -- 補回（共用工作樹先、共用 index 後）：日誌在就照日誌做；可重複
    def finish(self, j):
        g = self.git
        entries = j["entries"]
        paths = list(entries)
        cur_main = g.out(["rev-parse", REF]).strip()
        if cur_main != j["new"]:
            # main 已經又往前了：只補 main 上跟 NEW 一樣的那些路徑，其餘交給後來那個 commit
            now_ent = g.tree_entries(cur_main, paths)
            paths = [p for p in paths if (now_ent.get(p) and list(now_ent[p])) == entries[p] or
                     (entries[p] is None and p not in now_ent)]
            self.warnings.append(f"main is already past {j['new'][:10]}; finished only the paths it still has")
        # 1) 共用工作樹
        for path in paths:
            if path not in j["shared"]:
                continue                       # 申請者自己的檔：工作樹本來就是這份
            full = os.path.join(self.repo, path)
            ent = entries[path]
            old = j["shared_old"].get(path)
            cur = list(g.blob_of_file(full, path, False)) if os.path.exists(full) else None
            if cur == ent:
                continue
            if cur is None or (old and cur == list(old)):
                write_file(full, g.cat(ent[1]), ent[0])
                continue
            # 工作樹這份有別人沒 commit 的字：三方合併（工作樹、OLD、NEW），衝突就退回「在工作樹那份上重套 ops」
            tmpd = os.path.join(self.cache, "merge")
            os.makedirs(tmpd, exist_ok=True)
            fo, fn = os.path.join(tmpd, "old"), os.path.join(tmpd, "new")
            with open(fo, "wb") as f:
                f.write(g.cat(old[1]) if old else b"")
            with open(fn, "wb") as f:
                f.write(g.cat(ent[1]))
            m = subprocess.run(["git", "merge-file", "-p", full, fo, fn], env=g.env_shared, capture_output=True)
            try:
                if m.returncode == 0:
                    text = m.stdout.decode("utf-8")
                else:
                    with open(full, encoding="utf-8") as f:
                        text = f.read()
                text2, _ = apply_ops(text, j["shared"][path])
                write_file(full, text2.encode(), cur[0])
                self.warnings.append(f"{path}: working copy had uncommitted edits by someone; kept them and merged this commit in"
                                     + ("" if m.returncode == 0 else " (re-applied the ops; 3-way merge had conflicts)"))
            except ValueError as e:
                self.warnings.append(f"{path}: could not bring this commit into the working copy ({e}); left it as is")
        # 2) 共用 .git/index：一次寫完，再 refresh 填回 stat
        if paths:
            lines = [f"0 {'0' * 40}\t{p}" if entries[p] is None else f"{entries[p][0]} {entries[p][1]}\t{p}" for p in paths]
            for _ in range(50):
                p = g.run(["update-index", "-z", "--index-info"], data=("\0".join(lines) + "\0").encode(), check=False)
                if p.returncode == 0:
                    break
                if b"index.lock" not in p.stderr:
                    raise Stop("FAILED", "GitFailed", EXIT["internal"], f"update-index: {p.stderr.decode().strip()}")
                time.sleep(0.2)
            else:
                self.warnings.append("shared .git/index is locked by someone else; run `commit-request doctor --repair` later")
                return False
            # 填回 stat；不能帶路徑——`update-index <路徑>` 會把工作樹內容 stage 進去（工作樹上別人的字就被 stage 了）
            g.run(["update-index", "-q", "--refresh"], check=False)
        return True

    def repair(self):
        j = read_json(self.journal, None)
        if not j:
            return None
        if self.git.run(["merge-base", "--is-ancestor", j["new"], REF], check=False).returncode != 0:
            os.remove(self.journal)            # 死在 update-ref 成功之前：什麼都沒落地
            return None
        self.after_ref(j)
        if self.finish(j):
            os.remove(self.journal)
            self.warnings.append(f"finished an earlier interrupted commit {j['new'][:10]} ({j['line']})")
        return j["new"]

    def after_ref(self, j):
        """update-ref 成功後馬上做、可重複：放 claim、寫 log.jsonl。"""
        if j.get("released"):
            return
        cl = self.claims()
        if not j.get("keep_claim"):
            for f in j["own"]:
                if cl.get(f, {}).get("line") == j["line"]:
                    del cl[f]
            write_json(self.claims_path, cl)
        with open(os.path.join(self.cache, "log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now(), "line": j["line"], "commit": j["new"], "paths": sorted(j["entries"])},
                               ensure_ascii=False) + "\n")
        j["released"] = True
        write_json(self.journal, j)

    # -- 快取樹
    def align(self, old):
        g = self.git
        assert os.path.realpath(g.tree) != self.repo
        os.makedirs(g.tree, exist_ok=True)
        if not os.path.exists(g.index):
            g.run(["read-tree", old], "cache")
            g.run(["checkout-index", "-a", "-f"], "cache")
        else:
            g.run(["read-tree", "--reset", "-u", old], "cache")
        g.run(["update-index", "-q", "--refresh"], "cache", check=False)
        dirty = [p for p in g.out(["diff-files", "--name-only", "-z"], "cache").split("\0") if p]
        if dirty:
            g.run(["checkout-index", "-f", "-z", "--stdin"], "cache", data="\0".join(dirty).encode())
        g.run(["clean", "-fdxq"], "cache")


    def held_by_others(self, line, paths):
        """別條線的 claim 跟 paths 重疊的：鍵＝claim 的路徑，asked＝第一個撞到它的要求路徑。"""
        cl = self.claims()
        out = {}
        for p in paths:
            for key, c in cl.items():
                if key in out or c["line"] == line or not overlap(p, key):
                    continue
                age = None
                try:
                    age = int((datetime.datetime.now().astimezone() - datetime.datetime.fromisoformat(c["at"])).total_seconds() // 60)
                except (ValueError, TypeError):
                    pass
                out[key] = dict(c, minutes=age, stale=bool(age is not None and age >= STALE_MIN), asked=p)
        return out

    @staticmethod
    def held_msg(held):
        msgs = []
        for key, c in list(held.items())[:10]:
            shown = key if len(key) <= 200 else key[:200] + "…"
            what = f"{shown} is" if c["asked"] == key else f"{c['asked']} overlaps {shown},"
            msgs.append(f"{what} claimed by {c['line']} since {c['at']} ({c['minutes']} min"
                        + (", stale: the top level may `release --force`" if c["stale"] else "") + ")")
        if len(held) > 10:
            msgs.append(f"… and {len(held) - 10} more (see `commit-request claims`)")
        return "; ".join(msgs)

    # -- claim
    def one_path(self, p):
        """好幾個路徑黏成一個字串（zsh 不拆沒加引號的變數）就不收：存成一個鍵誰也擋不到。release 不查，舊鍵才放得掉。"""
        full = os.path.join(self.repo, p)       # p 是絕對路徑時就是 p
        glued = "\n" in p
        if " " in p and not glued and not os.path.lexists(full):
            glued = not os.path.isdir(os.path.dirname(full.rstrip("/"))) or \
                all(os.path.lexists(os.path.join(self.repo, w)) for w in p.split())
        if glued:
            shown = " ".join(p.split())
            shown = shown if len(shown) <= 80 else shown[:80] + "…"
            raise Stop("FAILED", "PathBad", EXIT["invalid"], f"several paths came in as one word ({shown}); nothing was claimed: "
                       "pass each path as its own argument (zsh does not split $VAR: write ${=VAR})")

    def claim(self, line, paths, wait):
        for p in paths:
            self.one_path(p)
        rel = [self.norm(p) for p in paths]
        with Lock(self.cache, line, wait):
            held = self.held_by_others(line, rel)
            if held:
                raise Stop("BLOCKED", "Claimed", EXIT["BLOCKED"], self.held_msg(held),
                           files=sorted({c["asked"] for c in held.values()}), holder=held, hint="mail that line to coordinate; nothing was claimed")
            cl = self.claims()
            for p in rel:
                cl[p] = {"line": line, "at": now()}
            write_json(self.claims_path, cl)
        return {"status": "DONE", "code": "Claimed", "files": rel}

    def release(self, line, paths, all_, force, wait):
        with Lock(self.cache, line or "release", wait):
            cl = self.claims()
            if all_:
                rel = [p for p, c in cl.items() if c["line"] == line]
            else:
                rel = [self.norm(p) for p in paths]
            done, skipped = [], []
            for p in rel:
                if p in cl and (force or cl[p]["line"] == line):
                    del cl[p]
                    done.append(p)
                elif p in cl:
                    skipped.append(f"{p} ({cl[p]['line']})")
            write_json(self.claims_path, cl)
        if skipped:
            self.warnings.append(f"claimed by other lines, not released: {skipped}")
        return {"status": "DONE", "code": "Released", "files": done}

    def doctor(self, repair, wait):
        g = self.git
        rep = {"cache": self.cache, "holder": read_json(os.path.join(self.cache, "holder.json"), {}),
               "journal": read_json(self.journal, None), "claims": self.claims()}
        rep["staged_in_shared_index"] = [p for p in g.out(["diff", "--cached", "--name-only", "-z", REF]).split("\0") if p]
        shared = [PROGRESS] + [p for p in g.out(["ls-files", "-z", "--", "thinking/*/README.md", "thinking/*/*/README.md",
                                                     "AGENTS/progress/*.json"]).split("\0") if p]
        rep["shared_files_dirty"] = [p for p in g.out(["diff", "--name-only", "-z", REF, "--"] + shared).split("\0") if p]
        if repair:
            with Lock(self.cache, "doctor", wait):
                rep["repaired"] = self.repair()
        return {"status": "DONE", "code": "Doctor", "report": rep}
