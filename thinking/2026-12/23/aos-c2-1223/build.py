# build.py: `tree build`: checks a text, brings the scratch aos up, builds the tree under a kernel of its own and records the run.
import json
import os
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

SHIPPED = {"by": "worker", "model": "luna", "cap": 40, "seconds": 900}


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


def read_names(*, options, text_path, wanted):
    path = options["names"] or os.path.join(os.path.dirname(text_path), "names.json")
    if not wanted and not os.path.exists(path):
        return path, {}
    table = names.load(path=path)
    names.check_known(names=table, wanted=wanted)
    return path, table


def build(*, word, options):
    """-> exit code. options: names, by, model, fake, cap, seconds, fresh, no_wait."""
    started, at = time.monotonic(), callrow.now()
    text_path = find_text(word=word)
    try:
        return _start(text_path=text_path, options=options, at=at, started=started)
    except (common.Refused, common.Failed) as e:
        _stopped_row(text_path=text_path, options=options, at=at, started=started, error=e)
        raise


def _stopped_row(*, text_path, options, at, started, error):
    """The row of a run that was refused or broke before its exam: nothing is known of what it touched."""
    refused = isinstance(error, common.Refused)
    run_id, folder = common.new_run()
    common.write_text(path=os.path.join(folder, "status"), text=f"{'refused' if refused else 'failed'}: {error}\n")
    none = 0 if refused else None
    callrow.write_row(path=common.CALLS, id=run_id, parent=None, by="program@1", at=at,
                      input=[(os.path.basename(text_path), common.read_text(path=text_path))], output=[],
                      outcome="refused" if refused else "failed", assumed=[], refused=[str(error)] if refused else None,
                      touched=[] if refused else None, origins=[], gaps=[] if refused else [str(error)[:300]],
                      spent={"model_calls": none, "tokens_in": none, "tokens_out": none,
                             "seconds": round(time.monotonic() - started, 1), "asks": 0},
                      extra={"job": _job_name(text_path=text_path), "model": "fake" if options["fake"] else options["model"]})


def _job_name(*, text_path):
    return os.path.splitext(os.path.basename(text_path))[0]


def _start(*, text_path, options, at, started):
    if not text_path.endswith(".py"):
        raise common.Refused("a translator for prose texts is not there yet (step 2): give a .py blueprint")
    text = common.read_text(path=text_path)
    source = checked_source(path=text_path, literal_paths=True, text=text)
    wanted = guard.vars_read(source=source)
    control = control_of(text_path=text_path)
    if control:
        control_source = checked_source(path=control, literal_paths=True, text=common.read_text(path=control))
        wanted = sorted(set(wanted) | set(guard.vars_read(source=control_source)))
    names_path, table = read_names(options=options, text_path=text_path, wanted=wanted)
    if options["cap"] == 0:
        raise common.Refused("the cap is 0 model calls: nothing is started")
    env = scratchenv.up()
    job = {"text_path": text_path, "names_path": names_path, "table": table, "wanted": wanted,
           "control": control, "options": options, "at": at, "started": started, "deadline": started + options["seconds"]}
    return _build_in(env=env, job=job)


def _kernels(*, env):
    listed = env.req(words=[env.root, "kernel", "ls", "-j"])
    return {o["id"]: o for o in (json.loads(x) for x in listed.splitlines())}


def _out_kernel(*, env, fresh):
    """-> the name of the kernel to build under: the last one, or a new empty one."""
    have = sorted(int(k[4:]) for k in _kernels(env=env) if k.startswith("out-") and k[4:].isdigit())
    if have and not fresh:
        return f"out-{have[-1]}"
    return f"out-{have[-1] + 1 if have else 1}"


def start_kernel(*, env, name, cwd):
    """Start an empty kernel under the scratch root when it is not there -> its root."""
    root = os.path.join(env.root, "kernel", "procs", name)
    if name not in _kernels(env=env):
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
        raise common.Refused(f"the cap of {cap} model calls is less than one for each of the {len(nodes)} model nodes")
    for i, path in enumerate(nodes):
        share = cap // len(nodes) + (1 if i < cap % len(nodes) else 0)
        env.limit_calls(who=node_root(out_root=out_root, path=path), most=share)


def aos_blueprint_run(*, env, words, timeout):
    """Run the env's own aos-blueprint -> CompletedProcess."""
    return env.run(argv=[os.path.join(env.tool, "aos-blueprint"), *words], timeout=timeout)


def _build_in(*, env, job):
    options = job["options"]
    out = _out_kernel(env=env, fresh=options["fresh"])
    work = os.path.join(env.dir, "work", out)
    os.makedirs(work, exist_ok=True)
    values, models = names.values(names=job["table"], wanted=job["wanted"], work=work, env=env, fake=options["fake"],
                                  make_src=source_maker(env=env))
    run_id, folder = common.new_run()
    text_name = os.path.basename(job["text_path"])
    text = common.read_text(path=job["text_path"])
    shutil.copyfile(job["text_path"], os.path.join(folder, text_name))
    shutil.copyfile(job["text_path"], os.path.join(folder, "tree.py"))
    if job["table"]:
        shutil.copyfile(job["names_path"], os.path.join(folder, "names.json"))
    tree_py = os.path.join(folder, "tree.py")
    bp = load_blueprint(path=tree_py, values=values, env=env)
    built = shape.of_blueprint(bp=bp, home=env.home)
    origins = guard.origins_of(source=text)
    common.write_json(path=os.path.join(folder, "shape.json"), value=built)
    common.write_json(path=os.path.join(folder, "origins.json"), value=origins)
    out_root = start_kernel(env=env, name=out, cwd=work)
    _cap_models(env=env, out_root=out_root, built=built, models=models, cap=options["cap"])
    wanted = guard.vars_read(source=text)
    var_words = [w for n in wanted for w in ("--var", f"{n}={values[n]}")]
    model_roots = [node_root(out_root=out_root, path=p) for p, v in built.items() if v["target"] in models]
    before = {root: len(env.ledger(who=root)) for root in model_roots}      # a rebuild: earlier calls are not this run's
    r = aos_blueprint_run(env=env, words=["build", tree_py, out_root, *var_words], timeout=300)
    print(r.stdout + r.stderr, end="")
    record = {"run": run_id, "folder": folder, "out": out, "out_root": out_root, "work": work, "text_name": text_name,
              "built_at": time.strftime("%H:%M"), "by": "program", "model": options["model"], "fake": options["fake"],
              "cap": options["cap"], "seconds": options["seconds"], "values": values, "models": models,
              "settings": _not_shipped(options=options)}
    common.write_json(path=common.CURRENT, value=record)
    results = [("FAIL", "build", f"aos-blueprint build exit {r.returncode}")]
    if r.returncode == 0:
        results = exam.run(env=env, record=record, bp=bp, built=built, job=job)
    lines = [f"{word:8} {what}: {why}" if why else f"{word:8} {what}" for word, what, why in results]
    print("exam:\n  " + "\n  ".join(lines))
    common.write_text(path=os.path.join(folder, "status"), text="\n".join(lines) + "\n")
    _run_row(env=env, record=record, job=job, built=built, origins=origins, results=results, lines=lines,
             outcome="done" if r.returncode == 0 else "failed", before=before)
    return 1 if any(word == "FAIL" for word, _, _ in results) else 0


def _not_shipped(*, options):
    out = [f"{k}={options[k]}" for k in ("cap", "seconds", "model") if options[k] != SHIPPED[k]]
    return out + (["fake models"] if options["fake"] else []) + (["own names file"] if options["names"] else [])


def spending(*, env, roots, before):
    """-> (model calls, tokens in, tokens out) of the procs at roots, from the llm ledger, leaving out the first
    before[root] calls; tokens None when unknown."""
    rows = [x for root in roots for x in env.ledger(who=root)[before.get(root, 0):]]
    used = [x for x in rows if x.get("in") is not None and x.get("out") is not None]
    if rows and len(used) < len(rows):
        return len(rows), None, None
    return len(rows), sum(x["in"] for x in used), sum(x["out"] for x in used)


def _run_row(*, env, record, job, built, origins, results, lines, outcome, before):
    calls, tokens_in, tokens_out = spending(env=env, roots=list(before), before=before)
    extra = {"job": _job_name(text_path=job["text_path"]), "model": "fake" if record["fake"] else record["model"],
             "exam": {"passed": not any(w == "FAIL" for w, _, _ in results), "checks": lines}}
    if job["options"]["no_wait"]:
        extra["at_least"] = ["model_calls", "tokens_in", "tokens_out", "seconds"]
    text = common.read_text(path=job["text_path"])
    callrow.write_row(path=common.CALLS, id=record["run"], parent=None, by="program@1", at=job["at"],
                      input=[(record["text_name"], text)], output=[("tree.py", text)], outcome=outcome, assumed=[],
                      refused=None, touched=list(built) if outcome == "done" else None, origins=origins, gaps=[],
                      spent={"model_calls": calls, "tokens_in": tokens_in, "tokens_out": tokens_out,
                             "seconds": round(time.monotonic() - job["started"], 1), "asks": 0}, extra=extra)
