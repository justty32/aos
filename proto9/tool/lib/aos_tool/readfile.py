"""readfile：read_file 的本體——讀一個文字檔，原樣印出內容（不加行號）；太大時印到上限為止，最後一行 `[more] …` 說下一次從第幾行接著讀。

參數：path（相對路徑照 cwd 算）、start（從第幾行，1 起）、lines（最多幾行）、max_bytes（一次最多印多少 bytes，預設 20000，最多 200000）。
讀的範圍不限（使用者沒限讀，12-10 第 359 段只限了寫）；卡住的檔案系統由 fsguard 的限時擋。只讀一般檔：資料夾、fifo、裝置、socket 都不開
（fifo 一開就等寫的人、/dev/zero 讀不完）。開頭 8192 bytes 裡有 NUL 就當不是文字；不是合法 UTF-8 的照印、壞的 byte 換成 U+FFFD、多一行 [note]。
整份印得下且沒指定 start、lines 時，印出來的就是檔案本身，不多一個字（只有空檔印 [empty]）。"""
import os
import stat

from aos_tool import fsguard
from aos_tool.fsguard import Fail

CAP, CAP_MAX, SNIFF = 20000, 200000, 8192


def line(f, keep):
    """下一行：留前 keep bytes，回 (留下的, 這行的全長)；到檔尾回 (b"", 0)。很長的一行也只留 keep，不整行讀進記憶體。"""
    got, total = b"", 0
    while True:
        piece = f.readline(65536)
        if not piece:
            return got, total
        total += len(piece)
        if len(got) < keep:
            got += piece[:keep - len(got)]
        if piece.endswith(b"\n"):
            return got, total


def trim(b):
    """切在一個 UTF-8 字的中間時，把尾巴那半個字去掉。"""
    for k in range(1, min(4, len(b)) + 1):
        c = b[-k]
        if c & 0xC0 == 0x80:
            continue
        if c >= 0xC0 and (2 if c < 0xE0 else 3 if c < 0xF0 else 4) > k:
            return b[:-k]
        break
    return b


def opened(path):
    """檢查 path 是一般檔，回 (stat, 開好的檔)；不是的話丟看得懂的 Fail。"""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        raise fsguard.missing(path)
    except NotADirectoryError:
        raise Fail("NotAFolder", "%s: a step on the way is a file, not a folder" % path)
    if stat.S_ISDIR(st.st_mode):
        raise Fail("IsFolder", '%s is a folder, not a file; list_dir with "path": "%s" shows what is in it' % (path, path))
    if not stat.S_ISREG(st.st_mode):
        raise Fail("NotAFile", "%s is a %s, not a plain file; read_file reads plain text files only"
                   % (path, fsguard.kind(st.st_mode)))
    return st, open(path, "rb")


def work(a):
    path = a["path"]
    fsguard.check_path(path)
    start, want, cap = a.get("start", 1), a.get("lines"), a.get("max_bytes", CAP)
    if cap > CAP_MAX:
        raise Fail("ArgumentsBad", "max_bytes must be at most %d" % CAP_MAX)
    st, f = opened(path)
    with f:
        head = f.read(SNIFF)
        if b"\0" in head:
            raise Fail("NotText", "%s does not look like text (a NUL byte at byte %d; %d bytes in all); read_file reads "
                       "text files only" % (path, head.index(b"\0"), st.st_size))
        f.seek(0)
        n = 0                                   # 已經讀過的行數
        while n < start - 1:
            if line(f, 0)[1] == 0:
                break
            n += 1
        if n < start - 1 or (start > 1 and not f.read(1)):
            if n == 0:
                return "[empty] %s has 0 bytes\n" % path
            raise Fail("StartPastEnd", '%s has only %d lines; give a "start" from 1 to %d' % (path, n, n))
        if start > 1:
            f.seek(-1, os.SEEK_CUR)
        shown, used, notes, nxt = [], 0, [], None
        while want is None or len(shown) < want:
            got, total = line(f, cap)
            if total == 0:
                break
            n += 1
            if used + total <= cap:
                shown.append(got)
                used += total
                continue
            if not shown:                       # 頭一行自己就超過上限：印它的前 cap bytes
                shown.append(trim(got))
                used = len(shown[0])
                more = ('give a bigger "max_bytes" (up to %d) to see more of it' % CAP_MAX if cap < CAP_MAX
                        else "this tool shows no more of that line")
                notes.append("[more] line %d is %d bytes long, only its first %d shown; %s; the next line is "
                             '"start": %d' % (n, total, used, more, n + 1))
            else:
                nxt = n
                n -= 1
            break
        else:
            if f.read(1):
                nxt = n + 1
        if not shown and start == 1:
            return "[empty] %s has 0 bytes\n" % path
    if nxt is not None:
        size = " of %d" % st.st_size if st.st_size else ""
        notes.append('[more] lines %d to %d shown (%d%s bytes); next: "start": %d' % (start, n, used, size, nxt))
    raw = b"".join(shown)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", "replace")
        notes.insert(0, "[note] not valid UTF-8: the bad bytes are shown as U+FFFD")
    if notes:
        text = (text if text.endswith("\n") or not text else text + "\n") + "\n".join(notes) + "\n"
    return text


def main(here):
    fsguard.run("read_file", here, work, exact=True)
