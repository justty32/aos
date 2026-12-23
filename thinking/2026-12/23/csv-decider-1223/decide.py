# decide.py: asks the decider program one question, checks its answer, and turns any failure into what was chosen.
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
DECIDERS = Path(__file__).resolve().parent / "deciders"
ANSWERS = {
    "go_on": {"go": "start the next agent run", "wait": "start nothing until a running one has ended, then ask again",
              "stop": "start no more runs"},
    "result": {"yes": "this run's result may be used", "no": "this run's result is not to be used"},
    "winner": {"new": "adopt the new version", "old": "the old version stays", "ask": "put it to the user"}}
ONE = {"go_on": {"pass": "go", "wait": "wait", "refuse": "stop", "warn": "go"},
       "result": {"pass": "yes", "refuse": "no", "warn": "yes"},
       "winner": {"pass": "new", "wait": "ask", "refuse": "old", "warn": "new"}}
HELD = {"go_on": "stop", "result": "no", "winner": "old"}


class Failure(Exception):
    pass


def offered(*, question, words):
    """{word: (what it means here, the per-question word it stands for)}"""
    if words == "per-question":
        return {w: (text, w) for w, text in ANSWERS[question].items()}
    return {w: (ANSWERS[question][m] + ("; the reason is shown as a warning" if w == "warn" else ""), m)
            for w, m in ONE[question].items()}


def program(name):
    return Path(name).expanduser().resolve() if "/" in name else DECIDERS / name


def run_program(*, path, payload, timeout):
    """(answer word, why, why_user or None) from one start of the program, or Failure."""
    if not path.is_file():
        raise Failure(f"no such program: {path}")
    if not os.access(path, os.X_OK):
        raise Failure(f"not executable: {path}")
    try:
        # its own session: the whole group can be killed, and Ctrl-C reaches it only through us
        p = subprocess.Popen([str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True)
    except OSError as e:
        raise Failure(f"could not start {path}: {e.strerror}")
    try:
        out, err = p.communicate(json.dumps(payload).encode(), timeout=timeout)
    except BaseException as e:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.communicate()
        if isinstance(e, subprocess.TimeoutExpired):
            raise Failure(f"too slow: no answer within {timeout:g} s")
        raise
    if p.returncode:
        lines = err.decode(errors="replace").strip().splitlines()
        raise Failure(f"exit {p.returncode}" + (f": {lines[-1][:200]}" if lines else ""))
    try:
        got = json.loads(out.decode())
        if not isinstance(got, dict):
            raise ValueError
    except ValueError:
        raise Failure("the answer is not one JSON object")
    why = got.get("why")
    if not isinstance(why, str) or not why.strip():
        raise Failure("the answer has no `why`")
    mine = got.get("why_user")
    if "why_user" in got and (not isinstance(mine, str) or not mine.strip()):
        raise Failure("`why_user` is there but is not a line of text")
    word = got.get("answer")
    if not isinstance(word, str) or word not in payload["answers"]:
        raise Failure(f"a word that was not offered: {json.dumps(word)[:80]}")
    return word, " ".join(why.split()), mine and " ".join(mine.split())


class Asker:
    def __init__(self, *, name, settings, timeout, on_failure, words, language):
        self.name, self.settings, self.timeout = name, settings, timeout
        self.on_failure, self.words, self.language = on_failure, words, language
        self.log, self.failed, self.held, self.said = None, False, False, set()

    def _once(self, line):
        if line not in self.said:
            self.said.add(line)
            print(line, flush=True)

    def _one(self, *, name, question, facts):
        words = offered(question=question, words=self.words)
        payload = {"contract": "trial-1", "question": question, "answers": {w: t for w, (t, _) in words.items()},
                   **facts, "settings": self.settings, "language": self.language}
        word, why, why_user = run_program(path=program(name), payload=payload, timeout=self.timeout)
        return word, words[word][1], why, why_user

    def ask(self, question, *, readings, old=None, change=None, comparable=None, next=None):
        """-> the decision, also written as one line to the log; its "meaning" is a per-question word."""
        facts = {"readings": readings, "old": old, "change": change, "comparable": comparable, "next": next}
        began, failure, by, word, why_user = time.monotonic(), None, self.name, None, None
        try:
            word, meaning, why, why_user = self._one(name=self.name, question=question, facts=facts)
        except Failure as e:
            failure, self.failed, by = str(e), True, "hold"
            self._once(f"DECIDER FAILED ({self.name}): {failure}")
            meaning, why = HELD[question], f"the decider failed: {failure}"
            if self.on_failure == "shipped":
                try:
                    word, meaning, why, why_user = self._one(name="shipped", question=question, facts=facts)
                    by = "shipped"
                    self._once("the shipped decider answers in its place")
                except Failure as again:
                    failure += f"; then shipped failed: {again}"
                    self._once(f"DECIDER FAILED (shipped): {again}")
            else:
                self._once("held: nothing new is started, used or adopted")
        self.held = self.held or bool(failure and by != "shipped")
        if word == "warn" and self.words == "one":
            self._once(f"warning: {why}")
        line = {"question": question, "answer": word, "meaning": meaning, "why": why, "why_user": why_user,
                "seconds": round(time.monotonic() - began, 3), "failure": failure, "by": by}
        if self.log:
            with open(self.log, "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
        return line
