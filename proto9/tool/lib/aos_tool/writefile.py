"""writefile：write_file 的本體——把 content 寫進 path，只准寫在 cwd 底下，和另外給的夾底下（使用者 12-10 第 359 段「補」：寫入只准在 agent 的工作夾；
agent 的工作夾就是它這個 proc 的 cwd，agent・執行中的本體第28條「proto8的工作夾（ws、AOS_WS）不搬，用proc的cwd就好」）。

另外給的夾（2026-12-24，hardrules A3）：agent 自己被關起來的，是它清單的 rw；掛工具時也可以寫（agent tools add -- <這個夾> /a /b）。

怎麼擋跑出去：不比字串前綴。從 cwd 開一個夾的 fd，path 一段一段往下走，每段都用 O_NOFOLLOW 開在上一段的 fd 底下；遇到連結自己讀出
它指到哪、把那幾段接回待走的段裡再走（絕對路徑的連結要落在可以寫的夾底下才接，否則擋），每一跳都檢查；".." 退到夾上面，沒落在另一個可以寫的夾就擋。
走兩遍：第一遍只看不動（缺的夾當作有、不建），全部過了才第二遍真的建夾、寫檔，所以被擋的那次不留下任何東西。
最後一段用 O_NOFOLLOW 開；replace 寫到同夾的暫存檔再 rename 過去（換掉目錄項，不改到別處硬連結著的同一個檔），append 遇到有別的硬連結的檔就擋。
另外不寫進這隻 agent 自己的本體夾（AOS_AGENT_SELF）：沒給 --cwd 起的 agent，cwd 就是本體夾（kernel 第5條），那裡放著它的狀態。

mode：new（預設；已經有就不寫，告訴模型改用 replace 或 append）、replace（整個換掉）、append（加在尾巴）；後兩個遇到沒有的檔就新建。
缺的夾一律建（mode 0777 扣 umask），回報裡列出建了哪些。"""
import os
import stat
import sys

from aos_tool import fsguard, nsrecord
from aos_tool.fsguard import Fail

MAXLINKS = 40           # 跟 OS 一樣：一條路上超過這麼多連結算繞圈
DIRFLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)


def under(p, root):
    return p == root or p.startswith(root.rstrip("/") + "/")


def show(at, name):
    return at + "/" + name if at else name


def roots():
    """可以寫的夾：[(寫下的名字, 實際路徑)]，cwd 第一個。agent 自己被關起來的，加它清單的 rw（nsrecord）；再加掛這支工具時給的夾
    （agent tools add -- <這個夾> /a /b）。不是夾的（單個檔、裝置、不在的）不算；在 agent 自己本體裡的不算；
    路上的連結放在可以寫的夾裡的也不算（那條連結可能是它自己改的，會指到外面）。"""
    cwd = os.getcwd()
    more = sys.argv[1:]
    for p in more:
        if not p.startswith("/"):
            raise Fail("ToolBad", "this tool was added with %s, which is not an absolute path; add it again: agent tools add -- "
                       "<the tool's folder> /a/folder..." % p)
    try:
        rec = nsrecord.read()
        more = (nsrecord.rw_paths(rec) if rec else []) + more
    except nsrecord.Missing as e:
        raise Fail("ToolBad", "%s; nothing was written" % e)
    more = [(p, os.path.realpath(p)) for p in map(os.path.normpath, more)]
    out = [(cwd, cwd)]
    if more:
        try:
            box = nsrecord.lib("nsinner")
        except nsrecord.Missing as e:
            raise Fail("ToolBad", "%s; nothing was written" % e)
        can = [cwd] + [real for _, real in more]
        out += [(p, real) for p, real in dict.fromkeys(more)
                if os.path.isdir(real) and (p, real) != out[0] and not box.moved_by(p, can) and not box.within(real, nsrecord.me())]
    return out


def only(rs):
    """錯誤裡說可以寫哪裡。"""
    more = [n for n, _ in rs[1:]]
    return "write_file writes only under the cwd" + (" %s and under %s" % (rs[0][1], ", ".join(more)) if more else "")


def pick(rs, path):
    """絕對路徑 path 落在哪個可以寫的夾：(那個夾的實際路徑, 它底下還要走的段)；都不在回 None。只看第一個 ".." 之前的段，後面的由 walk 走；
    幾個都合的取最深的。開頭的 ".." 前面是走過的實際路徑，直接退。"""
    done, todo = [], [c for c in path.split("/") if c not in ("", ".")]
    best = None
    names = {}
    for n, real in rs:
        names.setdefault(n, real)
        names.setdefault(real, real)
    if "/" in names:
        best = (names["/"], list(todo))
    while todo and todo[0] != "..":
        done.append(todo.pop(0))
        real = names.get("/" + "/".join(done))
        if real:
            best = (real, list(todo))
    return best


def label(rs, root, at):
    """at（從 root 起）給模型看的寫法：cwd 底下的寫相對的，別的夾寫絕對的。"""
    return at if root == rs[0][1] else os.path.join(root, at) if at else root


def walk(path, rs, start, dry):
    """照 start =（可以寫的夾, 段）往下走；走到夾外面（".."、連結）時，落在另一個可以寫的夾就從那個夾接著走，否則擋。
    回 (最後在哪個夾 root, 那個夾的 fd 或 None, 它從 root 起的相對路徑, 檔名, 檔的 lstat 或 None, 建了哪些夾, 要關的 fd)。
    dry：缺的夾不建，之後的段當作在一個空夾裡（fd 是 None）。"""
    root, parts = start
    stack, made, links, via = [(os.open(root, DIRFLAGS), "")], [], 0, ""
    todo = parts[::-1] or ["."]
    say = lambda x: label(rs, root, x)

    def move(to):      # 換到 to =（root, 段）
        close(stack)
        stack[:] = []
        stack.append((os.open(to[0], DIRFLAGS), ""))
        todo[:] = to[1][::-1] or ["."]
        return to[0]

    try:
        while True:
            c = todo.pop()
            last = not todo
            fd, at = stack[-1]
            if c in (".", ".."):
                if c == ".." and len(stack) == 1:
                    up = os.path.dirname(root)
                    while todo and todo[-1] in ("..", "."):
                        up = os.path.dirname(up) if todo.pop() == ".." else up
                    to = pick(rs, up + "/" + "/".join(todo[::-1]))
                    if to is None:
                        raise Fail("OutsideCwd", '%s: ".." goes above %s %s%s; %s'
                                   % (path, "the cwd" if root == rs[0][1] else "the folder", root, via, only(rs)))
                    root = move(to)
                    continue
                if c == "..":
                    old = stack.pop()[0]
                    if old is not None:
                        os.close(old)
                if last:
                    raise Fail("IsFolder", '%s is a folder; give a file path, e.g. "%s"' % (path, show(path.rstrip("/"), "out.txt")))
                continue
            st = None
            if fd is not None:
                try:
                    st = os.stat(c, dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
            if st is not None and stat.S_ISLNK(st.st_mode):
                links += 1
                if links > MAXLINKS:
                    raise Fail("LinkLoop", "%s: more than %d links on the way (a link loop?)" % (path, MAXLINKS))
                to = os.readlink(c, dir_fd=fd)
                via = " (through the link %s -> %s)" % (say(show(at, c)), to)
                if to.startswith("/"):
                    there = pick(rs, to + "/" + "/".join(todo[::-1]))
                    if there is None:
                        raise Fail("LinkOutside", "%s: the link %s points to %s, outside the cwd %s; write_file does not "
                                   "follow links out of the cwd%s" % (path, say(show(at, c)), to, rs[0][1],
                                                                      " and the folders given to it" if len(rs) > 1 else ""))
                    root = move(there)
                    continue
                todo.extend([x for x in to.split("/") if x][::-1] or ["."])
                continue
            if last:
                if st is not None and stat.S_ISDIR(st.st_mode):
                    raise Fail("IsFolder", '%s is a folder; give a file path, e.g. "%s"' % (path, show(path.rstrip("/"), "out.txt")))
                return root, fd, at, c, st, made, stack
            if st is None:
                if not dry:
                    os.mkdir(c, 0o777, dir_fd=fd)
                made.append(say(show(at, c)))
                stack.append((None if dry else os.open(c, DIRFLAGS, dir_fd=fd), show(at, c)))
                continue
            if not stat.S_ISDIR(st.st_mode):
                raise Fail("NotAFolder", "%s: %s is a %s, not a folder" % (path, say(show(at, c)), fsguard.kind(st.st_mode)))
            stack.append((os.open(c, DIRFLAGS, dir_fd=fd), show(at, c)))
    except BaseException:
        close(stack)
        raise


def close(stack):
    for fd, _ in stack:
        if fd is not None:
            os.close(fd)


def same(fd, folder):
    """fd 開著的就是 folder（換個名字走到的也算）。"""
    try:
        return fd is not None and os.path.samestat(os.fstat(fd), os.stat(folder))
    except OSError:
        return False


def put(fd, data):
    while data:
        data = data[os.write(fd, data):]


def write(fd, name, st, mode, data):
    """真的寫；回 (寫完的大小, 原本的大小或 None)。"""
    if st is not None and not stat.S_ISREG(st.st_mode):
        raise Fail("NotAFile", "it is a %s, not a plain file" % fsguard.kind(st.st_mode))
    if st is None or mode == "new":
        f = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o666, dir_fd=fd)
        try:
            put(f, data)
        finally:
            os.close(f)
        return len(data), None
    if mode == "append":
        f = os.open(name, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW, dir_fd=fd)
        try:
            if os.fstat(f).st_nlink > 1:
                raise Fail("HardLinked", 'it has other hard links (maybe outside the cwd); write_file appends only to a '
                           'file with one link; "mode": "replace" writes a new file in its place')
            put(f, data)
            return os.fstat(f).st_size, st.st_size
        finally:
            os.close(f)
    tmp = ".%s.write_file-%d" % (name, os.getpid())
    f = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    try:
        try:
            put(f, data)
            os.fchmod(f, stat.S_IMODE(st.st_mode))
        finally:
            os.close(f)
        os.replace(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
    except BaseException:
        try:
            os.unlink(tmp, dir_fd=fd)
        except OSError:
            pass
        raise
    return len(data), st.st_size


def work(a):
    path, content, mode = a["path"], a["content"], a.get("mode", "new")
    fsguard.check_path(path)
    rs = roots()
    cwd = rs[0][1]
    start = pick(rs, path) if os.path.isabs(path) else (cwd, [c for c in path.split("/") if c])
    if start is None:
        raise Fail("OutsideCwd", '%s is not under the cwd %s; %s: give a path relative to the cwd, e.g. "out.txt"' % (path, cwd, only(rs)))
    if path.endswith("/"):
        raise Fail("IsFolder", '%s ends with "/"; give a file path, e.g. "%s"' % (path, show(path.rstrip("/"), "out.txt")))
    me = nsrecord.me()
    for dry in (True, False):
        root, fd, at, name, st, made, stack = walk(path, rs, start, dry)
        try:
            real = os.path.join(root, show(at, name))
            if me and (under(real, me) or any(same(f, me) for f, _ in stack)):
                raise Fail("OwnBody", "%s is inside this agent's own folder %s, which holds the agent's state; write_file "
                           "does not write there. Ask for a work folder (the cwd: kernel exec --cwd, or X cwd set)" % (path, me))
            if dry:
                if st is not None and stat.S_ISREG(st.st_mode) and mode == "new":
                    raise Fail("Exists", '%s is already there (%d bytes); give "mode": "replace" to write over it, or '
                               '"mode": "append" to add to its end' % (path, st.st_size))
                if st is not None and not stat.S_ISREG(st.st_mode):
                    raise Fail("NotAFile", "%s is a %s, not a plain file" % (path, fsguard.kind(st.st_mode)))
                continue
            try:
                size, was = write(fd, name, st, mode, content.encode("utf-8"))
            except Fail as e:
                raise Fail(e.code, "%s: %s" % (path, e.reason))
            except FileExistsError:
                raise Fail("Exists", '%s appeared just now; give "mode": "replace" or "append"' % path)
        finally:
            close(stack)
    note = " (made folder %s)" % ", ".join(made) if made else ""
    n = len(content.encode("utf-8"))
    if was is None:
        return "wrote %s: %s, a new file%s" % (path, nbytes(n), note)
    if mode == "append":
        return "appended %s to %s: now %s" % (nbytes(n), path, nbytes(size))
    return "wrote %s: %s, in place of the old %s" % (path, nbytes(n), nbytes(was))


def nbytes(n):
    return "1 byte" if n == 1 else "%d bytes" % n


def main(here):
    fsguard.run("write_file", here, work)
