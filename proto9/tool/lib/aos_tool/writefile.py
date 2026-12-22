"""writefile：write_file 的本體——把 content 寫進 path，只准寫在 cwd 底下（使用者 12-10 第 359 段「補」：寫入只准在 agent 的工作夾；
agent 的工作夾就是它這個 proc 的 cwd，agent・執行中的本體第28條「proto8的工作夾（ws、AOS_WS）不搬，用proc的cwd就好」）。

怎麼擋跑出去：不比字串前綴。從 cwd 開一個夾的 fd，path 一段一段往下走，每段都用 O_NOFOLLOW 開在上一段的 fd 底下；遇到連結自己讀出
它指到哪、把那幾段接回待走的段裡再走（絕對路徑的連結要落在 cwd 底下才接，否則擋），每一跳都檢查；".." 退到 cwd 上面就擋。
走兩遍：第一遍只看不動（缺的夾當作有、不建），全部過了才第二遍真的建夾、寫檔，所以被擋的那次不留下任何東西。
最後一段用 O_NOFOLLOW 開；replace 寫到同夾的暫存檔再 rename 過去（換掉目錄項，不改到別處硬連結著的同一個檔），append 遇到有別的硬連結的檔就擋。
另外不寫進這隻 agent 自己的本體夾（AOS_AGENT_SELF）：沒給 --cwd 起的 agent，cwd 就是本體夾（kernel 第5條），那裡放著它的狀態。

mode：new（預設；已經有就不寫，告訴模型改用 replace 或 append）、replace（整個換掉）、append（加在尾巴）；後兩個遇到沒有的檔就新建。
缺的夾一律建（mode 0777 扣 umask），回報裡列出建了哪些。"""
import os
import stat

from aos_tool import fsguard
from aos_tool.fsguard import Fail

MAXLINKS = 40           # 跟 OS 一樣：一條路上超過這麼多連結算繞圈
DIRFLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)


def under(p, root):
    return p == root or p.startswith(root.rstrip("/") + "/")


def show(at, name):
    return at + "/" + name if at else name


def walk(path, root, parts, dry):
    """照 parts 從 root 往下走；回 (那個夾的 fd 或 None, 它從 cwd 起的相對路徑, 檔名, 檔的 lstat 或 None, 建了哪些夾, 要關的 fd)。
    dry：缺的夾不建，之後的段當作在一個空夾裡（fd 是 None）。"""
    rootfd = os.open(root, DIRFLAGS)
    stack, made, links, via = [(rootfd, "")], [], 0, ""
    todo = parts[::-1]
    try:
        while True:
            c = todo.pop()
            last = not todo
            fd, at = stack[-1]
            if c in (".", ".."):
                if c == "..":
                    if len(stack) == 1:
                        raise Fail("OutsideCwd", '%s: ".." goes above the cwd %s%s; write_file writes only under the cwd'
                                   % (path, root, via))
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
                via = " (through the link %s -> %s)" % (show(at, c), to)
                if to.startswith("/"):
                    if not under(to, root):
                        raise Fail("LinkOutside", "%s: the link %s points to %s, outside the cwd %s; write_file does not "
                                   "follow links out of the cwd" % (path, show(at, c), to, root))
                    while len(stack) > 1:
                        old = stack.pop()[0]
                        if old is not None:
                            os.close(old)
                    to = to[len(root):]
                new = [x for x in to.split("/") if x]
                if not new:
                    new = ["."]
                todo.extend(new[::-1])
                continue
            if last:
                if st is not None and stat.S_ISDIR(st.st_mode):
                    raise Fail("IsFolder", '%s is a folder; give a file path, e.g. "%s"' % (path, show(path.rstrip("/"), "out.txt")))
                return fd, at, c, st, made, stack
            if st is None:
                if not dry:
                    os.mkdir(c, 0o777, dir_fd=fd)
                made.append(show(at, c))
                stack.append((None if dry else os.open(c, DIRFLAGS, dir_fd=fd), show(at, c)))
                continue
            if not stat.S_ISDIR(st.st_mode):
                raise Fail("NotAFolder", "%s: %s is a %s, not a folder" % (path, show(at, c), fsguard.kind(st.st_mode)))
            stack.append((os.open(c, DIRFLAGS, dir_fd=fd), show(at, c)))
    except BaseException:
        close(stack)
        raise


def close(stack):
    for fd, _ in stack:
        if fd is not None:
            os.close(fd)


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
    root = os.getcwd()
    if os.path.isabs(path):
        if not under(path, root):
            raise Fail("OutsideCwd", '%s is not under the cwd %s; write_file writes only under the cwd: give a path '
                       'relative to it, e.g. "out.txt"' % (path, root))
        rel = path[len(root.rstrip("/")):]
    else:
        rel = path
    if path.endswith("/"):
        raise Fail("IsFolder", '%s ends with "/"; give a file path, e.g. "%s"' % (path, show(path.rstrip("/"), "out.txt")))
    parts = [c for c in rel.split("/") if c] or ["."]
    me = os.environ.get("AOS_AGENT_SELF")
    me = os.path.realpath(me) if me else None
    for dry in (True, False):
        fd, at, name, st, made, stack = walk(path, root, parts, dry)
        try:
            real = os.path.join(root, show(at, name))
            if me and under(real, me):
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
