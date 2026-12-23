# commands.py: the commands that run no case (show, restore, grant, refuse, bad, trust) and what they reply.
import datetime
import json
import shlex
import shutil
import sys

sys.dont_write_bytecode = True
import trust  # noqa: E402
from judge import PROGRAM, brought_up_to_date, flags, question_lines, restore_command  # noqa: E402
from question import command, stale, waiting  # noqa: E402

ZH_ERRORS = {
    "not_waiting": "這一題（{run}）已經不在等你回答了，什麼都沒改。",
    "other_in_use": "使用中的版本已經換成 {in_use}，這一題是拿另一版比的，什麼都沒改。",
    "price_now": "這一題現在要 {price} 點，它有 {balance} 點，加上這次給的還不夠，什麼都沒改。",
    "nothing_pending": "沒有在等你回答的題目。",
    "nothing_before": "沒有更早的版本可以退回。",
    "number": "grant 後面要接 0 以上的整數。",
    "unknown_key": "價目表裡沒有這些項目：{keys}。什麼都沒改。",
    "file": "記帳的檔案讀寫不了，什麼都沒改：{message}"}


def error_line(e, a):
    """A keeper failure, in the user's language for the commands that answer them."""
    if a.language != "zh" or a.command not in ("grant", "refuse", "bad", "trust") or e.reason not in ZH_ERRORS:
        return e.message
    facts = {k: "沒有任何版本" if v is None else v for k, v in e.facts.items()}
    return ZH_ERRORS[e.reason].format(message=e.message, **facts)


def show(*, a):
    last = a.results / "last"
    if not last.is_file():
        print(f"nothing to show: no run in {a.results}")
        return 1
    print((a.results / last.read_text().strip() / "table.txt").read_text(), end="")
    keeper = trust.Keeper(a.results / "keeper", a.who)
    account = keeper.show()
    pending = account["pending"]
    if not pending:
        return 0
    print()
    run = pending["run"]
    if pending["over"] != account["in_use"]:
        print("\n".join(stale(language=a.language, program=PROGRAM, flags=flags(a), run=run)))
        return 0
    path = a.results / run / "question.json"
    price = keeper.price(pending["keys"])["price"]
    try:
        facts = json.loads(path.read_text(encoding="utf-8"))
        if facts.get("over", pending["over"]) != pending["over"]:
            facts = brought_up_to_date(results=a.results, run=run, over=pending["over"], facts=facts)
        lines = question_lines(a=a, run=run, facts=facts, price=price, account=account)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"a question about {run} is waiting, but {path} cannot be read ({e!r}). To drop it:")
        print(command(PROGRAM, "refuse", "--for", run, flags=flags(a)))
        return 3
    print("\n".join(lines))
    return 0


def restore(*, a):
    in_use = trust.Keeper(a.results / "keeper", a.who).show()["in_use"]
    kept = a.results / str(in_use) / "worker.toml"
    if not in_use or not kept.is_file():
        print(f"nothing to restore: no version in use in {a.results}")
        return 1
    if a.worker.is_file():
        saved = a.results / "restored"
        saved.mkdir(exist_ok=True)
        copy = saved / f"worker-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.toml"
        shutil.copy(a.worker, copy)
        print(f"saved the present file as {copy}")
    shutil.copy(kept, a.worker)
    print(f"restored the version in use ({in_use}) into {a.worker}")
    return 0


def _zh(a, got, account):
    name = lambda run: run or "沒有"    # noqa: E731
    if a.command == "grant":
        line = f"給了 {a.number} 點，現在有 {got['balance']} 點。"
        return line + (f"已改用新版（{got['adopted']}）。" if got["adopted"] else "版本沒有變。")
    if a.command == "refuse":
        keeps = f"繼續用舊版（{got['in_use']}）" if got["in_use"] else "目前不用任何版本"
        return f"好，不要這次的改動（{got['refused']}）。{keeps}。現在有 {got['balance']} 點。"
    if a.command == "bad":
        line = f"已退回上一版（{got['in_use']}），改壞的是 {got['was']}。現在有 {got['balance']} 點。"
        return line + ("先停止自動採用；你給點數就會恢復。" if got["suspended"] else "")
    pending = account["pending"]
    line = (f"現在有 {account['balance']} 點。使用中的版本：{name(account['in_use'])}。"
            f"等你回答的：{name(pending and pending['run'])}。問過你 {account['asks']} 次。")
    return line + ("改壞過一次，先停止自動採用；你給點數就會恢復。" if account["suspended"] else "")


def _en(a, got, account):
    if a.command == "grant":
        line = f"granted {a.number}; trust is now {got['balance']}; "
        return line + (f"now in use: {got['adopted']}" if got["adopted"] else "the version did not change")
    if a.command == "refuse":
        return f"refused {got['refused']}; in use: {got['in_use'] or 'nothing'}; trust {got['balance']}"
    if a.command == "bad":
        line = f"{got['was']} was bad; back in use: {got['in_use']}; trust {got['balance']}"
        return line + ("; changes are stopped until you grant" if got["suspended"] else "")
    pending = account["pending"]
    line = (f"trust {account['balance']}; in use: {account['in_use'] or 'nothing'}; "
            f"waiting for you: {pending['run'] if pending else 'nothing'}; asked {account['asks']} times")
    return line + ("; changes are stopped until you grant" if account["suspended"] else "")


def pass_on(*, a):
    """The commands that go straight to the trust keeper, answered in one or two plain lines."""
    keeper = trust.Keeper(a.results / "keeper", a.who)
    got = account = None
    if a.command == "grant":
        got = keeper.grant(a.number, run=a.run_for)
    elif a.command == "refuse":
        got = keeper.refuse(run=a.run_for)
    elif a.command == "bad":
        got = keeper.bad()
    else:
        account = keeper.show()
    print({"zh": _zh, "en": _en}[a.language](a, got, account))
    # a replayed or fake run has no worker file of its own to build on
    if a.command == "grant" and got["adopted"] and a.results.name not in ("replay", "fake"):
        lead = {"zh": "要接著這一版改，先把它的設定放回 worker.toml：",
                "en": "To build on this version, first put its settings back into worker.toml: "}
        print(lead[a.language] + restore_command(a))
    # a plain grant adopts nothing, so say that the question is still there
    if a.command == "grant" and got["waiting"]:
        print(waiting(language=a.language, program=PROGRAM, flags=flags(a)))
    return 0
