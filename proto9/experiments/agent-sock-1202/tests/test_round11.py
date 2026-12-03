#!/usr/bin/env python3
"""Round 11 (the interfaces ruled 12-03): plain-text state with aos_ names (JSON as the second form), P's own
.aos half (proc, agent/use, agent/proc, decl/aos/agent/sock, decl/aos/proc/persists), AOS_SELF in the shell tool."""
import json
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Base, Round6  # noqa: E402
from helper_sock import agentd, ENV, state, request, dump, slurp, wait_up, InProc, call  # noqa: E402
from core import flat  # noqa: E402

STD = ("aos_name", "aos_pid", "aos_started_at", "stage", "queue")


def tool(path, *args):
    r = subprocess.run([path, *args], capture_output=True, text=True, env=ENV, timeout=10)
    assert r.returncode == 0, (path, args, r.returncode, r.stderr)
    return r.stdout


class TestFlat(unittest.TestCase):
    def test_text_and_parse(self):
        d = {"aos_name": "a", "n": 3, "ok": True, "none": None, "brain": {"model": "m", "x": {"y": 1}},
             "empty": {}, "list": [1, "b"], "multi": "one\ntwo"}
        t = flat.text(d)
        self.assertEqual(t, "aos_name: a\nn: 3\nok: true\nnone: null\nbrain.model: m\nbrain.x.y: 1\n"
                            "empty: {}\nlist: [1, \"b\"]\nmulti: one\\ntwo\n")
        self.assertEqual(flat.parse(t)["brain.x.y"], "1")
        self.assertEqual(flat.parse("a: b: c\nnoline\n"), {"a": "b: c"})


class TestRound11(Round6):
    def test_state_text_and_json(self):
        p = self.agent("--brain", "echo", "--name", "eleven")
        wait_up(self.use, proc=p)
        text = tool(os.path.join(self.use, "ctl"), "state")
        self.assertFalse(text.startswith("{"), text)
        st = flat.parse(text)
        self.assertLessEqual(set(STD), set(st))
        self.assertEqual((st["aos_name"], st["aos_pid"], st["stage"], st["queue"]), ("eleven", str(p.pid), "idle",
                                                                                     "0"))
        self.assertNotIn("name", st)
        self.assertNotIn("pid", st)
        js = json.loads(tool(os.path.join(self.use, "ctl"), "state", "--json"))
        self.assertEqual((js["aos_name"], js["aos_pid"]), ("eleven", p.pid))
        self.assertEqual(flat.parse(tool(os.path.join(self.use, "state.out")))["aos_name"], "eleven")
        self.assertEqual(json.loads(tool(os.path.join(self.use, "state.json.out")))["aos_pid"], p.pid)
        r = subprocess.run([os.path.join(self.use, "ctl"), "state", "--yaml"], capture_output=True, text=True,
                           env=ENV)
        self.assertNotEqual(r.returncode, 0)
        # running: text, locked; running.json: the same as JSON
        run = flat.parse(slurp(os.path.join(self.wad, "running")))
        self.assertEqual(sorted(run), ["aos_name", "aos_pid", "aos_started_at", "proc_dir", "proc_start"])
        self.assertEqual((run["aos_name"], run["aos_pid"], run["aos_started_at"]),
                         ("eleven", str(p.pid), js["aos_started_at"]))
        self.assertEqual(run["proc_start"], str(agentd.proc_start(p.pid)))
        rj = json.loads(slurp(os.path.join(self.wad, "running.json")))
        self.assertEqual(rj, {k: (int(v) if k in ("aos_pid", "proc_start") else v) for k, v in run.items()})
        r = subprocess.run(["flock", "-n", os.path.join(self.wad, "running"), "true"])
        self.assertNotEqual(r.returncode, 0)                              # held: alive
        # the 6.4 walk: proc_start in running matches /proc/PID/stat field 22
        self.assertEqual(slurp(os.path.join(self.wad, "proc", "stat")).rsplit(")", 1)[1].split()[19],
                         run["proc_start"])
        tool(os.path.join(self.use, "ctl"), "stop")
        self.assertEqual(p.wait(10), 0)
        self.assertEqual(sorted(os.listdir(self.wad)), [])

    def test_p_links_and_decl(self):
        p = self.agent("--brain", "echo", "--name", "links")
        st = wait_up(self.use, proc=p)
        P = st["proc_dir"]
        self.assertEqual(os.readlink(os.path.join(P, ".aos", "proc")), "/proc/%d" % p.pid)
        self.assertEqual(os.readlink(os.path.join(P, ".aos", "agent", "use")), "../..")
        self.assertEqual(os.readlink(os.path.join(P, ".aos", "agent", "proc")), "../proc")
        self.assertEqual(os.path.realpath(os.path.join(P, ".aos", "agent", "use")), os.path.realpath(P))
        self.assertIn("Pid:\t%d\n" % p.pid, slurp(os.path.join(P, ".aos", "agent", "proc", "status")))
        # the same rule works with X = P: X/.aos/agent/use/say
        self.assertTrue(os.access(os.path.join(P, ".aos", "agent", "use", "say"), os.X_OK))
        self.assertEqual(flat.parse(tool(os.path.join(P, ".aos", "agent", "use", "ctl"), "state"))["aos_name"],
                         "links")
        decl = os.path.join(P, ".aos", "decl", "aos")
        self.assertEqual(slurp(os.path.join(decl, "agent", "sock")), "aos-agent-sock\n")
        self.assertEqual(slurp(os.path.join(decl, "proc", "persists")), self.wad + "/\n")
        for d in (".aos/agent", ".aos/decl/aos/agent", ".aos/decl/aos/proc"):
            self.assertEqual(os.stat(os.path.join(P, d)).st_mode & 0o777, 0o500, d)
        for f in ("agent/sock", "proc/persists"):
            self.assertEqual(os.stat(os.path.join(decl, f)).st_mode & 0o777, 0o400, f)
        tool(os.path.join(self.use, "ctl"), "stop")
        self.assertEqual(p.wait(10), 0)
        self.assertFalse(os.path.lexists(P))                              # the default P goes whole


class TestSelfInProc(Base):
    def test_aos_self_and_dir_proc_link(self):
        ws = os.path.join(self.tmp, "ws")
        os.mkdir(ws)
        brain = agentd.FakeBrain([{"content": None, "tool_calls": [call("shell", {"command": "echo $AOS_SELF"},
                                                                         "s")]}, {"content": "done"}])
        with InProc(self.d, brain, cwd=ws):
            self.assertEqual(request(self.d, {"op": "ask", "text": "go"})[-1]["answer"], "done")
            hist = dump(self.d)
            self.assertEqual(os.readlink(os.path.join(self.d, ".aos", "proc")), "/proc/%d" % os.getpid())
            self.assertEqual(slurp(os.path.join(self.d, ".aos", "decl", "aos", "proc", "persists")),
                             os.path.join(ws, ".aos", "agent", "") + "\n")
        out = [h["msg"] for h in hist if h["msg"]["role"] == "tool"]
        self.assertEqual(json.loads(out[0]["content"])["stdout"], self.d + "\n")
        self.assertNotIn("AOS_SELF", os.environ)                          # only the tool's environment
        # a --dir P stays (0500); its .aos/proc is there only while alive, the agent/ links stay
        self.assertFalse(os.path.lexists(os.path.join(self.d, ".aos", "proc")))
        self.assertEqual(os.readlink(os.path.join(self.d, ".aos", "agent", "use")), "../..")
        with InProc(self.d, agentd.FakeBrain()):                          # a second start over the same --dir
            self.assertEqual(os.readlink(os.path.join(self.d, ".aos", "proc")), "/proc/%d" % os.getpid())
            self.assertEqual(state(self.d)["aos_name"], "bob")


if __name__ == "__main__":
    unittest.main()
