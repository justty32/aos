# back.py: `tree back` (the text read back from the running tree, with its gaps) and `tree check` (build that text again and compare).
import os
import sys
import time

sys.dont_write_bytecode = True
import build  # noqa: E402
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import shape  # noqa: E402
import show  # noqa: E402

ALWAYS = ("history", "mail", "goals in progress", "running state", "readings", "env values", "trust")


def gaps_of(*, bp, comments, why):
    """-> what the text read back does not hold. bp: the blueprint as built; comments: of the read text; why: read's own."""
    import aos_blueprint
    out = []
    for ids, p in aos_blueprint.walk(bp.procs):
        path = "/".join(ids)
        for m in p.mail:
            sender = m.sender if isinstance(m.sender, str) else "/".join(m.sender.proc_ids)
            out.append(f"{path}: a letter from {sender}, \"{m.title}\"")
        if p.goal is not None:
            out.append(f"{path}: a goal, \"{exam.flat(p.goal)[:60]}\"")
    out += [f"{p}: added with kernel add ({t}), a blueprint does not write it" for p, t in comments["added"].items()]
    out += [f"{p}: its llm line was changed after start" for p in comments["llm_changed"]]
    out += [f"{p}: {s}, what is under it was not read" for p, s in comments["stopped"].items()]
    out += [f"not read: {w}" for w in comments["not_read"]] + ([why] if why else [])
    seen = "" if not comments["llm_changed"] else " (but the llm changes named above)"
    return out + list(ALWAYS) + [f"not looked at: tools, timers, system text or llm changed after the start{seen}"]


def read_back(*, env, record):
    """Read the tree and write back/ and a call row -> (text, shape, gaps)."""
    at, began = callrow.now(), time.monotonic()
    seen, why = exam.read_shape(env=env, root=record["out_root"])
    if seen is None:
        raise common.Failed(f"the tree cannot be read: {why}")
    now, comments, text = seen
    built_py = os.path.join(record["folder"], "tree.py")
    bp = build.load_blueprint(path=built_py, values=record["values"], env=env)
    gaps = gaps_of(bp=bp, comments=comments, why=why)
    stem = os.path.splitext(record["text_name"])[0]
    common.write_text(path=os.path.join(record["folder"], "back", stem + ".py"), text=text)
    common.write_json(path=os.path.join(record["folder"], "back", "gaps.json"), value=gaps)
    children = [r for r in callrow.rows(path=common.CALLS) if r["parent"] == record["run"]]
    callrow.write_row(path=common.CALLS, id=f"{record['run']}.{len(children) + 1}", parent=record["run"], by="program@1",
                      at=at, input=[(f"tree:{record['out']}", common.read_text(path=built_py))], output=[(stem + ".py", text)],
                      outcome="done", assumed=[], refused=None, touched=[], origins=[], gaps=gaps,
                      spent={"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "seconds": round(time.monotonic() - began, 1),
                             "asks": 0}, extra={"job": "back"})
    return text, now, gaps


def back():
    env, record = show.current_env()
    text, _, gaps = read_back(env=env, record=record)
    print(text, end="")
    print("--- not in this text ---")
    print("\n".join(gaps))
    return 0


def check():
    """Build the text read back under an empty kernel, read that, compare the shapes, then remove the kernel."""
    env, record = show.current_env()
    text, now, gaps = read_back(env=env, record=record)
    path = os.path.join(record["folder"], "back", os.path.splitext(record["text_name"])[0] + ".py")
    build.checked_source(path=path, literal_paths=True, text=text)
    number = 1
    while os.path.exists(os.path.join(env.root, "kernel", "procs", f"check-{number}")):
        number += 1
    name = f"check-{number}"
    root = build.start_kernel(env=env, name=name, cwd=record["work"])
    try:
        r = build.aos_blueprint_run(env=env, words=["build", path, root], timeout=300)
        if r.returncode:
            raise common.Failed(f"the text read back does not build (exit {r.returncode}):\n{(r.stdout + r.stderr).strip()}")
        seen, why = exam.read_shape(env=env, root=root)
        if seen is None:
            raise common.Failed(f"the check tree cannot be read: {why}")
        differences = shape.compare(now, seen[0])
    finally:
        env.run(argv=[os.path.join(env.tool, "aos-blueprint"), "destroy", path, root], timeout=300)
        env.run(argv=["aos", "req", env.root, "kernel", "rm", "--kill", name], timeout=60)
    if differences:
        print("\n".join(differences))
        print(f"not the same: {len(differences)} differences; {len(gaps)} gaps")
        return 1
    print(f"same shape: {len(now)} nodes; {len(gaps)} gaps")
    return 0
