# tests/t_tree.py: the kernel-tree behaviours -- kill a kernel (3), a kernel ends (6), a kernel is kill -9'd (7, 9), no writable cgroup; plus a few timings.
import os, time
from lib import *                        # noqa: F403


def ppid(pid):
    with open(f"/proc/{pid}/stat") as f:
        return int(f.read().rsplit(")", 1)[1].split()[1])


def t_nested(R):
    section("behaviour 3: kill a kernel = it and the whole tree under it, with what they called directly")
    k1 = bg([f"{R}/exec", f"{SAMPLES}/k1"])
    K1 = f"{R}/procs/k1"
    wait_until(lambda: os.path.exists(f"{K1}/.sock"))
    check("R's exec starts k1 (a folder whose entry links to aos-kernel): on R's roster, places exec, procs, procs_ctl",
          roster(R) == ["k1"] and all(os.path.lexists(f"{K1}/{n}") for n in ("exec", "procs", "procs_ctl")))
    check("k1's .aos/proc was placed by R and k1 left it alone (it is R's child)", ppid(pid_of(K1)) == kernels[0].pid)
    os.symlink(f"{SAMPLES}/k1", f"{T}/k2")
    k2 = bg([f"{K1}/exec", f"{T}/k2"])
    K2 = f"{K1}/procs/k2"
    wait_until(lambda: os.path.exists(f"{K2}/.sock"))
    with open(f"{T}/w1", "w") as o1, open(f"{T}/w2", "w") as o2:
        w1, w2 = bg([f"{K1}/exec", f"{SAMPLES}/worker"], out=o1), bg([f"{K2}/exec", f"{SAMPLES}/worker"], out=o2)
    hs = helpers(f"{T}/w1") + helpers(f"{T}/w2")
    eve = bg([f"{SAMPLES}/self-placed", f"{T}/eveP2"])
    wait_until(lambda: alive(f"{T}/eveP2"))
    check("k1 adds eve (not started by k1)", ctl(K1, "add", "eve", f"{T}/eveP2").returncode == 0)
    tree = [pid_of(K1), pid_of(K2), pid_of(f"{K1}/procs/worker"), pid_of(f"{K2}/procs/worker")] + hs
    check(f"R > k1 > (worker, k2 > worker), each worker with 2 helpers: {len(tree)} processes alive",
          all(pid_alive(p) for p in tree) and roster(K1) == ["eve", "k2", "worker"], roster(K1))
    t0 = time.monotonic()
    r = ctl(R, "kill", "k1")
    ms = (time.monotonic() - t0) * 1000
    check("3. R/procs_ctl kill k1 answers 0 and R/procs/k1 is gone (the whole folder)",
          r.returncode == 0 and not os.path.lexists(K1), f"{ms:.0f} ms for the whole call")
    check(f"3. all {len(tree)} are dead: k1, k2, both workers, all 4 helpers (2 of them setsid)",
          not any(pid_alive(p) for p in tree))
    check("3. the call that started k1 gets 137; the calls into k1 and k2 get 125 (their kernel is gone)",
          (k1.wait(timeout=5), k2.wait(timeout=5), w1.wait(timeout=5), w2.wait(timeout=5)) == (137, 125, 125, 125))
    check("3. the cgroups of k1 and everything under it are removed", cgroups(kernels[0].pid) == [])
    check("6. eve (added to k1) lost only the link; it lives on with its own dir", alive(f"{T}/eveP2"))
    r = run(["sh", "-c", f"{K1}/procs_ctl kill worker"])
    check("7. call the dead k1's procs_ctl: the path is gone, the shell says not found (127)",
          r.returncode == 127 and "not found" in r.stderr, r.stderr.strip())
    eve.kill()
    eve.wait()


def t_kernel_ends():
    section("a kernel ends (SIGTERM): kills what it started, keeps what was added, takes its folder down")
    K = f"{T}/K2"
    kp = start_kernel(K)
    with open(f"{T}/w3", "w") as out:
        g = bg([f"{K}/exec", f"{SAMPLES}/worker"], out=out)
    hs = helpers(f"{T}/w3")
    dave = bg([f"{SAMPLES}/self-placed", f"{T}/daveP"])
    wait_until(lambda: alive(f"{T}/daveP"))
    ctl(K, "add", "dave", f"{T}/daveP")
    kp.terminate()
    check("the kernel exits 143; the call that started worker gets 137", kp.wait(timeout=5) == 143 and g.wait(timeout=5) == 137)
    check("worker's helpers died with it", not any(pid_alive(h) for h in hs))
    check("6. dave (added) lives on", alive(f"{T}/daveP"))
    check("the whole folder is gone (exec, procs_ctl, procs/, .sock, .aos), and its cgroups",
          not os.path.exists(K) and cgroups(kp.pid) == [])
    dave.kill()
    dave.wait()


def t_kernel_dies():
    section("behaviours 7 and 9: a root kernel is kill -9'd")
    K = f"{T}/K3"
    kp = start_kernel(K)
    g = bg([f"{K}/exec", f"{SAMPLES}/good-proc"])
    dave = bg([f"{SAMPLES}/self-placed", f"{T}/daveP3"])
    wait_until(lambda: os.path.exists(f"{K}/procs/good-proc/ctl") and alive(f"{T}/daveP3"))
    ctl(K, "add", "dave", f"{T}/daveP3")
    kp.kill()
    kp.wait()
    check("the exec call that was waiting gets 125 (the kernel hung up without an exit code)", g.wait(timeout=5) == 125)
    t0 = time.monotonic()
    r = ctl(K, "kill", "good-proc")
    ms = (time.monotonic() - t0) * 1000
    check("7. procs_ctl on the dead kernel: 125 at once, no hang", r.returncode == 125 and ms < 2000,
          f"{ms:.0f} ms; {r.stderr.strip()}")
    check("7. exec on the dead kernel: 125 too", run([f"{K}/exec", "true"]).returncode == 125)
    dave.kill()
    dave.wait()
    time.sleep(0.1)
    check("9. nobody cleans up: the roster still lists both cells", roster(K) == ["dave", "good-proc"], roster(K))
    check("9. the root was not fenced (started from a shell), so good-proc lives on; readers judge by .aos/proc",
          alive(f"{K}/procs/good-proc") and not alive(f"{K}/procs/dave"))


def t_no_cgroup(R):
    section("no writable cgroup: exec works, procs_ctl kill answers 1; and timings")
    D = f"{CG}/aos-test-{os.getpid()}"
    os.mkdir(D)
    os.chmod(D, 0o555)                   # the kernel may not make cgroups under its own any more

    def into_d():
        with open(f"{D}/cgroup.procs", "w") as f:
            f.write("0")
    K = f"{T}/K4"
    kp = start_kernel(K, preexec_fn=into_d)
    check("the kernel says it cannot fence", "no writable cgroup v2" in klog(K), klog(K).strip())
    check("exec still works", run([f"{K}/exec", "sh", "-c", "exit 6"]).returncode == 6)
    g = bg([f"{K}/exec", "sleep", "60"])
    wait_until(lambda: alive(f"{K}/procs/sleep"))
    r = ctl(K, "kill", "sleep")
    check("procs_ctl kill: 1, says this kernel cannot fence; the proc lives on",
          r.returncode == 1 and "cannot fence" in r.stderr and alive(f"{K}/procs/sleep"), r.stderr.strip())

    def med(argv):
        ts = []
        for _ in range(15):
            t0 = time.monotonic()
            run(argv)
            ts.append((time.monotonic() - t0) * 1000)
        return sorted(ts)[7]
    a, b = med([f"{R}/exec", "true"]), med([f"{K}/exec", "true"])
    print(f"  /bin/true {med(['/bin/true']):.1f} ms; aos-call true {med([CALL, 'true']):.1f} ms; "
          f"K/exec true with a cgroup {a:.1f} ms, without {b:.1f} ms (+{a - b:.1f} ms for the cgroup)")
    ms = []
    for _ in range(5):
        p = bg([f"{R}/exec", "sleep", "60"])
        wait_until(lambda: alive(f"{R}/procs/sleep"))
        t0 = time.monotonic()
        ctl(R, "kill", "sleep")
        ms.append((time.monotonic() - t0) * 1000)
        p.wait()
    print(f"  procs_ctl kill (the whole call, until the cell is gone): median {sorted(ms)[2]:.1f} ms")
    kp.terminate()
    check("the kernel ends on SIGTERM and still kills what it started (by pidfd)", kp.wait(timeout=5) == 143 and g.wait(timeout=5) == 137)
