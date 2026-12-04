# tests/tree.py: problem 2 -- build R > k1 > (a1, k2 > a2) per mode, kill k1 or R by SIGTERM / SIGKILL, report who survives and whether they still have a cell.
import os, signal, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                                           # noqa: E402,F403

PROCS = ["k1", "a1", "k2", "a2"]                            # procs with a cell (started through exec)
KIDS = ["kid", "sid"] + (["cgh"] if CG_OK else [])          # what each worker directly calls


def expected_roles():
    return PROCS + [f"{w}.{k}" for w in ("a1", "a2") for k in KIDS]


def build(base, mode):
    os.makedirs(f"{base}/src")
    for k in ("k1", "k2"):
        os.makedirs(f"{base}/src/{k}/.aos/.meta")
        os.symlink(KERNEL, f"{base}/src/{k}/.aos/.meta/call")
    for a in ("a1", "a2"):
        os.symlink(WORKER, f"{base}/src/{a}")
    R = f"{base}/R"
    rp = start_kernel(R, mode, ns_root="pidns" in mode)
    K1 = f"{R}/procs/k1"
    bg([f"{R}/exec", f"{base}/src/k1"])
    if wait_until(lambda: os.path.exists(f"{K1}/.exec.sock")) is None:
        raise RuntimeError("k1 did not start: " + klog(R))
    bg([f"{K1}/exec", f"{base}/src/a1"])
    bg([f"{K1}/exec", f"{base}/src/k2"])
    K2 = f"{K1}/procs/k2"
    if wait_until(lambda: os.path.exists(f"{K2}/.exec.sock")) is None:
        raise RuntimeError("k2 did not start: " + klog(R))
    bg([f"{K2}/exec", f"{base}/src/a2"])
    want = set(expected_roles())
    if wait_until(lambda: want <= set(roles()), timeout=8) is None:
        raise RuntimeError(f"tree incomplete: have {sorted(roles())}")
    time.sleep(0.1)
    return R, rp


def settle(before, timeout=3.0):
    """wait until the set of live roles stops changing for 300 ms."""
    last, since, t0 = None, time.monotonic(), time.monotonic()
    while time.monotonic() - t0 < timeout:
        now = frozenset(roles())
        if now != last:
            last, since = now, time.monotonic()
        elif time.monotonic() - since > 0.3:
            break
        time.sleep(0.02)
    return set(last or ())


def scenario(mode, target, sig):
    """returns a dict describing what is left."""
    base = f"{T}/{mode.replace(',', '+')}-{target}-{sig}"
    os.makedirs(base)
    R, rp = build(base, mode)
    rs = roles()
    if target == "k1":
        tpid = rs["k1"][0]
        if sig == "KILL":
            ctl(R, "kill k1")                       # the spec's kill: through the upper kernel's procs_ctl
        else:
            os.kill(tpid, signal.SIGTERM)
    else:
        tpid = link_pid(R)
        os.kill(tpid, getattr(signal, f"SIG{sig}"))
    wait_until(lambda: not alive_pid(tpid), timeout=3)
    left = settle(rs)
    target_dead = not alive_pid(tpid)
    after = roles()
    have_cells = cells(R)
    orphans = [r for r in PROCS if r in after and after[r][0] not in have_cells]
    bad_self = [r for r in PROCS if r in after and not os.path.isdir(after[r][1])]
    extra = ""
    if "subreaper" in mode and target == "k1" and "k2" in after and os.path.exists(f"{R}/procs/k2/exec"):
        r = run([f"{R}/procs/k2/exec", "true"], timeout=10)
        extra = f"adopted k2 exec -> {r.returncode}; R/procs/k1 reappeared: {os.path.isdir(f'{R}/procs/k1')}"
    cg_left = 0
    if "cgroup" in mode:
        cg_left = sum(1 for d, _, _ in os.walk(own_cgroup()) if os.path.basename(d).startswith("aos-"))
    res = {"cg_left": cg_left, "mode": mode, "target": target, "sig": sig, "target_dead": target_dead,
           "survivors": sorted(left & set(expected_roles())), "orphans": orphans,
           "bad_self": bad_self, "extra": extra, "log": klog(R)}
    kill_marked()
    return res


def subreaper_collision():
    """R already has an 'a1' of its own when k1 (with its own a1) dies: what name does the adopted one get?"""
    base = f"{T}/subreaper-collision"
    os.makedirs(base)
    R, _ = build(base, "subreaper")
    bg([f"{R}/exec", f"{base}/src/a1"])
    wait_until(lambda: os.path.exists(f"{R}/procs/a1/ready"))
    ctl(R, "kill k1")
    wait_until(lambda: os.path.lexists(f"{R}/procs/k2") and not os.path.lexists(f"{R}/procs/k1"))
    names = sorted(n for n in os.listdir(f"{R}/procs"))
    kill_marked()
    return names


MODES = ["none", "term", "pdeathsig", "pgroup", "term,pgroup", "pidns", "pidns,term", "cgroup", "cgroup,clone3", "subreaper"]
CASES = [("k1", "TERM"), ("k1", "KILL"), ("R", "TERM"), ("R", "KILL")]
RESULTS = {}


def short(res):
    if not res["target_dead"]:
        return "target ignored the signal (still alive)"
    s = res["survivors"]
    procs = [x for x in s if x in PROCS]
    kids = [x for x in s if x not in PROCS]
    out = "all dead" if not s else f"alive: {' '.join(procs + kids)}"
    if res["orphans"]:
        out += f" | no cell: {' '.join(res['orphans'])}"
    if res["bad_self"]:
        out += f" | AOS_SELF gone: {' '.join(res['bad_self'])}"
    if res["extra"]:
        out += f" | {res['extra']}"
    if res["cg_left"]:
        out += f" | cgroups left: {res['cg_left']}"
    return out


def cell(res):
    """one matrix cell: procs left/kids left, and how many procs are alive without a cell."""
    if res is None:
        return "-"
    if not res["target_dead"]:
        return "ignored"
    s = res["survivors"]
    p, k = len([x for x in s if x in PROCS]), len([x for x in s if x not in PROCS])
    return f"{p}/{k}" + (f" ({len(res['orphans'])} no cell)" if res["orphans"] else "") + \
        (" (moved)" if res["extra"] else "")


def main(modes=MODES):
    rows = []
    RESULTS.clear()
    for m in modes:
        if "cgroup" in m and not CG_OK:
            rows.append((m, "-", "-", "unavailable: no writable cgroup subtree"))
            continue
        for target, sig in CASES:
            try:
                res = scenario(m, target, sig)
                RESULTS[(m, target, sig)] = res
                rows.append((m, target, sig, short(res)))
            except Exception as e:                  # noqa: BLE001  report and continue
                rows.append((m, target, sig, f"ERROR {e}"[:300]))
                kill_marked()
            print(f"  {rows[-1][0]:<13} kill {rows[-1][1]:<3} {rows[-1][2]:<5} {rows[-1][3]}", flush=True)
    return rows


if __name__ == "__main__":
    try:
        main(sys.argv[1].split(";") if len(sys.argv) > 1 else MODES)
        print(f"  subreaper name clash: R/procs after adoption = {subreaper_collision()}")
    finally:
        print(f"cleanup: {cleanup()} marked process(es) left after cleanup")
