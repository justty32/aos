# cwdreg.py: "kept on the aos side, found by cwd" — one record per live agent under a tree keyed by its cwd (not in the cwd).
"""Tree (all 【擬】): BASE/<KEY>/<PID>@<START> -> P, plus BASE/<KEY>/.path holding the cwd as text.
  BASE  = $AOS_AGENT_CWD_DIR, else the folder next to the run folder: dirname($AOS_AGENT_RUN)/cwd
          (default $XDG_RUNTIME_DIR/aos/cwd, memory file system: gone at logout/reboot).
  KEY   = the cwd made into one file name; three ways (settings "key"):
          pct  = percent-encoding (urllib quote, nothing kept as is but letters, digits, _.-~)   default 【擬】
          dash = Claude Code's way: every char not a-z A-Z 0-9 becomes "-" (/a/b-c and /a/b/c collide)
          hash = sha256 of the path, first 32 hex chars (unreadable; .path says which folder)
  START = field 22 of /proc/PID/stat (start time in clock ticks), like Claude Code's procStart: a reused PID
          has another START, so an old record cannot be mistaken for the new process.
Settings: env AOS_AGENT_CWD_REC / _KEY / _PATH or flags --cwd-rec= / --cwd-key= / --cwd-path= (flags win;
  a kernel's exec does not pass the caller's env, so there only flags work).
  rec  = self (only a direct call, the agent placed P itself; default 【擬】) | all (also K/exec) | off
  path = real (os.getcwd(), symlinks resolved; default 【擬】) | logical ($PWD when it is the same folder)
A record is alive when: /proc/PID/stat is there and not a zombie, START matches, and P/.aos/proc -> /proc/PID.
Dead records (kill -9, a kernel kill) are removed by whoever looks them up."""
import hashlib, os, urllib.parse

DEFAULTS = {"rec": "self", "key": "pct", "path": "real"}
CHOICES = {"rec": ("self", "all", "off"), "key": ("pct", "dash", "hash"), "path": ("real", "logical")}


def settings(argv):
    """Take the --cwd-*= flags out of argv. Returns (settings dict, the other words)."""
    s = {k: os.environ.get(f"AOS_AGENT_CWD_{k.upper()}") or v for k, v in DEFAULTS.items()}
    rest = []
    for w in argv:
        k = w[6:].split("=", 1)[0] if w.startswith("--cwd-") and "=" in w else None
        if k in DEFAULTS:
            s[k] = w.split("=", 1)[1]
        else:
            rest.append(w)
    for k, v in s.items():
        if v not in CHOICES[k]:
            raise SystemExit(f"bad setting cwd-{k}={v} (choose from {'|'.join(CHOICES[k])})")
    return s, rest


def run_base():
    """Where self-placed P folders go (same rule as place.find_self)."""
    return os.environ.get("AOS_AGENT_RUN") or (
        os.path.join(os.environ["XDG_RUNTIME_DIR"], "aos", "proc") if os.environ.get("XDG_RUNTIME_DIR")
        else f"/tmp/aos-{os.getuid()}/proc")


def base():
    return os.environ.get("AOS_AGENT_CWD_DIR") or os.path.join(os.path.dirname(run_base().rstrip("/")), "cwd")


def key(path, how):
    if how == "dash":
        return "".join(c if c.isascii() and c.isalnum() else "-" for c in path)
    if how == "hash":
        return hashlib.sha256(path.encode()).hexdigest()[:32]
    return urllib.parse.quote(path, safe="")


def here(how, folder=None):
    """The folder as this setting sees it. real: symlinks resolved. logical: as typed / as $PWD says."""
    if folder is not None:
        return os.path.realpath(folder) if how == "real" else os.path.abspath(folder)
    cwd = os.getcwd()                         # getcwd() is always the resolved one
    if how == "logical":
        pwd = os.environ.get("PWD", "")
        try:
            if pwd.startswith("/") and os.path.samefile(pwd, cwd):
                return os.path.normpath(pwd)
        except OSError:
            pass
    return cwd


def start_time(pid):
    """Field 22 of /proc/PID/stat, or None if no such process or it is a zombie."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            rest = f.read().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if rest[0] in ("Z", "X") else rest[19]


def record(P, s, folder=None):
    """Write BASE/<KEY>/<PID>@<START> -> P. Returns the record path, or None with the reason (never stops the agent)."""
    path = here(s["path"], folder)
    d = os.path.join(base(), key(path, s["key"]))
    pid = os.getpid()
    rec = os.path.join(d, f"{pid}@{start_time(pid)}")
    for _ in range(3):                        # someone may rmdir d between our makedirs and symlink
        try:
            os.makedirs(d, exist_ok=True)
            if not os.path.exists(os.path.join(d, ".path")):
                tmp = os.path.join(d, f".path.{pid}")
                with open(tmp, "w") as f:
                    f.write(path + "\n")
                os.replace(tmp, os.path.join(d, ".path"))
            if os.path.lexists(rec):
                os.unlink(rec)
            os.symlink(P, rec)
            return rec, None
        except FileNotFoundError:
            continue
        except OSError as e:
            return None, f"{e.strerror} ({len(os.path.basename(d).encode())}-byte name)"
    return None, "the folder kept disappearing"


def drop(rec):
    """Remove one record; if only .path is left, remove the folder too (a newcomer racing us just retries)."""
    try:
        os.unlink(rec)
    except OSError:
        pass
    d = os.path.dirname(rec)
    try:
        left = os.listdir(d)
        if all(n.startswith(".path") for n in left):          # .path, or a .path.PID cut off mid-write
            for n in left:
                os.unlink(os.path.join(d, n))
            os.rmdir(d)
    except OSError:
        pass


def alive(rec, check_start=True):
    """(alive, P). check_start=False skips the START comparison (to show what a reused PID would do)."""
    name = os.path.basename(rec)
    pid, _, start = name.partition("@")
    try:
        P = os.readlink(rec)
        if os.readlink(os.path.join(P, ".aos/proc")) != f"/proc/{pid}":
            return False, P
    except OSError:
        return False, None
    now = start_time(pid)
    return now is not None and (not check_start or now == start), P


def lookup(folder_path, how_key, clean=True, check_start=True):
    """Live agents recorded for exactly this folder (path already made by here()). Oldest first.
    Returns [(pid, P)], and the number of dead records it removed."""
    d = os.path.join(base(), key(folder_path, how_key))
    try:
        names = [n for n in os.listdir(d) if "@" in n]
    except OSError:
        return [], 0
    live, dead = [], 0
    for n in names:
        ok, P = alive(os.path.join(d, n), check_start)
        if ok:
            live.append((int(n.partition("@")[2] or 0), int(n.partition("@")[0]), P))
        elif clean:
            drop(os.path.join(d, n))
            dead += 1
    return [(pid, P) for _, pid, P in sorted(live)], dead
