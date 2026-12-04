"""12-04 (ops bug aos-bug-resume-empty-result-20261202): on --resume claude -p may first print a result that is not this turn's
answer (num_turns 0, result "", origin.kind "task-notification") and only then work on the prompt. That result neither starts the
3 s stop nor becomes the answer; a run with only such results is a temporary CliFailed (the letters wait for a retry); an empty
real answer warns; the 11-25 behavior (first real result answers, later background rounds are cut off) stays. live_mail too."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aos.agentlib import cli_cell, cli_fault, cli_print, cli_stream  # noqa: E402

FAKE = r'''#!/usr/bin/env python3
import json, sys, time
mode = sys.argv[1]
def out(ev):
    print(json.dumps(ev), flush=True)
def result(text, turns=1, origin=None, **kw):
    out(dict({"type": "result", "subtype": "success", "is_error": False, "num_turns": turns, "result": text,
              "origin": origin, "session_id": "s1"}, **kw))
NOTICE = {"kind": "task-notification"}
if mode == "live":
    first = sys.stdin.readline()
    out({"type": "user", "isReplay": True, "message": {"role": "user", "content": json.loads(first)["message"]["content"]}})
    result("", 0, NOTICE)       # claude 2.1.336 replays the prompt after this result; if a CLI replays it first, the old code closed stdin here
    line = sys.stdin.readline()                            # a letter arrives about 1 s later if stdin is still open
    if line:
        out({"type": "user", "isReplay": True, "message": {"role": "user", "content": json.loads(line)["message"]["content"]}})
    result("real answer" + (" and the letter" if line else ", stdin was closed"))
    sys.stdin.read()
    sys.exit(0)
sys.stdin.read()
out({"type": "system", "subtype": "task_notification", "task_id": "t1", "status": "stopped"})
out({"type": "system", "subtype": "init", "session_id": "s1"})
result("", 0, NOTICE)
if mode == "notice_only":
    sys.exit(0)
time.sleep(4)                                              # longer than RESULT_GRACE_S: the model is working on the prompt
out({"type": "system", "subtype": "init", "session_id": "s1"})
if mode == "error":
    result("API Error: 429", 1, None, is_error=True, subtype="error_during_execution", api_error_status=429)
    sys.exit(1)
result("" if mode == "empty" else "real answer", 2)
if mode == "background":
    time.sleep(30)                                         # waiting for a background task, then a round of its own
    result("the background task finished", 1, {"kind": "task-notification", "producer": "session-task"})
'''


class Died(Exception):
    def __init__(self, code, reason):
        super().__init__("%s %s" % (code, reason))
        self.code = code


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="notice-result-"))
        self.fake = self.tmp / "claude"
        self.fake.write_text(FAKE)
        self.fake.chmod(0o755)
        self.live = self.tmp / "live.jsonl"


class Judge(unittest.TestCase):
    def test_turn_result(self):
        self.assertTrue(cli_fault.turn_result({"type": "result", "result": "a", "origin": None}))
        self.assertTrue(cli_fault.turn_result({"type": "result", "result": "", "num_turns": 0}))   # claude -p /compact
        self.assertTrue(cli_fault.turn_result({"type": "result", "is_error": True, "subtype": "error_during_execution"}))
        self.assertTrue(cli_fault.turn_result({"result": "old fake without a type"}))
        self.assertFalse(cli_fault.turn_result({"type": "result", "result": "", "origin": {"kind": "task-notification"}}))
        self.assertFalse(cli_fault.turn_result({"type": "assistant", "result": "x"}))
        self.assertFalse(cli_fault.turn_result("result"))
        self.assertEqual(cli_fault.skipped_results([json.dumps({"type": "result", "origin": {"kind": "task-notification"}}),
                                                    json.dumps({"type": "result", "result": "a"}), "{bad"]), 1)


class Stream(Base):
    def run_fake(self, mode):
        started = time.time()
        code, lines = cli_print.run_claude_stream([str(self.fake), mode], "hi", str(self.tmp), 0, str(self.live))
        return code, [json.loads(l) for l in lines], time.time() - started

    def test_notice_first_does_not_start_the_stop(self):
        code, evs, took = self.run_fake("notice")
        self.assertEqual(code, 0)
        self.assertGreaterEqual(took, 4)                                       # not stopped 3 s after the notice
        self.assertEqual([e["result"] for e in evs if e.get("type") == "result"], ["", "real answer"])
        self.assertIn('"task-notification"', self.live.read_text())           # the skipped line is in live.jsonl

    def test_background_round_after_the_answer_is_still_cut_off(self):
        code, evs, took = self.run_fake("background")
        self.assertEqual(code, 0)
        self.assertLess(took, 4 + cli_print.RESULT_GRACE_S + cli_print.STOP_GRACE_S * 2 + 5)   # not the fake's 30 s
        self.assertEqual([e["result"] for e in evs if e.get("type") == "result"], ["", "real answer"])


class PrintClaude(Base):
    def ask(self, mode, warn=None):
        real = cli_print.run_claude_stream
        cfg = {"kind": "claude", "flags": [], "print_flags": [], "external": [], "registry": None, "sub_registry": None,
               "cli_settings": None, "cli_def": str(self.tmp)}
        cell = cli_cell.Cell(str(self.tmp / "cell"))
        os.makedirs(cell.path, exist_ok=True)
        with patch.object(cli_print, "run_claude_stream", lambda argv, *a, **k: real([str(self.fake), mode], *a, **k)), \
                patch.object(cli_print, "mcp_argv", return_value=[]), patch.object(cli_print, "system_argv", return_value=[]), \
                patch.object(cli_print, "mark_session"), patch.object(cli_print, "transcripts", return_value=True), \
                patch.object(cli_print.cli_base, "warn", warn or (lambda s: None)), \
                patch.object(cli_print.cli_base, "die", side_effect=lambda code, reason: (_ for _ in ()).throw(Died(code, reason))):
            return cli_print.print_claude(cfg, cell, str(self.tmp), str(self.tmp), "hi", None, "s")

    def test_answer_is_the_real_result(self):
        warned = []
        self.assertEqual(self.ask("notice", warned.append), "real answer")
        self.assertEqual(warned, [])

    def test_answer_before_a_background_round(self):
        self.assertEqual(self.ask("background"), "real answer")

    def test_only_a_notice_is_a_temporary_failure(self):
        with self.assertRaises(Died) as got:
            self.ask("notice_only")
        self.assertEqual(got.exception.code, "CliFailed")
        self.assertIn("background-task notification", str(got.exception))
        self.assertEqual(got.exception.info["retry"], True)
        self.assertEqual(got.exception.info["cause"], "no_turn_result")

    def test_error_after_a_notice_is_classified_as_before(self):
        with self.assertRaises(Died) as got:
            self.ask("error")
        self.assertIn("API Error: 429", str(got.exception))
        self.assertEqual((got.exception.info["retry"], got.exception.info["cause"]), (True, "api_429"))

    def test_empty_real_answer_warns(self):
        warned = []
        self.assertEqual(self.ask("empty", warned.append), "")
        self.assertEqual(len(warned), 1)
        self.assertIn("empty", warned[0])

    def test_empty_zero_turn_answer_does_not_warn(self):
        """claude -p's /compact answers with num_turns 0 and an empty result: that is normal."""
        warned = []
        lines = [json.dumps({"type": "result", "is_error": False, "num_turns": 0, "result": "", "origin": None,
                             "session_id": "s"}) + "\n"]
        cfg = {"kind": "claude", "flags": [], "print_flags": [], "external": [], "registry": None, "sub_registry": None,
               "cli_settings": None, "cli_def": str(self.tmp)}
        cell = cli_cell.Cell(str(self.tmp / "cell"))
        os.makedirs(cell.path, exist_ok=True)
        with patch.object(cli_print, "run_claude_stream", return_value=(0, lines)), \
                patch.object(cli_print, "mcp_argv", return_value=[]), patch.object(cli_print, "system_argv", return_value=[]), \
                patch.object(cli_print, "mark_session"), patch.object(cli_print.cli_base, "warn", warned.append):
            self.assertEqual(cli_print.print_claude(cfg, cell, str(self.tmp), str(self.tmp), "/compact", None, "s"), "")
        self.assertEqual(warned, [])


BUDGET = {"type": "result", "subtype": "error_max_budget_usd", "is_error": True, "num_turns": 11, "stop_reason": "end_turn",
          "terminal_reason": "budget_exhausted", "errors": ["Reached maximum budget ($0.5)"], "origin": None, "session_id": "s"}
NOTICE_LINE = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 0, "result": "",
               "origin": {"kind": "task-notification"}, "session_id": "s"}


class ErrorWithoutText(Base):
    """claude's error results may have no "result" key (a real error_max_budget_usd in a home live.jsonl has none):
    they are classified by their own fields, whether or not a task-notification result came first."""

    def ask_lines(self, evs, code=1):
        cfg = {"kind": "claude", "flags": [], "print_flags": [], "external": [], "registry": None, "sub_registry": None,
               "cli_settings": None, "cli_def": str(self.tmp)}
        cell = cli_cell.Cell(str(self.tmp / "cell"))
        os.makedirs(cell.path, exist_ok=True)
        lines = [json.dumps(ev) + "\n" for ev in evs]
        with patch.object(cli_print, "run_claude_stream", return_value=(code, lines)), \
                patch.object(cli_print, "mcp_argv", return_value=[]), patch.object(cli_print, "system_argv", return_value=[]), \
                patch.object(cli_print, "mark_session"), patch.object(cli_print, "transcripts", return_value=True), \
                patch.object(cli_print.cli_base, "die", side_effect=lambda code, reason: (_ for _ in ()).throw(Died(code, reason))), \
                self.assertRaises(Died) as got:
            cli_print.print_claude(cfg, cell, str(self.tmp), str(self.tmp), "hi", None, "s")
        self.assertEqual(got.exception.code, "CliFailed")
        return got.exception.info["retry"], got.exception.info["cause"]

    def test_budget_alone_is_permanent(self):
        self.assertEqual(self.ask_lines([BUDGET]), (False, "error_max_budget_usd"))

    def test_budget_after_a_notice_is_permanent(self):
        self.assertEqual(self.ask_lines([NOTICE_LINE, BUDGET]), (False, "error_max_budget_usd"))

    def test_rate_limit_alone_is_temporary(self):
        err = dict(BUDGET, subtype="error_during_execution", terminal_reason="api_error", api_error_status=429, errors=[])
        self.assertEqual(self.ask_lines([err]), (True, "api_429"))

    def test_rate_limit_after_a_notice_is_temporary(self):
        err = dict(BUDGET, subtype="error_during_execution", terminal_reason="api_error", api_error_status=429, errors=[])
        self.assertEqual(self.ask_lines([NOTICE_LINE, err]), (True, "api_429"))


class Later:
    """a queue that has one letter, but only from 1 s on (after the fake's task-notification result)."""

    def __init__(self):
        self.t0, self.left = time.time(), ["a letter"]

    def take(self):
        if time.time() - self.t0 < 1 or not self.left:
            return []
        return [("someone", self.left.pop())]

    def sent(self):
        pass

    def unsent(self):
        pass


class LiveMail(Base):
    def test_notice_does_not_close_stdin(self):
        argv = [str(self.fake), "live"]
        code, lines = cli_stream.run_claude_stream_mid(argv, "hi", str(self.tmp), 10, str(self.live), more=Later())
        self.assertEqual(code, 0)
        self.assertEqual(cli_stream.answer_text(lines), "real answer and the letter")

    def test_answer_text_skips_a_notice_before_the_answer_only(self):
        notice = {"type": "result", "result": "about the stopped task", "origin": {"kind": "task-notification"}}
        lines = [json.dumps(notice), json.dumps({"type": "result", "result": "answer"}), json.dumps(dict(notice, result="later"))]
        self.assertEqual(cli_stream.answer_text(lines), "answer\n\nlater")


if __name__ == "__main__":
    unittest.main()
