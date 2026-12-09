"""call：經 X/.sock 叫一次 X（aos 基礎通用規範・呼叫第3條a、第6條）——寫一行 argv、再寫 stdin，讀回覆、拆掉收尾 \\0exit N\\n，N 就是返回碼；沒收尾算 125。

只做 .sock 這一種：mail 的工具只叫自己那隻 agent 的 mail send／ls／show，這幾個子指令本來就要 agent 在跑才行（mail 第4條：停著時只有 put 落到 .exec）。
所以這裡不找 .exec、.in/.out，也不往下一層找（X/.sock 不在就當 X 沒在跑）。完整的找法在原型的 aoscall／aoslib.py，這包不依賴它。
unix socket 的路徑上限約 108 bytes；長的經 /proc/self/fd/<夾的 fd>/.sock 連（Linux，原型 aoslib.py 也是這樣）。"""
import os
import re
import socket
import stat

TRAILER = re.compile(rb"\0exit (0|[1-9][0-9]{0,2})\n\Z")


class NotRunning(Exception):
    """X/.sock 不在、不是 sock、或連不上（基礎通用規範・呼叫第3條：連不上就當它沒在跑）。"""


def call(root, argv, data=b"", timeout=120):
    """(返回碼, 回覆的 bytes，收尾已拆)。argv 的每個字不能有空白（基礎通用規範・呼叫第7條），呼叫的人自己擋。"""
    sock = os.path.join(root, ".sock")
    try:
        if not stat.S_ISSOCK(os.stat(sock).st_mode):
            raise NotRunning("%s is not a socket" % sock)
    except OSError:
        raise NotRunning("%s does not exist" % sock) from None
    fd = None
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(timeout)
    try:
        if len(sock.encode()) < 100:
            where = sock
        else:
            fd = os.open(root, os.O_PATH | os.O_DIRECTORY)
            where = "/proc/self/fd/%d/.sock" % fd
        try:
            c.connect(where)
        except OSError as e:
            raise NotRunning("cannot connect to %s (%s)" % (sock, e.strerror or e)) from None
        c.sendall((" ".join(argv) + "\n").encode() + data)
        c.shutdown(socket.SHUT_WR)
        buf = b"".join(iter(lambda: c.recv(65536), b""))
    finally:
        c.close()
        if fd is not None:
            os.close(fd)
    m = TRAILER.search(buf)
    if m and int(m.group(1)) <= 255:
        return int(m.group(1)), buf[:m.start()]
    return 125, buf + ("%sno trailer from %s: it did not finish the reply; see its log (%s log)\n"
                       % ("\n" if buf and not buf.endswith(b"\n") else "", root, root)).encode()
