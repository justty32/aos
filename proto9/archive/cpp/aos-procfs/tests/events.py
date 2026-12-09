#!/usr/bin/env python3
# events.py：事件流 events 的測試（demo --events）——讀的時候等、整行、序號、多人同時讀、落後的人看到 lost、
# 訊號放開等著的讀；後半（end、伺服器結束、別的檔照常、人數上限、非阻塞、poll）與小工具在 events_more.py。
"""用法：python3 tests/events.py [測試名 ...]   （不給＝全部；名字見 TESTS）"""
import signal, subprocess, sys, time
from common import sh, cleanup, leftovers, check, RESULTS
from events_more import (reader, result, go, ctl, stats, stat_is, lines, demo, stop, t_end, t_shutdown, t_responsive,
                         t_nonblock, t_poll)


def t_basic():
    p, pid, root, mnt = demo("evbasic", "--events")
    rc, out, _ = sh("stat -c '%%a %%s %%F' %s/events" % root)
    check("events is a read-only regular file, size 0", out.strip() == "444 0 regular empty file", out)
    a, o = reader(root, "", 1)
    check("open ok", o == "ok", o)
    check("the reader waits (waiting 1)", stat_is(root, "waiting", 1))
    t = time.monotonic()
    ctl(root, "event hello  world")
    r = result(a, 5)
    check("an event wakes the waiting reader: '1 hello  world' (%.0f ms)" % ((time.monotonic() - t) * 1000),
          r and r["data"] == "1 hello  world\n" and r["end"] == "n", r)
    b, _ = reader(root, "", 1)
    ctl(root, "event second")
    r = result(b, 5)
    check("a reader opened later starts at now: first line is seq 2", r and r["data"] == "2 second\n", r)
    rc, _, err = sh("echo x > %s/events" % root)
    check("events cannot be written", rc != 0, err)
    check("readers gone after they close", stat_is(root, "readers", 0) and stat_is(root, "waiting", 0), stats(root))
    rc, out, _ = sh("timeout 1 cat %s/events" % root, 3)
    check("cat events with nothing new waits (timeout ends it: rc 124, no output)", rc == 124 and out == "", (rc, out))
    check("basic stops", stop(p, root) == 0)


def t_oldest():
    p, pid, root, mnt = demo("evold", "--events-oldest", "--events-max", "5")
    ctl(root, "burst 8")
    a, _ = reader(root, "nb")
    r = result(a, 5)
    check("--events-oldest: a new reader gets the kept 4..8, no lost line, then EAGAIN",
          r and r["data"] == lines(4, 8) and r["end"] == "EAGAIN", r)
    st = stats(root)
    check("stats: last 8, first kept 4, kept 5, dropped 3",
          (st.get("last_seq"), st.get("first_kept"), st.get("kept"), st.get("dropped")) == ("8", "4", "5", "3"), st)
    check("oldest stops", stop(p, root) == 0)


def concurrent(name, *extra):
    p, pid, root, mnt = demo(name, "--events", *extra)
    rs = [reader(root, "", 50)[0] for _ in range(5)]
    stat_is(root, "waiting", 5)
    ctl(root, "burst 20")
    ctl(root, "burst 30")
    want = lines(1, 20) + "".join("%d burst %d\n" % (20 + i, i) for i in range(1, 31))
    res = [result(r, 10) for r in rs]
    check("%s: 5 readers each get all 50 events in order" % name, all(r and r["data"] == want for r in res),
          [r and r["data"][:80] for r in res])
    check("%s: every read returns whole lines" % name, all(r and all(c.endswith("\n") for c in r["chunks"]) for r in res))
    check("%s stops" % name, stop(p, root) == 0)


def t_concurrent():
    concurrent("evconc")


def t_overflow():
    p, pid, root, mnt = demo("evover", "--events", "--events-max", "8")
    a, _ = reader(root, "gate", 9)
    ctl(root, "burst 20")
    go(a)
    r = result(a, 5)
    check("slow reader: 'lost 1..12' then 13..20", r and r["data"] == "lost 1..12\n" + lines(13, 20), r)
    st = stats(root)
    check("stats: dropped 12, kept 8", (st.get("dropped"), st.get("kept")) == ("12", "8"), st)
    b, _ = reader(root, "gate", 3)
    ctl(root, "burst 3")
    go(b)
    r = result(b, 5)
    check("a reader that did not fall behind gets no lost line", r and r["data"] == "21 burst 1\n22 burst 2\n23 burst 3\n", r)
    check("overflow stops", stop(p, root) == 0)
    p, pid, root, mnt = demo("evbytes", "--events-oldest", "--events-bytes", "60")
    ctl(root, "burst 20")
    st = stats(root)
    a, _ = reader(root, "nb")
    r = result(a, 5)
    kept = int(st.get("kept", 0))
    check("--events-bytes 60: at most 60 bytes kept (%s bytes, %s events)" % (st.get("bytes"), kept),
          int(st.get("bytes", 999)) <= 60 and kept >= 1 and r and r["data"] == lines(21 - kept, 20), (st, r))
    check("bytes stops", stop(p, root) == 0)


def t_smallbuf():
    p, pid, root, mnt = demo("evsmall", "--events", "--events-line", "10")
    a, _ = reader(root, "gate", 3, 5)
    ctl(root, "burst 3")
    go(a)
    r = result(a, 5)
    check("5-byte reads: pieces add up to the same lines, none longer than 5",
          r and r["data"] == lines(1, 3) and all(len(c) <= 5 for c in r["chunks"]), r)
    b, _ = reader(root, "", 2)
    ctl(root, "event abcdefghijklmnop")
    ctl(root, "event αααααα")
    r = result(b, 5)
    check("--events-line 10: text cut at 10 bytes, not inside a UTF-8 character",
          r and r["data"] == "4 abcdefghij\n5 ααααα\n", r)
    check("smallbuf stops", stop(p, root) == 0)
    # 一次讀 1 MiB：核心拆成幾個 READ，前一個沒填滿就不送下一個；庫總是留 1 byte 不填滿，所以拿到東西就回來、不等
    p, pid, root, mnt = demo("evbig", "--events-oldest", "--events-max", "20000", "--events-bytes", "1000000")
    ctl(root, "burst 12000")
    a, _ = reader(root, "", 12000, 1 << 20)
    r = result(a, 10)
    want = lines(1, 12000)
    check("1 MiB reads of %d bytes of events: all come back in order, no read waits (%d reads)"
          % (len(want), len((r or {}).get("chunks", []))), r and r["data"] == want and r["dt"] < 2.0, r and r["dt"])
    check("big stops", stop(p, root) == 0)


def interrupts(name, *extra):
    p, pid, root, mnt = demo(name, "--events", *extra)
    a, _ = reader(root, "", 1)
    stat_is(root, "waiting", 1)
    time.sleep(0.1)
    t = time.monotonic()
    a.send_signal(signal.SIGUSR1)
    r = result(a, 5)
    dt = time.monotonic() - t
    check("%s: a signal frees the waiting reader at once (%.0f ms)" % (name, dt * 1000),
          r and r["end"] == "interrupted" and dt < 1.0, r)
    check("%s: ... no read waits any more, the reader is gone" % name, stat_is(root, "waiting", 0) and stat_is(root, "readers", 0),
          stats(root))
    a, _ = reader(root, "", 1)
    stat_is(root, "waiting", 1)
    t = time.monotonic()
    a.kill()
    try:
        a.wait(3)
        dt = time.monotonic() - t
    except subprocess.TimeoutExpired:
        dt = None
    check("%s: SIGKILL of a waiting reader works at once" % name, dt is not None and dt < 1.0, dt)
    check("%s: ... and it is cleaned up" % name, stat_is(root, "waiting", 0) and stat_is(root, "readers", 0), stats(root))
    t = time.monotonic()
    rc, out, _ = sh("timeout 0.5 cat %s/events" % root, 5)
    dt = time.monotonic() - t
    check("%s: timeout 0.5 cat events ends in time (rc 124, %.2f s)" % (name, dt), rc == 124 and dt < 1.5, (rc, dt))
    b, _ = reader(root, "", 1)
    ctl(root, "event after")
    r = result(b, 5)
    check("%s: reading works after the interrupts" % name, r and r["data"] == "1 after\n", r)
    check("%s stops" % name, stop(p, root) == 0)


def t_interrupt():
    interrupts("evint")


def t_threads():
    interrupts("evthr", "--threads", "4")
    concurrent("evthrc", "--threads", "4")


TESTS = {"basic": t_basic, "oldest": t_oldest, "concurrent": t_concurrent, "overflow": t_overflow, "smallbuf": t_smallbuf,
         "interrupt": t_interrupt, "threads": t_threads, "end": t_end, "shutdown": t_shutdown, "responsive": t_responsive,
         "nonblock": t_nonblock, "poll": t_poll}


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
