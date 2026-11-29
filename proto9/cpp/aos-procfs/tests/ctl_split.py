#!/usr/bin/env python3
# ctl_split.py：一次 write() 不會變成兩道指令——核心把一次寫入切成幾次 WRITE 時（writev 的緩衝太多、整段空白過上限、
# 沒談到 FUSE_MAX_PAGES 的舊核心），後段一律拒；pwrite 與 O_APPEND 也不給。預設的 ctl 與做完才回的（--ctl-wait）各跑一次。
"""用法：python3 tests/ctl_split.py [測試名 ...]   （不給＝全部；名字見 TESTS）"""
import errno, os, sys, time
from common import start_demo, sh, status, wait_until, cleanup, leftovers, check, RESULTS
from ctl_wait import fb, stop


def t_split():
    """一次 write() 不會變成兩道指令（核心把它切成幾次 WRITE 時）：開 ctl 是串流（FOPEN_STREAM），每次 write() 從位置 0 寫起，
    接著的段位置大於 0 → 拒；整段都是空白但超過上限的也拒（以前回 0、後面那段照跑）；pwrite 拿 ESPIPE；
    切過一次的那個開著的檔之後都拒（照短寫重送剩下的人不會把後半截送成新指令）；O_APPEND、同一個 fd 寫兩次照舊。"""
    for mode in ((), ("--ctl-wait",)):
        tag = "split%s" % ("" if not mode else " (ctl-wait)")
        p, pid, root, mnt = start_demo("cwsplit", *mode)

        def count():
            return int((status(root) or {}).get("aos_ctl_count", "-1"))

        def settle():
            wait_until(lambda: fb(root)[1] != "doing", 5)

        def link(n):
            return os.path.islink(root + "/links/" + n)

        def call(f):
            try:
                return f(), 0
            except OSError as e:
                return None, e.errno

        # writev 35 個緩衝：核心每個緩衝至少算一頁，34 頁滿了就切（第一段是前 34 個、第二段位置 = 第一段長度）
        first = [b"link", b" ", b"v1", b" ", b"t"] + [b" "] * 29
        second = [b"link v2 t"]
        c0 = count()
        fd = os.open(root + "/ctl", os.O_WRONLY)
        n, e = call(lambda: os.writev(fd, first + second))
        settle()
        c = fb(root)
        n2, e2 = call(lambda: os.write(fd, b"link v3 t"))   # 照短寫重送剩下的：同一個開著的檔
        settle()
        c2 = fb(root)
        os.close(fd)
        # 回饋：做完才回的 ctl 後段到的時候前段已經做完 → rejected WriteSplit；一般 ctl 前段可能還鎖著 → 後段 EBUSY、回饋不動
        fb_ok = c[1] == "rejected" and (c[2] or "").startswith("WriteSplit") and c[0] == "<9 bytes>"
        if not mode:
            fb_ok = fb_ok or c == ("link v1 t", "done", None) or c[:2] == ("link v1 t", "done")
        check("%s: writev of 35 buffers -> the second piece is refused: links/v2 not made, write() short (%d of %d), "
              "rejected WriteSplit (cmd only its length)%s" % (tag, sum(map(len, first)), sum(map(len, first + second)),
                                                               "" if mode else " or EBUSY"),
              not link("v2") and e == 0 and n == sum(map(len, first)) and fb_ok, (n, e, c, link("v1"), link("v2")))
        check("%s: ... the first piece ran as one command (the residual: links/v1)" % tag, link("v1"), (c, count() - c0))
        check("%s: ... a later write on that same open file is refused (EINVAL WriteSplit), links/v3 not made" % tag,
              e2 == errno.EINVAL and not link("v3") and (c2[2] or "").startswith("WriteSplit"), (n2, e2, c2))
        n, e = call(lambda: sh("echo link v4 t > %s/ctl" % root)[0])
        settle()
        check("%s: ... opening ctl again works (links/v4)" % tag, n == 0 and link("v4") and fb(root)[1] == "done", (n, fb(root)))

        # 整段空白超過上限：第一段（max_write）是空白也要整次拒，後面的「link w1 t」不會跑
        for pad in (135168, 135168 + 4096, 200000):
            c0 = count()
            fd = os.open(root + "/ctl", os.O_WRONLY)
            n, e = call(lambda: os.write(fd, b" " * pad + b"link w%d t" % pad))
            os.close(fd)
            time.sleep(0.2)
            settle()
            c = fb(root)
            check("%s: %d spaces then 'link w%d t' in one write -> EINVAL WriteTooBig, the tail is not run, counted once" % (tag, pad, pad),
                  e == errno.EINVAL and not link("w%d" % pad) and (c[2] or "").startswith("WriteTooBig") and count() - c0 == 1,
                  (n, e, c, count() - c0))

        # pwrite：串流檔沒有位置，核心當場回 ESPIPE、伺服器收不到
        for off in (99, 0):
            c0 = count()
            fd = os.open(root + "/ctl", os.O_WRONLY)
            n, e = call(lambda: os.pwrite(fd, b"link p%d t" % off, off))
            os.close(fd)
            settle()
            check("%s: pwrite at offset %d -> ESPIPE, nothing run" % (tag, off),
                  e == errno.ESPIPE and not link("p%d" % off) and count() == c0, (n, e, count() - c0))

        # 照舊的：同一個 fd 寫兩次＝兩道指令（串流：兩次都從位置 0）
        fd = os.open(root + "/ctl", os.O_WRONLY)
        r1 = call(lambda: os.write(fd, b"link s1 t"))
        settle()
        r2 = call(lambda: os.write(fd, b"link s2 t\n"))
        settle()
        os.close(fd)
        check("%s: two writes on one fd -> two commands (links/s1, links/s2)" % tag,
              r1 == (9, 0) and r2 == (10, 0) and link("s1") and link("s2"), (r1, r2))
        # O_APPEND 不給開（附加寫的位置每寫一次就變，跟被切開的後段分不出來）；shell 的 '>' 照舊
        c0 = count()
        r = call(lambda: os.open(root + "/ctl", os.O_WRONLY | os.O_APPEND))
        rc, _, err = sh("echo link sh1 t >> %s/ctl" % root)
        rc2, _, _ = sh("echo link sh2 t > %s/ctl && echo link sh3 t > %s/ctl" % (root, root))
        settle()
        check("%s: open with O_APPEND -> EINVAL; shell '>>' fails, '>' twice runs both" % tag,
              r[1] == errno.EINVAL and rc != 0 and not link("sh1") and rc2 == 0 and link("sh2") and link("sh3") and count() - c0 == 2,
              (r, rc, err, rc2, count() - c0))
        # pwritev2 的 RWF_APPEND（開檔時沒有 O_APPEND）：第一次位置正好是 ctl 報的大小、收；之後核心記的大小變大了 → 當成後段拒（寧可拒）
        if hasattr(os, "RWF_APPEND"):
            fd = os.open(root + "/ctl", os.O_WRONLY)
            r1 = call(lambda: os.pwritev(fd, [b"link ra1 t"], -1, os.RWF_APPEND))
            settle()
            r2 = call(lambda: os.pwritev(fd, [b"link ra2 t"], -1, os.RWF_APPEND))
            settle()
            r3 = call(lambda: os.write(fd, b"link ra3 t"))
            settle()
            os.close(fd)
            # 一般的 ctl 報 0，前面的寫入已經讓核心記的大小變大，所以第一次就可能被拒；做完才回的 ctl 寫入不過檔尾，第一次正好是報的大小
            first_ok = (r1 == (10, 0) and link("ra1")) if mode else (r1 == (10, 0) and link("ra1")) or (r1 == (None, errno.EINVAL) and not link("ra1"))
            check("%s: pwritev2 RWF_APPEND: the first runs only at the reported size%s; the second (kernel's size grew) is refused "
                  "WriteSplit, and so is a plain write after it on that open file" % (tag, "" if mode else " (else refused)"),
                  first_ok and r2 == (None, errno.EINVAL) and not link("ra2") and
                  r3 == (None, errno.EINVAL) and not link("ra3"), (r1, r2, r3, fb(root)))
        check("%s stops" % tag, stop(p, root) == 0)


def t_oldkernel():
    """沒談到 FUSE_MAX_PAGES 的核心（4.20 以前；demo --no-max-pages 假裝）：一次 WRITE 最多 32 頁，所以 ctl 一次寫入的上限
    降成 31 頁（126976 位元組）：這麼大的單一緩衝不管在頁裡哪裡都一次到；再大的第一段就超過、整次拒，不會被切成兩道指令。"""
    for mode in ((), ("--ctl-wait",)):
        tag = "oldkernel%s" % ("" if not mode else " (ctl-wait)")
        p, pid, root, mnt = start_demo("cwold", "--no-max-pages", *mode)

        def raw(data):
            try:
                fd = os.open(root + "/ctl", os.O_WRONLY)
                try:
                    os.write(fd, data)
                finally:
                    os.close(fd)
                return 0
            except OSError as e:
                return e.errno

        def count():
            return int((status(root) or {}).get("aos_ctl_count", "-1"))

        buf = bytearray(150000)
        got = []
        for size in (126976, 131072):
            for off in (0, 1, 3000, 4095):
                name = b"o%d_%d" % (size, off)
                tail = b"link " + name + b" t"
                # 切成兩次的話前半是一道完整的 "link oX_0 t"＋空白，後半是另一道 "link …"
                head = b"link h" + name + b" t"
                line = head + b" " * (size - len(head) - len(tail)) + tail
                c0 = count()
                buf[off:off + len(line)] = line
                e = raw(memoryview(buf)[off:off + len(line)])
                wait_until(lambda: fb(root)[1] != "doing", 5)
                got.append((size, off, e, count() - c0, fb(root)[1:], os.path.islink(root + "/links/" + name.decode()),
                            os.path.islink(root + "/links/h" + name.decode())))
        small = [g for g in got if g[0] == 126976]
        big = [g for g in got if g[0] == 131072]
        check("%s: 126976 bytes (31 pages) at page offsets 0, 1, 3000, 4095 -> one command each (rejected ArgumentsBad, no link)" % tag,
              all(e == errno.EINVAL and k == 1 and f[0] == "rejected" and (f[1] or "").startswith("ArgumentsBad") and not a and not b
                  for _, _, e, k, f, a, b in small), small)
        check("%s: 131072 bytes at page offsets 0, 1, 3000, 4095 -> EINVAL WriteTooBig (at most 126976), counted once, nothing run" % tag,
              all(e == errno.EINVAL and k == 1 and f[0] == "rejected" and "at most 126976" in (f[1] or "") and not a and not b
                  for _, _, e, k, f, a, b in big), big)
        e = raw(b"link ok t\n")
        wait_until(lambda: fb(root)[1] != "doing", 5)
        check("%s: a normal write still runs" % tag, e == 0 and os.path.islink(root + "/links/ok"), (e, fb(root)))
        check("%s stops" % tag, stop(p, root) == 0)


TESTS = {"split": t_split, "oldkernel": t_oldkernel}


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
