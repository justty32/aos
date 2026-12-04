# tests/t_cwd_edge.py: edge cases of the cwd records — three ways to name a cwd, symlinked cwd, subfolders, moved or deleted cwd, cost.
import os, statistics, time
from lib import T, check, run, section, start_agent, stop, wait_until
from t_cwd import AOS_HERE, CWD, cwdreg, found, here, tree, wait_found


def t_keys():
    section("cwd edge: naming a cwd — dash (Claude Code), pct, hash")
    a, b = f"{T}/k/a/b-c", f"{T}/k/a/b/c"
    os.makedirs(a), os.makedirs(b)
    print(f"   dash: {cwdreg.key(a, 'dash')[-12:]} vs {cwdreg.key(b, 'dash')[-12:]}")
    pa, Pa = start_agent("--cwd-key=dash", cwd=a)
    pb, Pb = start_agent("--cwd-key=dash", cwd=b)
    wait_found(2, "--cwd-key=dash", cwd=a)
    check("dash: /a/b-c and /a/b/c are one name, so either folder lists both agents",
          found("--cwd-key=dash", cwd=a) == found("--cwd-key=dash", cwd=b) == [Pa, Pb], found("--cwd-key=dash", cwd=a))
    d = f"{CWD}/{cwdreg.key(a, 'dash')}"
    check("dash: .path holds only the first one's folder (the second is not written down anywhere)",
          open(f"{d}/.path").read() == a + "\n")
    r = here("--cwd-key=dash", "say", "x", cwd=a)
    check("dash: so 'aos-here say' in b-c refuses (exit 5) though only one agent is really there", r.returncode == 5)
    stop(pa), stop(pb)
    for how in ("pct", "hash"):
        pa, Pa = start_agent(f"--cwd-key={how}", cwd=a)
        pb, Pb = start_agent(f"--cwd-key={how}", cwd=b)
        ok = wait_found(1, f"--cwd-key={how}", cwd=a) and wait_found(1, f"--cwd-key={how}", cwd=b)
        check(f"{how}: no collision, one each", ok and found(f"--cwd-key={how}", cwd=a) == [Pa]
              and found(f"--cwd-key={how}", cwd=b) == [Pb])
        stop(pa), stop(pb)
    h = cwdreg.key(a, "hash")
    check(f"hash: the name says nothing ({h}); .path inside is the only way to tell", len(h) == 32)
    # Long paths: a 255-byte file name limit applies to the key, not to the path.
    deep = f"{T}/k/" + "/".join(["d" * 40] * 6)               # path about 300 bytes, ASCII
    zh = f"{T}/k/" + "資料夾" * 10 + "/" + "專案" * 15         # path about 160 bytes, 25+30 CJK characters
    for path in (deep, zh):
        os.makedirs(path)
        lens = {how: len(cwdreg.key(path, how).encode()) for how in ("dash", "pct", "hash")}
        print(f"   path {len(path.encode())} bytes -> key bytes {lens}")
        for how in ("dash", "pct", "hash"):
            p, P = start_agent(f"--cwd-key={how}", cwd=path)
            ok = wait_found(1, f"--cwd-key={how}", cwd=path, timeout=1.5)
            log = open(p.log).read()
            fail = "cwd record failed" in log
            check(f"{len(path.encode())}-byte path, {how} ({lens[how]}-byte key): "
                  + ("found" if ok else "not recorded, the agent still runs"),
                  ok == (lens[how] <= 255) and fail == (lens[how] > 255) and os.path.lexists(f"{P}/say"),
                  log.split("cwd record failed: ")[1].splitlines()[0] if fail else "")
            stop(p)


def t_symlink():
    section("cwd edge: a cwd reached through a symlink (logical vs real path)")
    R, L = f"{T}/real", f"{T}/link"
    os.makedirs(R)
    os.symlink(R, L)
    for how in ("real", "logical"):
        p, P = start_agent(f"--cwd-path={how}", cwd=R, PWD=L)              # like a shell after "cd link"
        wait_until(lambda: tree() != [], timeout=3)
        rec_dir = [x for x in tree() if "@" in x][0].split("/")[0]
        fl = found(f"--cwd-path={how}", "-C", L)
        fr = found(f"--cwd-path={how}", "-C", R)
        check(f"{how}: recorded as {'real' if rec_dir == cwdreg.key(R, 'pct') else 'link'}; "
              f"from link: {len(fl)}, from real: {len(fr)}",
              (rec_dir, len(fl), len(fr)) == ((cwdreg.key(R, "pct"), 1, 1) if how == "real"
                                              else (cwdreg.key(L, "pct"), 1, 0)), rec_dir)
        stop(p)


def t_sub():
    section("cwd edge: looking from a subfolder")
    top = f"{T}/top"
    os.makedirs(f"{top}/sub/deeper")
    p, P = start_agent(cwd=top)
    wait_found(1, cwd=top)
    r = here(cwd=f"{top}/sub/deeper")
    check("exactly this folder (default): none from top/sub/deeper", r.returncode == 1 and r.stdout == "")
    r = here("--up", cwd=f"{top}/sub/deeper")
    check("--up: found two levels up", r.stdout.split() == [P] and f"found in {top}" in r.stderr, r.stderr.strip())
    stop(p)


def t_moved():
    section("cwd edge: the cwd is renamed or removed while the agent runs")
    old, new = f"{T}/mv/old", f"{T}/mv/new"
    os.makedirs(old)
    p, P = start_agent(cwd=old)
    wait_found(1, "-C", old)
    os.rename(old, new)
    r = here("-l", "-C", old)
    f = r.stdout.strip().split("\t")
    check("renamed: still found under the old name (the record does not move); -l shows its cwd is now new",
          f[0] == P and f[-1] == new, f)
    check("renamed: nothing under the new name", found("-C", new) == [])
    r = run([f"{P}/ask", "use echo after rename"])
    check("renamed: the agent and its tools keep working", "tools said: after rename" in r.stdout, r.stdout.strip())
    stop(p)
    check("renamed: a polite end still removes the record", tree() == [], tree())
    gone = f"{T}/mv/gone"
    os.makedirs(gone)
    p, P = start_agent(cwd=gone)
    wait_found(1, "-C", gone)
    os.rmdir(gone)
    r = here("-l", "-C", gone)
    f = r.stdout.strip().split("\t")
    check("removed: still found under the path; -l shows the cwd as '(deleted)'",
          f[0] == P and f[-1].endswith("(deleted)"), f[-1:])
    r = run([f"{P}/ask", "use echo in a deleted cwd"])
    check("removed: what a tool call does now", r.returncode in (0, 1), r.stdout.strip()[:110])
    stop(p)


def med(xs):
    return f"median {statistics.median(xs):.1f} (min {min(xs):.1f}, max {max(xs):.1f}, n={len(xs)})"


def t_cost():
    section("cwd edge: cost")
    os.environ["AOS_AGENT_CWD_DIR"] = f"{T}/bench"
    fakeP = f"{T}/benchP"
    os.makedirs(f"{fakeP}/.aos")
    os.symlink(f"/proc/{os.getpid()}", f"{fakeP}/.aos/proc")
    s = {"rec": "self", "key": "pct", "path": "real"}
    rec_us, drop_us, look_us = [], [], []
    for _ in range(300):
        t0 = time.perf_counter()
        rec, _ = cwdreg.record(fakeP, s, f"{T}/work")
        t1 = time.perf_counter()
        live, _ = cwdreg.lookup(f"{T}/work", "pct")
        t2 = time.perf_counter()
        cwdreg.drop(rec)
        t3 = time.perf_counter()
        rec_us.append((t1 - t0) * 1e6), look_us.append((t2 - t1) * 1e6), drop_us.append((t3 - t2) * 1e6)
    print(f"num record one (in the agent, Python, µs): {med(rec_us)}")
    print(f"num look up one cwd with one live record (Python function, µs): {med(look_us)}")
    print(f"num remove one record on a polite end (µs): {med(drop_us)}")
    del os.environ["AOS_AGENT_CWD_DIR"]
    p, P = start_agent()
    wait_found(1)
    cli, py = [], []
    for _ in range(15):
        t0 = time.monotonic()
        run([AOS_HERE])
        t1 = time.monotonic()
        run(["python3", "-c", "pass"])
        cli.append((t1 - t0) * 1000), py.append((time.monotonic() - t1) * 1000)
    print(f"num aos-here end to end (ms): {med(cli)}; python3 -c pass (ms): {med(py)}")
    stop(p)
    check("cost measured", len(rec_us) == 300 and len(cli) == 15 and len(live) == 1)


def all_cwd_edge():
    t_keys()
    t_symlink()
    t_sub()
    t_moved()
    t_cost()
