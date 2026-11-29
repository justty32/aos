#!/usr/bin/python3
"""tool.py: layer C's real tool (run by the drop launcher at /usr/local/bin/tool): runs two helpers, reads three folders, looks at its masks and limits, prints one JSON object."""

import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time

T_MAIN = time.monotonic()
out = {"tool": "C", "argv": sys.argv, "pid": os.getpid(), "t_main": T_MAIN}


def sha(path):
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()
    except OSError as e:
        return "error: " + e.strerror


def text(path):
    try:
        return open(path).read()
    except OSError as e:
        return "error: " + e.strerror


def run(argv):
    r = subprocess.run(argv, capture_output=True, text=True)
    return {"argv": argv, "code": r.returncode, "out": r.stdout.strip(), "err": r.stderr.strip()[-300:]}


# how it got here: the launcher's timestamps
for k in ("SCN_DROP_T0", "SCN_DROP_T1", "SCN_DROP_FILE"):
    out[k.lower()] = os.environ.get(k)
if out["scn_drop_t0"]:
    out["launcher_us"] = round((float(out["scn_drop_t1"]) - float(out["scn_drop_t0"])) * 1e6, 1)
    out["launcher_to_main_ms"] = round((T_MAIN - float(out["scn_drop_t0"])) * 1000, 2)
out["exe"] = os.path.realpath("/proc/self/exe")
out["readlink_tool"] = os.readlink("/usr/local/bin/tool") if os.path.islink("/usr/local/bin/tool") else None
out["cgroup"] = text("/proc/self/cgroup").strip()

# 1. the two other files it runs, each from a different base
out["helper1"] = run(["/opt/x/helper1", "from-tool"])
out["helper1_sha"] = sha("/opt/x/helper1")
out["helper2"] = run(["/usr/bin/sha256sum", "/data/a/a.txt"])
out["helper2_sha"] = sha("/usr/bin/sha256sum")

# 2. the three folders it reads, each from a different base
out["data_a"] = text("/data/a/a.txt")
out["live_b_status_1"] = text("/live/b/status")
t_first = time.monotonic()
try:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(2)
    s.connect("/live/b/sock")
    out["live_b_sock"] = s.recv(200).decode().strip()
    s.close()
except OSError as e:
    out["live_b_sock"] = "error: " + str(e)
out["work_c_input"] = text("/work/c/input.txt")
try:
    with open("/work/c/result.txt", "w") as f:
        f.write("tool C was here; input was: %s" % out["work_c_input"])
    out["work_c_write"] = "ok"
except OSError as e:
    out["work_c_write"] = "error: " + e.strerror

# 3. masks: the outer pack's (agent) and the inner pack's (tool)
def view(p):
    if not os.path.lexists(p):
        return "absent"
    if os.path.isdir(p):
        try:
            return "dir with %d entries" % len(os.listdir(p))
        except OSError as e:
            return "dir: " + e.strerror
    return "file of %d bytes" % os.path.getsize(p)


out["masks"] = {p: view(p) for p in ("/etc/hostname", "/usr/share/doc", "/work/agent", "/data/a/private.txt", "/llm",
                                     "/aos", "/cgroup", "/work/basket")}
out["limits_seen"] = {f: text("/.aos/pack/limits/" + f).strip() for f in ("cpu", "mem", "pids", "net")}

# 4. limits: pids (fork until refused), memory (a child fills 200 MB), cpu (share of one CPU over 0.4 s)
kids = []
try:
    while len(kids) < 200:
        pid = os.fork()
        if pid == 0:
            signal.pause()
            os._exit(0)
        kids.append(pid)
    out["fork"] = {"forked": len(kids), "refused": None}
except OSError as e:
    out["fork"] = {"forked": len(kids), "refused": e.strerror}
for pid in kids:
    os.kill(pid, signal.SIGKILL)
for pid in kids:
    os.waitpid(pid, 0)

r = subprocess.run([sys.executable, "-c", "x = b'x' * (200 << 20); print(len(x))"], capture_output=True, text=True)
out["mem_200m"] = {"code": r.returncode, "out": r.stdout.strip()}

w0, c0 = time.monotonic(), time.process_time()
while time.monotonic() - w0 < 0.4:
    pass
out["cpu_share"] = round((time.process_time() - c0) / (time.monotonic() - w0), 3)

# 5. network
try:
    out["net_devs"] = sorted(l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:])
except OSError as e:
    out["net_devs"] = "error: " + e.strerror
try:
    socket.create_connection(("1.1.1.1", 53), timeout=1).close()
    out["net_connect"] = "connected"
except OSError as e:
    out["net_connect"] = "error: " + (e.strerror or str(e))

# the live folder again, at least 0.6 s after the first read (liveproc rewrites status every 0.5 s)
time.sleep(max(0.0, 0.6 - (time.monotonic() - t_first)))
out["live_b_status_2"] = text("/live/b/status")
out["t_end"] = time.monotonic()
print(json.dumps(out))
