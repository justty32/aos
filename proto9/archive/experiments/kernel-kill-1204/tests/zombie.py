# tests/zombie.py: problem 1 -- how long a dead proc's .aos/proc still opens (zombie), for kernel-started, added, and orphaned procs; cost of the "not a zombie" check.
import os, signal, subprocess, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                                           # noqa: E402,F403

LAZY = r'''
import os, sys, time
folder = sys.argv[1]
pid = os.fork()
if pid == 0:
    os.makedirs(folder + "/.aos", exist_ok=True)
    os.symlink(f"/proc/{os.getpid()}", folder + "/.aos/proc")
    os.execvp("sleep", ["sleep", "1000"])
time.sleep(float(sys.argv[2]))          # never waits for the child: it stays a zombie until we exit
'''


def watch(pid, cell, timeout=3.0):
    """busy-poll; return (ms the process was a zombie, ms the cell stayed while the process was dead)."""
    t_z = t_reaped = t_cell = None
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        now = time.monotonic()
        st = proc_state(pid)
        has_cell = os.path.lexists(cell)
        if st == "Z" and t_z is None:
            t_z = now
        if st is None and t_reaped is None:
            t_reaped = now
            t_z = t_z or now
        if t_z is not None and not has_cell and t_cell is None:
            t_cell = now
        if t_reaped and t_cell:
            break
    ms = lambda a, b: (b - a) * 1000 if a and b else float("nan")    # noqa: E731
    return ms(t_z, t_reaped), max(0.0, ms(t_z, t_cell))


def own_child(mode, n=20):
    K = f"{T}/z-{mode}"
    start_kernel(K, mode)
    zs, cs = [], []
    for _ in range(n):
        p = bg([f"{K}/exec", "sleep", "0.15"])
        cell = f"{K}/procs/sleep"
        wait_until(lambda: link_pid(cell))
        z, c = watch(link_pid(cell), cell)
        zs.append(z)
        cs.append(c)
        p.wait()
    return median(zs), max(zs), median(cs), max(cs)


def added_lazy_parent(hold=1.5):
    K = f"{T}/z-add"
    start_kernel(K, "none")
    folder = f"{T}/lazyP"
    parent = subprocess.Popen([sys.executable, "-c", LAZY, folder, str(hold)], env=ENV)
    wait_until(lambda: link_pid(folder) and alive_pid(link_pid(folder)))
    pid = link_pid(folder)
    ctl(K, f"add lazy {folder}")
    wait_until(lambda: os.path.lexists(f"{K}/procs/lazy"))
    t0 = time.monotonic()
    ctl(K, "kill lazy")
    link_ms = wait_until(lambda: not os.path.lexists(f"{K}/procs/lazy"))
    wait_until(lambda: proc_state(pid) == "Z")
    naive_says_alive = os.path.exists(f"{folder}/.aos/proc")
    try:
        os.kill(pid, 0)
        kill0 = True
    except ProcessLookupError:
        kill0 = False
    ctl(K, f"add lazy2 {folder}")
    wait_until(lambda: "add lazy2" in klog(K))
    readd_refused = not os.path.lexists(f"{K}/procs/lazy2")
    zombie_ms = wait_until(lambda: proc_state(pid) is None, timeout=hold + 3)
    zombie_ms = (time.monotonic() - t0) * 1000 if zombie_ms is not None else None
    parent.wait()
    return {"link_ms": link_ms, "naive": naive_says_alive, "kill0": kill0, "readd_refused": readd_refused,
            "zombie_ms": zombie_ms, "hold_ms": hold * 1000}


def orphan_of_dead_kernel():
    """kernel killed -9, then its child dies: who reaps it now, and how fast."""
    K = f"{T}/z-orph"
    kp = start_kernel(K, "none")
    bg([f"{K}/exec", "sleep", "1000"])
    cell = f"{K}/procs/sleep"
    wait_until(lambda: link_pid(cell))
    pid = link_pid(cell)
    kp.kill()
    kp.wait()
    wait_until(lambda: open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[1] != str(kp.pid))
    with open(f"/proc/{pid}/stat") as f:
        newparent = int(f.read().rsplit(")", 1)[1].split()[1])
    with open(f"/proc/{newparent}/comm") as f:
        who = f.read().strip()
    os.kill(pid, signal.SIGKILL)
    z, _ = watch(pid, cell, timeout=2)
    return {"new_parent": f"{who} ({newparent})", "zombie_ms": z, "cell_left": os.path.lexists(cell)}


def check_cost():
    link = f"{T}/costP/.aos/proc"
    os.makedirs(os.path.dirname(link))
    os.symlink(f"/proc/{os.getpid()}", link)
    n = 20000
    t0 = time.perf_counter()
    for _ in range(n):
        os.path.exists(link)
    a = (time.perf_counter() - t0) / n * 1e6
    t0 = time.perf_counter()
    for _ in range(n):
        with open(f"{link}/stat") as f:
            f.read().rsplit(")", 1)[1].split()[0]
    b = (time.perf_counter() - t0) / n * 1e6
    sh = {}
    for name, body in (("exists", f'[ -e "{link}" ]'),
                       ("not-zombie", f'read -r s < "{link}/stat"; s=${{s##*) }}; [ "${{s%% *}}" != Z ]')):
        t0 = time.perf_counter()
        run(["bash", "-c", f"for i in $(seq 2000); do {body}; done"])
        sh[name] = (time.perf_counter() - t0) / 2000 * 1e6
    return {"py_exists_us": a, "py_stat_us": b, "sh_exists_us": sh["exists"], "sh_stat_us": sh["not-zombie"]}


def main():
    out = {}
    for mode in ("none", "dropfirst"):
        out[mode] = own_child(mode)
        z, zmax, c, cmax = out[mode]
        print(f"  kernel's own child, {mode:<9}: zombie {z:.2f} ms median (max {zmax:.2f}); "
              f"cell still there while dead {c:.2f} ms median (max {cmax:.2f})")
    a = added_lazy_parent()
    out["added"] = a
    print(f"  added proc, parent never reaps: roster link gone {a['link_ms']:.1f} ms after kill; its own .aos/proc "
          f"still opens: {a['naive']}; kill -0 says it exists: {a['kill0']}; re-add refused by the Z check: "
          f"{a['readd_refused']}; zombie lasted {a['zombie_ms']:.0f} ms (= until the parent exited, {a['hold_ms']:.0f} ms)")
    o = orphan_of_dead_kernel()
    out["orphan"] = o
    print(f"  child of a dead kernel: reparented to {o['new_parent']}; zombie {o['zombie_ms']:.2f} ms; "
          f"cell left behind: {o['cell_left']}")
    c = check_cost()
    out["cost"] = c
    print(f"  check cost: python exists {c['py_exists_us']:.1f} us vs read stat {c['py_stat_us']:.1f} us; "
          f"bash [ -e ] {c['sh_exists_us']:.1f} us vs read stat {c['sh_stat_us']:.1f} us")
    return out


if __name__ == "__main__":
    try:
        main()
    finally:
        print(f"cleanup: {cleanup()} marked process(es) left after cleanup")
