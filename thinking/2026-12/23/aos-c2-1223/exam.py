# exam.py: the checks of a built tree: its shape as read back, decl-check of a kernel and an agent, and each letter's arrival and answer.
import json
import os
import re
import sys
import time
import unicodedata

sys.dont_write_bytecode = True
import common  # noqa: E402
import shape  # noqa: E402

IDLE_GIVE_UP = 8      # s the receiver must stay idle, with no answer, before the wait ends
# checks of proto9 that are wrong themselves; we do not edit them
KNOWN_BAD_CHECKS = {"decl/tokens.json#/requires/0": "its pattern for the `total` line of `agent tokens` allows no 4th field, "
                                                    "spec/agent/tokens.md allows `cache read R`"}


def run(*, env, record, bp, built, job):
    """-> ([(ok | FAIL | not run, what, why)], the model nodes still busy at the end). Letters come first: decl-check and
    the count of model calls need the model nodes idle."""
    import build
    out = []
    seen, why = read_shape(env=env, root=record["out_root"])
    if seen is None:
        out.append(("FAIL", "shape as read back", why))
    else:
        out.append(_verdict(what="shape as read back = shape built", differences=shape.compare(built, seen[0])))
        if job["control"]:
            control = build.load_blueprint(path=job["control"], values=record["values"], env=env)
            differences = shape.compare(shape.of_blueprint(bp=control, home=env.home), seen[0])
            out.append(_verdict(what=f"shape = control/{os.path.basename(job['control'])}", differences=differences))
        else:
            out.append(("not run", "shape = control", "no control for this text"))
    out += _letters(env=env, record=record, bp=bp, built=built, job=job)
    models = [p for p in built if built[p]["target"] in record["models"]]
    no_wait = job["options"]["no_wait"]
    busy = [] if no_wait else wait_idle(env=env, record=record, paths=models, deadline=job["deadline"])
    reason = "--no-wait" if no_wait else f"still busy at the deadline: {', '.join(busy)}" if busy else ""
    return out + _decl_checks(env=env, record=record, built=built, agent_not_run=reason), busy


def wait_idle(*, env, record, paths, deadline):
    """Wait until every node of paths says idle twice, a second apart -> [] or those still busy at the deadline."""
    import build
    quiet = 0
    while True:
        busy = []
        for path in paths:
            root = build.node_root(out_root=record["out_root"], path=path)
            if env.run(argv=["aos", "req", root, "agent", "status"], timeout=30).stdout.split()[:1] != ["idle"]:
                busy.append(path)
        quiet = 0 if busy else quiet + 1
        if quiet == 2 or not paths:
            return []
        if busy and time.monotonic() > deadline:
            return busy
        time.sleep(1)


def _verdict(*, what, differences):
    return ("FAIL", what, "; ".join(differences)) if differences else ("ok", what, "")


def read_text_of(*, env, root):
    """-> (the text `aos-blueprint read` prints, or None; why it failed or what it could not read)."""
    import build
    r = build.aos_blueprint_run(env=env, words=["read", root], timeout=120)
    if r.returncode not in (0, 1) or not r.stdout:
        return None, f"read exit {r.returncode}: {r.stderr.strip()[:300]}"
    return r.stdout, r.stderr.strip()


def read_shape(*, env, root):
    """-> ((shape, comments, text), why) of the running tree under root, or (None, why)."""
    import build
    text, why = read_text_of(env=env, root=root)
    if text is None:
        return None, why
    path = os.path.join(common.RESULTS, "read.py")
    common.write_text(path=path, text=text)
    build.checked_source(path=path, literal_paths=True, text=text)
    bp = build.load_blueprint(path=path, values={}, env=env)
    return (shape.of_blueprint(bp=bp, home=env.home), shape.read_comments(text=text), text), why


def judge_decl(*, code, output, tokens):
    """-> (ok | FAIL, why) of one decl-check run. tokens: what `agent tokens` of the node prints. A check named in
    KNOWN_BAD_CHECKS is let through only when it is the one failure and its cause is there to be seen."""
    if code == 0:
        return "ok", ""
    failed = [f[1] for f in (x.split("\t") for x in output.splitlines()) if f[0] == "fail" and len(f) > 1]
    total = next((x.split("\t") for x in tokens.splitlines() if x.startswith("total\t")), [])
    if code == 1 and len(failed) == 1 and failed[0] in KNOWN_BAD_CHECKS and len(total) > 4:      # total, calls, in, out, and a further field
        return "ok", f"(except {failed[0]}: {KNOWN_BAD_CHECKS[failed[0]]})"
    return "FAIL", ", ".join(failed) or f"decl-check exit {code}"


def _decl_checks(*, env, record, built, agent_not_run):
    import build
    kernel = next((p for p in built if any(q.startswith(p + "/") for q in built)), None)
    agents = [p for p in built if os.path.isdir(os.path.join(built[p]["target"], "agent"))]
    agent = next((p for p in agents if built[p]["target"] in record["models"]), agents[0] if agents else None)
    out = []
    for what, path, spec in (("kernel", kernel, "spec/proc/kernel"), ("agent", agent, "spec/agent")):
        if path is None:
            out.append(("not run", f"decl-check of a {what}", "the tree has none"))
            continue
        name = f"decl-check {path} against {spec}"
        if what == "agent" and agent_not_run:
            out.append(("not run", name, agent_not_run))
            continue
        tool = os.path.join(env.repo, "proto9", "test", "decl", "checker", "decl-check")
        root = build.node_root(out_root=record["out_root"], path=path)
        r = env.run(argv=[tool, root, "--spec", os.path.join(env.home, spec)], timeout=120)
        tokens = env.run(argv=["aos", "req", root, "agent", "tokens"], timeout=30).stdout if what == "agent" else ""
        word, why = judge_decl(code=r.returncode, output=r.stdout, tokens=tokens)
        out.append((word, name, why))
    return out


def flat(text):
    return " ".join("".join(" " if unicodedata.category(c) == "Cc" else c for c in str(text)).split())


def _json_lines(*, env, words):
    r = env.run(argv=["aos", "req", *words], timeout=30)
    if r.returncode:
        return []
    return [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]


def mail_seen(*, env, root):
    """-> (letters of X's mailbox, the text of the notices in its history): read letters leave the mailbox, the notice stays."""
    box = _json_lines(env=env, words=[root, "agent", "mail", "ls", "-a", "-j"])
    history = _json_lines(env=env, words=[root, "agent", "history", "ls", "-a", "-j"])
    return box, "\n".join(str(e.get("text", "")) for e in history if e.get("role") == "user")


def arrivals(*, box, notices, sender, title):
    """-> the numbers under which a letter from sender with this title is in the mailbox or was told of."""
    found = {x["n"] for x in box if x.get("dir") == "in" and x.get("from") == sender and x.get("title") == title}
    told = rf"#(\d+) from [^;]*?\({re.escape(sender)}\)(?: \[[^\]]*\])?: {re.escape(flat(title))}"
    return found | {int(n) for n in re.findall(told, notices)}


def answers(*, box, notices, receiver):
    """-> how many letters from receiver the sender got (mailbox or notices)."""
    found = {x["n"] for x in box if x.get("dir") == "in" and x.get("from") == receiver}
    return len(found | {int(n) for n in re.findall(rf"#(\d+) from [^;]*?\({re.escape(receiver)}\)", notices)})


def _letters(*, env, record, bp, built, job):
    import build
    build.use_tool(folder=env.tool)
    import aos_blueprint
    letters = []
    for ids, p in aos_blueprint.walk(bp.procs):
        for m in p.mail:
            sender = m.sender if isinstance(m.sender, str) else build.node_root(out_root=record["out_root"],
                                                                                path="/".join(m.sender.proc_ids))
            path = "/".join(ids)
            letters.append({"path": path, "title": m.title, "sender": sender, "model": built[path]["target"] in record["models"],
                            "receiver": build.node_root(out_root=record["out_root"], path=path)})
    if not letters:
        return [("not run", "letters", "the blueprint sends none")]
    if job["options"]["no_wait"]:
        return [("not run", f"letter to {x['path']}", "--no-wait") for x in letters]
    return [line for x in letters for line in _one_letter(env=env, letter=x, deadline=job["deadline"])]


def _one_letter(*, env, letter, deadline):
    name = f"letter to {letter['path']} \"{letter['title']}\""
    idle_since = None
    while True:
        box, notices = mail_seen(env=env, root=letter["receiver"])
        arrived = arrivals(box=box, notices=notices, sender=letter["sender"], title=letter["title"])
        if not letter["model"]:
            answered = None
        else:
            got = mail_seen(env=env, root=letter["sender"])
            answered = answers(box=got[0], notices=got[1], receiver=letter["receiver"])
        if arrived and answered != 0 or time.monotonic() > deadline:
            break
        status = env.run(argv=["aos", "req", letter["receiver"], "agent", "status"], timeout=30).stdout
        idle = status.split()[:1] == ["idle"]
        idle_since = (idle_since or time.monotonic()) if idle else None
        if idle_since and time.monotonic() - idle_since > IDLE_GIVE_UP:
            break
        time.sleep(1)
    out = [("ok", f"{name} arrived once", "") if len(arrived) == 1 else
           ("FAIL", f"{name} arrived once", f"arrived {len(arrived)} times")]
    if answered is None:
        return out + [("not run", f"{name} answered", "its receiver has no model")]
    return out + [("ok", f"{name} answered", "") if answered else
                  ("FAIL", f"{name} answered", "no letter came back to the sender")]
