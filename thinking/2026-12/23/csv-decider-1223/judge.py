# judge.py: what follows the calls: asks the decider, has the keeper adopt or ask, and builds the lines the user sees.
import contextlib
import json
import os
import shlex
import sys
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True
import table  # noqa: E402  (from the old trial's folder)
import trust  # noqa: E402
from question import question, waiting, wrap  # noqa: E402

HERE = Path(__file__).resolve().parent
PROGRAM = HERE / "csv-decider"
KEYS = {"source": str, "model": str, "tools": list, "task": str}
RESULTS = "~/aos/scratch/csv-decider-1223/results"


def default_results():
    return Path(os.environ.get("CSV_DECIDER_RESULTS") or RESULTS).expanduser().resolve()


def flags(a):
    """What a pasted command needs to reach the same keeper account and answer in the same language."""
    got = [] if a.results == Path(RESULTS).expanduser().resolve() else ["--results", str(a.results)]
    got += [] if a.who == "csv-worker" else ["--who", a.who]
    return got + (["--language", "en"] if a.language == "en" else [])


def restore_command(a):
    """The line that puts the version in use back into the worker file, without its indent."""
    mine = a.worker.resolve()
    words = [str(PROGRAM), "restore", *flags(a), *([] if mine == HERE / "worker.toml" else ["--worker", str(mine)])]
    return shlex.join(words)


def compare(old_summary, summary):
    """(why the two runs cannot be compared or None, whether the difference may be luck)."""
    comparable = table.not_comparable(old=old_summary, new=summary)
    luck = bool(not comparable and old_summary["totals"]["ran"] and summary["totals"]["ran"]
                and table.overlap(old=old_summary, new=summary))
    return comparable, luck


def counts(readings):
    return {k: readings[k] for k in ("runs_passed", "runs_done")}


def brought_up_to_date(*, results, run, over, facts):
    """The facts for a question whose old version has been run again: its present counts, when they can be read."""
    facts = {**facts, "rerun": True}
    try:
        old, new = (json.loads((results / name / "summary.json").read_text()) for name in (over, run))
        comparable, luck = compare(old, new)
        facts.update(old=counts(old["readings"]), comparable=comparable, luck=luck)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass      # the stored numbers stay, and the line says they are the earlier ones
    return facts


def restore_hint(a):
    """Lines that say how to put the version in use back; none where there is no real worker file to put it in."""
    if a.fake or a.replay:
        return []
    return ["to put its settings back into the worker file, run:", "      " + restore_command(a)]


def question_lines(*, a, run, facts, price, account):
    """The question from what question.json holds, at the present price and balance."""
    facts = dict(facts)
    facts.pop("over", None)
    # why_user was written in the language of that run
    if facts.pop("language") != a.language:
        facts["why_user"] = None
    return question(language=a.language, program=PROGRAM, flags=flags(a), run=run, price=price, account=account,
                    **facts)


def waiting_line(*, a, keeper):
    """The line (with its newline) for a question still open after a run that asked none, else nothing."""
    with contextlib.suppress(trust.TrustError):
        if keeper.show()["pending"]:
            return waiting(language=a.language, program=PROGRAM, flags=flags(a)) + "\n"
    return ""


class Gate:
    """The handler of Ctrl-C and SIGTERM. It raises KeyboardInterrupt only while `raising`, and notes every signal."""

    def __init__(self):
        self.raising, self.hit = True, False

    def __call__(self, *_):
        self.hit = True
        if self.raising:
            raise KeyboardInterrupt

    @contextlib.contextmanager
    def held(self):
        """For an act of the keeper and the line that reports it: a signal waits until both are done."""
        was, self.raising = self.raising, False
        try:
            yield
        finally:
            self.raising = was
            if was and self.hit:
                raise KeyboardInterrupt


def judge(*, a, asker, keeper, summary, toml_text, folder, gate, lines, asks):
    """Appends to `lines` and `asks` as it goes, so an interrupt loses neither; True = the keeper failed."""
    def say(*texts):
        lines.extend(wrap(x) for x in texts)

    if asker.held:
        say("not used: the decider failed earlier in this run, so nothing is adopted")
        return False
    mine = summary["readings"]
    said = asker.ask("result", readings=mine)
    if said["meaning"] != "yes":
        say(f"not used: {said['why']}")
        return False
    try:
        account = keeper.show()
        run_in_use = account["in_use"]
        mine = {**mine, "trust_balance": account["balance"], "trust_suspended": account["suspended"],
                "asks_to_user": account["asks"]}
        old = old_summary = comparable = None
        luck, keys = False, ["first"]
        if run_in_use:
            before = a.results / run_in_use
            try:
                old_summary = json.loads((before / "summary.json").read_text())
                old_toml = (before / "worker.toml").read_text(encoding="utf-8")
                old, was, now = old_summary["readings"], tomllib.loads(old_toml), tomllib.loads(toml_text)
            except (OSError, ValueError, KeyError) as e:
                say(f"the version in use cannot be read, so it stays: {before}: {e}")
                return True
            keys = [k for k in KEYS if was.get(k) != now.get(k)]
            comparable, luck = compare(old_summary, summary)
            say(*([f"not compared: {comparable}"] if comparable else
                  table.render_compare(old=old_summary, new=summary, old_toml=old_toml, new_toml=toml_text)))
        if luck:
            say("the ranges overlap: this may be luck; more --runs tells more")
        failed, price = False, None
        try:
            price = keeper.price(keys)["price"]
        except trust.TrustError as e:
            failed = True
            say(f"the keeper cannot price this change: {e.message}")
        change = {"changed": keys, "price": price}
        said = asker.ask("winner", readings=mine, old=old, change=change, comparable=comparable)
        meaning, why = said["meaning"], said["why"]
        if meaning == "ask" and old and not keys:
            say("nothing to ask: the settings are the same")
            return failed
        if meaning == "old":
            say(("the old version stays: " if old else "no version is in use: ") + why)
            if old:
                lines.extend(restore_hint(a))
            return failed
        deal = {"run": folder.name, "keys": keys, "over": run_in_use}
        try:
            if meaning == "new":
                try:
                    with gate.held():
                        got = keeper.adopt(**deal)
                        say(f"new version in use: {why} (price {got['price']}, trust left {got['balance']})")
                    return failed
                except trust.TrustError as e:
                    if e.code not in (4, 5):
                        raise
            facts = {"keys": keys, "why": why, "why_user": said["why_user"], "language": a.language, "luck": luck,
                     "comparable": comparable, "over": run_in_use, "new": counts(mine), "old": old and counts(old)}
            # written before the ask: a pending question always has its facts
            (folder / "question.json").write_text(json.dumps(facts, indent=1) + "\n", encoding="utf-8")
            with gate.held():
                asked = keeper.ask(**deal)
                asks.extend(question_lines(a=a, run=folder.name, facts=facts, price=asked["price"],
                                           account=keeper.show()))
        except trust.TrustError as e:
            if e.code != 6:
                raise
            say(f"not adopted: {e.message}")
        return failed
    except trust.TrustError as e:
        say(f"the trust keeper failed, nothing was adopted: {e.message}")
        return True
