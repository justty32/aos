# scratch_env.py: helpers of AGENTS/tools/scratch (clean env of listed names only, pid checks, repo copy and overlay of the working tree, state file).
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time


HOME = os.path.expanduser("~")
SCR = os.path.join(HOME, "aos", "scratch")
REPO = subprocess.run(["git", "-C", os.path.dirname(os.path.realpath(__file__)), "rev-parse", "--show-toplevel"],
                      capture_output=True, text=True).stdout.strip()
USER = os.environ.get("USER") or str(os.getuid())

# The only names a scratch tree takes from the caller's environment (more: SCRATCH_KEEP). The rest stays out; an agent
# session's variables, for one, hold its messaging socket and token.
KEEP = (
    # any program: who and where the caller is, terminal, language, time zone, temporary files
    "HOME", "USER", "LOGNAME", "SHELL", "PATH", "TERM", "COLORTERM", "LANG", "LANGUAGE", "TZ", "TMPDIR",
    # systemd-run --user, for capped scopes
    "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS",
    # where a CLI (claude, codex, ...) finds its login and settings
    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME",
    # network: proxies and certificates
    "http_proxy", "https_proxy", "no_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE",
    # running Windows programs from WSL
    "WSL_DISTRO_NAME", "WSL_INTEROP",
    # where tmux keeps its sockets
    "TMUX_TMPDIR",
)
KEEP_PREFIX = ("LC_", "HEAVY_")  # the locale; the settings of the shared gate script heavy


def die(msg, code=2):
    print("scratch: " + msg, file=sys.stderr)
    sys.exit(code)


def under(path, env):
    if not os.path.isabs(path):
        return False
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


def extra_names():
    """The names the caller adds in SCRATCH_KEEP (spaces or commas between them); an AOS_* name ends the program."""
    names = [n for n in re.split(r"[\s,]+", os.environ.get("SCRATCH_KEEP", "")) if n]
    for n in names:
        if n.startswith("AOS_"):
            die("SCRATCH_KEEP must not name %s: AOS_* variables are never passed on" % n.split("=")[0])
    return set(names) - {"SCRATCH_KEEP"}


def clean_env(env):
    keep = set(KEEP) | extra_names()
    e = {k: v for k, v in os.environ.items() if k in keep or k.startswith(KEEP_PREFIX)}
    drop = os.path.join(HOME, "aos", "home", "bin")
    path = [p for p in e.get("PATH", "").split(":") if p and p != drop]
    e["AOS_HOME"] = env + "/home"
    e["PATH"] = ":".join([env + "/home/bin"] + path)
    return e


def sh(cmd, env, **kw):
    return subprocess.run(cmd, env=clean_env(env), **kw)


def pid_under(pid, env):
    """True if the process runs in env: cwd or exe under env, argv[0] or its first non-option arg (the script)
    under env, any arg of a wrapper (bwrap/tmux), or AOS_HOME of its environ under env. A mere later argument
    that names env (scratch down <env>, tail <env>/x.log) does not count."""
    try:
        argv = open("/proc/%d/cmdline" % pid, "rb").read().decode(errors="replace").split("\0")
        argv = [a for a in argv if a]
        if argv:
            if under(argv[0], env):
                return True
            rest = [a for a in argv[1:] if not a.startswith("-")]
            if rest and under(rest[0], env):
                return True
            if os.path.basename(argv[0]) in ("bwrap", "tmux") and any(under(a, env) for a in argv[1:]):
                return True
        if under(os.readlink("/proc/%d/cwd" % pid), env) or under(os.readlink("/proc/%d/exe" % pid), env):
            return True
        for kv in open("/proc/%d/environ" % pid, "rb").read().split(b"\0"):
            if kv.startswith(b"AOS_HOME="):
                return under(kv[9:].decode(errors="replace"), env)
        return False
    except OSError:
        return False


def ancestors():
    out, pid = set(), os.getpid()
    while pid > 1 and pid not in out:
        out.add(pid)
        try:
            pid = int(open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return out


def procs_under(env, wait=1.5):
    """Pids under env, excluding this process and its ancestors; candidates must still be under env after a short poll."""
    skip = ancestors()
    cand = [int(d) for d in os.listdir("/proc") if d.isdigit() and int(d) not in skip and pid_under(int(d), env)]
    end = time.time() + wait
    while cand and time.time() < end:
        time.sleep(0.2)
        cand = [p for p in cand if pid_under(p, env)]
    return cand


def holders(env):
    """pid -> what of every process (this one and its ancestors too) that holds env: cwd, root, exe or an open file under it."""
    def held(link):
        try:
            path = os.readlink(link)
        except OSError:  # another user's process, or one that ended
            return None
        real = path[:-len(" (deleted)")] if path.endswith(" (deleted)") else path
        # the text test first: under() resolves the path, and other processes' paths (a hung mount, say) are not to be touched
        return path if (real == env or real.startswith(env + "/")) and under(real, env) else None

    out = {}
    for pid in (int(d) for d in os.listdir("/proc") if d.isdigit()):
        base = "/proc/%d/" % pid
        what = next((n for n in ("cwd", "root", "exe") if held(base + n)), None)
        if not what:
            try:
                fds = os.listdir(base + "fd")
            except OSError:
                continue
            path = next(filter(None, (held(base + "fd/" + fd) for fd in fds)), None)
            what = path and "open file " + path
        if what:
            out[pid] = what
    return out


def mounts_under(env, text=None):
    """Mount points at or under env, from the text of /proc/self/mountinfo (field 5, its octal escapes decoded)."""
    if text is None:
        with open("/proc/self/mountinfo", errors="surrogateescape") as f:
            text = f.read()
    points = (re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), l.split(" ")[4]) for l in text.splitlines())
    return [p for p in points if p == env or p.startswith(env + "/")]


def cmdline(pid):
    """The command line of pid on one line; empty if it cannot be read."""
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            return " ".join(f.read().decode(errors="replace").replace("\0", " ").split())
    except OSError:
        return ""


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
            files.append(items[i])  # the rename source is gone from the working tree
            i += 1
        files.append(it[3:])
    return [f for f in files if f.startswith(("proto9/", "AGENTS/"))]


def unlink_any(p):
    """Remove p itself: a link or file is unlinked (never followed), a real directory is removed with its content."""
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    elif os.path.lexists(p):
        os.unlink(p)


def overlay(dst, files):
    """Make each path of dst equal to the working tree: type (file, link, dir), link target, content, mode."""
    for f in files:
        src, tgt, parts = os.path.join(REPO, f), os.path.join(dst, f), f.split("/")
        real_dir = os.path.isdir(src) and not os.path.islink(src)
        for n in range(1, len(parts) + (1 if real_dir else 0)):  # a parent (or the path itself) that is a real dir here
            d, w = os.path.join(dst, *parts[:n]), os.path.join(REPO, *parts[:n])
            if not os.path.islink(w) and not (os.path.isdir(d) and not os.path.islink(d)):
                unlink_any(d)  # but a link or file in the archive: never write through it
                os.mkdir(d)
        if real_dir:
            continue
        unlink_any(tgt)
        if os.path.lexists(src):
            subprocess.run(["cp", "-a", "-T", src, tgt], check=True)
            continue
        for n in range(len(parts) - 1, 0, -1):  # a deleted path leaves no empty directory the working tree lacks
            d = os.path.join(dst, *parts[:n])
            if os.path.lexists(os.path.join(REPO, *parts[:n])) or os.path.islink(d) or os.listdir(d):
                break
            os.rmdir(d)
