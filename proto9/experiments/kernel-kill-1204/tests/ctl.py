# tests/ctl.py: problem 3 -- writing procs_ctl after its kernel died: plain fifo, O_NONBLOCK, <>, cell removed by the upper kernel, socket, procs_ctl as a program.
import errno, os, socket, subprocess, sys, threading, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                                           # noqa: E402,F403

WAIT = 1.0                                                  # how long we let a writer hang before calling it "hangs"


def timed_sh(cmd, timeout=WAIT):
    t0 = time.monotonic()
    try:
        r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, env=ENV, timeout=timeout)
        rc, err = r.returncode, r.stderr.strip().splitlines()[-1:] or [""]
    except subprocess.TimeoutExpired:
        rc, err = "hang", [f"still blocked after {timeout:.1f} s"]
    return rc, (time.monotonic() - t0) * 1000, err[0][-90:]


def dead_kernel(name, mode="none"):
    K = f"{T}/{name}"
    kp = start_kernel(K, mode)
    kp.kill()
    kp.wait()
    return K


def row(rows, what, rc, ms, note):
    rows.append((what, str(rc), f"{ms:.1f}", note))
    print(f"  {what:<58} rc={rc!s:<5} {ms:8.1f} ms  {note}", flush=True)


def main():
    rows = []
    K = dead_kernel("c-fifo")
    rc, ms, err = timed_sh(f'echo "kill x" > {K}/procs_ctl')
    row(rows, "fifo, kernel dead: echo > procs_ctl", rc, ms, err)
    t0 = time.monotonic()
    try:
        os.close(os.open(f"{K}/procs_ctl", os.O_WRONLY | os.O_NONBLOCK))
        res = "opened (no error!)"
    except OSError as e:
        res = errno.errorcode[e.errno]
    row(rows, "fifo, kernel dead: open(O_WRONLY|O_NONBLOCK)", res, (time.monotonic() - t0) * 1000, "")
    rc, ms, err = timed_sh(f'echo "kill x" 1<> {K}/procs_ctl')
    row(rows, "fifo, kernel dead: echo 1<> procs_ctl (read-write open)", rc, ms, "succeeds; the line is silently lost")
    rc, ms, err = timed_sh(f'timeout 0.2 bash -c \'echo "kill x" > {K}/procs_ctl\'')
    row(rows, "fifo, kernel dead: timeout 0.2 bash -c 'echo > procs_ctl'", rc, ms, "124 = timed out")
    rc, ms, err = timed_sh(f'[ -e {K}/.aos/proc ] && echo "kill x" > {K}/procs_ctl')
    row(rows, "fifo, kernel dead: [ -e .aos/proc ] && echo > procs_ctl", rc, ms, "check first (racy, see README)")

    # the upper kernel drops the dead kernel's cell
    R = f"{T}/c-up"
    start_kernel(R, "none")
    bg([f"{R}/exec", f"{HERE}/aos-kernel"])
    K1 = f"{R}/procs/aos-kernel"
    wait_until(lambda: os.path.exists(f"{K1}/.exec.sock"))
    os.kill(link_pid(K1), 9)
    wait_until(lambda: not os.path.lexists(K1))
    rc, ms, err = timed_sh(f'echo "kill x" > {K1}/procs_ctl')
    row(rows, "fifo, dead kernel's cell dropped by upper: echo > procs_ctl", rc, ms, err)
    rc, ms, err = timed_sh(f'echo "kill nobody" > {R}/procs_ctl')
    row(rows, "fifo, kernel alive (for comparison): echo > procs_ctl", rc, ms, "no reply; bash startup included")

    # a writer that was already blocked when the path went away
    K = dead_kernel("c-blocked")
    w = subprocess.Popen(["bash", "-c", f'echo "kill x" > {K}/procs_ctl'], env=ENV)
    time.sleep(0.2)
    subprocess.run(["rm", "-rf", K])
    time.sleep(0.5)
    still = w.poll() is None
    w.kill()
    w.wait()
    row(rows, "fifo, writer blocked first, then the folder is removed", "hang" if still else w.returncode, 700,
        "removing the path does not wake it" if still else "woke up")

    # a kernel that cleans up after itself by removing procs_ctl (folder stays)
    K = dead_kernel("c-unlinked")
    os.unlink(f"{K}/procs_ctl")
    rc, ms, err = timed_sh(f'echo "kill x" > {K}/procs_ctl')
    kind = "regular file" if os.path.isfile(f"{K}/procs_ctl") else "?"
    row(rows, "procs_ctl removed, folder kept: echo > procs_ctl", rc, ms, f"creates a {kind}: silent no-op")

    # procs_ctl as a unix socket
    S = f"{T}/c-sock"
    os.makedirs(S)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(f"{S}/procs_ctl")
    srv.listen(1)

    def serve_one():
        c, _ = srv.accept()
        got.append(c.recv(100))
        c.close()
    got = []
    threading.Thread(target=serve_one, daemon=True).start()
    rc, ms, err = timed_sh(f'echo "kill x" > {S}/procs_ctl')
    row(rows, "socket, kernel alive: echo > procs_ctl", rc, ms, err)
    rc, ms, err = timed_sh(f'echo "kill x" | nc -U -N {S}/procs_ctl')
    row(rows, "socket, kernel alive: echo | nc -U", rc, ms, f"server got {got[:1]}; needs a client program")
    srv.close()                                             # listener gone, file stays: like a dead kernel
    rc, ms, err = timed_sh(f'echo "kill x" | nc -U -N {S}/procs_ctl')
    row(rows, "socket, kernel dead: echo | nc -U", rc, ms, err or "fails at once")

    # procs_ctl as a program (ctlsock mode)
    K = f"{T}/c-prog"
    start_kernel(K, "ctlsock")
    p = bg([f"{K}/exec", "sleep", "1000"])
    wait_until(lambda: os.path.lexists(f"{K}/procs/sleep/.aos/proc"))
    ts = []
    for name in ["sleep"] + ["nobody"] * 10:
        t0 = time.monotonic()
        r = run([f"{K}/procs_ctl", "kill", name])
        ts.append((time.monotonic() - t0) * 1000)
    p.wait(timeout=5)
    row(rows, "program, kernel alive: K/procs_ctl kill <name>", r.returncode, median(ts), "median of 11; replies")
    r = run([f"{K}/procs_ctl", "add", "x", "/nonexistent"])
    row(rows, "program, kernel alive: K/procs_ctl add <bad path>", r.returncode, 0, "1 = refused, told to the caller")
    kernels[-1].kill()
    kernels[-1].wait()
    rc, ms, err = timed_sh(f"{K}/procs_ctl kill x")
    row(rows, "program, kernel dead: K/procs_ctl kill x", rc, ms, err)
    # old habit against the program form -- on a throwaway copy, never on the real aos-kctl
    C = f"{T}/c-habit"
    os.makedirs(C)
    with open(f"{HERE}/aos-kctl", "rb") as src, open(f"{C}/aos-kctl-copy", "wb") as dst:
        dst.write(src.read())
    os.chmod(f"{C}/aos-kctl-copy", 0o755)
    os.symlink(f"{C}/aos-kctl-copy", f"{C}/procs_ctl")
    rc, ms, err = timed_sh(f'echo "kill x" > {C}/procs_ctl')
    with open(f"{C}/aos-kctl-copy") as f:
        clobbered = f.read() == "kill x\n"
    row(rows, "program: echo > procs_ctl (old habit, on a copy)", rc, ms,
        "overwrote the program itself" if clobbered else "program intact")
    return rows


if __name__ == "__main__":
    try:
        main()
    finally:
        print(f"cleanup: {cleanup()} marked process(es) left after cleanup")
