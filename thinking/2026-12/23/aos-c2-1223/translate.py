# translate.py: turns a prose text into a blueprint by the worker agent or a program, checks what came back, records each call.
import json
import os
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import agentcall  # noqa: E402
import callrow  # noqa: E402
import common  # noqa: E402
import guard  # noqa: E402
import names  # noqa: E402
import shape  # noqa: E402

TRIES = 3      # the worker: one, and up to two repair rounds
FILES = ("tree.py", "answer.json")


def next_id(*, run):
    return f"{run}.{len([r for r in callrow.rows(path=common.CALLS) if r['parent'] == run]) + 1}"


def by_name(*, by):
    return "worker@1" if by == "worker" else f"{os.path.basename(by)}@1"


def prompt(*, env, text, table, problems):
    template = common.read_text(path=os.path.join(common.HERE, "translators", "worker.md")).split("\n", 1)[1]
    numbered = "\n".join(f"{n}| {line}" for n, line in enumerate(text.splitlines(), 1))
    lines = [f"{word} | var('{name}') | {names.describe(spec=spec, home=env.home)}" for name, (word, spec) in table.items()]
    return template.format(text=numbered, names="\n".join(lines), problems=problems)


def canned_lines(*, attempt):
    """For the fake model only: `use write_file {...}` lines from the folder C2_CANNED[/<attempt>], which fake-llm obeys."""
    folder = os.environ.get("C2_CANNED", "")
    if not folder:
        return ""
    if os.path.isdir(os.path.join(folder, str(attempt))):
        folder = os.path.join(folder, str(attempt))
    out = ""
    for name in FILES:
        path = os.path.join(folder, name)
        if os.path.exists(path):
            out += "\nuse write_file " + json.dumps({"path": name, "content": common.read_text(path=path)})
    return out


def answer_problems(data):
    """-> problems with the form of answer.json."""
    if not isinstance(data, dict):
        return ["answer.json is not an object"]
    refused = data.get("refused")
    if refused is not None:
        ok = isinstance(refused, list) and refused and all(isinstance(x, str) and x.strip() for x in refused)
        return [] if ok else ["answer.json: refused is null or a list of sentences"]
    out = []
    for key, fields in (("assumed", None), ("origins", ("thing", "lines")), ("unused", ("lines", "why"))):
        items = data.get(key)
        good = isinstance(items, list) and all(
            isinstance(x, str) if fields is None else isinstance(x, dict) and all(isinstance(x.get(f), str) for f in fields)
            for x in items)
        if not good:
            out.append(f"answer.json: {key} is missing or has the wrong form")
    claim = data.get("claim")
    worked = claim.get("worked") if isinstance(claim, dict) else None
    if not isinstance(worked, dict) or not isinstance(worked.get("value"), str) or not worked.get("value", "").strip() \
            or worked.get("from") not in ("text", "default", "assumed"):
        out.append('answer.json: claim.worked needs "value" and "from" (text or assumed)')
    for key in ("model_calls", "seconds"):
        value = claim.get(key) if isinstance(claim, dict) else None
        if value is not None and (type(value) is not int or value < 0):
            out.append(f"answer.json: claim.{key} is a whole number or null")
    return out


def judge(*, env, folder, job):
    """The checks of what a translator wrote in folder -> (problems, data). data: answer, source, values, models, bp,
    origins, assumed, unused, refused. job: text, table, work, fake, make_src, load."""
    data = {"answer": None, "refused": None, "origins": [], "assumed": None, "unused": []}
    try:
        answer = common.read_json(path=os.path.join(folder, "answer.json"))
    except (OSError, ValueError) as e:
        return [f"answer.json cannot be read: {type(e).__name__}"], data
    problems = answer_problems(answer)
    if problems:
        return problems, data
    data["answer"] = answer
    if answer.get("refused"):
        data["refused"] = answer["refused"]
        return [], data
    data.update(origins=answer["origins"], assumed=list(answer["assumed"]), unused=answer["unused"])
    path = os.path.join(folder, "tree.py")
    if not os.path.isfile(path):
        return ["tree.py was not written"], data
    source = common.read_text(path=path)
    problems = guard.check_source(source=source, literal_paths=False, text=job["text"])
    if problems:
        return [f"tree.py {x}" for x in problems], data
    try:
        values, models = names.values(names=job["table"], wanted=guard.vars_read(source=source), work=job["work"], env=env,
                                      fake=job["fake"], make_src=job["make_src"])
    except common.Refused as e:      # an unknown name: the harness's own refusal, as final as the worker's
        data["refused"] = e.missing
        return [], data
    try:
        bp = job["load"](path=path, values=values, env=env)
    except common.Refused as e:
        return e.missing, data
    silent = guard.empty_letters(bp=bp)
    if silent:
        data["refused"] = silent
        return [], data
    kinds = {name: set(spec) for name, (_, spec) in job["table"].items()}
    problems = guard.loaded_problems(
        bp=bp, text=job["text"], targets={v for n, v in values.items() if kinds[n] & {"source", "base"}},
        folders={v for n, v in values.items() if kinds[n] & {"folder", "copy"}})
    built = shape.of_blueprint(bp=bp, home=env.home)
    named = [o["thing"] for o in data["origins"]]
    problems += [f"{p}: no origin (which lines of the text made it)" for p in built if p not in named]
    problems += [f"origin of {x}: the blueprint has no such proc" for x in named if x not in built]
    problems += guard.coverage_problems(text=job["text"], origins=data["origins"], unused=data["unused"])
    data["assumed"] += [f"the name {p.split('/')[-1]} does not stand in the text" for p in built
                        if p.split("/")[-1] not in job["text"]]
    data.update(source=source, values=values, models=models, bp=bp)
    return problems, data


def _run_program(*, env, program, folder, seconds):
    """-> the same keys call_agent gives; what a program spent on models is not known."""
    unknown = {"model_calls": None, "tokens_in": None, "tokens_out": None, "partial": False}
    try:
        r = subprocess.run([program], cwd=folder, env=env.environ, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors="replace", timeout=seconds)
    except subprocess.TimeoutExpired:
        return dict(unknown, outcome="stopped", why="the deadline passed")
    except OSError as e:
        return dict(unknown, outcome="failed", why=str(e))
    if r.returncode:
        return dict(unknown, outcome="failed", why=f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}")
    return dict(unknown, outcome="done", why="")


def _record_call(*, job, at, began, folder, got, data, problems):
    """The call row of one translator call."""
    outcome = "refused" if data["refused"] else got["outcome"]
    outputs = [(n, common.read_text(path=os.path.join(folder, n))) for n in FILES if os.path.isfile(os.path.join(folder, n))]
    extra = {"job": job["job"], "exam": None if outcome != "done" else {"passed": not problems, "checks": problems},
             "unused": data["unused"]}
    if job["by"] == "worker":
        extra["model"] = job["model"]
    if got["partial"]:
        extra["at_least"] = ["tokens_in", "tokens_out"]
    origins = [o for o in data["origins"] if isinstance(o, dict) and "thing" in o and "lines" in o]
    callrow.write_row(path=common.CALLS, id=next_id(run=job["run"]), parent=job["run"], by=by_name(by=job["by"]), at=at,
                      input=[(job["text_name"], job["text"]), ("names.json", common.read_text(path=job["names_path"]))],
                      output=outputs, outcome=outcome, assumed=data["assumed"], refused=data["refused"],
                      touched=[n for n, _ in outputs], origins=origins, gaps=[],
                      spent={"model_calls": got["model_calls"], "tokens_in": got["tokens_in"], "tokens_out": got["tokens_out"],
                             "seconds": round(time.monotonic() - began, 1), "asks": 0}, extra=extra)


def translate(*, env, job):
    """-> data of judge() for the first good try. job also: run, folder, job, by, model, budget (model calls), deadline,
    text_name, names_path. Every call is appended to job["calls"] and recorded."""
    problems, last = [], ""
    for attempt in range(1, (TRIES if job["by"] == "worker" else 1) + 1):
        at, began = callrow.now(), time.monotonic()
        folder = os.path.join(job["folder"], f"translate-{next_id(run=job['run'])}")
        os.makedirs(folder)
        common.write_text(path=os.path.join(folder, "text"), text=job["text"])
        shutil.copyfile(job["names_path"], os.path.join(folder, "names.json"))
        seconds = job["deadline"] - began
        budget = job["budget"] - sum(c["model_calls"] or 0 for c in job["calls"])
        if seconds <= 0 or (job["by"] == "worker" and budget < 1):
            raise common.Stopped("no time or no model call left for translating; " + "; ".join(problems))
        if job["by"] == "worker":
            task = prompt(env=env, text=job["text"], table=job["table"], problems=last)
            if job["model"] == "fake":
                task += canned_lines(attempt=attempt)
            got = agentcall.call_agent(env=env, task=task, folder=folder, model=job["model"], seconds=seconds, max_calls=budget)
        else:
            got = _run_program(env=env, program=job["by"], folder=folder, seconds=seconds)
        job["calls"].append(got)
        problems, data = judge(env=env, folder=folder, job=job)
        if got["outcome"] != "done":
            problems = [f"the translator {got['outcome']}: {got['why']}"] + problems
        _record_call(job=job, at=at, began=began, folder=folder, got=got, data=data, problems=problems)
        if data["refused"]:
            raise common.Refused(data["refused"])
        if not problems:
            return data
        if got["outcome"] == "stopped":
            raise common.Stopped("; ".join(problems))
        files = "".join(f"\n--- {n} as it was ---\n{common.read_text(path=os.path.join(folder, n))}" for n in FILES
                        if os.path.isfile(os.path.join(folder, n)))
        last = "\nYOUR LAST TRY HAD PROBLEMS\n" + "\n".join(f"- {x}" for x in problems) + files
    raise common.Failed("the translation still has problems, nothing is built:\n" + "\n".join(problems))
