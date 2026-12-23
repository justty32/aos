# The runner of csv-decider: runs the cases, asks the decider what to do, and lets the trust keeper adopt.
import argparse, contextlib, datetime, hashlib, json, queue, shutil, signal, sys, threading, time, tomllib
from collections import deque
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "csv-trial-1223"
if str(OLD) not in sys.path:
    sys.path.append(str(OLD))      # after HERE, so this trial.py wins

import check_rows, table                       # noqa: E402
import decide, readings, trust                 # noqa: E402
import commands                                # noqa: E402
from judge import Gate, KEYS, default_results, judge, waiting_line  # noqa: E402
DEFAULTS = {"runs": 3, "deadline": 120, "max_model_calls": 12, "max_total_calls": 100}
PASS_ON = ("grant", "refuse", "bad", "trust")


def parse(argv):
    p = argparse.ArgumentParser(prog="csv-decider", description="Run the CSV cases through the worker agent of "
                                "worker.toml. A decider program judges; adopting a change costs the worker trust.")
    p.add_argument("command", nargs="?", default="run", choices=["run", "restore", "show", *PASS_ON],
                   help="run (default); show: the last result; restore: copy back the version in use; "
                        "grant N: give trust; refuse: drop the question; bad: go back one version; trust: the account")
    p.add_argument("number", nargs="?", type=int, help="for grant")
    p.add_argument("--for", dest="run_for", metavar="RUN",
                   help="grant/refuse: answer the question about RUN; grant adopts only with this")
    p.add_argument("--worker", type=Path, default=HERE / "worker.toml", help="the worker file (default: %(default)s)")
    p.add_argument("--cases", type=Path, default=OLD / "cases", help="folder of <name>/in.csv + want.csv")
    p.add_argument("--runs", type=int, help="runs per case (3)")
    p.add_argument("--jobs", type=int, default=3, help="calls at once (%(default)s)")
    p.add_argument("--deadline", type=float, help="seconds per call (120)")
    p.add_argument("--max-model-calls", type=int, help="model calls per agent call (12)")
    p.add_argument("--max-total-calls", type=int, help="start no new call once this many model calls were sent; calls in flight may go past it (100)")
    p.add_argument("--unseen", action="append", metavar="NAME",
                   help="case whose wrong rows are not printed; may repeat (default: unseen)")
    p.add_argument("--results", type=Path, help="default: $CSV_DECIDER_RESULTS or ~/aos/scratch/csv-decider-1223/results")
    p.add_argument("--fake", action="store_true", help="fake model writing scripted answers, results in <results>/fake")
    p.add_argument("--replay", type=Path, metavar="DIR",
                   help="play a recorded run again, no tree and no model, results in <results>/replay")
    p.add_argument("--who", default="csv-worker", help="whose trust account (%(default)s)")
    p.add_argument("--decider", default="shipped", help="name in deciders/, or a path (%(default)s)")
    p.add_argument("--set", action="append", default=[], metavar="K=V", help="a setting for the decider; may repeat")
    p.add_argument("--decider-timeout", type=float, default=10, help="seconds per question (%(default)s)")
    p.add_argument("--on-decider-failure", choices=["hold", "shipped"], default="hold", help="(%(default)s)")
    p.add_argument("--words", choices=["per-question", "one"], default="per-question", help="(%(default)s)")
    p.add_argument("--language", choices=["zh", "en"], default="zh", help="of the question and the replies to you (%(default)s)")
    a = p.parse_args(argv)
    if (a.command == "grant") != (a.number is not None):
        p.error("grant 後面要接一個整數，別的指令不用數字" if a.language == "zh" and a.command in PASS_ON else
                "grant takes one number; no other command does")
    if a.run_for is not None and a.command not in ("grant", "refuse"):
        p.error("--for goes only with grant and refuse")
    if a.fake and a.replay:
        p.error("--fake and --replay do not go together")
    for name in (*DEFAULTS, "jobs", "decider_timeout"):
        value = getattr(a, name)
        if value is not None and not value > 0:
            p.error(f"--{name.replace('_', '-')} must be above 0")
    a.settings = {}
    for item in a.set:
        key, eq, value = item.partition("=")
        if not eq or not key:
            p.error(f"--set wants KEY=VALUE, got {item}")
        try:
            a.settings[key] = json.loads(value)
        except ValueError:
            a.settings[key] = value
    a.results = Path(a.results).expanduser().resolve() if a.results else default_results()
    if a.fake or a.replay:
        a.results = a.results / ("fake" if a.fake else "replay")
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


def load_replay(*, a, cases):
    """The records {(case, run): record} of a recorded run; fills the run count and caps not given."""
    folder = a.replay.expanduser().resolve()
    summary = json.loads((folder / "summary.json").read_text())
    for name, sha, _ in cases:
        if summary["cases"].get(name, {}).get("sha") != sha:
            raise ValueError(f"replay: case {name} is not the one that was recorded")
    for name, value in {"runs": summary["runs"], **summary["caps"]}.items():
        if getattr(a, name) is None:
            setattr(a, name, value)
    a.worker = folder / "worker.toml"
    records = {}
    for line in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        records[(rec["labels"]["case"], rec["labels"]["run"])] = rec
    return records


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


class Live:
    """Agent runs on threads; get() hands out whichever ends next."""

    def __init__(self, *, a, worker, cases, folder, tree, caller):
        self.a, self.worker, self.folder, self.tree, self.caller = a, worker, folder, tree, caller
        self.first, self.box = cases[0][0], queue.Queue()
        self.check_version = hashlib.sha256(Path(check_rows.__file__).read_bytes()).hexdigest()[:16]

    def start(self, key):
        # daemon: on Ctrl-C the tree goes down without waiting for calls in flight
        threading.Thread(target=self._one, args=key, daemon=True).start()

    def _one(self, name, n):
        a, worker = self.a, self.worker
        try:
            work = self.folder / "work" / f"{name}-{n}"
            work.mkdir(parents=True)
            shutil.copy(a.cases / name / "in.csv", work / "in.csv")
            want = a.cases / name / "want.csv"
            task = fake_task(want=want, right=name == self.first) if a.fake else worker["task"]
            rec = self.caller(tree=self.tree, source=worker["source"], task=task, folder=work, model=worker["model"],
                              tools=tuple(worker["tools"]), deadline=a.deadline, max_model_calls=a.max_model_calls,
                              check=lambda f: check_rows.check(out=Path(f) / "out.csv", want=want),
                              labels={"case": name, "run": n}, log=self.folder / "calls.jsonl",
                              parent=self.folder.name, check_version=self.check_version)
            self.box.put(((name, n), rec, None))
        except BaseException as e:
            self.box.put(((name, n), None, e))

    def get(self):
        key, rec, error = self.box.get()
        if error:
            raise error
        return key, rec


class Replayed:
    """Recorded runs, handed out in the order they were started."""

    def __init__(self, *, records, folder):
        self.records, self.folder, self.started = records, folder, deque()

    def start(self, key):
        self.started.append(key)

    def get(self):
        key = self.started.popleft()
        if key not in self.records:
            raise ValueError(f"replay: {key[0]} run {key[1]} was not recorded")
        with open(self.folder / "calls.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(self.records[key]) + "\n")
        return key, self.records[key]


def run_calls(*, a, pool, asker, todo, first, results, read):
    """Fills results, at most a.jobs at once; `first` is the answer already given about the first run."""
    planned, running, sent = len(todo), 0, 0
    while todo or running:
        while todo and running < a.jobs:
            if sent >= a.max_total_calls:
                print(f"stopped: {sent} model calls sent (--max-total-calls {a.max_total_calls}); "
                      f"{len(todo)} {'run' if len(todo) == 1 else 'runs'} not run", flush=True)
                todo.clear()
                break
            name, n = todo[0]
            said, first = first or asker.ask("go_on", readings=read(running), next={"case": name, "run": n}), None
            if said["meaning"] == "go":
                pool.start(todo.popleft())
                running += 1
            elif said["meaning"] == "wait" and running:
                break
            else:
                print(f"stopped by the decider: {said['why']} ({len(todo)} {'run' if len(todo) == 1 else 'runs'} not started)", flush=True)
                todo.clear()
        if not running:
            return
        key, rec = pool.get()
        running -= 1
        results[key] = rec
        # a call whose count is unknown counts as its cap
        sent += a.max_model_calls if rec["model_calls"] is None else rec["model_calls"]
        progress(done=len(results), planned=planned, name=key[0], run=key[1], rec=rec)


def run(*, a, caller, tree_factory):
    cases = load_cases(folder=a.cases.resolve(), unseen=a.unseen)
    records = load_replay(a=a, cases=cases) if a.replay else None
    for name, value in DEFAULTS.items():
        if getattr(a, name) is None:
            setattr(a, name, value)
    worker, toml_text = load_worker(path=a.worker, fake=a.fake)
    wants = {name: readings.want_keys(want=a.cases / name / "want.csv") for name, _, _ in cases}
    keeper = trust.Keeper(a.results / "keeper", a.who)
    account = keeper.show()      # a broken keeper is found before anything is spent
    if caller is None and not a.replay:
        from agentcall import call_agent as caller
    if tree_factory is None and not a.replay:
        from tree import Tree
        tree_factory = lambda: Tree(line="csv-decider-1223")      # noqa: E731
    folder = new_folder(results=a.results)
    (folder / "worker.toml").write_text(toml_text, encoding="utf-8")
    asker = decide.Asker(name=a.decider, settings=a.settings, timeout=a.decider_timeout,
                         on_failure=a.on_decider_failure, words=a.words,
                         language=a.language)
    asker.log = folder / "decisions.jsonl"
    print(f"{len(cases)} cases x {a.runs} runs, model {worker['model']}, results in {folder}")
    print(f"decider {a.decider}, settings {json.dumps(a.settings)}, on failure {a.on_decider_failure}, "
          f"words {a.words}, language {a.language}", flush=True)
    caps = {"deadline": a.deadline, "max_model_calls": a.max_model_calls, "max_total_calls": a.max_total_calls}
    results, interrupted, start = {}, False, None

    def read(running):
        return readings.build(cases=cases, wants=wants, results=results, runs=a.runs, running=running,
                              wall=time.monotonic() - start if start else 0.0, interrupted=interrupted,
                              asks=account["asks"], balance=account["balance"], suspended=account["suspended"],
                              caps=caps)

    todo = deque((name, n) for n in range(1, a.runs + 1) for name, _, _ in cases)
    gate = Gate()
    before = {s: signal.signal(s, gate) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        try:
            # asked before the tree goes up: a missing decider costs no tree
            first = asker.ask("go_on", readings=read(0), next={"case": todo[0][0], "run": todo[0][1]})
            need_tree = not a.replay and first["meaning"] == "go"
            with tree_factory() if need_tree else contextlib.nullcontext() as tree:
                start = time.monotonic()
                try:
                    pool = (Replayed(records=records, folder=folder) if a.replay else
                            Live(a=a, worker=worker, cases=cases, folder=folder, tree=tree, caller=caller))
                    run_calls(a=a, pool=pool, asker=asker, todo=todo, first=first, results=results, read=read)
                finally:
                    wall = time.monotonic() - start
            gate.raising = False
        except KeyboardInterrupt:
            gate.raising = False
            interrupted = True
            wall = time.monotonic() - start if start else 0.0
            print("interrupted: partial results kept", flush=True)
        # from here a signal only stops the judging: table.txt and `last` are written whatever happens
        gate.hit = False
        summary = table.summarize(cases=cases, results=results, runs=a.runs, caps=caps, wall=wall,
                                  interrupted=interrupted)
        summary["run"] = folder.name
        summary["readings"] = {**read(0), "seconds_wall": round(wall, 1)}
        (folder / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        lines, asks, keeper_failed = [], [], False
        try:
            gate.raising = True
            if gate.hit:
                raise KeyboardInterrupt
            keeper_failed = judge(a=a, asker=asker, keeper=keeper, summary=summary, toml_text=toml_text, folder=folder,
                                  gate=gate, lines=lines, asks=asks)
        except KeyboardInterrupt:
            lines.append("interrupted while judging: nothing more is decided")
        finally:
            gate.raising = False
        text = "\n".join([table.render(summary), ""] + lines)
        (folder / "table.txt").write_text(text + "\n", encoding="utf-8")
        (a.results / "last").write_text(folder.name + "\n")
        print("\n" + text)
        # the question is not kept in table.txt: `show` builds it anew
        print("\n" + "\n".join(asks) if asks else waiting_line(a=a, keeper=keeper), end="\n" if asks else "",
              flush=True)
        return 130 if interrupted or gate.hit else 3 if asker.failed or keeper_failed else 0
    finally:
        for s, handler in before.items():
            signal.signal(s, handler)


def _stop(*_):
    raise KeyboardInterrupt


def run_cli(*, argv, caller=None, tree_factory=None):
    """caller and tree_factory default to agentcall.call_agent and tree.Tree."""
    a = parse(argv)
    signal.signal(signal.SIGTERM, _stop)
    try:
        if a.command == "show":
            return commands.show(a=a)
        if a.command == "restore":
            return commands.restore(a=a)
        if a.command in PASS_ON:
            return commands.pass_on(a=a)
        return run(a=a, caller=caller, tree_factory=tree_factory)
    except KeyboardInterrupt:
        print("csv-decider: interrupted", file=sys.stderr)
        return 130
    except trust.TrustError as e:
        print(f"csv-decider: {commands.error_line(e, a)}", file=sys.stderr)
        return e.code
    except (OSError, ValueError) as e:
        print(f"csv-decider: {e}", file=sys.stderr)
        return 2
