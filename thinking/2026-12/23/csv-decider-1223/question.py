# question.py: the text, in Chinese or English, that puts a change to the user with the lines to paste; only builds text.
import re
import shlex
import sys
import unicodedata

sys.dont_write_bytecode = True
import table  # noqa: E402  (from the old trial's folder)

PARENS = {"en": {"task": "what it is told to do", "model": "which AI model it uses", "tools": "what programs it may use",
                 "source": "which agent program it is"},
          "zh": {"task": "交代它做什麼的那段話", "model": "用哪個 AI 模型", "tools": "可以用哪些工具",
                 "source": "用哪一份 agent 程式"}}


def width(text):
    """Columns on a terminal: a Chinese character takes 2."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def wrap(line, indent="  "):
    if width(line) <= table.WIDTH:
        return line
    # pieces that must stay whole: a word, or one wide character with the punctuation after it
    pieces = re.findall(r" +|(?:[!-~]+|[^ !-~])[，。、；：）]*", line)
    done, now = [], ""
    for piece in pieces:
        if now.strip() and piece.strip() and width(now + piece) > table.WIDTH:
            done.append(now.rstrip())
            now = indent
        now += piece
    return "\n".join(done + [now.rstrip()])


def _en(*, keys, why, why_user, new, old, luck, comparable, price, balance, left, suspended, rerun=False):
    head = ["QUESTION FOR YOU. Until you answer, " +
            ("the old version stays in use." if old else "no version is in use.")]
    if old:
        what = ", ".join(f"{k} ({PARENS['en'][k]})" for k in keys)
        head.append(f"The CSV worker wants to change its own settings: {what}.")
        head.append(f"Right in {new['runs_passed']} of {new['runs_done']} tries; the old version "
                    f"{old['runs_passed']} of {old['runs_done']}." + (" The difference may be luck." if luck else ""))
        if comparable:
            head.append(f"The two runs cannot be compared: {comparable}.")
    else:
        head.append("The CSV worker has a first version of its settings ready.")
        head.append(f"Right in {new['runs_passed']} of {new['runs_done']} tries; "
                    "there is no version in use to compare with.")
    head.append(f"Reason given: {why}")
    if rerun:
        head.append("(The reason was given against the old version's earlier numbers; it has been run again since.)")
    head += ['"Trust" is a number you give the worker: how much it may change without asking you.',
             f"This change costs {price}; the worker has {balance}."]
    if suspended:
        head.append("Changes were stopped after a bad one; granting lifts that.")
    head.append("Tick one and run its line:")
    one = (f"Yes. It is used from now on; it may adopt changes up to {left} in total by itself." if left > 0 else
           "Yes, this one only. It is used from now on; the next change is asked again.")
    more = f"Yes, and 5 more. It is used from now on; it may adopt changes up to {left + 5} in total by itself."
    no = "The old version stays" if old else "Nothing is used"
    return head, one, more, f"No. {no}; you are asked again only if a later run brings it up again."


def _zh(*, keys, why, why_user, new, old, luck, comparable, price, balance, left, suspended, rerun=False):
    head = ["要問你一件事。你回答之前，" + ("繼續用舊版。" if old else "不會用任何版本。")]
    if old:
        what = "、".join(f"{k}（{PARENS['zh'][k]}）" for k in keys)
        head.append(f"做 CSV 的 agent 想改自己的設定：{what}。")
        head.append(f"新版 {new['runs_done']} 次做對 {new['runs_passed']} 次，舊版 {old['runs_done']} 次做對 "
                    f"{old['runs_passed']} 次。" + ("試的次數少，這個差別可能只是運氣。" if luck else ""))
        if comparable:
            head.append("這兩次的條件不同，不能直接比。")
    else:
        head.append("做 CSV 的 agent 準備好第一版設定了。")
        head.append(f"{new['runs_done']} 次做對 {new['runs_passed']} 次，還沒有舊版可以比。")
    head.append("理由：" + (why_user or f"（判斷程式只給了英文）{why}"))
    if rerun:
        head.append("（理由是照舊版之前的成績說的，之後舊版又重跑過。）")
    head += ["「信任額度」是你給它的點數：有點數，它改設定就不用先問你。",
             f"這次要 {price} 點，它現在有 {balance} 點。"]
    if suspended:
        head.append("之前有一次改壞了，所以先停止自動採用；你給點數就會恢復。")
    head.append("勾一個，執行它下面那行：")
    one = (f"好，准這次。馬上改用新版，之後 {left} 點以內的改動可以自己採用。" if left > 0 else
           "好，只准這次。馬上改用新版，下次要改再問你。")
    more = f"好，再多給 5 點。馬上改用新版，之後 {left + 5} 點以內的改動可以自己採用。"
    no = ("不要。繼續用舊版；以後再跑出同樣的改動，還是會問你。" if old else
          "不要。先不用任何版本；以後再跑出新的一版，還是會問你。")
    return head, one, more, no


def command(program, *words, flags):
    """A line to paste."""
    return "      " + shlex.join([str(program), *words, *flags])


def question(*, language, program, flags, run, price, account, **facts):
    """The question's lines; program and flags make each printed command work when pasted."""
    balance = account["balance"]
    missing = max(0, price - balance)
    head, one, more, no = {"en": _en, "zh": _zh}[language](
        price=price, balance=balance, left=balance + missing - price, suspended=account["suspended"], **facts)
    return [wrap(line) for line in head] + [
        wrap("[ ] " + one, "    "), command(program, "grant", str(missing), "--for", run, flags=flags),
        wrap("[ ] " + more, "    "), command(program, "grant", str(missing + 5), "--for", run, flags=flags),
        wrap("[ ] " + no, "    "), command(program, "refuse", "--for", run, flags=flags)]


def waiting(*, language, program, flags):
    """One line: a question from an earlier run is still open."""
    head = {"zh": "還有一題在等你：", "en": "A question is still waiting for you: "}[language]
    return head + command(program, "show", flags=flags).strip()


def stale(*, language, program, flags, run):
    """The pending question was judged against a version that is not in use any more: it can only be dropped."""
    text = {"zh": f"有一題（{run}）是拿另一個版本比的，現在不能答應了。要丟掉它：",
            "en": f"The question about {run} was judged against another version and cannot be accepted. To drop it:"}
    return [wrap(text[language]), command(program, "refuse", "--for", run, flags=flags)]
