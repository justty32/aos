# tests/t_basic.py: the first-version six (entry, say, ask, state, .aos/proc, decl), tool and model failures, polite end and kill.
import os, signal, time
from lib import CALL, T, W, alive, marked_pids, bg, check, run, section, start_agent, state, stop, wait_until


def t_start():
    section("start one by calling the source folder (direct call, self-placed)")
    p, P = start_agent()
    names = sorted(os.listdir(P))
    check("P has say, ask, state, prompts, llm, tools and .aos/{proc,decl,.meta/call}",
          {"say", "ask", "state", "prompts", "llm", "tools"} <= set(names)
          and all(os.path.lexists(f"{P}/.aos/{n}") for n in ("proc", "decl", ".meta/call")), names)
    check(".aos/proc walks into the agent itself", alive(P) and os.readlink(f"{P}/.aos/proc") == f"/proc/{p.pid}")
    check("default: nothing in the work area (no .aos, nothing at all)", os.listdir(W) == [], os.listdir(W))
    st = state(P)
    check("the starter's PID ($!) is the agent's (aos-call execs), so P = run/<that PID>",
          st.get("aos_pid") == str(p.pid) and P.endswith(f"/{p.pid}"))
    check("state: aos_name, aos_pid, stage idle, queue 0, switches",
          st.get("aos_name") == "alice" and st.get("aos_pid") == str(p.pid) and st.get("stage") == "idle"
          and st.get("queue") == "0" and st.get("switches") == "q1=a q2=a q3=a use_link=0", st)
    check(".aos/decl is the JSON candidate", open(f"{P}/.aos/decl").read().lstrip().startswith("{"))
    return p, P


def t_talk(P):
    section("say, ask, tools, model failure")
    r = run([f"{P}/say", "hello"])
    check("say: exit 0 and prints an id at once", r.returncode == 0 and "-" in r.stdout, r.stdout.strip())
    r = run([f"{P}/ask", "hi there"])
    check("ask: exit 0 and the final answer", r.returncode == 0 and r.stdout == "answer to: hi there\n", r.stdout)
    r = run([f"{P}/ask"], input="from stdin\n")
    check("ask with no words reads stdin", r.stdout == "answer to: from stdin\n", r.stdout)
    r = run([f"{P}/ask", "use echo abc"])
    check("a tool call: the model sees the tool's output", r.stdout == "answer to: use echo abc ; tools said: abc\n",
          r.stdout)
    r = run([f"{P}/ask", "use nosuch x"])
    check("no such tool = 127, the round still ends", "error: nosuch exited 127: no such tool" in r.stdout, r.stdout)
    r = run([f"{P}/ask", "what tools"])
    check("the model is shown tools/.aos/decl", r.stdout == "tools: echo slow upper\n", r.stdout)
    r = run([f"{P}/ask", "LLMFAIL now"])
    check("model fails: ask exit 1 with the reason", r.returncode == 1 and "exit 7: 404 endpoint not found" in r.stdout,
          r.stdout)
    r = run([f"{P}/ask", "after the failure"])
    check("the next ask works again", r.returncode == 0 and "after the failure" in r.stdout)
    r = run([CALL, P, "call the live folder"])
    check("call P = ask (q3=a)", r.returncode == 0 and r.stdout == "answer to: call the live folder\n", r.stdout)
    r = run([f"{P}/say"], input="")
    check("say with nothing = exit 2", r.returncode == 2)


def t_state_busy():
    section("state while busy; say while busy")
    p, P = start_agent(FAKE_LLM_DELAY=0.6)
    a = bg([f"{P}/ask", "use slow 1"])
    seen = set()
    t0 = time.monotonic()
    while a.poll() is None and time.monotonic() - t0 < 10:
        seen.add(state(P)["stage"])
        time.sleep(0.02)
    check("state shows thinking, then tool slow, while the round runs", {"thinking", "tool slow"} <= seen, seen)
    b = bg([f"{P}/ask", "use slow 1"])
    wait_until(lambda: state(P)["stage"] == "tool slow")
    t1 = time.monotonic()
    r = run([f"{P}/say", "while busy"])
    ms = (time.monotonic() - t1) * 1000
    check("say is received while the loop waits on a tool", r.returncode == 0 and ms < 500, f"{ms:.0f} ms")
    wait_until(lambda: state(P)["queue"] == "1", timeout=2)
    check("state queue counts the waiting sentence", state(P)["queue"] == "1")
    b.communicate(timeout=10)
    stop(p)


def t_end(p, P):
    section("ends")
    r = bg([f"{P}/ask", "use slow 3"])
    wait_until(lambda: state(P)["stage"] == "tool slow")
    code = stop(p)
    out, err = r.communicate(timeout=5)
    check("SIGTERM: agent exits 143", code == 143, code)
    check("an ask still waiting gets exit 4", r.returncode == 4, (r.returncode, err.strip()))
    check("polite end removes the self-placed P; the work area is still empty",
          not os.path.lexists(P) and os.listdir(W) == [])
    check("polite end takes the running tool (my child) with it",
          wait_until(lambda: not any_cmd("sleep 3"), timeout=2) is not None)
    p2, P2 = start_agent()
    os.kill(p2.pid, signal.SIGKILL)
    p2.wait()
    check("SIGKILL: P stays, but .aos/proc no longer walks in (alive = .aos/proc)",
          os.path.isdir(P2) and not alive(P2))
    r = run([f"{P2}/ask", "anyone?"])
    check("ask a killed one: exit 3 (not running)", r.returncode == 3, r.stderr.strip())


def t_use_link():
    section("switch --use-link / AOS_AGENT_USE_LINK=1: the old W/.aos/agent/use -> P (off by default)")
    for how, args, kw in (("--use-link", ["--use-link"], {}), ("AOS_AGENT_USE_LINK=1", [], {"AOS_AGENT_USE_LINK": 1})):
        U = f"{T}/work-{len(how)}"
        os.makedirs(U)
        p, P = start_agent(*args, cwd=U, **kw)
        use = f"{U}/.aos/agent/use"
        check(f"{how}: link is there and points at P; state shows use_link=1",
              os.path.islink(use) and os.readlink(use) == P and state(P)["switches"].endswith("use_link=1"))
        code = stop(p)
        check(f"{how}: after a polite end the link and the folders it made are gone",
              code == 143 and not os.path.lexists(P) and os.listdir(U) == [], os.listdir(U))
    p, P = start_agent("--use-link=0", cwd=U, AOS_AGENT_USE_LINK=1)
    check("the flag wins over the env (--use-link=0 with AOS_AGENT_USE_LINK=1: no link)",
          os.listdir(U) == [] and state(P)["switches"].endswith("use_link=0"), os.listdir(U))
    stop(p)


def any_cmd(text):
    """Is a process of this test run (marked) running exactly this command line?"""
    for pid in marked_pids():
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                if f.read().replace(b"\0", b" ").strip() == text.encode():
                    return True
        except OSError:
            pass
    return False


def all_basic():
    p, P = t_start()
    t_talk(P)
    t_end(p, P)
    t_state_busy()
    t_use_link()
