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


def run(*, env, record, bp, built, job):
    """-> [(ok | FAIL | not run, what, why)]."""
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
    out += _decl_checks(env=env, record=record, built=built)
    return out + _letters(env=env, record=record, bp=bp, built=built, job=job)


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


def _decl_checks(*, env, record, built):
    import build
    kernel = next((p for p in built if any(q.startswith(p + "/") for q in built)), None)
    agents = [p for p in built if os.path.isdir(os.path.join(built[p]["target"], "agent"))]
    agent = next((p for p in agents if built[p]["target"] in record["models"]), agents[0] if agents else None)
    out = []
    for what, path, spec in (("kernel", kernel, "spec/proc/kernel"), ("agent", agent, "spec/agent")):
        if path is None:
            out.append(("not run", f"decl-check of a {what}", "the tree has none"))
            continue
        tool = os.path.join(env.repo, "proto9", "test", "decl", "checker", "decl-check")
        root = build.node_root(out_root=record["out_root"], path=path)
        r = env.run(argv=[tool, root, "--spec", os.path.join(env.home, spec)], timeout=120)
        bad = [x for x in r.stdout.splitlines() if x.startswith(("fail", "summary"))]
        why = "; ".join(bad)[:600] if r.returncode else ""
        out.append(("FAIL" if r.returncode else "ok", f"decl-check {path} against {spec}", why or ""))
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
