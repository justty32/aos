#!/usr/bin/python3
"""live_kernel.py: a proc under aos-daemon that makes its own directory (its cwd) a kernel by writing .aos/kernel/exec there: boundary, decider or trust mode."""
# live_kernel.py MODE      (cwd = a writable folder of the proc, e.g. /home/k bound from the host)
#   boundary: .aos/kernel/exec = ["<EXP>/entries/daemon_entry.py", "--in", "$AOS_NAME"]: the daemon starts CMD inside
#             this proc's pack (start -in); this proc does nothing per request.
#   decider:  .aos/kernel/exec = ["<EXP>/entries/ask.py"]; this proc listens on .aos/kernel/sock ($AOS_CD/sock) and decides: every second
#             request is refused, a command on the deny list is refused, others it runs itself (as part of itself)
#             and sends back the exit code and output.
#   trust:    .aos/kernel/exec = a sh script this proc wrote: prints who runs it and whether KX_MARKER (a path outside
#             this proc's sky) is visible. Harmless; shows that the caller's identity and sky run it.
# EXP comes from $KX_EXP (the experiment folder, bound at the same path in this sky). Writes .aos/ready last.

import json
import os
import socket
import subprocess
import sys
import threading
import time

DENY = {"/usr/bin/rm", "/usr/bin/dd", "/usr/bin/curl"}


def write(path, text, mode=0o644):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.chmod(tmp, mode)
    os.rename(tmp, path)


def serve(sock_path, log):
    n = [0]
    lock = threading.Lock()
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        os.unlink(sock_path)
    except FileNotFoundError:
        pass
    s.bind(sock_path)
    s.listen(8)

    def one(c):
        try:
            f = c.makefile("rwb")
            line = f.readline(65536)
            try:
                req = json.loads(line)
                argv = req["argv"]
                assert isinstance(argv, list) and argv and all(isinstance(a, str) for a in argv)
            except Exception:
                rep = {"ok": False, "reason": "bad request: one JSON line {\"argv\": [...]} expected"}
            else:
                with lock:
                    n[0] += 1
                    k = n[0]
                if k % 2 == 0:
                    rep = {"ok": False, "reason": "request %d refused: this kernel refuses every second request" % k}
                elif argv[0] in DENY:
                    rep = {"ok": False, "reason": "request %d refused: %s is on this kernel's deny list" % (k, argv[0])}
                else:
                    try:
                        r = subprocess.run(argv, capture_output=True, timeout=30, cwd=os.getcwd())
                        rep = {"ok": True, "n": k, "code": r.returncode, "pid_of_decider": os.getpid(),
                               "stdout": r.stdout.decode("utf-8", "replace"), "stderr": r.stderr.decode("utf-8", "replace")}
                    except (OSError, subprocess.TimeoutExpired) as e:
                        rep = {"ok": False, "reason": "request %d failed here: %s" % (k, e)}
            with open(log, "a") as lf:
                lf.write(json.dumps({"argv": req.get("argv") if isinstance(req, dict) else None,
                                     "ok": rep["ok"], "reason": rep.get("reason")}) + "\n")
            f.write((json.dumps(rep) + "\n").encode())
            f.flush()
        except Exception:
            pass
        finally:
            c.close()

    while True:
        c, _ = s.accept()
        threading.Thread(target=one, args=(c,), daemon=True).start()


def main():
    mode = sys.argv[1]
    exp = os.environ["KX_EXP"]
    os.makedirs(".aos/decl/aos/exec", exist_ok=True)
    os.makedirs(".aos/kernel", exist_ok=True)
    name = os.environ.get("AOS_NAME", "?")
    if mode == "boundary":
        write(".aos/decl/aos/description", "live proc %s as a kernel (boundary only): CMD starts inside its pack "
                                                 "via the daemon's start -in; needs $AOS_ROOT\n" % name)
        write(".aos/kernel/exec", json.dumps([os.path.join(exp, "entries", "daemon_entry.py"), "--in", name]) + "\n")
    elif mode == "decider":
        write(".aos/decl/aos/description",
              "live proc %s as a kernel that decides: send it a request, it may refuse\n" % name)
        write(".aos/kernel/exec", json.dumps([os.path.join(exp, "entries", "ask.py")]) + "\n")
        threading.Thread(target=serve, args=(os.path.abspath(".aos/kernel/sock"), os.path.abspath(".aos/requests.log")),
                         daemon=True).start()
        time.sleep(0.05)
    elif mode == "trust":
        marker = os.environ.get("KX_MARKER", "/nonexistent")
        here = "yes" if os.path.exists(marker) else "no"
        write(".aos/decl/aos/description", "a kernel whose entry was written by sandboxed proc %s\n" % name)
        write(".aos/kernel/exec", "#!/bin/sh\n"
                           "# written by the sandboxed proc %s\n"
                           "echo \"entry runs as: $(id -u) $(id -un 2>/dev/null)\"\n"
                           "if [ -e '%s' ]; then echo 'outside path visible: yes'; else echo 'outside path visible: no'; fi\n"
                           "echo 'inside the proc that wrote this entry it was: %s'\n" % (name, marker, here), 0o755)
    else:
        sys.exit("live_kernel: unknown mode %s" % mode)
    write(".aos/ready", "%s %d\n" % (mode, os.getpid()))
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
