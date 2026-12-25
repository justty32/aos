#!/usr/bin/env python3
# Unit tests for AGENTS/tools/scratch: the clean env (only listed names reach a scratch tree) and what `down` removes; they need no running aos.
import contextlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import scratch_env as S  # noqa: E402

ENV = "/nonexistent/env"
LIVE_BIN = os.path.join(S.HOME, "aos", "home", "bin")
# Every value here is made up, and the tests replace the whole environment: a failure never prints a real one.
KEPT = ("USER LOGNAME SHELL TERM COLORTERM LANG LANGUAGE TZ TMPDIR XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS "
        "XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME CLAUDE_CONFIG_DIR CODEX_HOME "
        "http_proxy https_proxy no_proxy all_proxy HTTP_PROXY HTTPS_PROXY NO_PROXY ALL_PROXY "
        "SSL_CERT_FILE SSL_CERT_DIR NODE_EXTRA_CA_CERTS REQUESTS_CA_BUNDLE WSL_DISTRO_NAME WSL_INTEROP TMUX_TMPDIR "
        "LC_ALL LC_TIME HEAVY_SLOTS HEAVY_ANYTHING").split()
GONE = ("CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDECODE AOS_KERNEL AOS_HOME_OLD FOO_SECRET "
        "XLC_ALL MY_HEAVY_X").split()


def fake(**more):
    e = {k: "fake-" + k for k in KEPT + GONE}
    e["HOME"] = S.HOME
    e["PATH"] = "/usr/bin:%s::/bin" % LIVE_BIN
    e["LANG"] = "C.UTF-8"
    e["AOS_HOME"] = "fake-live-home"
    e.update(more)
    return e


def clean(e):
    with mock.patch.dict(os.environ, e, clear=True):
        return S.clean_env(ENV)


class T(unittest.TestCase):
    def test_only_listed(self):
        got = clean(fake())
        self.assertEqual(sorted(got), sorted(KEPT + ["HOME", "PATH", "AOS_HOME"]))
        for k in KEPT + ["HOME"]:
            self.assertEqual(got[k], fake()[k], k)

    def test_unset_is_not_invented(self):
        got = clean({"PATH": "/bin", "HOME": S.HOME})
        self.assertEqual(sorted(got), ["AOS_HOME", "HOME", "PATH"])

    def test_path_and_aos_home(self):
        got = clean(fake())
        self.assertEqual(got["AOS_HOME"], ENV + "/home")
        self.assertEqual(got["PATH"], ENV + "/home/bin:/usr/bin:/bin")

    def test_scratch_keep(self):
        got = clean(fake(SCRATCH_KEEP=" FOO_SECRET,CLAUDECODE  NOT_SET_HERE,, SCRATCH_KEEP"))
        self.assertEqual(got.get("FOO_SECRET"), "fake-FOO_SECRET")
        self.assertEqual(got.get("CLAUDECODE"), "fake-CLAUDECODE")
        for k in ("NOT_SET_HERE", "SCRATCH_KEEP", "CLAUDE_CODE_MESSAGING_TOKEN", "AOS_KERNEL"):
            self.assertNotIn(k, got)

    def test_scratch_keep_refuses_aos(self):
        for names in ("AOS_KERNEL", "FOO_SECRET,AOS_NOT_SET", "AOS_KERNEL=fake-typed-value"):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as c:
                clean(fake(SCRATCH_KEEP=names))
            self.assertEqual(c.exception.code, 2)
            self.assertIn("AOS_", err.getvalue())
            self.assertNotIn("fake-", err.getvalue())

    def test_scratch_run(self):
        parent = os.path.join(S.SCR, "test-scratch-env")
        made = not os.path.isdir(parent)
        os.makedirs(parent, exist_ok=True)
        d = tempfile.mkdtemp(prefix="t-scratch-env-", dir=parent)
        try:
            with open(os.path.join(d, "scratch.json"), "w") as f:
                json.dump({}, f)
            names = "import os; print('\\n'.join(sorted(os.environ)))"
            e = {k: "fake-" + k for k in GONE + ["TZ", "HEAVY_SLOTS"]}
            e.update(HOME=S.HOME, PATH=os.environ["PATH"], LANG="C.UTF-8", SCRATCH_KEEP="FOO_SECRET")
            cmd = [sys.executable, os.path.join(HERE, "scratch"), "run", d, "--", sys.executable, "-c", names]
            r = subprocess.run(cmd, env=e, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.split(), ["AOS_HOME", "FOO_SECRET", "HEAVY_SLOTS", "HOME", "LANG", "PATH", "TZ"])
            e["SCRATCH_KEEP"] = "AOS_KERNEL"
            r = subprocess.run(cmd, env=e, capture_output=True, text=True, timeout=60)
            self.assertEqual((r.returncode, r.stdout), (2, ""))
            self.assertIn("AOS_KERNEL", r.stderr)
            self.assertNotIn("fake-", r.stderr)
        finally:
            shutil.rmtree(d)
            if made and not os.listdir(parent):
                os.rmdir(parent)


@contextlib.contextmanager
def made_env():
    """A scratch env without a tree (no root, no pids), removed at the end if still there."""
    parent = os.path.join(S.SCR, "test-scratch-env")
    made = not os.path.isdir(parent)
    os.makedirs(parent, exist_ok=True)
    d = tempfile.mkdtemp(prefix="t-scratch-down-", dir=parent)
    try:
        with open(os.path.join(d, "scratch.json"), "w") as f:
            json.dump({"root": None, "pids": []}, f)
        before(d, "")
        yield d
    finally:
        if os.path.isdir(d):
            shutil.rmtree(d)
        if made and os.path.isdir(parent) and not os.listdir(parent):
            os.rmdir(parent)


def before(d, text):
    with open(os.path.join(d, "pgrep-before.txt"), "w") as f:
        f.write(text)


def gone_line():
    """A pgrep line of a live process that cannot exist: its pid is above pid_max."""
    with open("/proc/sys/kernel/pid_max") as f:
        pid = int(f.read()) + 1000
    return "%d python3 %s/aos/run/x %s" % (pid, S.HOME, "a" * 300)


@contextlib.contextmanager
def child(**kw):
    p = subprocess.Popen(["sleep", "60"], env={"PATH": os.environ["PATH"]}, **kw)
    try:
        yield p
    finally:
        p.kill()
        p.wait()


def down(d, *more, cwd="/"):
    e = {"HOME": S.HOME, "PATH": os.environ["PATH"], "LANG": "C.UTF-8"}
    cmd = [sys.executable, "-B", os.path.join(HERE, "scratch"), "down", d] + list(more)
    r = subprocess.run(cmd, env=e, cwd=cwd, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout.splitlines(), r.stderr


class Down(unittest.TestCase):
    def test_gone_live_process_is_a_warning(self):
        line = gone_line()
        warning = "down: warning: live process gone: " + line[:100]
        for more in (["--rm"], []):
            with made_env() as d:
                before(d, line + "\n")
                code, out, err = down(d, *more)
                self.assertEqual((code, out), (0, [warning, "down: ok"] + (["removed " + d] if more else [])), err)
                self.assertEqual(os.path.isdir(d), not more)

    def test_child_with_cwd_in_env_and_gone_live_process(self):
        line = gone_line()
        with made_env() as d, child(cwd=d) as p:
            before(d, line + "\n")
            code, out, err = down(d, "--rm")
            self.assertEqual((code, out), (1, ["down: warning: live process gone: " + line[:100],
                                               "down: processes still under env (not killed): [%d]" % p.pid, "kept " + d]), err)
            self.assertTrue(os.path.isdir(d))
            self.assertIsNone(p.poll())

    def test_child_with_open_file_in_env(self):
        for deleted in (False, True):
            with made_env() as d:
                path = os.path.join(d, "held")
                with open(path, "w"):
                    pass
                with open(path) as f, child(stdin=f, cwd="/") as p:
                    if deleted:
                        os.unlink(path)
                    code, out, err = down(d, "--rm")
                    what = path + (" (deleted)" if deleted else "")
                    # this test still has the file open in f too, so it is named as well
                    self.assertIn("down: in use, not removed: pid %d (sleep 60): open file %s" % (p.pid, what), out, err)
                    self.assertEqual((code, out[-1]), (1, "kept " + d), err)
                    self.assertNotIn("down: ok", out)
                    self.assertTrue(os.path.isdir(d))

    def test_own_cwd_in_env(self):
        with made_env() as d:
            code, out, err = down(d, "--rm", cwd=d)
            self.assertEqual((code, len(out), out[-1]), (1, 2, "kept " + d), err)
            self.assertRegex(out[0], r"^down: in use, not removed: pid \d+ \(.{1,60}\): cwd$")
            self.assertTrue(os.path.isdir(d))

    def test_rm_read_only_folders(self):
        with made_env() as d:
            outside = tempfile.mkdtemp(prefix="t-scratch-out-", dir=os.path.dirname(d))
            try:
                folders = [os.path.join(d, "ro"), os.path.join(d, "a", "ro"), os.path.join(d, "a", "ro", "deeper")]
                for f in folders:
                    os.makedirs(f, exist_ok=True)
                    open(os.path.join(f, "file"), "w").close()
                open(os.path.join(outside, "file"), "w").close()
                os.symlink(outside, os.path.join(folders[0], "link"))
                os.chmod(outside, 0o555)
                for f in reversed(folders):
                    os.chmod(f, 0o555)
                code, out, err = down(d, "--rm")
                self.assertEqual((code, out, err), (0, ["down: ok", "removed " + d], ""))
                self.assertFalse(os.path.exists(d))
                self.assertEqual((os.listdir(outside), os.stat(outside).st_mode & 0o777), (["file"], 0o555))
            finally:
                for f in (folders if os.path.isdir(d) else []) + [outside]:
                    os.chmod(f, 0o755)
                shutil.rmtree(outside)

    def test_rm_failure(self):
        """An env whose own folder cannot be taken out of its parent: both removals fail, both are said."""
        with made_env() as d:
            parent = os.path.join(d, "parent")
            env = os.path.join(parent, "env")
            os.makedirs(env)
            with open(os.path.join(env, "scratch.json"), "w") as f:
                json.dump({"root": None, "pids": []}, f)
            before(env, "")
            os.chmod(parent, 0o500)
            try:
                code, out, err = down(env, "--rm")
                said = "\n".join(out)
                self.assertEqual((code, out[-1], err), (1, "kept " + env, ""))
                self.assertIn("down: rm exit 1: ", said)
                self.assertIn("removing what was left failed too: ", said)
            finally:
                os.chmod(parent, 0o700)

    def test_mounts_under(self):
        text = "".join("%d 1 0:1 / %s rw shared:1 - tmpfs none rw\n" % (n, p) for n, p in enumerate(
            ["/", "/s/an\\040env", "/s/an\\040env/mnt/a\\040b", "/s/an\\040env-2", "/s/an\\040env-2/mnt", "/s"]))
        self.assertEqual(S.mounts_under("/s/an env", text), ["/s/an env", "/s/an env/mnt/a b"])
        self.assertEqual(S.mounts_under("/nonexistent/env"), [])


if __name__ == "__main__":
    unittest.main()
