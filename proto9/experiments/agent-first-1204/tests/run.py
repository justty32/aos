#!/usr/bin/env python3
# tests/run.py: runs every test of agent-first-1204 (basics, the three questions, cwd records, with the kernel-first-1204 kernel) and measures.
import json, os, statistics, subprocess, sys, time
sys.dont_write_bytecode = True                # leave no __pycache__ in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import (ALICE, CALL, T, W, bg, check, cleanup, env, finish, run, section,  # noqa: E402
                 start_agent, start_kernel, state, stop, wait_until)
import t_basic, t_cwd, t_cwd_edge, t_questions  # noqa: E402


def t_kernel():
    section("with the kernel-first-1204 kernel (K/exec, procs/, procs_ctl kill)")
    K = f"{T}/K"
    start_kernel(K)
    g = bg([f"{K}/exec", ALICE])
    cell = f"{K}/procs/alice"
    ms = wait_until(lambda: os.path.lexists(f"{cell}/say"))
    check("K/exec alice: a slot K/procs/alice appears and the agent fills it (say last)", ms is not None,
          f"{ms:.0f} ms" if ms else "")
    pid = int(os.path.basename(os.readlink(f"{cell}/.aos/proc")))
    check("it used the slot (AOS_SELF), not a self-placed folder; nothing in the work area",
          state(cell).get("aos_pid") == str(pid) and not os.path.isdir(f"{T}/run/{pid}") and os.listdir(W) == [])
    r = run([f"{cell}/ask", "via the kernel"])
    check("K/procs/alice/ask works", r.stdout == "answer to: via the kernel\n", r.stdout)
    r = run([CALL, cell, "call the slot"])
    check("call K/procs/alice = ask", r.stdout == "answer to: call the slot\n", r.stdout)
    with open(f"{K}/procs_ctl", "w") as f:
        f.write("kill alice\n")
    ms = wait_until(lambda: not os.path.lexists(cell))
    out, _ = g.communicate(timeout=5)
    check("procs_ctl kill alice: the slot is gone at once", ms is not None, f"{ms:.1f} ms" if ms else "")
    check("the K/exec that started it gets 137", g.returncode == 137, g.returncode)
    r = run([f"{K}/exec", ALICE, "--q1=b", "--q3=b", "one round via the kernel"])
    check("K/exec alice --q3=b WORDS: one round, answer, exit 0, slot gone",
          r.returncode == 0 and r.stdout == "answer to: one round via the kernel\n" and not os.listdir(f"{K}/procs"),
          r.stdout.strip())
    return K


def med(xs):
    return f"{statistics.median(xs):.1f} ms (min {min(xs):.1f}, max {max(xs):.1f}, n={len(xs)})"


def numbers(K):
    section("numbers (this machine)")
    starts = []
    for _ in range(8):
        t0 = time.monotonic()
        p = subprocess.Popen([CALL, ALICE], cwd=W, env=env(), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wait_until(lambda: os.path.lexists(f"{T}/run/{p.pid}/say"))
        starts.append((time.monotonic() - t0) * 1000)
        stop(p)
    print(f"num start one, direct call until say exists: {med(starts)}")
    kstarts, kills = [], []
    for _ in range(8):
        t0 = time.monotonic()
        g = subprocess.Popen([f"{K}/exec", ALICE], cwd=W, env=env(), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cell = f"{K}/procs/alice"
        wait_until(lambda: os.path.lexists(f"{cell}/say"))
        kstarts.append((time.monotonic() - t0) * 1000)
        with open(f"{K}/procs_ctl", "w") as f:
            f.write("kill alice\n")
        kills.append(wait_until(lambda: not os.path.lexists(cell)))
        g.wait(timeout=5)
    print(f"num start one, K/exec until K/procs/alice/say exists: {med(kstarts)}")
    print(f"num kill: write 'kill alice' to procs_ctl until the slot is gone: {med(kills)}")
    p, P = start_agent(FAKE_LLM_DELAY=0)
    asks = []
    for i in range(15):
        t0 = time.monotonic()
        run([f"{P}/ask", f"ping {i}"], FAKE_LLM_DELAY=0)
        asks.append((time.monotonic() - t0) * 1000)
    stop(p)
    data = json.dumps([{"role": "user", "text": "ping"}])
    llms, calls = [], []
    for _ in range(15):
        t0 = time.monotonic()
        run([CALL, f"{ALICE}/llm", "-", f"{ALICE}/tools"], input=data, FAKE_LLM_DELAY=0)
        llms.append((time.monotonic() - t0) * 1000)
        t0 = time.monotonic()
        run([CALL, "true"])
        calls.append((time.monotonic() - t0) * 1000)
    print(f"num ask round trip (fake llm delay 0): {med(asks)}")
    print(f"num one fake llm call through aos-call (its own cost): {med(llms)}")
    print(f"num aos-call true (cost of one call): {med(calls)}")
    print(f"num ask minus the fake llm: {statistics.median(asks) - statistics.median(llms):.1f} ms")
    check("numbers measured", len(asks) == 15 and all(k is not None for k in kills))


def main():
    try:
        t_basic.all_basic()
        t_questions.all_questions()
        t_cwd.all_cwd()
        t_cwd_edge.all_cwd_edge()
        K = t_kernel()
        numbers(K)
    finally:
        cleanup()
    finish()


main()
