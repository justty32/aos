"""call：照 aos 基礎通用規範 0.4.0・呼叫第4條找到要叫的、叫一次（第2、3、6條）——自己執行、.sock、.in/.out 都收；交給對方的拆掉收尾 \\0exit N\\n，N 就是返回碼，沒收尾算 125。

找法（第4條）：預設從深的開始——順著 argv 往下走（只認單純的名字：不含 /、不以 - 開頭、不是 . 或 ..、不是空的；走到不存在的就停，
N/a.sock、N/a.in＋N/a.out 在就算 N/a 在），從最深的試起，叫不動退一層，最後才是 N；N/.aosm 寫 "lookup": "shallow" 的改成從淺的開始。
叫不動的普通檔最後才算：從深到淺都沒有叫得動的、走到的最深處是這種檔，才印出它（剩下的 argv 與 stdin 不理）。.exec 不另外算。
所以 mail 的工具叫 `X agent mail send …` 時，X 跑著的話是 X/agent/mail/.exec（mail 第4條那支）接、它再轉給 X；長出來的領域也叫得到。
完整的找法在原型的 aoscall／aoslib.py，這包不依賴它，自己照條文寫一份（12-09 第十五輪，原本只連 X/.sock）。
第一行（argv）照第3條a：帶空白、換行、空的、以 " 開頭的參數寫成 JSON 字串（12-09 第十七輪，原本用空白接起來）。
unix socket 的路徑上限約 108 bytes；長的經 /proc/self/fd/<夾的 fd>/<檔名> 連（Linux，原型 aoslib.py 也是這樣）。"""
import json
import os
import re
import select
import socket
import stat
import subprocess
import time

TRAILER = re.compile(rb"\0exit (0|[1-9][0-9]{0,2})\n\Z")


class NotRunning(Exception):
    """沒有能叫的、或 sock 連不上、.in 沒人讀（基礎通用規範・呼叫第3條：連不上就當它沒在跑）。"""


def _kind(p):
    try:
        m = os.stat(p).st_mode
    except OSError:
        return None
    if stat.S_ISDIR(m):
        return "d"
    if stat.S_ISREG(m):
        return "x" if os.access(p, os.X_OK) else "f"
    if stat.S_ISSOCK(m):
        return "s"
    if stat.S_ISFIFO(m):
        return "p"
    return "?"


def method(p):
    """p 自己怎麼叫（第2、3、5條；第4條的另一種寫法 N.sock、N.in/N.out）：('exec'|'sock'|'inout', 路徑) 或 None。
    順序：自己執行 > .sock > .in/.out；.in/.out 兩個都是 FIFO 才算。"""
    k = _kind(p)
    if k == "d" and _kind(os.path.join(p, ".exec")) == "x":
        return "exec", os.path.join(p, ".exec")
    if k == "x":
        return "exec", p
    if k == "d" and _kind(os.path.join(p, ".sock")) == "s":
        return "sock", os.path.join(p, ".sock")
    if k == "s":
        return "sock", p
    if _kind(p + ".sock") == "s":
        return "sock", p + ".sock"
    if k == "d" and _kind(os.path.join(p, ".in")) == "p" and _kind(os.path.join(p, ".out")) == "p":
        return "inout", os.path.join(p, ".")       # base + "in" = N/.in (round 17: was N/in, never reached)
    if _kind(p + ".in") == "p" and _kind(p + ".out") == "p":
        return "inout", p + "."
    return None


def _plain(a):
    return bool(a) and "/" not in a and not a.startswith("-") and a not in (".", "..")


def _shallow(root):
    try:
        with open(os.path.join(root, ".aosm"), encoding="utf-8") as f:
            v = json.load(f)
        return isinstance(v, dict) and v.get("lookup") == "shallow"
    except (OSError, ValueError):
        return False


def resolve(root, argv):
    """第4條：(kind, 路徑, 剩下的 argv)，kind 是 exec|sock|inout|file；沒有能叫的回 None。"""
    root = os.path.abspath(root)
    chain, p = [(root, 0)], root
    for k, a in enumerate(argv):
        if _kind(p) != "d" or not _plain(a):
            break
        q = os.path.join(p, a)
        if not (os.path.lexists(q) or method(q)):
            break
        p = q
        chain.append((p, k + 1))
    order = chain if _shallow(root) else list(reversed(chain))
    for p, k in order:
        m = method(p)
        if m:
            return m[0], m[1], list(argv[k:])
        if _shallow(root) and _kind(p) == "f":      # 淺的先：走到檔就是走到底
            return "file", p, list(argv[k:])
    p, k = chain[-1]
    if _kind(p) == "f":
        return "file", p, list(argv[k:])
    return None


def _strip(buf, root):
    m = TRAILER.search(buf)
    if m and int(m.group(1)) <= 255:
        return int(m.group(1)), buf[:m.start()]
    return 125, buf + ("%sno trailer from %s: it did not finish the reply; see its log (%s log)\n"
                       % ("\n" if buf and not buf.endswith(b"\n") else "", root, root)).encode()


def _sock(path, line, data, timeout):
    fd = None
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(timeout)
    try:
        if len(path.encode()) < 100:
            where = path
        else:
            fd = os.open(os.path.dirname(path), os.O_PATH | os.O_DIRECTORY)
            where = "/proc/self/fd/%d/%s" % (fd, os.path.basename(path))
        try:
            c.connect(where)
        except OSError as e:
            raise NotRunning("cannot connect to %s (%s)" % (path, e.strerror or e)) from None
        c.sendall(line + data)
        c.shutdown(socket.SHUT_WR)
        return b"".join(iter(lambda: c.recv(65536), b""))
    finally:
        c.close()
        if fd is not None:
            os.close(fd)


def _inout(base, line, data, timeout):
    """第3條b：開 .in（5 秒內沒人讀算連不上）寫 argv 一行＋stdin、關掉；再讀 .out 到對方關掉。"""
    t0 = time.time()
    while True:
        try:
            w = os.open(base + "in", os.O_WRONLY | os.O_NONBLOCK)
            break
        except OSError:
            if time.time() - t0 > 5:
                raise NotRunning("nobody reads %sin" % base) from None
            time.sleep(0.05)
    os.set_blocking(w, True)
    try:
        os.write(w, line + data)
    finally:
        os.close(w)
    r = os.open(base + "out", os.O_RDONLY)
    out = []
    try:
        while True:
            if not select.select([r], [], [], timeout)[0]:
                break
            b = os.read(r, 65536)
            if not b:
                break
            out.append(b)
    finally:
        os.close(r)
    return b"".join(out)


def argv_line(argv):
    """第3條a（基礎通用規範 0.4.0）的發起端：寫進 .sock 或 .in 的第一行。參數裡有空白（TAB、換行也算）、是空的、或以 " 開頭的，
    寫成一個 JSON 字串；其餘照原樣；用一個空白接起來、換行結束。原型 aoslib.argv_line 是同一個寫法，這包不依賴它，自己照條文寫一份。"""
    def q(a):
        if a == "" or a.startswith('"') or any(ch.isspace() for ch in a):
            return json.dumps(a, ensure_ascii=False)
        return a
    return (" ".join(q(a) for a in argv) + "\n").encode()


def call(root, argv, data=b"", timeout=120):
    """(返回碼, 回覆的 bytes；交給對方的收尾已拆)。argv 的字可以帶空白、換行：走 .sock、.in/.out 時照第3條a寫成 JSON 字串。
    沒有能叫的、連不上：丟 NotRunning。"""
    r = resolve(root, argv)
    if not r:
        raise NotRunning("nothing to call at %s (rule 4: looked down only)" % root)
    kind, where, rest = r
    if kind == "file":
        with open(where, "rb") as f:
            return 0, f.read()
    if kind == "exec":
        try:
            p = subprocess.run([where] + rest, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout)
        except subprocess.TimeoutExpired as e:
            return 124, (e.stdout or b"") + ("timed out after %ss: %s\n" % (timeout, where)).encode()
        return p.returncode if 0 <= p.returncode <= 255 else 1, p.stdout
    line = argv_line(rest)
    buf = _sock(where, line, data, timeout) if kind == "sock" else _inout(where, line, data, timeout)
    return _strip(buf, root)
