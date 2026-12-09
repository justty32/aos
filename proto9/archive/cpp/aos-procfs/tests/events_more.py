#!/usr/bin/env python3
# events_more.py：events.py 的後半與共用小工具——讀的人（另一支 python）、推事件、看 events_stats；
# end 與伺服器結束時讀的人拿到 EOF、等著的時候別的檔照常、開檔人數上限、非阻塞、poll。
import json, os, signal, subprocess, sys, time
from common import start_demo, sh, wait_until, mounted, check, parse_kv, _stuck

# 讀的人：另開一支 python（卡住也不拖住測試）。argv: 路徑 模式 [要幾行（0＝讀到 EOF）] [一次讀幾 byte]
# 模式裡有 nb＝O_NONBLOCK 開；gate＝開好檔先印、等 stdin 一行再讀；poll＝先 select 0.3 秒、再 select 等到可讀才讀。
# SIGUSR1 的處理丟例外（不然 Python 碰到 EINTR 會自己重讀）。最後印一行 json。
READER = r'''
import errno, json, os, select, signal, sys, time
class Intr(Exception): pass
def h(*a): raise Intr()
signal.signal(signal.SIGUSR1, h)
path, mode = sys.argv[1], sys.argv[2]
want = int(sys.argv[3]) if len(sys.argv) > 3 else 0
bufsize = int(sys.argv[4]) if len(sys.argv) > 4 else 65536
try:
    fd = os.open(path, os.O_RDONLY | (os.O_NONBLOCK if "nb" in mode else 0))
except OSError as e:
    print(json.dumps({"open": errno.errorcode.get(e.errno, str(e.errno))}), flush=True)
    sys.exit()
print(json.dumps({"open": "ok"}), flush=True)
if "gate" in mode:
    sys.stdin.readline()
res = {}
if "poll" in mode:
    r, _, _ = select.select([fd], [], [], 0.3)
    res["early"] = bool(r)
    print(json.dumps({"polling": True}), flush=True)
    t = time.monotonic()
    r, _, _ = select.select([fd], [], [], 5)
    res["ready"], res["poll_dt"] = bool(r), time.monotonic() - t
data, chunks, end, t = b"", [], None, time.monotonic()
try:
    while True:
        b = os.read(fd, bufsize)
        if not b:
            end = "eof"
            break
        data += b
        chunks.append(b.decode())
        if want and data.count(b"\n") >= want:
            end = "n"
            break
except OSError as e:
    end = errno.errorcode.get(e.errno, str(e.errno))
except Intr:
    end = "interrupted"
res.update({"end": end, "data": data.decode(), "chunks": chunks, "dt": time.monotonic() - t})
print(json.dumps(res), flush=True)
'''


def reader(root, mode="", want=0, bufsize=65536):
    """起一個讀的人，等它開好檔；回 (Popen, 開檔結果)。"""
    args = [sys.executable, "-c", READER, root + "/events", mode or "-", str(want), str(bufsize)]
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    _stuck.append(p)
    first = json.loads(p.stdout.readline() or '{"open": "none"}')
    return p, first["open"]


def result(p, timeout=10.0):
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    lines = [l for l in out.splitlines() if l.startswith("{") and '"end"' in l]
    return json.loads(lines[-1]) if lines else {"end": "rc=%s" % p.returncode, "data": "", "chunks": []}


def go(p):
    p.stdin.write("go\n")
    p.stdin.flush()


def ctl(root, line, timeout=5.0):
    rc, _, err = sh("echo %s > %s/ctl" % (shq(line), root), timeout)
    return rc == 0


def shq(s):
    return "'" + s.replace("'", "'\\''") + "'"


def stats(root):
    rc, out, _ = sh("cat %s/events_stats" % root, 3.0)
    return parse_kv(out) if rc == 0 else {}


def stat_is(root, key, value, timeout=5.0):
    return wait_until(lambda: stats(root).get(key) == str(value), timeout)


def lines(a, b, word="burst"):
    return "".join("%d %s %d\n" % (i, word, i) for i in range(a, b + 1))


def demo(name, *extra):
    return start_demo(name, "--ctl-wait", *extra)


def stop(p, root):
    sh("echo stop > %s/ctl" % root)
    try:
        return p.wait(5)
    except subprocess.TimeoutExpired:
        return None


def t_end():
    p, pid, root, mnt = demo("evend", "--events")
    a, _ = reader(root)
    b, _ = reader(root, "gate")
    stat_is(root, "waiting", 1)
    ctl(root, "burst 3")
    t = time.monotonic()
    ok = ctl(root, "endevents")
    r = result(a, 5)
    check("endevents: the waiting reader gets the 3 events, then EOF (%.0f ms)" % ((time.monotonic() - t) * 1000),
          ok and r and r["data"] == lines(1, 3) and r["end"] == "eof", r)
    go(b)
    r = result(b, 5)
    check("a reader that had not read yet still gets what is kept, then EOF", r and r["data"] == lines(1, 3) and r["end"] == "eof", r)
    rc, out, _ = sh("cat %s/events" % root, 3)
    check("after the end, cat events ends at once with rc 0", rc == 0 and out == "", (rc, out))
    check("pushing after the end fails (EventsEnded)", not ctl(root, "event late") and stats(root).get("ended") == "yes")
    check("end stops", stop(p, root) == 0)


def t_shutdown():
    p, pid, root, mnt = demo("evdown", "--events")
    cats = [subprocess.Popen(["bash", "-c", "cat %s/events; echo rc=$?" % root], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True) for _ in range(3)]
    _stuck.extend(cats)
    rd, _ = reader(root)
    stat_is(root, "waiting", 4)
    t = time.monotonic()
    p.send_signal(signal.SIGTERM)
    outs = []
    for c in cats:
        try:
            outs.append(c.communicate(timeout=5)[0])
        except subprocess.TimeoutExpired:
            outs.append(None)
    r = result(rd, 5)
    dt = time.monotonic() - t
    check("server stops while 4 reads wait: each cat ends with rc 0 (EOF) (%.0f ms)" % (dt * 1000),
          all(o == "rc=0\n" for o in outs) and dt < 3.0, outs)
    check("... the python reader gets EOF", r and r["end"] == "eof", r)
    try:
        code = p.wait(5)
    except subprocess.TimeoutExpired:
        code = None
    check("... the server exits 0 and the mount is gone", code == 0 and not mounted(mnt), code)


def t_responsive():
    p, pid, root, mnt = demo("evbusy", "--events")
    rs = [reader(root, "", 1)[0] for _ in range(16)]
    check("16 readers wait", stat_is(root, "waiting", 16), stats(root))
    t = time.monotonic()
    rc, out, _ = sh("cat %s/status" % root, 2)
    dt = time.monotonic() - t
    check("while 16 reads wait, status reads fine (%.0f ms)" % (dt * 1000), rc == 0 and "aos_name: evbusy" in out and dt < 0.5)
    t = time.monotonic()
    ok = ctl(root, "pause")
    rc2, out2, _ = sh("ls %s" % root, 2)
    dt = time.monotonic() - t
    check("... ctl and ls work too (%.0f ms)" % (dt * 1000), ok and rc2 == 0 and "events" in out2 and dt < 1.0)
    x, o = reader(root, "", 1)
    check("a 17th open gets EBUSY", o == "EBUSY", o)
    rs[0].kill()
    rs[0].wait(3)
    stat_is(root, "readers", 15)
    x, o = reader(root, "", 1)
    check("after one closes, open works again", o == "ok", o)
    ctl(root, "event all")
    res = [result(r, 5) for r in rs[1:] + [x]]
    check("one event wakes all 16", all(r and r["data"] == "1 all\n" for r in res), [r and r["data"] for r in res])
    check("responsive stops", stop(p, root) == 0)


def t_nonblock():
    p, pid, root, mnt = demo("evnb", "--events")
    t = time.monotonic()
    a, _ = reader(root, "nb")
    r = result(a, 5)
    check("O_NONBLOCK with nothing new: EAGAIN at once", r and r["end"] == "EAGAIN" and r["dt"] < 0.5, r)
    check("nonblock stops", stop(p, root) == 0)


def t_poll():
    p, pid, root, mnt = demo("evpoll", "--events")
    a, _ = reader(root, "poll", 1)
    a.stdout.readline()   # {"polling": true}：第一次 select 0.3 秒過了
    time.sleep(0.3)
    ctl(root, "event ping")
    r = result(a, 5)
    check("poll: not readable before an event", r and r.get("early") is False, r)
    check("poll: readable soon after an event (%.0f ms in select)" % ((r or {}).get("poll_dt", 0) * 1000),
          r and r.get("ready") and r["data"] == "1 ping\n", r)
    rc, out, _ = sh("python3 -c \"import select,os; fd=os.open('%s/status', os.O_RDONLY); "
                    "print(bool(select.select([fd],[],[],1)[0]))\"" % root, 3)
    check("poll on other files: readable at once (as before)", out.strip() == "True", (rc, out))
    check("poll stops", stop(p, root) == 0)
