# The runner of csv-trial: runs the cases through the worker agent, keeps the better worker.toml.
import argparse, datetime, hashlib, json, os, queue, shutil, signal, sys, textwrap, threading, time, tomllib
from collections import deque
from pathlib import Path

import check_rows, table

HERE = Path(__file__).resolve().parent
KEYS = {"source": str, "model": str, "tools": list, "task": str}


def parse(argv):
    p = argparse.ArgumentParser(prog="csv-trial", description="Run the CSV cases N times through the worker agent "
                                "of worker.toml; show passes and cost, and before/after against the kept version.")
    p.add_argument("command", nargs="?", choices=["run", "restore", "show"], default="run",
                   help="run (default); restore: copy the kept worker.toml back; show: print the last result again")
    p.add_argument("--worker", type=Path, default=HERE / "worker.toml", help="the worker file (default: %(default)s)")
    p.add_argument("--cases", type=Path, default=HERE / "cases", help="folder of <name>/in.csv + want.csv")
    p.add_argument("--runs", type=int, default=3, help="runs per case (%(default)s)")
    p.add_argument("--jobs", type=int, default=3, help="calls at once (%(default)s)")
    p.add_argument("--deadline", type=float, default=120, help="seconds per call (%(default)s)")
    p.add_argument("--max-model-calls", type=int, default=12, help="model calls per agent call (%(default)s)")
    p.add_argument("--max-total-calls", type=int, default=100,
                   help="start no new call once this many model calls were sent (%(default)s)")
    p.add_argument("--unseen", action="append", metavar="NAME",
                   help="case whose wrong rows are not printed; may repeat (default: unseen)")
    p.add_argument("--results", type=Path, help="default: $CSV_TRIAL_RESULTS or ~/aos/scratch/csv-trial-1223/results")
    p.add_argument("--fake", action="store_true", help="fake model writing scripted answers, results in <results>/fake")
    a = p.parse_args(argv)
    for name in ("runs", "jobs", "deadline", "max_model_calls", "max_total_calls"):
        if getattr(a, name) <= 0:
            p.error(f"--{name.replace('_', '-')} must be above 0")
    default = os.environ.get("CSV_TRIAL_RESULTS") or "~/aos/scratch/csv-trial-1223/results"
    a.results = Path(a.results or default).expanduser().resolve()
    if a.fake:
        a.results = a.results / "fake"
    a.unseen = a.unseen or ["unseen"]
    return a


def load_worker(*, path, fake):
    text = path.read_text(encoding="utf-8")
    w = tomllib.loads(text)
    for key, kind in KEYS.items():
        if not isinstance(w.get(key), kind):
            raise ValueError(f"{path}: `{key}` must be a {kind.__name__}")
    if set(w) - set(KEYS):
        raise ValueError(f"{path}: unknown keys {sorted(set(w) - set(KEYS))}")
    if fake:
        w["model"] = "fake"
    return w, text


def load_cases(*, folder, unseen):
    """[(name, sha of in+want, unseen)], the unseen ones last."""
    found = []
    for d in sorted(folder.iterdir()):
        if (d / "in.csv").is_file() and (d / "want.csv").is_file():
            data = (d / "in.csv").read_bytes() + b"\0" + (d / "want.csv").read_bytes()
            found.append((d.name, hashlib.sha256(data).hexdigest()[:16], d.name in unseen))
    if not found:
        raise ValueError(f"no cases in {folder}")
    return sorted(found, key=lambda c: c[2])


def fake_task(*, want, right):
    """A task the fake model obeys: write the wanted file, or with its first total one too high."""
    lines = want.read_text(encoding="utf-8").splitlines()
    if not right:
        head, total = lines[1].rsplit(",", 1)
        lines[1] = f"{head},{float(total) + 1:.2f}"
    return "use write_file " + json.dumps({"path": "out.csv", "content": "\n".join(lines) + "\n"})


def new_folder(*, results):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    results.mkdir(parents=True, exist_ok=True)
    for n in range(1, 1000):
        path = results / (stamp if n == 1 else f"{stamp}-{n}")
        try:
            path.mkdir()
            return path
        except FileExistsError:
            pass
    raise OSError(f"cannot make a run folder in {results}")


def progress(*, done, planned, name, run, rec):
    check = rec.get("check") or {}
    verdict = "pass" if check.get("passed") is True else "fail"
    how = "" if rec["outcome"] == "answered" else f" ({rec['outcome']})"
    tokens = table.combine(parts=[table.quantity(value=rec.get(k), exact=rec.get("calls_without_usage") == 0)
                                  for k in ("tokens_in", "tokens_out")], fn=sum)
    print(f"[{done}/{planned}] {name} run {run}: {verdict}{how}, tokens {table.show(tokens)}, "
          f"model calls {table.show([rec.get('model_calls'), rec.get('model_calls') is not None])}, "
          f"{rec['seconds']}s", flush=True)


def run_calls(*, a, worker, cases, folder, tree, caller, results):
    """Fills results {(case, run): record}, round by round, at most a.jobs at once."""
    todo = deque((name, n) for n in range(1, a.runs + 1) for name, _, _ in cases)
    planned, running, sent, box = len(todo), 0, 0, queue.Queue()
    first = cases[0][0]

    def one(name, n):
        try:
            work = folder / "work" / f"{name}-{n}"
            work.mkdir(parents=True)
            shutil.copy(a.cases / name / "in.csv", work / "in.csv")
            want = a.cases / name / "want.csv"
            task = fake_task(want=want, right=name == first) if a.fake else worker["task"]
            rec = caller(tree=tree, source=worker["source"], task=task, folder=work, model=worker["model"],
                         tools=tuple(worker["tools"]), deadline=a.deadline, max_model_calls=a.max_model_calls,
                         check=lambda f: check_rows.check(out=Path(f) / "out.csv", want=want),
                         labels={"case": name, "run": n}, log=folder / "calls.jsonl")
            box.put(((name, n), rec, None))
        except BaseException as e:
            box.put(((name, n), None, e))

    while todo or running:
        while todo and running < a.jobs and sent < a.max_total_calls:
            # daemon: on Ctrl-C the tree goes down without waiting for calls in flight
            threading.Thread(target=one, args=todo.popleft(), daemon=True).start()
            running += 1
        if not running:
            print(f"stopped: {sent} model calls sent (--max-total-calls {a.max_total_calls}); "
                  f"{len(todo)} runs not run", flush=True)
            return
        key, rec, error = box.get()
        running -= 1
        if error:
            raise error
        results[key] = rec
        # a call whose count is unknown counts as its cap
        sent += a.max_model_calls if rec["model_calls"] is None else rec["model_calls"]
        progress(done=len(results), planned=planned, name=key[0], run=key[1], rec=rec)


def judge(*, a, summary, toml_text, folder):
    """The lines after the table; keeps this run when it is the better one."""
    kept = a.results / "kept"
    why = table.unusable(summary)
    if why:
        return [f"not compared, not kept: {why}"]

    def keep():
        kept.mkdir(exist_ok=True)
        for name in ("worker.toml", "summary.json"):
            shutil.copy(folder / name, kept / (name + ".new"))
            os.replace(kept / (name + ".new"), kept / name)

    if not (kept / "summary.json").is_file():
        keep()
        return ["first run: this is now the kept version"]
    old = json.loads((kept / "summary.json").read_text())
    why = table.not_comparable(old=old, new=summary)
    if why:
        return [f"not compared: {why}", f"the old version stays kept (to start over, remove {kept})"]
    lines = table.render_compare(old=old, new=summary, old_toml=(kept / "worker.toml").read_text(), new_toml=toml_text)
    better, reason = table.decide(old=old, new=summary)
    lines.append(reason)
    if table.overlap(old=old, new=summary):
        lines.append("the ranges overlap: this may be luck; more --runs tells more")
    if better:
        keep()
    return lines


def run(*, a, caller, tree_factory):
    worker, toml_text = load_worker(path=a.worker, fake=a.fake)
    cases = load_cases(folder=a.cases.resolve(), unseen=a.unseen)
    if caller is None:
        from agentcall import call_agent as caller
    if tree_factory is None:
        from tree import Tree as tree_factory
    folder = new_folder(results=a.results)
    (folder / "worker.toml").write_text(toml_text, encoding="utf-8")
    print(f"{len(cases)} cases x {a.runs} runs, model {worker['model']}, results in {folder}", flush=True)
    results, interrupted, start = {}, False, None
    try:
        with tree_factory() as tree:
            start = time.monotonic()
            try:
                run_calls(a=a, worker=worker, cases=cases, folder=folder, tree=tree, caller=caller, results=results)
            finally:
                wall = time.monotonic() - start
    except KeyboardInterrupt:
        interrupted = True
        wall = time.monotonic() - start if start else 0.0
        print("interrupted: the tree was taken down, partial results kept", flush=True)
    caps = {"deadline": a.deadline, "max_model_calls": a.max_model_calls, "max_total_calls": a.max_total_calls}
    summary = table.summarize(cases=cases, results=results, runs=a.runs, caps=caps, wall=wall, interrupted=interrupted)
    summary["run"] = folder.name
    (folder / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    verdict = [textwrap.fill(line, table.WIDTH, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)
               if len(line) > table.WIDTH else line
               for line in judge(a=a, summary=summary, toml_text=toml_text, folder=folder)]
    text = "\n".join([table.render(summary), ""] + verdict)
    (folder / "table.txt").write_text(text + "\n", encoding="utf-8")
    (a.results / "last").write_text(folder.name + "\n")
    print("\n" + text)
    return 130 if interrupted else 0


def show(*, a):
    last = a.results / "last"
    if not last.is_file():
        print(f"nothing to show: no run in {a.results}")
        return 1
    print((a.results / last.read_text().strip() / "table.txt").read_text(), end="")
    return 0


def restore(*, a):
    kept = a.results / "kept" / "worker.toml"
    if not kept.is_file():
        print(f"nothing to restore: no kept version in {a.results}")
        return 1
    if a.worker.is_file():
        saved = a.results / "restored"
        saved.mkdir(exist_ok=True)
        copy = saved / f"worker-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.toml"
        shutil.copy(a.worker, copy)
        print(f"saved the present file as {copy}")
    shutil.copy(kept, a.worker)
    print(f"restored the kept version into {a.worker}")
    return 0


def _stop(*_):
    raise KeyboardInterrupt


def run_cli(*, argv, caller=None, tree_factory=None):
    """caller and tree_factory default to agentcall.call_agent and tree.Tree."""
    a = parse(argv)
    signal.signal(signal.SIGTERM, _stop)
    try:
        if a.command == "show":
            return show(a=a)
        if a.command == "restore":
            return restore(a=a)
        return run(a=a, caller=caller, tree_factory=tree_factory)
    except (OSError, ValueError) as e:
        print(f"csv-trial: {e}", file=sys.stderr)
        return 2
