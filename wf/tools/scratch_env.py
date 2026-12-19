# scratch_env.py: helpers of wf/tools/scratch (clean env, pid checks, repo copy, state file).
import json
import os
import re
import subprocess
import sys
import tempfile


HOME = os.path.expanduser("~")
SCR = os.path.join(HOME, "aos", "scratch")
REPO = subprocess.run(["git", "-C", os.path.dirname(os.path.realpath(__file__)), "rev-parse", "--show-toplevel"],
                      capture_output=True, text=True).stdout.strip()
USER = os.environ.get("USER") or str(os.getuid())


def die(msg, code=2):
    print("scratch: " + msg, file=sys.stderr)
    sys.exit(code)


def under(path, env):
    try:
        p = os.path.realpath(path)
    except OSError:
        return False
    return p == env or p.startswith(env + "/")


def check_env(env, must_exist=True):
    env = os.path.realpath(env)
    if not env.startswith(SCR + "/") or env == SCR:
        die("%s is not under %s" % (env, SCR))
    if must_exist and not os.path.exists(os.path.join(env, "scratch.json")):
        die("%s has no scratch.json" % env)
    return env


def clean_env(env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("AOS_")}
    drop = os.path.join(HOME, "aos", "home", "bin")
    path = [p for p in e.get("PATH", "").split(":") if p and p != drop]
    e["AOS_HOME"] = env + "/home"
    e["PATH"] = ":".join([env + "/home/bin"] + path)
    return e


def sh(cmd, env, **kw):
    return subprocess.run(cmd, env=clean_env(env), **kw)


def pid_under(pid, env):
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode(errors="replace")
        if any(w == env or w.startswith(env + "/") for w in cmd.split()):
            return True
        return under(os.readlink("/proc/%d/cwd" % pid), env)
    except OSError:
        return False


def procs_under(env):
    out = []
    for d in os.listdir("/proc"):
        if d.isdigit() and int(d) != os.getpid() and pid_under(int(d), env):
            out.append(int(d))
    return out


def pgrep():
    r = subprocess.run(["pgrep", "-u", USER, "-af", HOME + "/aos/"], capture_output=True, text=True)
    return r.stdout


def save(env, st):
    fd, tmp = tempfile.mkstemp(dir=env, prefix=".scratch.json.")
    with os.fdopen(fd, "w") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, os.path.join(env, "scratch.json"))


def load(env):
    return json.load(open(os.path.join(env, "scratch.json")))


def git(*a, **kw):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, **kw)


def archive(commit, dst):
    os.makedirs(dst)
    a = subprocess.Popen(["git", "-C", REPO, "archive", commit], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", dst], stdin=a.stdout, check=True)
    if a.wait():
        die("git archive %s failed" % commit, 1)


def changed_files():
    out = git("status", "--porcelain", "-z", "-uall", text=True).stdout
    items, files = out.split("\0"), []
    i = 0
    while i < len(items):
        it = items[i]
        i += 1
        if len(it) < 4:
            continue
        if it[0] in "RC":
            i += 1  # skip the rename source
        files.append(it[3:])
    return [f for f in files if f.startswith(("proto9/", "wf/"))]


def overlay(dst, files):
    for f in files:
        src, tgt = os.path.join(REPO, f), os.path.join(dst, f)
        if os.path.isfile(src) or os.path.islink(src):
            os.makedirs(os.path.dirname(tgt), exist_ok=True)
            subprocess.run(["cp", "-a", "--remove-destination", src, tgt], check=True)
        elif os.path.lexists(tgt):
            subprocess.run(["rm", "-rf", tgt], check=True)
