# tests/t_questions.py: the three open questions, each switch value checked (q1 interruptions, q2 prompts, q3 calling a folder).
import os, time
from lib import ALICE, CALL, HERE, T, alive, bg, check, run, section, start_agent, state, stop, wait_until


def two_talk(P):
    """A asks 'use slow 1'; while the tool runs B asks 'and one more thing'. Returns (A, B) as (time, text)."""
    t0 = time.monotonic()
    a = bg([f"{P}/ask", "use slow 1"])
    wait_until(lambda: state(P)["stage"] == "tool slow")
    b = bg([f"{P}/ask", "and one more thing"])
    out = []
    for p in (a, b):
        o, _ = p.communicate(timeout=15)
        out.append(o.strip())
    return out, time.monotonic() - t0


def t_q1():
    section("question 1: someone cuts in mid-round")
    p, P = start_agent(AOS_AGENT_Q1="a")
    (a, b), _ = two_talk(P)
    want = "answer to: use slow 1 | and one more thing ; tools said: slept 1"
    check("q1=a: B's words go in after the tool, before the next model call; both get the same answer",
          a == b == want, (a, b))
    stop(p)
    p, P = start_agent(AOS_AGENT_Q1="b")
    (a, b), _ = two_talk(P)
    check("q1=b: queue; A gets only its own round, B gets its own answer",
          a == "answer to: use slow 1 ; tools said: slept 1" and b == "answer to: and one more thing", (a, b))
    stop(p)


def t_q2():
    section("question 2: how prompts show")
    p, P = start_agent(AOS_AGENT_Q2="a")
    run([f"{P}/ask", "first"])
    files = [f for d, _, fs in os.walk(P) for f in fs if os.path.isfile(os.path.join(d, f))
             and not os.path.islink(os.path.join(d, f))]
    check("q2=a: P/prompts is a program, not a folder", os.path.isfile(f"{P}/prompts") and os.access(f"{P}/prompts", os.X_OK))
    r = run([f"{P}/prompts"])
    check("q2=a: running it prints the conversation", "1 user: first" in r.stdout and "2 assistant: answer to: first"
          in r.stdout, r.stdout)
    check("q2=a: the only plain file the agent wrote is state", files == ["state"], files)
    stop(p)
    p, P = start_agent(AOS_AGENT_Q2="b")
    run([f"{P}/ask", "first"])
    run([f"{P}/ask", "second"])
    names = sorted(os.listdir(f"{P}/prompts"))
    check("q2=b: P/prompts/ is a folder, one file per message",
          names == ["0000-system", "0001-user", "0002-assistant", "0003-user", "0004-assistant"], names)
    check("q2=b: cat works", open(f"{P}/prompts/0001-user").read() == "first")
    r = run([f"{P}/ask", "how many"])
    check("q2=b: model counts 3 things said", r.stdout.strip() == "you have said 3 things so far", r.stdout)
    os.unlink(f"{P}/prompts/0001-user")
    r = run([f"{P}/ask", "how many"])
    check("q2=b: rm a message from outside; the model no longer sees it",
          r.stdout.strip() == "you have said 3 things so far" and "0001-user" not in os.listdir(f"{P}/prompts"),
          r.stdout.strip() + " (4 without the rm)")
    check("q2=b: P/prompts is not a program here (a folder)", os.path.isdir(f"{P}/prompts"))
    stop(p)


def make_bob(alice_P):
    """A second source tree whose tools/ holds alice's live folder (pseudo 4.9)."""
    B = f"{T}/bob"
    os.makedirs(f"{B}/.aos/.meta")
    os.makedirs(f"{B}/tools/.aos")
    os.symlink(f"{HERE}/lib/agent.py", f"{B}/.aos/.meta/call")
    os.symlink(f"{HERE}/decl/alice.json", f"{B}/.aos/decl")
    os.symlink(f"{HERE}/lib/fake_llm.py", f"{B}/llm")
    os.makedirs(f"{B}/prompts")
    os.symlink(alice_P, f"{B}/tools/alice")
    with open(f"{B}/tools/.aos/decl", "w") as f:
        f.write('{"members": [{"name": "alice", "op": "call", "args": ["text"], "returns": "alice\'s answer"}]}\n')
    return B


def t_q3():
    section("question 3: what calling an agent's folder means")
    p, P = start_agent(AOS_AGENT_Q3="a")
    r = run([CALL, P, "hello live"])
    check("q3=a: call the live folder = ask", r.returncode == 0 and r.stdout == "answer to: hello live\n", r.stdout)
    r = run([CALL, ALICE, "hello source"])
    check("q3=a: call the source folder with words = refused (exit 1, usage)", r.returncode == 1 and
          "takes no words" in r.stderr, r.stderr.strip())
    pb, PB = start_agent(src=make_bob(P))
    r = run([f"{PB}/ask", "use alice what is up"])
    check("q3=a: bob uses alice's live folder as a plain tool",
          r.stdout.strip() == "answer to: use alice what is up ; tools said: answer to: what is up", r.stdout)
    stop(pb)
    stop(p)
    t0 = time.monotonic()
    r = run([CALL, ALICE, "--q3=b", "one shot"])
    ms = (time.monotonic() - t0) * 1000
    check("q3=b: call the source folder with words = start, one round, print, exit 0",
          r.returncode == 0 and r.stdout == "answer to: one shot\n", f"{ms:.0f} ms")
    left = os.listdir(f"{T}/run") if os.path.isdir(f"{T}/run") else []
    r2 = run([CALL, ALICE, "--q3=b", "how many"])
    check("q3=b: no memory between calls; nothing left behind",
          r2.stdout.strip() == "you have said 1 things so far" and not [n for n in left if alive(f"{T}/run/{n}")],
          r2.stdout.strip())
    r = run([CALL, ALICE, "--q3=b", "LLMFAIL"])
    check("q3=b: the round has no answer = exit 1", r.returncode == 1)
    p, P = start_agent(AOS_AGENT_Q3="c")
    r = run([CALL, P, "hello"])
    check("q3=c: the live folder cannot be called (126, no .aos/.meta/call)",
          r.returncode == 126 and not os.path.lexists(f"{P}/.aos/.meta/call"), r.returncode)
    check("q3=c: say/ask still work", run([f"{P}/ask", "hi"]).stdout == "answer to: hi\n")
    stop(p)


def all_questions():
    t_q1()
    t_q2()
    t_q3()
