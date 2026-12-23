# back.py: `tree back` (the text read back from the running tree, with its gaps) and `tree check` (build that text again and compare).
import os
import sys
import time

sys.dont_write_bytecode = True
import build  # noqa: E402
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import names  # noqa: E402
import prose  # noqa: E402
import shape  # noqa: E402
import show  # noqa: E402
import translate  # noqa: E402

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


def read_back(*, env, record, form, lang):
    """Read the tree, write it in back/ as form ("blueprint" or "prose") and record the call -> (text, path, shape, gaps)."""
    at, began = callrow.now(), time.monotonic()
    seen, why = exam.read_shape(env=env, root=record["out_root"])
    if seen is None:
        raise common.Failed(f"the tree cannot be read: {why}")
    now, comments, text = seen
    built_py = os.path.join(record["folder"], "tree.py")
    bp = build.load_blueprint(path=built_py, values=record["values"], env=env)
    gaps = gaps_of(bp=bp, comments=comments, why=why)
    stem, folder = os.path.splitext(record["text_name"])[0], os.path.join(record["folder"], "back")
    if form == "prose":
        table = names.load(path=record["names_path"]) if record["names_path"] else {}
        text, named = prose.write(shape=now, table=table, values=record["values"], home=env.home, work=record["work"],
                                  lang=lang)
        common.write_json(path=os.path.join(folder, "names.json"), value=named)
    name = stem + (".md" if form == "prose" else ".py")
    common.write_text(path=os.path.join(folder, name), text=text)
    common.write_json(path=os.path.join(folder, "gaps.json"), value=gaps)
    callrow.write_row(path=common.CALLS, id=translate.next_id(run=record["run"]), parent=record["run"], by="program@1",
                      at=at, input=[(f"tree:{record['out']}", common.read_text(path=built_py))], output=[(name, text)],
                      outcome="done", assumed=[], refused=None, touched=[], origins=[], gaps=gaps,
                      spent={"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "seconds": round(time.monotonic() - began, 1),
                             "asks": 0}, extra={"job": "back"})
    return text, os.path.join(folder, name), now, gaps


def back(*, form, lang):
    env, record = show.current_env()
    text, _, _, gaps = read_back(env=env, record=record, form=form, lang=lang)
    print(text, end="")
    print("--- not in this text ---")
    print("\n".join(gaps))
    return 0


def _translated_back(*, env, record, text, by, model, fake):
    """Translate the prose read back -> the data of translate.judge. It spends, so it is a run of its own (its run row
    comes last and holds the total of its translator calls), not a child added to the build's finished row."""
    run_id, folder = common.new_run()
    names_path = os.path.join(record["folder"], "back", "names.json")
    at, began, data, error = callrow.now(), time.monotonic(), None, None
    job = {"run": run_id, "folder": folder, "job": "check", "by": by, "model": "fake" if fake else model,
           "text": text, "text_name": os.path.splitext(record["text_name"])[0] + ".md", "names_path": names_path,
           "table": names.load(path=names_path), "work": record["work"], "fake": record["fake"],
           "budget": record["cap"] // 2, "deadline": began + record["seconds"], "calls": [],
           "make_src": build.source_maker(env=env), "load": build.load_blueprint}
    try:
        data = translate.translate(env=env, job=job)
        return data
    except (common.Refused, common.Failed) as e:
        error = e
        raise
    finally:
        _check_row(job=job, at=at, began=began, data=data, error=error)


def _check_row(*, job, at, began, data, error):
    """The run row of a check's translation."""
    outcome = "done" if data else "refused" if isinstance(error, common.Refused) else \
        "stopped" if isinstance(error, common.Stopped) else "failed"
    spent = {}
    for key in ("model_calls", "tokens_in", "tokens_out"):
        got = [c[key] for c in job["calls"]]
        spent[key] = None if None in got else sum(got)
    extra = {"job": "check"}
    if job["by"] == "worker":
        extra["model"] = job["model"]
    if any(c["partial"] for c in job["calls"]):
        extra["at_least"] = ["tokens_in", "tokens_out"]
    callrow.write_row(path=common.CALLS, id=job["run"], parent=None, by=translate.by_name(by=job["by"]), at=at,
                      input=[(job["text_name"], job["text"])], output=[("tree.py", data["source"])] if data else [],
                      outcome=outcome, assumed=data["assumed"] if data else [],
                      refused=error.missing if outcome == "refused" else None, touched=[],
                      origins=data["origins"] if data else [], gaps=[],
                      spent=dict(spent, seconds=round(time.monotonic() - began, 1), asks=0), extra=extra)


def _invented(*, bp):
    """Letters and goals a translation of read-back prose may not have: the prose holds none."""
    import aos_blueprint
    out = []
    for ids, p in aos_blueprint.walk(bp.procs):
        out += [f"+ {'/'.join(ids)}: a letter not in the source (\"{m.title}\")" for m in p.mail]
        if p.goal is not None:
            out.append(f"+ {'/'.join(ids)}: a goal not in the source")
    return out


def check(*, form, lang, by, model, fake):
    """Build the text read back under an empty kernel, read that, compare the shapes, then remove the kernel."""
    env, record = show.current_env()
    text, path, now, gaps = read_back(env=env, record=record, form=form, lang=lang)
    extra, words = [], []
    if form == "prose":
        data = _translated_back(env=env, record=record, text=text, by=by, model=model, fake=fake)
        path = os.path.join(record["folder"], "back", "translated.py")
        common.write_text(path=path, text=data["source"])
        extra, new = _invented(bp=data["bp"]), shape.of_blueprint(bp=data["bp"], home=env.home)
        words = [w for n in sorted(data["values"]) for w in ("--var", f"{n}={data['values'][n]}")]
        planned = new
    else:
        build.checked_source(path=path, literal_paths=True, text=text)
        planned = now
    number = 1
    while os.path.exists(os.path.join(env.root, "kernel", "procs", f"check-{number}")):
        number += 1
    name = f"check-{number}"
    root = build.start_kernel(env=env, name=name, cwd=record["work"])
    try:
        for node in planned:      # the check tree must not be able to spend
            env.limit_calls(who=build.node_root(out_root=root, path=node), most=0)
        if extra:      # an invented letter would be sent: it is already a difference, so build the tree without it
            seen_shape = new
        else:
            r = build.aos_blueprint_run(env=env, words=["build", path, root, *words], timeout=300)
            if r.returncode:
                raise common.Failed(f"the text read back does not build (exit {r.returncode}):\n{(r.stdout + r.stderr).strip()}")
            seen, why = exam.read_shape(env=env, root=root)
            if seen is None:
                raise common.Failed(f"the check tree cannot be read: {why}")
            seen_shape = seen[0]
        differences = shape.compare(now, seen_shape) + extra
    finally:
        if not extra:
            env.run(argv=[os.path.join(env.tool, "aos-blueprint"), "destroy", path, root, *words], timeout=300)
        env.run(argv=["aos", "req", env.root, "kernel", "rm", "--kill", name], timeout=60)
    if differences:
        print("\n".join(differences))
        print(f"not the same: {len(differences)} differences; {len(gaps)} gaps")
        return 1
    print(f"same shape: {len(now)} nodes; {len(gaps)} gaps")
    return 0
