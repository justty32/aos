#!/usr/bin/env python3
"""Tests for aos-tree2json and aos-check. Run: python3 tests/run.py"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
TOP = os.path.dirname(HERE)
T2J = os.path.join(TOP, "aos-tree2json")
CHECK = os.path.join(TOP, "aos-check")


def write(path, text="", mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, mode)


def tool(path):
    write(path, "#!/bin/sh\necho ok\n", 0o755)


def tree2json(path, *args):
    out = subprocess.run([sys.executable, T2J, path, *args],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def check(name, path):
    r = subprocess.run([sys.executable, CHECK, name, path], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def make_agent(x, live=True):
    """X with .aos/agent/use -> P (P inside X, like a workspace), per plan 4.2."""
    p = os.path.join(x, ".run", "P")
    tool(os.path.join(p, "say"))
    tool(os.path.join(p, "ctl"))
    tool(os.path.join(p, "ask"))
    os.mkfifo(os.path.join(p, "say.in"), 0o622)
    write(os.path.join(p, ".aos/decl/aos/name"), "alice\n")
    write(os.path.join(p, ".aos/decl/aos/description"), "say WORDS: give alice a line\n")
    os.makedirs(os.path.join(p, ".aos/agent"))
    os.symlink("../..", os.path.join(p, ".aos/agent/use"))
    a = os.path.join(x, ".aos/agent")
    os.makedirs(a)
    os.symlink(p, os.path.join(a, "use"))
    os.symlink("/proc/self" if live else "/proc/999999999", os.path.join(a, "proc"))
    write(os.path.join(a, "running"), "aos_name: alice\naos_pid: 4300\n")
    return p


class Tree2Json(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="aos-schema-test-")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_kinds(self):
        write(os.path.join(self.d, "small"), "hello\n")
        write(os.path.join(self.d, "empty"), "")
        write(os.path.join(self.d, "big"), "x" * 5000)
        write(os.path.join(self.d, "bin"), "")
        with open(os.path.join(self.d, "bin"), "wb") as f:
            f.write(b"\xff\xfe\x00")
        tool(os.path.join(self.d, "t"))
        os.mkfifo(os.path.join(self.d, "q"))
        s = socket.socket(socket.AF_UNIX)
        s.bind(os.path.join(self.d, "sock"))
        os.symlink("nowhere", os.path.join(self.d, "dangling"))
        os.symlink("/proc/self", os.path.join(self.d, "proc"))
        j = tree2json(self.d)
        s.close()
        self.assertEqual(j["small"], "hello\n")
        self.assertEqual(j["empty"], "")
        self.assertEqual(j["big"]["type"], "file")
        self.assertEqual(j["bin"]["type"], "file")
        self.assertEqual(j["t"], {"type": "exec", "mode": "r" + j["t"]["mode"][1] + "x"})
        self.assertEqual(j["q"]["type"], "fifo")
        self.assertEqual(j["sock"]["type"], "sock")
        self.assertEqual(j["dangling"]["type"], "broken")
        self.assertEqual(j["proc"], {"type": "dir", "mode": "r-x"})

    def test_loop_and_depth(self):
        make_agent(self.d)
        j = tree2json(self.d)
        use = j[".aos"]["agent"]["use"]
        self.assertEqual(use["say"]["type"], "exec")
        self.assertEqual(use[".aos"]["decl"]["aos"]["name"], "alice\n")
        # use -> ../.. points back to an ancestor: shown as an unwalked dir
        self.assertEqual(use[".aos"]["agent"]["use"]["type"], "dir")
        # the same P reached through .run/P is also shown in full
        self.assertEqual(j[".run"]["P"]["say"]["type"], "exec")
        os.makedirs(os.path.join(self.d, "a/b/c"))
        shallow = tree2json(self.d, "--depth", "2")
        self.assertEqual(shallow["a"]["b"]["type"], "dir")

    def test_max_size(self):
        write(os.path.join(self.d, "f"), "abcdef")
        self.assertEqual(tree2json(self.d, "--max-size", "3")["f"]["type"], "file")


class Check(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="aos-schema-test-")

    def tearDown(self):
        shutil.rmtree(self.d)

    def assertPass(self, name, path=None):
        code, out = check(name, path or self.d)
        self.assertEqual(code, 0, out)

    def assertFail(self, name, needle, path=None):
        code, out = check(name, path or self.d)
        self.assertEqual(code, 1, out)
        self.assertIn(needle, out)

    def test_agent_pass(self):
        make_agent(self.d)
        self.assertPass("aos/agent")
        self.assertPass("agent")  # short name

    def test_agent_missing_ctl(self):
        p = make_agent(self.d)
        os.remove(os.path.join(p, "ctl"))
        self.assertFail("aos/agent", "'ctl' is a required property")

    def test_agent_say_not_exec(self):
        p = make_agent(self.d)
        os.chmod(os.path.join(p, "say"), 0o644)
        self.assertFail("aos/agent", "at .aos/agent/use/say")

    def test_agent_dead_proc(self):
        make_agent(self.d, live=False)
        self.assertFail("aos/agent", "at .aos/agent/proc")

    def test_agent_empty_name(self):
        p = make_agent(self.d)
        write(os.path.join(p, ".aos/decl/aos/name"), "")
        self.assertFail("aos/agent", "name")

    def test_agent_is_not_kernel(self):
        make_agent(self.d)
        self.assertFail("aos/kernel", "'kernel' is a required property")

    def test_kernel(self):
        k = os.path.join(self.d, ".aos/kernel")
        tool(os.path.join(k, "exec"))
        self.assertPass("aos/kernel")  # static recipe: no proc needed
        write(os.path.join(k, "procs_ctl"), "", 0o244)
        os.makedirs(os.path.join(k, "procs"))
        write(os.path.join(k, "decl/cmd"), "")
        self.assertPass("aos/kernel")
        os.chmod(os.path.join(k, "exec"), 0o644)
        self.assertFail("aos/kernel", "at .aos/kernel/exec")

    def test_proc(self):
        os.makedirs(os.path.join(self.d, ".aos"))
        link = os.path.join(self.d, ".aos/proc")
        self.assertFail("aos/proc", "'proc' is a required property")
        os.symlink("/proc/self", link)
        self.assertPass("aos/proc")
        write(os.path.join(self.d, ".aos/running"), "aos_name: x\naos_pid: 12\n")
        self.assertPass("aos/proc")
        write(os.path.join(self.d, ".aos/running"), "garbage\n")
        self.assertFail("aos/proc", "at .aos/running")
        os.remove(os.path.join(self.d, ".aos/running"))
        os.remove(link)
        os.symlink("/proc/999999999", link)
        self.assertFail("aos/proc", "at .aos/proc")
        os.remove(link)
        os.makedirs(link)  # a plain dir is not /proc
        self.assertFail("aos/proc", "at .aos/proc")

    def test_meta(self):
        self.assertPass("aos/meta")  # no MUST: empty folder passes
        os.makedirs(os.path.join(self.d, ".meta"))
        self.assertPass("aos/meta")
        tool(os.path.join(self.d, ".meta/call"))
        self.assertPass("aos/meta")
        shutil.rmtree(os.path.join(self.d, ".meta"))
        write(os.path.join(self.d, ".meta"), "not a dir\n")
        self.assertFail("aos/meta", "at .meta")

    def test_usage_errors(self):
        self.assertEqual(check("aos/nosuch", self.d)[0], 2)
        self.assertEqual(check("aos/agent", os.path.join(self.d, "missing"))[0], 2)
        r = subprocess.run([sys.executable, CHECK], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_aos_schema_env(self):
        alt = os.path.join(self.d, "alt/aos/x")
        os.makedirs(alt)
        write(os.path.join(alt, "schema.json"), json.dumps({"required": ["zz"]}))
        env = dict(os.environ, AOS_SCHEMA=os.path.join(self.d, "alt"))
        r = subprocess.run([sys.executable, CHECK, "aos/x", self.d],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
