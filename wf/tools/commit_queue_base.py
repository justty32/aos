#!/usr/bin/env python3
"""commit_queue_base — commit 排隊的共用底層：常數、Stop、git 兩種環境（共用／快取）、鎖、JSON 與檔案的寫法、測試掛勾。"""
import datetime
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import time

PROG = "commit-request"
REF = "refs/heads/main"
GEN_NAME = "_index.json"
HAND_PREFIX = "proto8/knowledge/"   # 知識庫的 _index.json 是手寫的（index_gen.json：knowledge 不在範圍），佇列不重生，當一般檔收
PROGRESS = "wf/progress.json"
PROGRESS_FIELDS = ("title", "status", "flow", "what", "next", "see", "since")   # 條目欄位與寫回的順序
PROGRESS_STATUS = ("open", "等使用者", "暫停", "凍結")
PROGRESS_KEY_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
SHARED_RE = re.compile(r"thinking/\d{4}-\d\d/(\d\d/)?README\.md")
STALE_MIN = 120          # claim 超過這麼多分鐘，擋下時標 stale
CONFIG = "wf/tools/commit_queue.json"   # 可調的設定（單檔門檻、放行名單）；從 HEAD 讀
MAX_FILE_BYTES = 1048576 # 單檔大小門檻的預設值（1 MB）；設定檔沒給或讀不懂就用這個
DAY_TEMPLATE = """# proto8 討論紀錄：{date}

← [{month}](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
"""
EXIT = {"DONE": 0, "internal": 1, "BLOCKED": 2, "invalid": 3, "generator": 4, "busy": 5, "repo": 6}


class Stop(Exception):
    """結束這次處理：status、code、exit、訊息、附帶欄位。"""

    def __init__(self, status, code, exit_code, msg, **extra):
        super().__init__(msg)
        self.status, self.code, self.exit_code, self.msg, self.extra = status, code, exit_code, msg, extra


def say(msg):
    print(f"{PROG}: {msg}", file=sys.stderr)


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def is_generated(path):
    if path.startswith(HAND_PREFIX):
        return False
    return os.path.basename(path) == GEN_NAME   # 12-14 起只剩 _index.json；code map（wf/knowledge/code-map/）不再生（第 689 段）


# ---------------------------------------------------------------- git

class Git:
    """兩種環境：shared＝共用工作樹與共用 index；cache＝同一個 .git，但工作樹與 index 是快取的。"""

    def __init__(self, repo, cache):
        self.repo, self.cache = repo, cache
        self.gitdir = os.path.join(repo, ".git")
        self.tree = os.path.join(cache, "tree")
        self.index = os.path.join(cache, "index")
        base = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env_shared = dict(base)
        self.env_cache = dict(base, GIT_DIR=self.gitdir, GIT_WORK_TREE=self.tree, GIT_INDEX_FILE=self.index)

    def run(self, args, where="shared", data=None, check=True):
        env = self.env_shared if where == "shared" else self.env_cache
        cwd = self.repo if where == "shared" else self.tree
        p = subprocess.run(["git"] + args, cwd=cwd, env=env, input=data, capture_output=True)
        if check and p.returncode != 0:
            raise Stop("FAILED", "GitFailed", EXIT["internal"],
                       f"git {' '.join(args[:3])}…: {p.stderr.decode(errors='replace').strip()}")
        return p

    def out(self, args, where="shared", data=None):
        return self.run(args, where, data).stdout.decode()

    def tree_entries(self, commit, paths):
        """{path: (mode, sha)}，只含 commit 裡有的。"""
        if not paths:
            return {}
        res = {}
        raw = self.run(["ls-tree", "-z", "--full-tree", commit, "--"] + list(paths)).stdout.decode()
        for rec in raw.split("\0"):
            if not rec:
                continue
            meta, path = rec.split("\t", 1)
            mode, typ, sha = meta.split()
            if typ == "blob":
                res[path] = (mode, sha)
        return res

    def blob_of_file(self, full, path, write):
        """工作樹檔 → (mode, sha)。符號連結照 git 的收法。"""
        if os.path.islink(full):
            data, mode = os.readlink(full).encode(), "120000"
            args = ["hash-object", "--stdin", "--no-filters"]
        else:
            with open(full, "rb") as f:
                data = f.read()
            mode = "100755" if os.access(full, os.X_OK) else "100644"
            args = ["hash-object", "--stdin", "--path", path]
        if write:
            args.insert(1, "-w")
        return mode, self.out(args, data=data).strip()

    def cat(self, sha):
        return self.run(["cat-file", "blob", sha]).stdout



# ---------------------------------------------------------------- 快取夾：鎖、claim、日誌

def default_cache(repo):
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "aos-commit-queue", hashlib.sha1(repo.encode()).hexdigest()[:10])


class Lock:
    def __init__(self, cache, line, wait):
        self.path = os.path.join(cache, "lock")
        self.holder = os.path.join(cache, "holder.json")
        self.line, self.wait, self.fd = line, wait, None

    def __enter__(self):
        self.fd = open(self.path, "a+")
        deadline = time.time() + self.wait
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() >= deadline:
                    who = read_json(self.holder, {})
                    raise Stop("FAILED", "Busy", EXIT["busy"], f"queue busy for {self.wait}s; holder {who}",
                               holder=who, hint="retry later")
                time.sleep(0.2)
        write_json(self.holder, {"line": self.line, "pid": os.getpid(), "since": now()})
        return self

    def __exit__(self, *a):
        try:
            write_json(self.holder, {})
        finally:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            self.fd.close()


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path, obj):
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def write_file(full, data, mode="100644"):
    """先寫暫存再改名；mode 照 git。"""
    os.makedirs(os.path.dirname(full), exist_ok=True)
    tmp = f"{full}.cq-tmp.{os.getpid()}"
    if mode == "120000":
        os.symlink(data.decode(), tmp)
    else:
        with open(tmp, "wb") as f:
            f.write(data)
        os.chmod(tmp, 0o755 if mode == "100755" else 0o644)
    os.replace(tmp, full)


def test_hook(stage):
    """只給測試用：CQ_TEST_DIE_AT=<stage> 在那一刻硬退；CQ_TEST_RUN_AT=<stage> 在那一刻跑 CQ_TEST_CMD。"""
    if os.environ.get("CQ_TEST_RUN_AT") == stage and os.environ.get("CQ_TEST_CMD"):
        subprocess.run(["bash", "-c", os.environ["CQ_TEST_CMD"]], check=False)
    if os.environ.get("CQ_TEST_DIE_AT") == stage:
        os._exit(9)
