"""listdir：list_dir 的本體——列一個夾裡有什麼，一行一項「名字 TAB 種類 TAB 細節」：檔帶大小、連結帶指向哪裡與那裡是什麼。

參數：path（預設 "."＝cwd）、depth（往下幾層，預設 1、最多 10；連結指的夾不往裡走，免得繞圈）、offset、limit（預設 200）。
第一行 `[folder] <path> (<絕對路徑>), N entries`（給的是相對路徑才帶括號，讓模型知道 cwd 在哪）；名字照字元順序、整棵深度優先（夾後面緊接它裡面的，名字帶相對路徑 a/b）；
超過 limit 印 `[more] i to j of N shown; next: "offset": k`（跟 json_ls 同一個樣子）。一次最多走 WALK_MAX 項，再多只說「N+」、叫它往下列。
列的範圍不限（跟 read_file 一樣）；卡住的掛載由 fsguard 的限時擋。點開頭的也列（aos 的 .exec、.aosm、.sock 都是有意義的）。"""
import os
import stat

from aos_tool import fsguard
from aos_tool.fsguard import Fail

LIMIT, DEPTH_MAX, WALK_MAX = 200, 10, 5000


def row(dirpath, name, rel):
    """一項的那一行，和它是不是要往下走的夾。"""
    p = os.path.join(dirpath, name)
    try:
        st = os.lstat(p)
    except OSError as e:
        return "%s\t?\t(%s)" % (rel, e.strerror), False
    k = fsguard.kind(st.st_mode)
    if k == "file":
        return "%s\tfile\t%d bytes" % (rel, st.st_size), False
    if k == "link":
        try:
            to = os.readlink(p)
        except OSError:
            to = "?"
        try:
            there = fsguard.kind(os.stat(p).st_mode)
        except OSError:
            there = "missing"
        return "%s\tlink\t-> %s (%s)" % (rel, to, there), False
    return "%s\t%s" % (rel, k), k == "folder"


def walk(dirpath, prefix, depth, rows):
    """把 dirpath 裡的一項項加進 rows；depth > 1 時往下走。回 True＝走到 WALK_MAX 停了。"""
    names = sorted(os.listdir(dirpath))
    for name in names:
        if len(rows) >= WALK_MAX:
            return True
        rel = prefix + name
        line, down = row(dirpath, name, rel)
        rows.append(line)
        if down and depth > 1:
            try:
                if walk(os.path.join(dirpath, name), rel + "/", depth - 1, rows):
                    return True
            except OSError as e:
                rows[-1] += "\t(cannot look inside: %s)" % (e.strerror or e)
    return False


def work(a):
    path = a.get("path", ".")
    fsguard.check_path(path)
    depth, offset, cap = a.get("depth", 1), a.get("offset", 0), a.get("limit", LIMIT)
    if depth > DEPTH_MAX:
        raise Fail("ArgumentsBad", "depth must be at most %d" % DEPTH_MAX)
    try:
        st = os.stat(path)
    except FileNotFoundError:
        raise fsguard.missing(path)
    except NotADirectoryError:
        raise Fail("NotAFolder", "%s: a step on the way is a file, not a folder" % path)
    if stat.S_ISREG(st.st_mode):
        raise Fail("NotAFolder", '%s is a file (%d bytes), not a folder; read_file with "path": "%s" reads it'
                   % (path, st.st_size, path))
    if not stat.S_ISDIR(st.st_mode):
        raise Fail("NotAFolder", "%s is a %s, not a folder" % (path, fsguard.kind(st.st_mode)))
    rows = []
    full = walk(path, "", depth, rows)
    total = "%d%s" % (len(rows), "+" if full else "")
    where = "" if os.path.isabs(path) else " (%s)" % os.path.abspath(path)
    out = ["[folder] %s%s, %s entries" % (path, where, total)]
    shown = rows[offset:offset + cap]
    out += shown
    if offset and offset >= len(rows) and rows:
        out.append('[none] "offset" %d is past the last entry (%d entries, offset 0 to %d)'
                   % (offset, len(rows), len(rows) - 1))
    elif offset + cap < len(rows):
        out.append('[more] %d to %d of %s shown; next: "offset": %d'
                   % (offset, offset + len(shown) - 1, total, offset + len(shown)))
    elif full:
        out.append('[more] the listing stopped at %d entries; list a folder further down, or give a smaller "depth", '
                   "to see the rest" % WALK_MAX)
    return "\n".join(out)


def main(here):
    fsguard.run("list_dir", here, work)
