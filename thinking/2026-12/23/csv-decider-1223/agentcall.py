# agentcall.py: copy of csv-trial-1223's with the calls cap measured on the tree and record fields for a cost ledger.
import datetime
import glob
import hashlib
import json
import math
import os
import secrets
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
_LIMITS_LOCK = threading.Lock()
_LOG_LOCK = threading.Lock()
_SPARE_LOCK = threading.Lock()


class _Deadline(Exception):
    pass


class _Failed(Exception):
    pass


def _expand(tree, path):
    return path.replace("$AOS_HOME", tree.home)


def _under(path, top):
    return os.path.realpath(path).startswith(os.path.realpath(top) + "/")


def _req(tree, end, *argv, stdin=None):
    """One `aos req` that must succeed, inside what is left until end."""
    left = end - time.monotonic()
    if left <= 0:
        raise _Deadline()
    try:
        r = tree.run(argv=["aos", "req", *argv], stdin=stdin, timeout=left)
    except subprocess.TimeoutExpired:
        raise _Deadline()
    if r.returncode:
        raise _Failed(f"`{' '.join(argv[1:4])}` failed (exit {r.returncode}): {_first(r.stdout + r.stderr)}")
    return r.stdout


def _first(text):
    return next((line.strip() for line in text.splitlines() if line.strip()), "no reason given")[:400]


def _write_row(tree, who, most):
    path = os.path.join(tree.llm, "llm", "limits.json")
    row = {"cost": "calls", "who": who, "per": "run", "max": most, "then": "refuse"}
    with _LIMITS_LOCK:
        try:
            with open(path) as f:
                rows = json.load(f)
        except FileNotFoundError:
            rows = []
        with open(path + ".tmp", "w") as f:
            json.dump(rows + [row], f)
        os.replace(path + ".tmp", path)


def _spare_calls(tree):
    """How many calls more than "max" this tree's llm kernel lets through, 0 or 1; measured once, with the fake model."""
    with _SPARE_LOCK:
        spare = getattr(tree, "spare_calls", None)
        if spare is None:
            who = "probe-calls"
            _write_row(tree, who, 0)
            r = tree.run(argv=["aos", "req", tree.llm, "llm", "call", "--model", "fake", "--from", who],
                         stdin='{"history":[{"role":"user","text":"hello"}]}\n', timeout=30)
            if r.returncode not in (0, 5):
                raise _Failed(f"the calls cap could not be measured (exit {r.returncode}): {_first(r.stdout + r.stderr)}")
            spare = tree.spare_calls = 0 if r.returncode == 5 else 1
        return spare


def _add_limit(tree, who, max_model_calls):
    _write_row(tree, who, max_model_calls - _spare_calls(tree))


def _version(path):
    """A short sha256 over the names and bytes of a file, or of every file in a folder."""
    if os.path.isfile(path):
        files = [(os.path.basename(path), path)]
    else:
        files = sorted((os.path.relpath(os.path.join(top, n), path), os.path.join(top, n))
                       for top, _, names in os.walk(path) if "__pycache__" not in top for n in names)
    digest = hashlib.sha256()
    for name, full in files:
        with open(full, "rb") as f:
            data = f.read()
        digest.update(f"{name}\0{len(data)}\0".encode() + data)
    return digest.hexdigest()[:16]


def _ledger(tree, who):
    rows = []
    for name in sorted(glob.glob(os.path.join(tree.llm, "llm", "ledger", "*"))):
        with open(name) as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("from") == who:
                    rows.append(row)
    return rows


def _wait_booked(tree, who):
    """A killed agent's last call is booked a moment later: wait until the kernel no longer lists one of its calls."""
    end = time.monotonic() + 5
    while time.monotonic() < end:
        r = tree.run(argv=["aos", "req", tree.llm, "llm", "queue"], timeout=10)
        if r.returncode or who not in r.stdout:
            return
        time.sleep(0.1)


def _ns_list(tree, name, tools):
    """The worker sees its cwd (given by ns), the llm kernel's socket, and tools from outside $AOS_HOME. Nothing else."""
    ro = ["sys", os.path.join(tree.llm, ".sock")] + [os.path.realpath(t) for t in tools if not _under(t, tree.home)]
    folder = os.path.join(tree.env, "ns")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".json")
    with open(path, "w") as f:
        json.dump({"fs": {"rest": "hidden", "ro": ro}, "net": "off", "ps": "own"}, f)
    return path


def call_agent(*, tree, source, task, folder, model, tools=(), system=None, deadline=120, max_model_calls=12,
               check=None, labels=None, log=None, parent=None, check_version=None):
    """Run one fresh agent from source on task, shut into folder -> the record (a dict). A failed agent raises nothing."""
    for key, value in (("source", source), ("task", task), ("model", model)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
    if not os.path.isdir(folder):
        raise ValueError(f"folder is not a directory: {folder}")
    if isinstance(tools, str) or not all(isinstance(t, str) for t in tools):
        raise ValueError("tools must be a list of strings")
    if not isinstance(deadline, (int, float)) or not deadline > 0:
        raise ValueError("deadline must be a number of seconds above 0")
    if not isinstance(max_model_calls, int) or max_model_calls < 1:
        raise ValueError("max_model_calls must be a whole number, 1 or more")

    began = time.monotonic()
    end = began + deadline
    now = datetime.datetime.now(datetime.timezone.utc)
    name = f"w{now:%H%M%S}-{secrets.token_hex(3)}"
    agent = os.path.join(tree.root, "kernel", "procs", name)
    folder = os.path.realpath(folder)
    rec = {"id": name, "started": f"{now:%Y-%m-%dT%H:%M:%SZ}", "source": source, "model": model, "tools": list(tools),
           "task": task, "labels": dict(labels or {}), "folder": folder, "outcome": "start_failed", "ended": "",
           "answer": None, "seconds": 0.0, "model_calls": None, "tokens_in": None, "tokens_out": None,
           "calls_without_usage": None, "check": None, "parent": parent,
           "limits": {"deadline": deadline, "max_model_calls": max_model_calls}, "source_version": None,
           "check_version": check_version, "cache_read": None, "cache_write": None}
    started = asked = False
    try:
        src = _expand(tree, source)
        paths = [_expand(tree, t) for t in tools]
        missing = [p for p in [src] + paths if not os.path.exists(p)]
        if missing:
            raise _Failed(f"no such source or tool: {missing[0]}")
        rec["source_version"] = _version(os.path.realpath(src))
        _spare_calls(tree)      # before the first agent
        ns = _ns_list(tree, name, paths)
        started = True      # from here a proc may exist, so the finally removes it
        _req(tree, end, tree.root, "kernel", "exec", "--name", name, "--log", "log", "--cwd", folder,
             "--env", f"AOS_LLM_KERNEL={tree.llm}", "--ns", ns, src)
        while tree.run(argv=["aos", "req", agent, "agent", "status"], timeout=30).returncode:
            if time.monotonic() > min(end, began + 30):
                raise _Deadline() if time.monotonic() > end else _Failed("the agent did not answer `agent status`")
            time.sleep(0.1)
        _add_limit(tree, agent, max_model_calls)
        _req(tree, end, agent, "agent", "llm", "set", os.path.join(tree.home, "bin", "aos"), "req", tree.llm,
             "llm", "call", "--model", model)
        if system is not None:
            _req(tree, end, agent, "agent", "system", "set", stdin=system)
        for path in paths:
            _req(tree, end, agent, "agent", "tools", "add", path)
        left = end - time.monotonic()
        if left <= 0:
            raise _Deadline()
        asked = True
        try:
            r = tree.run(argv=["aos", "req", agent, "agent", "ask", "-t", str(math.ceil(left) + 5)], stdin=task, timeout=left)
        except subprocess.TimeoutExpired:
            raise _Deadline()
        if r.returncode:
            rec["outcome"], rec["ended"] = "model_failed", f"The model call failed: {_first(r.stdout + r.stderr)}"
        else:
            rec["outcome"], rec["ended"], rec["answer"] = "answered", "The agent answered.", r.stdout.rstrip("\n")
    except _Deadline:
        rec["outcome"] = "deadline"
        rec["ended"] = f"Killed at the deadline of {deadline} s" + ("." if asked else ", before the task was given.")
    except Exception as e:
        rec["outcome"] = "model_failed" if asked else "start_failed"
        rec["ended"] = f"{'The call' if asked else 'The agent could not start'}: {e}"
    finally:
        rec["seconds"] = round(time.monotonic() - began, 1)
        if started:
            try:
                tree.run(argv=["aos", "req", tree.root, "kernel", "rm", "--kill", name], timeout=30)
                _wait_booked(tree, agent)
            except (OSError, subprocess.SubprocessError) as e:
                print(f"agent {name} could not be removed: {e}", file=sys.stderr)

    try:
        rows = _ledger(tree, agent)
        sent = [x for x in rows if x.get("rc") != 5 and x.get("sent") is not False]
        used = [x for x in sent if x.get("in") is not None and x.get("out") is not None]
        rec["model_calls"] = len(sent)
        rec["calls_without_usage"] = len(sent) - len(used)
        if used:
            rec["tokens_in"], rec["tokens_out"] = sum(x["in"] for x in used), sum(x["out"] for x in used)
        for key in ("cache_read", "cache_write"):
            got = [x[key] for x in rows if x.get(key) is not None]
            rec[key] = sum(got) if got else None
        refused = [x for x in rows if x.get("rc") == 5]
        if refused and rec["outcome"] == "model_failed":
            rec["outcome"] = "max_model_calls"
            rec["ended"] = f"Stopped at the cap of {max_model_calls} model calls: the next one was refused."
    except OSError as e:
        rec["ended"] += f" The llm ledger could not be read: {e}"
    if check is not None:
        try:
            rec["check"] = check(folder)
        except Exception as e:
            rec["check"] = {"passed": None, "wrong": [], "error": f"{type(e).__name__}: {e}"}
    if log is not None:
        data = (json.dumps(rec, default=str) + "\n").encode()
        with _LOG_LOCK:
            fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, data)
            finally:
                os.close(fd)
    return rec
