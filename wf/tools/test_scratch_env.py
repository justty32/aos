#!/usr/bin/env python3
# Unit tests for the clean env of wf/tools/scratch (only listed names reach a scratch tree); they need no running aos.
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


if __name__ == "__main__":
    unittest.main()
