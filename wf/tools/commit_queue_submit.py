#!/usr/bin/env python3
"""commit_queue_submit — commit 排隊的交件：驗申請、查單檔大小、拿鎖、在快取樹組 commit、跑生成器、CAS 推進 main（Queue 的一半，混進 commit_queue_core 的 Queue）。"""
import fnmatch
import json
import os
import subprocess
import sys

from commit_queue_base import (CONFIG, DAY_TEMPLATE, EXIT, MAX_FILE_BYTES, PROGRESS, REF, SHARED_RE, Lock, Stop,
                               is_generated, now, say, test_hook, write_file, write_json)
from commit_queue_ops import apply_ops, check_op, op_target


class Submit:
    """交件的方法；用到的 git、claims、align、finish、after_ref 等在 Queue（commit_queue_core）。"""

    # -- 申請
    def submit(self, a, ops):
        g = self.git
        msg_file = os.path.abspath(a.msg_file)
        if not os.path.isfile(msg_file) or not open(msg_file, "rb").read().strip():
            raise Stop("FAILED", "MessageBad", EXIT["invalid"], f"{a.msg_file}: missing or empty")
        files = [self.norm(p) for p in a.files]
        rms = [self.norm(p) for p in a.rm]
        if len(set(files + rms)) != len(files + rms):
            raise Stop("FAILED", "PathBad", EXIT["invalid"], "a path is listed twice")
        if not files and not rms and not ops:
            raise Stop("FAILED", "EmptyRequest", EXIT["invalid"], "nothing to commit (give --files, --rm or --op)")
        for op in ops:
            check_op(op)
        targets = {}
        for op in ops:
            targets.setdefault(op_target(op), []).append(op)
        bad = []
        for p in files:
            full = os.path.join(self.repo, p)
            if not os.path.lexists(full):
                bad.append(f"{p}: does not exist (to delete it use --rm)")
            elif os.path.isdir(full) and not os.path.islink(full):
                bad.append(f"{p}: is a folder; list files one by one")
            elif is_generated(p):
                bad.append(f"{p}: generated file; the queue regenerates it")
            elif p == PROGRESS or SHARED_RE.fullmatch(p):
                bad.append(f"{p}: shared index file; send --op instead of the file")
        if bad:
            raise Stop("FAILED", "RequestBad", EXIT["invalid"], "; ".join(bad))
        # 查單檔大小放在拍快照之前：快照會把檔寫進 .git 的物件庫，太大的檔擋下時一個 byte 都不進去
        self.check_sizes(files)
        # 等鎖之前先拍一次快照：等鎖期間又被改，就擋下（交出的是半成品）
        pre ={p: g.blob_of_file(os.path.join(self.repo, p), p, True) for p in files}
        with Lock(self.cache, a.line, a.wait):
            self.repair()
            for attempt in range(3):
                old = self.head()
                res = self.build(a, files, rms, targets, old, msg_file, pre)
                if a.dry_run or res.get("status") != "RETRY":
                    return res
                self.warnings.append(f"main moved during processing (attempt {attempt + 1}); redone on the new HEAD")
            raise Stop("FAILED", "MainMoving", EXIT["repo"], "main kept moving; 3 attempts failed")

    def size_rules(self):
        """(門檻 bytes, 放行名單)：讀 main 上那份 CONFIG（工作樹沒交的改動不算）；不在或讀不懂的鍵用預設值並警告。"""
        limit, allow = MAX_FILE_BYTES, []
        p = self.git.run(["show", f"{REF}:{CONFIG}"], check=False)
        if p.returncode != 0:
            self.warnings.append(f"{CONFIG} not in main; using the default size limit {MAX_FILE_BYTES} bytes")
            return limit, allow
        try:
            cfg = json.loads(p.stdout.decode("utf-8"))
            if not isinstance(cfg, dict):
                raise ValueError("not a JSON object")
        except ValueError as e:
            self.warnings.append(f"{CONFIG} unreadable ({e}); using the default size limit {MAX_FILE_BYTES} bytes")
            return limit, allow
        v = cfg.get("max_file_bytes", MAX_FILE_BYTES)
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
            self.warnings.append(f"{CONFIG}: max_file_bytes must be a positive integer ({v!r}); using {MAX_FILE_BYTES}")
        else:
            limit = v
        b = cfg.get("big_ok", [])
        if not isinstance(b, list) or not all(isinstance(x, str) and x for x in b):
            self.warnings.append(f"{CONFIG}: big_ok must be a list of paths or globs; ignored")
        else:
            allow = b
        return limit, allow

    def check_sizes(self, files):
        """--files 裡超過門檻的檔（不在 big_ok）：有就整個申請不收。"""
        if not files:
            return
        limit, allow = self.size_rules()
        big = []
        for p in files:
            if any(p == pat or fnmatch.fnmatchcase(p, pat) for pat in allow):
                continue
            size = os.lstat(os.path.join(self.repo, p)).st_size
            if size > limit:
                big.append((p, size))
        if big:
            raise Stop("FAILED", "RequestBad", EXIT["invalid"],
                       f"file too big (limit {limit} bytes): " + "; ".join(f"{p} is {s} bytes" for p, s in big),
                       files=[p for p, _ in big],
                       hint=f"put it under a temp/ folder (not tracked), or ask the top level to add it to big_ok in {CONFIG}; "
                            "nothing was committed")

    def build(self, a, files, rms, targets, old, msg_file, pre):
        g = self.git
        head = g.tree_entries(old, files + rms + list(targets))
        # 驗：改動、刪除、忽略、claim
        bad = []
        for p in rms:
            if p not in head:
                bad.append(f"{p}: --rm but not in HEAD")
            elif os.path.lexists(os.path.join(self.repo, p)):
                bad.append(f"{p}: --rm but still in the working tree (delete it yourself first)")
        if bad:
            raise Stop("FAILED", "RequestBad", EXIT["invalid"], "; ".join(bad))
        new_files = [p for p in files if p not in head]
        if new_files:
            ign = g.run(["check-ignore", "--stdin", "-z"], data="\0".join(new_files).encode(), check=False).stdout.decode()
            ign = [p for p in ign.split("\0") if p]
            if ign:
                raise Stop("FAILED", "RequestBad", EXIT["invalid"], f"ignored by .gitignore: {ign}")
        snap = {p: g.blob_of_file(os.path.join(self.repo, p), p, True) for p in files}
        moved = [p for p in files if snap[p] != pre[p]]
        if moved:
            raise Stop("BLOCKED", "ChangedWhileWaiting", EXIT["BLOCKED"], f"changed while waiting for the queue: {moved}",
                       files=moved, hint="finish editing, then submit again")
        same = [p for p in files if head.get(p) == snap[p]]
        if same:
            if len(same) == len(files) and not rms and not targets and \
                    g.out(["log", "-1", "--format=%B", old]).strip() == open(msg_file, encoding="utf-8", errors="replace").read().strip():
                self.warnings.append(f"already committed at {old[:10]} (same files and message); nothing done")
                return {"status": "DONE", "code": "AlreadyCommitted", "commit": old, "files": files, "generated": []}
            raise Stop("BLOCKED", "Unchanged", EXIT["BLOCKED"], f"no change against HEAD: {same}", files=same,
                       hint="drop them from --files")
        held = self.held_by_others(a.line, files + rms)
        if held:
            raise Stop("BLOCKED", "Claimed", EXIT["BLOCKED"], self.held_msg(held), files=sorted(held), holder=held,
                       hint="ask that line (aos mail) to submit or release first; do not commit over it")
        claims = self.claims()
        unclaimed = [p for p in files + rms if p not in claims]
        if unclaimed:
            self.warnings.append(f"not claimed: {unclaimed}")

        # 組：快取樹＝OLD＋清單檔＋共用檔操作
        self.align(old)
        info = []
        for p in files:
            mode, sha = snap[p]
            write_file(os.path.join(g.tree, p), g.cat(sha), mode)
            info.append(f"{mode} {sha}\t{p}")
        for p in rms:
            full = os.path.join(g.tree, p)
            if os.path.lexists(full):
                os.remove(full)
            info.append(f"0 {'0' * 40}\t{p}")
        shared_old = {}
        for path, ops in targets.items():
            if path in head:
                shared_old[path] = head[path]
                text, mode = g.cat(head[path][1]).decode("utf-8"), head[path][0]
            elif path.endswith("/README.md") and path.count("/") == 3:      # 新的一天：用範本開日索引
                date = targets[path][0]["date"]
                text, mode = DAY_TEMPLATE.format(date=date, month=date[:7]), "100644"
            else:
                raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{path} not in HEAD")
            try:
                text2, w = apply_ops(text, ops)
            except ValueError as e:
                raise Stop("BLOCKED", "OpFailed", EXIT["BLOCKED"], f"{path}: {e}", files=[path])
            self.warnings += w
            if path in head and text2 == text:
                continue
            sha = g.out(["hash-object", "-w", "--stdin", "--path", path], data=text2.encode()).strip()
            write_file(os.path.join(g.tree, path), text2.encode(), mode)
            info.append(f"{mode} {sha}\t{path}")
        if info:
            g.run(["update-index", "--index-info"], "cache", data=("\n".join(info) + "\n").encode())

        # 生成物：用快取樹裡那支 index_gen（＝HEAD＋本次的版本）
        gen = subprocess.run([sys.executable, os.path.join(g.tree, "wf/tools/index_gen.py"), "--root", g.tree, "--apply", "--quiet"],
                             cwd=g.tree, env=g.env_cache, capture_output=True)
        if gen.returncode != 0:
            raise Stop("FAILED", "GeneratorFailed", EXIT["generator"], gen.stderr.decode(errors="replace").strip(),
                       hint="fix the header lines it names, then submit again; nothing was committed")
        st = g.out(["status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"], "cache")
        generated, outside = [], []
        for rec in [r for r in st.split("\0") if r]:
            code, path = rec[:2], rec[3:]
            if code[1] == " ":          # 只看工作樹 vs 快取 index（第一欄是本次放進去的）
                continue
            (generated if is_generated(path) else outside).append(path)
        if outside:
            raise Stop("FAILED", "GeneratorOutside", EXIT["generator"], f"index_gen changed non-generated files: {outside}")
        gen_info = []
        for path in generated:
            full = os.path.join(g.tree, path)
            if os.path.lexists(full):
                mode, sha = g.blob_of_file(full, path, True)
                gen_info.append(f"{mode} {sha}\t{path}")
            else:
                gen_info.append(f"0 {'0' * 40}\t{path}")
        if gen_info:
            g.run(["update-index", "--index-info"], "cache", data=("\n".join(gen_info) + "\n").encode())
        test_hook("before_commit_tree")
        tree = g.out(["write-tree"], "cache").strip()
        if tree == g.out(["rev-parse", old + "^{tree}"]).strip():
            raise Stop("BLOCKED", "NothingToCommit", EXIT["BLOCKED"], "the result equals HEAD")
        new = g.out(["commit-tree", tree, "-p", old, "-F", msg_file], "cache").strip()
        # 這次真正變了哪些路徑：以 diff-tree 為準
        entries = {}
        raw = g.out(["diff-tree", "-r", "-z", "--no-renames", "--no-commit-id", old, new]).split("\0")
        for i in range(0, len(raw) - 1, 2):
            meta, path = raw[i], raw[i + 1]
            if not meta:
                break
            _, nmode, _, nsha, status = meta[1:].split()
            entries[path] = None if status == "D" else [nmode, nsha]
        gen_paths = sorted(p for p in entries if is_generated(p))
        result = {"status": "DONE", "code": "Committed", "commit": new,
                  "files": sorted(p for p in entries if not is_generated(p)), "generated": gen_paths}
        if a.dry_run:
            say("dry run, nothing committed:\n" + g.out(["diff", "--stat", old, new]))
            result.update(code="DryRun", commit=None, would_be=new)
            return result

        test_hook("before_update_ref")
        j = {"line": a.line, "old": old, "new": new, "entries": entries, "generated": gen_paths,
             "shared": {p: targets[p] for p in targets if p in entries},
             "shared_old": {p: shared_old.get(p) for p in targets if p in entries},
             "own": files + rms, "keep_claim": a.keep_claim, "at": now()}
        write_json(self.journal, j)
        p = g.run(["update-ref", "-m", f"commit-queue {a.line}", REF, new, old], check=False)
        if p.returncode != 0:
            os.remove(self.journal)
            return {"status": "RETRY"}
        self.after_ref(j)
        test_hook("after_update_ref")
        if self.finish(j):
            os.remove(self.journal)
        for f in files:
            full = os.path.join(self.repo, f)
            if os.path.lexists(full) and g.blob_of_file(full, f, False) != tuple(snap[f]):
                self.warnings.append(f"{f}: changed again after it was taken for the commit")
        say(f"committed {new[:10]} for {a.line}: {len(result['files'])} files + {len(gen_paths)} generated")
        return result
