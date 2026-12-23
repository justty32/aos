# build.py: `tree build`: gets a blueprint from the text, builds the tree under a kernel of its own, examines and records the run.
import json
import os
import re
import shutil
import sys
import time

sys.dont_write_bytecode = True
import callrow  # noqa: E402
import common  # noqa: E402
import exam  # noqa: E402
import guard  # noqa: E402
import names  # noqa: E402
import scratchenv  # noqa: E402
import shape  # noqa: E402
import translate  # noqa: E402

SHIPPED = {"by": "worker", "model": "luna", "cap": 40, "seconds": 900}
CHECKS = ["shape as read back", "shape = control", "decl-check kernel", "decl-check agent", "letters arrived and answered"]


def find_text(*, word):
    """TEXT -> the path: a name in texts/ (.md, then .py) or a path."""
    for path in (os.path.join(common.HERE, "texts", word + ".md"), os.path.join(common.HERE, "texts", word + ".py"), word):
        if os.path.isfile(path):
            return os.path.realpath(path)
    raise common.BadUse(f"no such text: {word}")


def use_tool(*, folder):
    """Make the blueprint tool's modules of `folder` importable."""
    if folder not in sys.path:
        sys.path.insert(0, folder)


def load_blueprint(*, path, values, env):
    """Load with the tool's own loader, giving exactly the vars the file reads -> Blueprint."""
    use_tool(folder=env.tool)
    import aos_blueprint
    wanted = guard.vars_read(source=common.read_text(path=path))
    bp, why = aos_blueprint.load(path, {n: values[n] for n in wanted})
    if why:
        raise common.Refused(f"not a blueprint: {why}")
    return bp


def checked_source(*, path, literal_paths, text):
    source = common.read_text(path=path)
    problems = guard.check_source(source=source, literal_paths=literal_paths, text=text)
    if problems:
        raise common.Refused(f"{os.path.basename(path)} is not loaded: " + "; ".join(problems))
    return source


def control_of(*, text_path):
    """-> control/<first word of the text's name>.py when there is one, else None."""
    stem = os.path.splitext(os.path.basename(text_path))[0].split("-")[0]
    path = os.path.join(common.HERE, "control", stem + ".py")
    return path if os.path.isfile(path) else None


def _names_of(*, options, text_path, wanted):
    path = options["names"] or os.path.join(os.path.dirname(text_path), "names.json")
    if not wanted and not os.path.exists(path):
        return path, {}
    table = names.load(path=path)
    names.check_known(names=table, wanted=wanted)
    return path, table


def build(*, word, options):
    """-> exit code. options: names, by, model, fake, cap, seconds, fresh, no_wait."""
    text_path = find_text(word=word)
    if not text_path.endswith(".py") and options["by"] != "worker":
        if not os.access(options["by"], os.X_OK):
            raise common.BadUse(f"--by {options['by']}: not a program that can be run")
        options = dict(options, by=os.path.abspath(options["by"]))
    translated = not text_path.endswith(".py")
    run_id, folder = common.new_run()
    job = {"run": run_id, "folder": folder, "text_path": text_path, "text_name": os.path.basename(text_path),
           "text": common.read_text(path=text_path), "job": os.path.splitext(os.path.basename(text_path))[0],
           "options": options, "translated": translated, "by": options["by"] if translated else "program",
           "model": "fake" if options["fake"] else options["model"], "at": callrow.now(), "started": time.monotonic(),
           "calls": []}
    job["deadline"] = job["started"] + options["seconds"]
    shutil.copyfile(text_path, os.path.join(folder, job["text_name"]))
    try:
        return _translated(job=job) if translated else _plain(job=job)
    except (common.Refused, common.Failed) as e:
        _stopped_row(job=job, error=e)
        raise


def _no_cap(*, job):
    if job["options"]["cap"] == 0:
        raise common.Refused("the cap is 0 model calls: nothing is started")


def _plain(*, job):
    """A .py text is the blueprint itself."""
    source = checked_source(path=job["text_path"], literal_paths=True, text=job["text"])
    control, wanted = _control(job=job)
    wanted = sorted(set(wanted) | set(guard.vars_read(source=source)))
    names_path, table = _names_of(options=job["options"], text_path=job["text_path"], wanted=wanted)
    _no_cap(job=job)
    env = scratchenv.up()
    out, work = _out_kernel(env=env, fresh=job["options"]["fresh"])
    values, models = names.values(names=table, wanted=wanted, work=work, env=env, fake=job["options"]["fake"],
                                  make_src=source_maker(env=env))
    shutil.copyfile(job["text_path"], os.path.join(job["folder"], "tree.py"))
    bp = load_blueprint(path=os.path.join(job["folder"], "tree.py"), values=values, env=env)
    data = {"bp": bp, "values": values, "models": models, "source": source, "assumed": [], "unused": [], "answer": None,
            "origins": guard.origins_of(source=source)}
    return _build_in(env=env, job=job, data=data, control=control, names_path=names_path, table=table, out=out, work=work)


def _control(*, job):
    """-> (the control blueprint's path or None, the vars it reads)."""
    control = control_of(text_path=job["text_path"])
    if not control:
        return None, []
    source = checked_source(path=control, literal_paths=True, text=common.read_text(path=control))
    return control, guard.vars_read(source=source)


def _translated(*, job):
    """A prose text goes through the translator first."""
    control, wanted = _control(job=job)
    names_path = job["options"]["names"] or os.path.join(os.path.dirname(job["text_path"]), "names.json")
    table = names.load(path=names_path)
    names.check_known(names=table, wanted=wanted)
    _no_cap(job=job)
    budget = job["options"]["cap"] // 2
    if job["by"] == "worker" and budget < 1:
        raise common.Refused(f"a cap of {job['options']['cap']} leaves the translator no model call (it gets at most half)")
    env = scratchenv.up()
    out, work = _out_kernel(env=env, fresh=job["options"]["fresh"])
    data = translate.translate(env=env, job=dict(      # its "calls" is the job's own list
        job, work=work, budget=budget, table=table, names_path=names_path, fake=job["options"]["fake"],
        make_src=source_maker(env=env), load=load_blueprint))
    if control:
        more, _ = names.values(names=table, wanted=set(wanted) - set(data["values"]), work=work, env=env,
                               fake=job["options"]["fake"], make_src=source_maker(env=env))
        data["values"] = dict(data["values"], **more)
    common.write_text(path=os.path.join(job["folder"], "tree.py"), text=data["source"])
    common.write_json(path=os.path.join(job["folder"], "answer.json"), value=data["answer"])
    return _build_in(env=env, job=job, data=data, control=control, names_path=names_path, table=table, out=out, work=work)


def kernels(*, env):
    listed = env.req(words=[env.root, "kernel", "ls", "-j"])
    return {o["id"]: o for o in (json.loads(x) for x in listed.splitlines())}


def _out_kernel(*, env, fresh):
    """-> (name of the kernel to build under: the last one, or a new one; the job's work folder, made)."""
    have = sorted(int(k[4:]) for k in kernels(env=env) if k.startswith("out-") and k[4:].isdigit())
    number = have[-1] if have and not fresh else (have[-1] + 1 if have else 1)
    work = os.path.join(env.dir, "work", f"out-{number}")
    os.makedirs(work, exist_ok=True)
    return f"out-{number}", work


def start_kernel(*, env, name, cwd):
    """Start an empty kernel under the scratch root when it is not there -> its root."""
    root = os.path.join(env.root, "kernel", "procs", name)
    if name not in kernels(env=env):
        env.req(words=[env.root, "kernel", "exec", "--name", name, "--cwd", cwd, env.home + "/src/kernel"])
        env.wait_answers(words=[root, "kernel", "ls", "-j"])
    return root


def source_maker(*, env):
    """-> make_src(name, base, llm) for names.values, using the blueprint tool's own src builder."""
    use_tool(folder=env.tool)
    import aos_blueprint
    import aos_blueprint_src
    folder = os.path.join(env.dir, "src-own")
    os.makedirs(folder, exist_ok=True)

    def make_src(*, name, base, llm):
        made = aos_blueprint.src(name, base, llm=llm)
        status, diff = aos_blueprint_src.make(made, env.home, folder)
        if status == aos_blueprint_src.DIFFERS:
            raise common.Failed(f"the source folder {name} is there and differs: {'; '.join(diff)}")
        return aos_blueprint_src.dest_of(made, folder)

    return make_src


def node_root(*, out_root, path):
    """notes/clerk under a kernel's root -> its root folder."""
    return os.path.join(out_root, *[w for part in path.split("/") for w in ("kernel", "procs", part)])


def _cap_models(*, env, out_root, built, models, cap):
    """A limits row in the llm kernel for each model node; they share the cap."""
    nodes = [p for p, v in built.items() if v["target"] in models]
    if not nodes:
        return
    if cap < len(nodes):
        raise common.Refused(f"{max(cap, 0)} model calls are left, less than one for each of the {len(nodes)} model nodes")
    for i, path in enumerate(nodes):
        share = cap // len(nodes) + (1 if i < cap % len(nodes) else 0)
        env.limit_calls(who=node_root(out_root=out_root, path=path), most=share)


def aos_blueprint_run(*, env, words, timeout):
    """Run the env's own aos-blueprint -> CompletedProcess."""
    return env.run(argv=[os.path.join(env.tool, "aos-blueprint"), *words], timeout=timeout)


def short_lines(*, output, out_root):
    """What `aos-blueprint build` printed, as one short line per node and letter; differs, errors and anything else
    stay whole. ext calls are only in build.log."""
    def path(root):
        return root[len(out_root):].replace("/kernel/procs/", "/").strip("/")

    out = []
    for line in output.splitlines():
        if m := re.match(r"(done|there) aos req (\S+) kernel exec --name (\S+) ", line):
            node = "/".join(x for x in (path(m.group(2)), m.group(3)) if x)
            out.append(f"{'started' if m.group(1) == 'done' else 'there'} {node}")
        elif m := re.match(r"done aos req (\S+) agent mail send --to (\S+) (?:--topic=.*? )?-- (.*?)(?: <<< \".*)?$", line):
            out.append(f"sent {path(m.group(1))} -> {path(m.group(2))} \"{m.group(3)}\"")
        elif m := re.match(r"done aos req (\S+) agent goal set", line):
            out.append(f"goal set on {path(m.group(1))}")
        elif not re.match(r"(done|there) aos req \S+ (\S+ )*ext (add|rm) ", line):
            out.append(line)
    return out


def _claim(*, job, data, work):
    """claim.json (interface 2), the effective limits, and where each value came from."""
    said = (data["answer"] or {}).get("claim") or {}
    calls, calls_from = guard.limit(stated=said.get("model_calls"), granted=job["options"]["cap"])
    seconds, seconds_from = guard.limit(stated=said.get("seconds"), granted=job["options"]["seconds"])
    worked = said.get("worked") or {"value": "the exam of the run passes", "from": "default"}
    source = {"returns.fits": "default", "touches.write": "default", "limits.model_calls": calls_from,
              "limits.seconds": seconds_from, "exam": "default", "worked": worked["from"]}
    claim = {"takes": {"schema": {"type": "string"}}, "returns": {"fits": ["aos-spec/proc/kernel", "aos-spec/agent"]},
             "touches": {"write": [work]}, "limits": {"model_calls": calls, "seconds": seconds}, "exam": CHECKS,
             "worked": worked["value"], "from": source}
    common.write_json(path=os.path.join(job["folder"], "claim.json"), value=claim)
    return claim


def _translator_total(*, job):
    """The translator calls together -> {model_calls, tokens_in, tokens_out, partial}; None where one is unknown."""
    out = {"partial": any(c["partial"] for c in job["calls"])}
    for key in ("model_calls", "tokens_in", "tokens_out"):
        values = [c[key] for c in job["calls"]]
        out[key] = None if None in values else sum(values)
    return out


def _build_in(*, env, job, data, control, names_path, table, out, work):
    options, bp, values, models = job["options"], data["bp"], data["values"], data["models"]
    folder, tree_py = job["folder"], os.path.join(job["folder"], "tree.py")
    if table:
        shutil.copyfile(names_path, os.path.join(folder, "names.json"))
    built = shape.of_blueprint(bp=bp, home=env.home)
    common.write_json(path=os.path.join(folder, "shape.json"), value=built)
    common.write_json(path=os.path.join(folder, "origins.json"), value=data["origins"])
    claim = _claim(job=job, data=data, work=work)
    job.update(claim=claim, deadline=job["started"] + claim["limits"]["seconds"])
    out_root = start_kernel(env=env, name=out, cwd=work)
    used = _translator_total(job=job)["model_calls"] or 0
    _cap_models(env=env, out_root=out_root, built=built, models=models, cap=claim["limits"]["model_calls"] - used)
    wanted = guard.vars_read(source=data["source"])
    var_words = [w for n in wanted for w in ("--var", f"{n}={values[n]}")]
    model_roots = [node_root(out_root=out_root, path=p) for p, v in built.items() if v["target"] in models]
    before = {root: len(env.ledger(who=root)) for root in model_roots}      # a rebuild: earlier calls are not this run's
    r = aos_blueprint_run(env=env, words=["build", tree_py, out_root, *var_words], timeout=300)
    job["built"] = True
    common.write_text(path=os.path.join(folder, "build.log"), text=r.stdout + r.stderr)
    for line in short_lines(output=r.stdout + r.stderr, out_root=out_root):
        print(line)
    translated = None
    if job["translated"]:
        translated = dict(_translator_total(job=job), by=translate.by_name(by=job["by"]), assumed=data["assumed"])
    record = {"run": job["run"], "folder": folder, "out": out, "out_root": out_root, "work": work,
              "text_name": job["text_name"], "names_path": os.path.join(folder, "names.json") if table else None,
              "built_at": time.strftime("%H:%M"), "by": translate.by_name(by=job["by"]) if job["translated"] else "program",
              "model": job["model"], "fake": options["fake"], "cap": options["cap"], "seconds": options["seconds"],
              "values": values, "models": models, "translated": translated, "settings": _not_shipped(job=job)}
    common.write_json(path=common.CURRENT, value=record)
    results, busy = [("FAIL", "build", f"aos-blueprint build exit {r.returncode}")], []
    if r.returncode == 0:
        results, busy = exam.run(env=env, record=record, bp=bp, built=built, job=dict(job, control=control))
    lines = [f"{word:8} {what}{' ' if why.startswith('(') else ': ' if why else ''}{why}" for word, what, why in results]
    print("exam:\n  " + "\n  ".join(lines))
    common.write_text(path=os.path.join(folder, "status"), text="\n".join(lines) + "\n")
    _run_row(env=env, record=record, job=job, data=data, built=built, results=results, lines=lines,
             outcome="done" if r.returncode == 0 else "failed", before=before, busy=busy)
    return 1 if any(word == "FAIL" for word, _, _ in results) else 0


def _not_shipped(*, job):
    options = job["options"]
    out = [f"{k}={options[k]}" for k in ("cap", "seconds") if options[k] != SHIPPED[k]]
    if job["translated"] and options["by"] != SHIPPED["by"]:
        out.append(f"by={os.path.basename(options['by'])}")
    if options["model"] != SHIPPED["model"]:
        out.append(f"model={options['model']}")
    return out + (["fake models"] if options["fake"] else []) + (["own names file"] if options["names"] else [])


def _sum(*parts):
    """None (unknown) when any part is unknown."""
    return None if None in parts else sum(parts)


def _run_row(*, env, record, job, data, built, results, lines, outcome, before, busy):
    """The row of the whole run: its spending includes the translator calls and the team."""
    by_node = {}
    for path in built:
        root = node_root(out_root=record["out_root"], path=path)
        if root in before:
            by_node[path] = env.spent(roots=[root], before=before)
    translator = _translator_total(job=job)
    spent = {k: _sum(translator[k], *[n[k] for n in by_node.values()]) for k in ("model_calls", "tokens_in", "tokens_out")}
    low = ["tokens_in", "tokens_out"] if translator["partial"] or any(n["partial"] for n in by_node.values()) else []
    if busy:      # still working: more calls may follow
        low = ["model_calls", "tokens_in", "tokens_out"]
    if job["options"]["no_wait"]:
        low = ["model_calls", "tokens_in", "tokens_out", "seconds"]
    extra = {"job": job["job"], "exam": {"passed": not any(w == "FAIL" for w, _, _ in results), "checks": lines},
             "unused": data["unused"], "claim_from": job["claim"]["from"],
             "spent_by_node": {p: {k: v for k, v in n.items() if k != "partial"} for p, n in by_node.items()}}
    if not job["translated"] or job["by"] == "worker":
        extra["model"] = job["model"]
    if low:
        extra["at_least"] = low
    source = data["source"]
    callrow.write_row(path=common.CALLS, id=job["run"], parent=None,
                      by=translate.by_name(by=job["by"]) if job["translated"] else "program@1", at=job["at"],
                      input=[(job["text_name"], job["text"])], output=[("tree.py", source)], outcome=outcome,
                      assumed=data["assumed"], refused=None, touched=list(built) if outcome == "done" else None,
                      origins=data["origins"], gaps=[],
                      spent=dict(spent, seconds=round(time.monotonic() - job["started"], 1), asks=0), extra=extra)


def _stopped_row(*, job, error):
    """The row of a run that was refused, stopped or broke before its exam: nothing is known of what it touched."""
    outcome = "refused" if isinstance(error, common.Refused) else "stopped" if isinstance(error, common.Stopped) else "failed"
    common.write_text(path=os.path.join(job["folder"], "status"), text=f"{outcome}: {error}\n")
    spent = _translator_total(job=job)
    if job.get("built"):      # the team may have spent something that was not added up
        spent = dict.fromkeys(spent)
    extra = {"job": job["job"]}
    if not job["translated"] or job["by"] == "worker":
        extra["model"] = job["model"]
    callrow.write_row(path=common.CALLS, id=job["run"], parent=None,
                      by=translate.by_name(by=job["by"]) if job["translated"] else "program@1", at=job["at"],
                      input=[(job["text_name"], job["text"])], output=[], outcome=outcome, assumed=[],
                      refused=error.missing if outcome == "refused" else None, touched=[] if outcome == "refused" else None,
                      origins=[], gaps=[] if outcome == "refused" else [str(error)[:300]],
                      spent={"model_calls": spent["model_calls"], "tokens_in": spent["tokens_in"],
                             "tokens_out": spent["tokens_out"], "seconds": round(time.monotonic() - job["started"], 1),
                             "asks": 0}, extra=extra)
