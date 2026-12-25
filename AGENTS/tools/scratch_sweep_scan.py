# scratch_sweep_scan: the scanning parts of scratch-sweep (measure items, read mentions, find busy ones, group and decide what is stale, remove).
import os
import re
import shutil
import time

SUFFIXES = (".ops.json", ".files", ".msg")


def stem(name):
    for s in SUFFIXES:
        if name.endswith(s) and len(name) > len(s):
            return name[: -len(s)]
    return name


def human(n):
    for unit in ("B", "K", "M", "G"):
        if n < 1024 or unit == "G":
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024.0


def measure(path, cutoff):
    """(最新 mtime, 大小)；夾就走遍裡面，不跟著連結走。碰到比 cutoff 新的就不再走（反正不列，大小不用算）。"""
    st = os.lstat(path)
    newest, size = st.st_mtime, (st.st_size if not os.path.isdir(path) or os.path.islink(path) else 0)
    if os.path.isdir(path) and not os.path.islink(path):
        for root, dirs, files in os.walk(path, onerror=lambda e: None):
            for n in dirs + files:
                try:
                    s = os.lstat(os.path.join(root, n))
                except OSError:
                    continue
                newest = max(newest, s.st_mtime)
                if newest > cutoff:
                    return newest, size
                if n in files:
                    size += s.st_size
    return newest, size


def read_mentions(repo):
    """點名的來源：AGENTS/handoff.md、progress.json 骨架與 AGENTS/progress/*.json 分類檔的文字。回 (文字, 讀不到的清單)。"""
    texts, missing = [], []

    def read(path):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                texts.append(f.read())
        except OSError as e:
            missing.append(f"{path}: {e.strerror}")

    cat_dir = os.path.join(repo, "AGENTS/progress")
    cats = sorted(n for n in os.listdir(cat_dir) if n.endswith(".json")) if os.path.isdir(cat_dir) else []
    for rel in ["AGENTS/handoff.md", "AGENTS/progress.json"] + ["AGENTS/progress/" + n for n in cats]:
        read(os.path.join(repo, rel))
    return "\n".join(texts), missing


def is_named(name, text):
    # 前後不能接字母、數字、_、-：x 不算點到 x-1217；後面接 . 或 / 算（x.msg、x/...）
    return re.search(r"(?<![A-Za-z0-9_-])" + re.escape(name) + r"(?![A-Za-z0-9_-])", text) is not None


def proc_paths():
    """所有行程的 cwd 與開著的檔（讀得到的）。"""
    seen = set()
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        base = f"/proc/{pid}"
        try:
            seen.add(os.readlink(f"{base}/cwd"))
        except OSError:
            pass
        try:
            fds = os.listdir(f"{base}/fd")
        except OSError:
            continue
        for fd in fds:
            try:
                seen.add(os.readlink(f"{base}/fd/{fd}"))
            except OSError:
                pass
    return seen


def busy(path, paths):
    real = os.path.realpath(path)
    cands = {path, real}
    return any(p == c or p.startswith(c + "/") for p in paths for c in cands)


def scan(d, days, mentions):
    now = time.time()
    names = sorted(os.listdir(d))
    info = {}
    for n in names:
        try:
            info[n] = measure(os.path.join(d, n), now - days * 86400)
        except OSError:
            continue
    backups = [n for n in info if n.startswith("home-backup-")]
    newest_backup = max(backups, key=lambda n: (info[n][0], n)) if backups else None
    procs = proc_paths()
    groups = {}
    for n in info:
        groups.setdefault(stem(n), []).append(n)
    listed, kept = [], {"recent": [], "named": [], "in use": [], "newest backup": []}
    for key in sorted(groups):
        members = sorted(groups[key])
        why = None
        if newest_backup in members:
            why = "newest backup"
        elif is_named(key, mentions):
            why = "named"
        elif any(now - info[m][0] <= days * 86400 for m in members):
            why = "recent"
        elif any(busy(os.path.join(d, m), procs) for m in members):
            why = "in use"
        if why:
            kept[why].extend(members)
            continue
        size = sum(info[m][1] for m in members)
        age = min((now - info[m][0]) / 86400 for m in members)
        listed.append((size, age, members))
    listed.sort(key=lambda x: (-x[0], x[2]))
    return listed, kept


def remove(d, name):
    """只刪 d 第一層底下的這一項，不往上。"""
    if not name or "/" in name or name in (".", ".."):
        raise OSError(f"refusing odd name {name!r}")
    path = os.path.join(d, name)
    if os.path.dirname(path) != d:
        raise OSError(f"refusing {path}: not directly under {d}")
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    else:
        os.unlink(path)
