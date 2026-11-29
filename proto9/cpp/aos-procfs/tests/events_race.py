#!/usr/bin/env python3
# events_race.py：事件流跟其他東西同時動時不能卡住——
# race1／race4：擁有者一條線加夾、拿掉整棵（送 FUSE_NOTIFY_INVAL_ENTRY），另一條拿著自己的鎖推事件，
#   外面一直 stat 不存在的名字、poll 與讀 events、開關 events、讀 status（status 也要那把鎖）；1 條與 4 條回答的線。
#   以前的庫在這裡一兩秒內就卡死（行程殺不掉，只能 abort 連線）。卡住就 abort 連線、算失敗。
# epollet：EPOLLET（邊緣觸發）的 epoll 每一則新事件都要醒，不是只有第一則。
# readv：readv 給很多 1 byte 的小段時核心把一次讀拆成很多個幾十 byte 的 READ；一行剛好填滿一個 READ 時，
#   下一個 READ 不能在伺服器那邊等（讀的人明明已經拿到東西）。
# slots：一個 fd 好幾條線一起讀，只有一條等、其他 EBUSY，別人的 fd 照樣能等；卸載時開著的檔不佔再掛上之後的位子、
#   再掛上讀得到新事件（不是 EOF）；擁有者 end() 過的再掛上照樣 EOF。
# 小伺服器 events_race.cpp 在這裡編（連 build/libaos-procfs.a），不動 Makefile。
"""用法：python3 tests/events_race.py [測試名 ...]   （不給＝全部；名字見 TESTS）"""
import json, os, select, signal, subprocess, sys, time
import common
from common import MNT, HERE, check, cleanup, leftovers, RESULTS, _procs, _stuck
from events_more import ctl, demo, stop, stat_is

ROOT = os.path.normpath(os.path.join(HERE, ".."))
LIB = os.path.join(ROOT, "build", "libaos-procfs.a")
SRC = os.path.join(HERE, "events_race.cpp")
BIN = os.path.join(ROOT, "build", "bin", "events-race")

# 外面的人：照 aos-daemon 會碰到的樣子一直敲。argv: 根 秒數
STORM = r'''
import os, sys, select, threading, time
root, secs = sys.argv[1], float(sys.argv[2])
end = time.monotonic() + secs
def stats():
    i = 0
    while time.monotonic() < end:
        i += 1
        try: os.stat("%s/procs/none%d" % (root, i % 50))
        except OSError: pass
def polls(t):
    fd = os.open(root + "/events", os.O_RDONLY | os.O_NONBLOCK)
    p = select.poll(); p.register(fd, select.POLLIN)
    while time.monotonic() < end:
        p.poll(t)
        try: os.read(fd, 65536)
        except OSError: pass
def opens():
    while time.monotonic() < end:
        try: os.close(os.open(root + "/events", os.O_RDONLY))
        except OSError: pass
def status():
    while time.monotonic() < end:
        try:
            with open(root + "/status") as f: f.read()
        except OSError: pass
ts = [threading.Thread(target=f, args=a) for f, a, n in ((stats, (), 6), (polls, (0,), 2), (polls, (5,), 1), (opens, (), 1), (status, (), 2))
      for _ in range(n)]
for t in ts: t.start()
for t in ts: t.join()
print("storm done", flush=True)
'''


def build():
    if os.path.exists(BIN) and os.path.getmtime(BIN) >= max(os.path.getmtime(LIB), os.path.getmtime(SRC)):
        return True
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    r = subprocess.run(["g++", "-std=c++20", "-O2", "-pthread", "-I" + os.path.join(ROOT, "include"), SRC, LIB, "-o", BIN],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
    return r.returncode == 0


def conn_id(mnt):
    """/proc/self/mountinfo 找掛載的 dev minor＝/sys/fs/fuse/connections/ 底下的編號（不 stat 掛載點：卡住時 stat 也會卡）。"""
    with open("/proc/self/mountinfo") as f:
        for line in f:
            parts = line.split()
            if parts[4] == mnt:
                return int(parts[2].split(":")[1])
    return None


def abort(mnt):
    cid = conn_id(mnt)
    if cid is None:
        return False
    try:
        with open("/sys/fs/fuse/connections/%d/abort" % cid, "w") as f:
            f.write("1")
        return True
    except OSError:
        return False


def race(name, threads, secs=6.0, stall=3.0):
    if not build():
        check("%s: events-race builds" % name, False)
        return
    os.makedirs(MNT, exist_ok=True)
    mnt = os.path.join(MNT, "%s-%d" % (name, os.getpid()))
    srv = subprocess.Popen([BIN, mnt, str(threads), str(secs + 0.5)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd="/")
    _procs.append(srv)
    fd = srv.stdout.fileno()
    buf, lines = b"", []

    def more(t):
        nonlocal buf
        r, _, _ = select.select([fd], [], [], t)
        if not r:
            return True
        chunk = os.read(fd, 4096)
        if not chunk:
            return False
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            lines.append(line.decode())
        return True

    deadline = time.monotonic() + 5
    while "mounted" not in lines and time.monotonic() < deadline and more(0.1):
        pass
    if "mounted" not in lines:
        check("%s: server mounts" % name, False, lines)
        return
    storm = subprocess.Popen([sys.executable, "-c", STORM, mnt, str(secs - 0.5)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, cwd="/")
    _stuck.append(storm)
    last, last_t, stuck, done = None, time.monotonic(), False, None
    deadline = time.monotonic() + secs + 10
    while time.monotonic() < deadline:
        if not more(0.2):
            break
        for l in lines:
            if l.startswith("done"):
                done = l
        if done:
            break
        prog = [l for l in lines if l.startswith("t=")]
        if prog:
            cur = tuple(prog[-1].split()[1:3])
            if cur != last:
                last, last_t = cur, time.monotonic()
        if time.monotonic() - last_t > stall:
            stuck = True
            break
    if not done:
        aborted = abort(mnt)
        for p in (srv, storm):
            if p.poll() is None:
                p.kill()
        for p in (srv, storm):
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                pass
        check("%s: %d answer thread(s): owner threads keep going, server stops by itself" % (name, threads), False,
              "stuck at %s (no progress for %.0f s), connection aborted: %s" % (last, stall, aborted) if stuck else lines[-3:])
        return
    try:
        sout, _ = storm.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        sout = None
    rc = srv.wait(5)
    check("%s: %d answer thread(s), %.0f s of remove_tree + push under a lock + stat/poll/open/status storm: never stuck (%s)"
          % (name, threads, secs, done), rc == 0 and sout == "storm done\n", (rc, sout))


def t_race1():
    race("evrace1", 1)


def t_race4():
    race("evrace4", 4)


def t_epollet():
    p, pid, root, mnt = demo("evet", "--events")
    fd = os.open(root + "/events", os.O_RDONLY | os.O_NONBLOCK)

    def drain():
        out = b""
        while True:
            try:
                b = os.read(fd, 4096)
            except BlockingIOError:
                return out
            if not b:
                return out
            out += b

    for name, flags in (("level", select.EPOLLIN), ("edge", select.EPOLLIN | select.EPOLLET)):
        ep = select.epoll()
        ep.register(fd, flags)
        got = []
        for i in range(5):
            ctl(root, "event %s %d" % (name, i))
            r = ep.poll(2)
            got.append((bool(r), drain().decode()))
        ep.close()
        seq0 = 1 if name == "level" else 6
        want = [(True, "%d %s %d\n" % (seq0 + i, name, i)) for i in range(5)]
        check("epoll %s-triggered: each of 5 events wakes epoll_wait and is read" % name, got == want, got)
    os.close(fd)
    check("epollet stops", stop(p, root) == 0)


# 讀的人：readv 給 N 個 1 byte 的小段，一直讀到換行算一行，每行印一個 json。卡住就卡在 READ 裡（訊號放得開）
READV = r'''
import json, os, sys
fd = os.open(sys.argv[1], os.O_RDONLY)
n = int(sys.argv[2])
print("ok", flush=True)
line = b""
while True:
    bufs = [bytearray(1) for _ in range(n)]
    k = os.readv(fd, bufs)
    if k == 0:
        break
    line += b"".join(bytes(b) for b in bufs)[:k]
    while b"\n" in line:
        one, line = line.split(b"\n", 1)
        print(json.dumps(one.decode()), flush=True)
'''


def t_readv():
    p, pid, root, mnt = demo("evreadv", "--events")
    rd = subprocess.Popen([sys.executable, "-c", READV, root + "/events", "300"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True)
    _stuck.append(rd)
    ok = rd.stdout.readline().strip() == "ok"
    bad = None
    for k in range(1, 121):
        seq = k
        text = "x" * k
        ctl(root, "event " + text)
        r, _, _ = select.select([rd.stdout], [], [], 2)
        got = json.loads(rd.stdout.readline()) if r else None
        if got != "%d %s" % (seq, text):
            bad = (k, len("%d %s\n" % (seq, text)), got)
            break
    rd.kill()
    rd.wait(3)
    check("readv into 300 one-byte pieces: lines of 4..125 bytes each come back at once (no READ waits)", ok and bad is None,
          "line of %s bytes (text %s) -> %r" % (bad[1], bad[0], bad[2]) if bad else ok)
    check("readv stops", stop(p, root) == 0)


def t_slots():
    if not build():
        check("slots: events-race builds", False)
        return
    os.makedirs(MNT, exist_ok=True)
    mnt = os.path.join(MNT, "evslots-%d" % os.getpid())
    srv = subprocess.Popen([BIN, mnt, "slots"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd="/")
    _procs.append(srv)
    try:
        out, err = srv.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        abort(mnt)
        srv.kill()
        out, err = srv.communicate()
    got = dict(l.split(" ", 1) for l in out.splitlines() if " " in l)
    check("slots: one fd, 16 threads read at once: 1 waits, the other 15 get EBUSY at once (status waiting 1)",
          got.get("same_fd_busy") == "15" and got.get("same_fd_waiting") == "1", got)
    check("slots: ... another fd's blocking read still waits (waiting 2) and gets the first event",
          got.get("other_fd_waiting") == "2" and (got.get("other_fd_read") or "").startswith("data:1 a0"), got)
    check("slots: ... the one waiting thread on the first fd gets data too", got.get("same_fd_got") == "1", got)
    check("slots: unmount with 3 open: readers back to 0", got.get("after_unmount_readers") == "0", got)
    check("slots: mount again: open works, read with nothing new is EAGAIN (not EOF), then gets the new event",
          (got.get("remount_open"), got.get("remount_read_empty"), got.get("remount_read")) == ("ok", "EAGAIN", "again"), got)
    check("slots: ... and 16 can be open again (the 3 from before the unmount hold no slot)", got.get("remount_opened") == "16", got)
    check("slots: after the owner's end(), unmount and mount: read is EOF", got.get("ended_remount_read") == "eof", got)
    check("slots: server ends with 0", srv.returncode == 0 and got.get("done") == "0", (srv.returncode, err[-300:]))


TESTS = {"race1": t_race1, "race4": t_race4, "epollet": t_epollet, "readv": t_readv, "slots": t_slots}


def main():
    names = sys.argv[1:] or list(TESTS)
    try:
        for n in names:
            print("== %s" % n, flush=True)
            try:
                TESTS[n]()
            except Exception as e:
                check("%s raised" % n, False, repr(e))
    finally:
        cleanup()
    procs, mounts = leftovers()
    check("no leftover processes or mounts", not procs and not mounts, (procs, mounts))
    print("%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
