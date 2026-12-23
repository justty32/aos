# agentcall.py: cut down from csv-decider-1223/agentcall.py: one fresh fsm-text agent, shut into one folder, on one task, then removed.
import datetime
import math
import os
import secrets
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import common  # noqa: E402

SOURCE = "src/fsm-text"


def _ns_file(*, env, name):
    """The agent sees its cwd (given by ns) and the llm kernel's socket, nothing else of ours."""
    path = os.path.join(env.dir, "ns", name + ".json")
    common.write_json(path=path, value={"fs": {"rest": "hidden", "ro": ["sys", os.path.join(env.llm, ".sock")]},
                                        "net": "off", "ps": "own"})
    return path


def _left(end):
    left = end - time.monotonic()
    if left <= 0:
        raise common.Stopped("the deadline passed")
    return left


def _wait_booked(*, env, who):
    """A killed agent's last call is booked a moment later: wait until the llm kernel no longer lists one of its calls."""
    end = time.monotonic() + 5
    while time.monotonic() < end:
        r = env.run(argv=["aos", "req", env.llm, "llm", "queue"], timeout=10)
        if r.returncode or who not in r.stdout:
            return
        time.sleep(0.1)


def call_agent(*, env, task, folder, model, seconds, max_calls):
    """-> {"outcome": done | stopped | failed, "why", and the ledger's model_calls, tokens_in, tokens_out, partial}."""
    end = time.monotonic() + seconds
    name = f"w{datetime.datetime.now():%H%M%S}-{secrets.token_hex(3)}"
    agent = os.path.join(env.root, "kernel", "procs", name)
    outcome, why, started = "done", "", False
    try:
        ns = _ns_file(env=env, name=name)
        started = True      # from here a proc may exist, so the finally removes it
        env.req(words=[env.root, "kernel", "exec", "--name", name, "--log", "log", "--cwd", os.path.realpath(folder),
                       "--env", f"AOS_LLM_KERNEL={env.llm}", "--ns", ns, os.path.join(env.home, SOURCE)], timeout=_left(end))
        env.wait_answers(words=[agent, "agent", "status"], seconds=min(30, _left(end)))
        env.limit_calls(who=agent, most=max_calls)
        env.req(words=[agent, "agent", "llm", "set", os.path.join(env.home, "bin", "aos"), "req", env.llm, "llm", "call",
                       "--model", model], timeout=_left(end))
        left = _left(end)
        r = env.run(argv=["aos", "req", agent, "agent", "ask", "-t", str(math.ceil(left) + 5)], stdin=task, timeout=left)
        if r.returncode:
            said = (r.stdout + r.stderr).strip()[:300]
            _left(end)
            outcome = "stopped" if "over limit" in said else "failed"
            why = said
    except common.Stopped as e:
        outcome, why = "stopped", str(e)
    except (common.Failed, OSError, subprocess.SubprocessError) as e:
        outcome, why = "failed", str(e)
    finally:
        if started:
            env.run(argv=["aos", "req", env.root, "kernel", "rm", "--kill", name], timeout=30)
            _wait_booked(env=env, who=agent)
    return dict(env.spent(roots=[agent], before={}), outcome=outcome, why=why)
