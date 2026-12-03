#!/usr/bin/env python3
"""The work area's .aos/agent (running, proc, use) and the per-process directory; kill -9; a second agent.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import json
import os
import pty
import stat
import subprocess
import sys
import threading
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Round6  # noqa: E402
from helper_sock import (agentd, old_tools, HERE, XDG, ENV, PROC_BASE, ctl, state, users, users_in_file, mark,  # noqa: E402
                         wipe, slurp, wait_for, wait_up, snapshot, Watch, put)


def read_pty(fd, until, secs=10):
    """Read a pty master until `until` (bytes) shows up, the other side is gone, or secs pass."""
    import select
    out, end = b"", time.monotonic() + secs
    while until not in out and time.monotonic() < end:
        if not select.select([fd], [], [], 0.1)[0]:
            continue
        try:
            chunk = os.read(fd, 4096)
        except OSError:                                   # EIO: nobody holds the other side any more
            break
        if not chunk:
            break
        out += chunk
    return out.decode("utf-8", "replace")


class TestRound6(Round6):
    """Round 6: the agent's cwd is its work area; .aos/agent there (running, proc, use, the save); the per-process
    directory under $XDG_RUNTIME_DIR/aos/proc/PID; the start-up rules; --def; a second agent in the same folder."""

    def test_marker_links_and_clean_stop(self):
        p = self.agent("--brain", "echo", "--name", "linky")
        st = wait_up(self.use, proc=p)
        pid = p.pid
        self.assertEqual(st["proc_dir"], os.path.join(PROC_BASE, str(pid)))
        self.assertEqual((st["cwd"], st["agent_dir"], st["save_dir"]), (self.work, self.wad, self.wad))
        self.assertEqual(sorted(os.listdir(self.wad)), ["proc", "running", "running.json", "use"])
        self.assertEqual(os.readlink(os.path.join(self.wad, "proc")), "/proc/%d" % pid)
        self.assertEqual(os.readlink(self.use), st["proc_dir"])
        info = json.loads(slurp(os.path.join(self.wad, "running.json")))
        self.assertEqual(sorted(info), ["aos_name", "aos_pid", "aos_started_at", "proc_dir", "proc_start"])
        self.assertEqual((info["aos_name"], info["aos_pid"], info["proc_dir"], info["proc_start"], info["aos_started_at"]),
                         ("linky", pid, st["proc_dir"], agentd.proc_start(pid), st["aos_started_at"]))
        self.assertIn("Pid:\t%d\n" % pid, slurp(os.path.join(self.wad, "proc", "status")))   # /proc/PID itself
        for path, mode in ((os.path.join(self.work, ".aos"), 0o700), (self.wad, 0o700),
                           (os.path.join(self.wad, "running"), 0o600), (os.path.join(XDG, "aos"), 0o700),
                           (PROC_BASE, 0o700), (st["proc_dir"], 0o500)):
            self.assertEqual(oct(stat.S_IMODE(os.stat(path).st_mode)), oct(mode), path)
        self.assertEqual(old_tools(os.listdir(st["proc_dir"])), [".aos", "ask", "ctl", "ctl.in", "history.out", "say",
                                                              "say.in", "sock", "state.json.out", "state.out"])
        self.assertEqual(slurp(os.path.join(self.use, ".aos/decl/aos/name")), "linky\n")
        # the tools through the link, from the work area
        run = lambda *a: subprocess.run(list(a), cwd=self.work, capture_output=True, text=True, env=ENV,  # noqa
                                        timeout=20, stdin=subprocess.DEVNULL)
        self.assertEqual(run("./.aos/agent/use/ask", "via use").stdout, "echo: via use\n")
        self.assertEqual(json.loads(run("./.aos/agent/use/ctl", "state", "--json").stdout)["turns"], 1)
        r = run("./.aos/agent/use/ctl", "save")
        self.assertEqual(r.stdout, "saved 1 turns to .aos/agent/saved.jsonl (%d bytes)\n" % os.path.getsize(self.wsf))
        put(os.path.join(self.use, "say.in"), b"via the pipe\n")
        wait_for(lambda: state(self.use)["turns"] == 2, what="say.in through use")
        self.assertEqual(run("./.aos/agent/use/ctl", "stop").stdout, "stopped\n")
        self.assertEqual(p.wait(10), 0)
        self.assertEqual(os.listdir(self.wad), ["saved.jsonl"])               # running, proc, use removed
        self.assertFalse(os.path.lexists(st["proc_dir"]))                     # the per-process directory too
        self.assertTrue(os.path.isdir(PROC_BASE))

    def test_kill9_then_restart_takes_over(self):
        p = self.agent("--brain", "echo")
        st = wait_up(self.use, proc=p)
        self.ask("remember me")
        ctl(self.use, "save")
        old = st["proc_dir"]
        # other per-process directories: one of a PID that is gone (stale), one held by a live process, one not
        # made by agentd (no marker, not empty)
        stale, held, foreign = (os.path.join(PROC_BASE, n) for n in ("4194999", "4194998", "4194997"))
        for x in (stale, held, foreign):
            os.mkdir(x, 0o700)
        mark(stale)
        with open(os.path.join(foreign, "keep"), "w") as f:
            f.write("mine")
        holder = subprocess.Popen([sys.executable, "-c", "import fcntl, os, sys, time\n"
                                   "fd = os.open(sys.argv[1], os.O_RDONLY)\nfcntl.flock(fd, fcntl.LOCK_EX)\n"
                                   "print('held', flush=True)\ntime.sleep(60)\n", held], stdout=subprocess.PIPE)
        self.procs.append(holder)
        self.assertEqual(holder.stdout.readline(), b"held\n")
        p.kill()
        p.wait()
        # what a SIGKILL leaves behind: an unlocked marker, proc -> a dead PID, use -> the leftover directory
        self.assertEqual(json.loads(slurp(os.path.join(self.wad, "running.json")))["aos_pid"], p.pid)
        self.assertFalse(os.path.exists(os.path.join(self.wad, "proc")))     # dangling
        self.assertEqual(os.readlink(self.use), old)
        self.assertTrue(os.path.exists(os.path.join(old, "sock")))
        r = subprocess.run([os.path.join(self.use, "state.out")], capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 3)
        self.assertIn("left over from a dead agent", r.stderr)
        got = []                                                               # a writer blocks on the old say.in

        def writer():
            try:
                put(os.path.join(old, "say.in"), b"lost\n")
                got.append("written")
            except OSError as e:
                got.append(type(e).__name__)
        th = threading.Thread(target=writer, daemon=True)
        th.start()
        time.sleep(0.3)
        self.assertTrue(th.is_alive())
        p2 = self.agent("--brain", "echo")                                     # a bare restart in the same folder
        st2 = wait_up(self.use, proc=p2)
        self.assertEqual((st2["turns"], st2["aos_pid"]), (1, p2.pid))
        self.assertEqual(users(self.use), ["remember me"])
        self.assertEqual(os.readlink(os.path.join(self.wad, "proc")), "/proc/%d" % p2.pid)
        self.assertEqual(os.readlink(self.use), st2["proc_dir"])
        self.assertEqual(json.loads(slurp(os.path.join(self.wad, "running.json")))["aos_pid"], p2.pid)
        self.assertFalse(os.path.lexists(old))                                 # the killed agent's: removed
        th.join(5)
        self.assertEqual(got, ["BrokenPipeError"])                             # released, and told: not delivered
        self.assertFalse(os.path.lexists(stale))
        self.assertTrue(os.path.isdir(held) and os.path.isdir(foreign))       # locked / not agentd's: left alone
        err = self.err()
        self.assertIn("taking over %s: the agent that wrote running is gone" % self.wad, err)
        self.assertIn("removed %s, left by an agent that is gone" % old, err)
        self.assertIn("leaving %s alone: not locked, but no .aos/agentd in it" % foreign, err)
        holder.kill()
        holder.wait()
        self.stop(p2)
        for x in (held, foreign):
            wipe(x)

    def test_second_agent_in_the_same_folder(self):
        a = self.agent("--brain", "echo", "--name", "first")
        sa = wait_up(self.use, proc=a)
        before = sorted(os.listdir(PROC_BASE))
        err = self.refused("--brain", "echo", "--name", "second")             # not on a terminal: refused
        self.assertIn("an agent is already working in %s: first (pid %d, since %s). To run another agent in this "
                      "folder, start it with --agent-dir .aos/agents/second" % (self.work, a.pid, sa["aos_started_at"]),
                      err)
        self.assertEqual(sorted(os.listdir(PROC_BASE)), before)                # no per-process directory made
        self.assertEqual(sorted(os.listdir(self.wad)), ["proc", "running", "running.json", "use"])
        b = self.agent("--brain", "echo", "--name", "second", "--agent-dir", ".aos/agents/second")
        bad = os.path.join(self.work, ".aos", "agents", "second")
        buse = os.path.join(bad, "use")
        sb = wait_up(buse, proc=b)
        self.assertEqual((sb["agent_dir"], sb["save_dir"], sb["cwd"], sb["aos_name"]), (bad, bad, self.work, "second"))
        self.assertEqual(oct(stat.S_IMODE(os.stat(os.path.join(self.work, ".aos", "agents")).st_mode)), "0o700")
        self.assertEqual(self.ask("to first")["answer"], "echo: to first")
        self.assertEqual(self.ask("to second", buse)["answer"], "echo: to second")
        self.assertEqual(ctl(self.use, "save")[-1]["file"], ".aos/agent/saved.jsonl")
        self.assertEqual(ctl(buse, "save")[-1]["file"], ".aos/agents/second/saved.jsonl")
        self.assertEqual(users_in_file(self.wsf), ["to first"])
        self.assertEqual(users_in_file(os.path.join(bad, "saved.jsonl")), ["to second"])
        err = self.refused("--brain", "echo", "--agent-dir", ".aos/agents/second")
        self.assertIn("%s is taken: second (pid %d, since" % (bad, b.pid), err)
        self.stop(b, buse)
        self.stop(a)
        self.assertEqual((os.listdir(self.wad), os.listdir(bad)), (["saved.jsonl"], ["saved.jsonl"]))
        b = self.agent("--brain", "echo", "--agent-dir", ".aos/agents/second")   # its own save comes back
        self.assertEqual(wait_up(buse, proc=b)["aos_name"], "second")
        self.assertEqual(users(buse), ["to second"])
        self.stop(b, buse)

    def test_second_agent_on_a_terminal(self):
        a = self.agent("--brain", "echo", "--name", "first")
        wait_up(self.use, proc=a)

        def on_tty(answer):
            master, slave = pty.openpty()
            p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--brain", "echo", "--name", "bee"],
                                 cwd=self.work, env=ENV, stdin=slave, stderr=slave, stdout=subprocess.DEVNULL)
            os.close(slave)
            self.procs.append(p)
            self.addCleanup(os.close, master)
            out = read_pty(master, b"[y/N] ")
            os.write(master, answer + b"\n")
            return p, master, out
        p, m, out = on_tty(b"n")
        self.assertIn("an agent is already working in %s: first (pid %d" % (self.work, a.pid), out)
        self.assertIn("Use .aos/agents/bee/ for this agent instead? [y/N] ", out)
        self.assertEqual(p.wait(10), 1)
        self.assertIn("not started: an agent is already working in", read_pty(m, b"\n\n", 2))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".aos", "agents")))
        p, m, out = on_tty(b"y")
        bad = os.path.join(self.work, ".aos", "agents", "bee")
        buse = os.path.join(bad, "use")
        sb = wait_up(buse, proc=p)
        self.assertEqual((sb["agent_dir"], sb["aos_name"]), (bad, "bee"))
        self.assertEqual(self.ask("hello bee", buse)["answer"], "echo: hello bee")
        p3, m3, out3 = on_tty(b"y")                                           # another "bee": that one is taken too
        self.assertEqual(p3.wait(10), 1)
        self.assertIn("%s is taken too: bee (pid %d" % (bad, p.pid), read_pty(m3, b"\n\n", 2))
        self.stop(p, buse)
        self.stop(a)

    def test_per_process_dir_fallback_and_refusals(self):
        tmpd = os.path.join(self.tmp, "tmpdir")
        os.mkdir(tmpd, 0o755)
        root = os.path.join(tmpd, "aos-%d" % os.getuid())
        p = self.agent("--brain", "echo", env={"TMPDIR": tmpd}, drop=("XDG_RUNTIME_DIR",))
        st = wait_up(self.use, proc=p)
        self.assertEqual(st["proc_dir"], os.path.join(root, "proc", str(p.pid)))
        self.assertEqual([oct(stat.S_IMODE(os.stat(x).st_mode)) for x in (root, os.path.join(root, "proc"))],
                         ["0o700", "0o700"])
        self.assertIn("XDG_RUNTIME_DIR is not set; the per-process directory goes under %s/proc" % root, self.err())
        self.stop(p)
        self.assertEqual(os.listdir(os.path.join(root, "proc")), [])          # removed on a clean stop
        loose = os.path.join(self.tmp, "loose-xdg")                            # writable by others: not used
        os.mkdir(loose)
        os.chmod(loose, 0o777)
        p = self.agent("--brain", "echo", env={"TMPDIR": tmpd, "XDG_RUNTIME_DIR": loose})
        st = wait_up(self.use, proc=p)
        self.assertTrue(st["proc_dir"].startswith(root + "/"))
        self.assertIn("XDG_RUNTIME_DIR (%s) is not a directory of yours that only you can write" % loose, self.err())
        self.stop(p)
        self.assertEqual(os.listdir(loose), [])
        os.chmod(root, 0o755)                                                  # the shared place must be ours alone
        err = self.refused("--brain", "echo", env={"TMPDIR": tmpd}, drop=("XDG_RUNTIME_DIR",))
        self.assertIn("%s is not yours alone (owner uid %d, mode 755)" % (root, os.getuid()), err)
        self.assertEqual(os.listdir(self.wad), [])                             # no marker left
        os.chmod(root, 0o700)
        link = os.path.join(tmpd, "elsewhere")
        os.mkdir(link, 0o700)
        os.rename(root, os.path.join(tmpd, "moved"))
        os.symlink(link, root)                                                 # a symlink in its place: refused
        self.assertIn("cannot use %s for the per-process directory" % root,
                      self.refused("--brain", "echo", env={"TMPDIR": tmpd}, drop=("XDG_RUNTIME_DIR",)))
        self.assertEqual(os.listdir(link), [])

    def test_zero_file_ops_in_both_directories(self):
        p = self.agent("--llm-url", self.llm.url, "--model", "m")
        st = wait_up(self.use, proc=p)
        time.sleep(0.2)
        before = snapshot(st["proc_dir"]), snapshot(self.wad)
        with Watch(st["proc_dir"], os.path.join(self.tmp, "w-proc.tsv")) as w1, \
                Watch(self.wad, os.path.join(self.tmp, "w-agent.tsv")) as w2:
            for i in range(2):                                                 # 2 model calls + 1 shell each
                r = subprocess.run(["./.aos/agent/use/ask", "RUNTOOL %d" % i], cwd=self.work, capture_output=True,
                                   text=True, env=ENV, timeout=20, stdin=subprocess.DEVNULL)
                self.assertIn("after tool:", r.stdout)
            self.assertEqual(self.ask("plain")["answer"], "fake: plain")
            for t in (("say", "queued"), ("ctl", "state"), ("ctl", "dump"), ("history.out",), ("state.out",)):
                subprocess.run([os.path.join(".aos/agent/use", t[0]), *t[1:]], cwd=self.work, capture_output=True,
                               env=ENV, timeout=20, stdin=subprocess.DEVNULL)
            wait_for(lambda: state(self.use)["turns"] == 4, what="4 turns")
        self.assertEqual((w1.events(), w2.events()), ([], []))      # (a caller writing into say.in would show)
        self.assertEqual((snapshot(st["proc_dir"]), snapshot(self.wad)), before)
        self.assertEqual(state(self.use)["brain"]["calls"], 6)
        self.stop(p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
