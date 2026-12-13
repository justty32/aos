#!/usr/bin/env python3
"""patrol.py - read-only janitor patrol for agent-run processes.

Only reads /proc and os.stat. It never signals, kills, writes or changes
anything. Lists processes owned by the current user that "somebody should
know about", most suspicious first.

Signs (code - meaning):
  cwd-high      shell (or child of a shell) under an agent whose cwd is ~, ~/repo,
                / or a dir that holds several git repos (not inside one, not scratch)
  stuck-child   child of a shell, no children of its own, older than N min,
                and zero CPU ticks over the sampling window
  orphan        shell/python/node whose parent is pid 1 or systemd, cmdline
                mentions a scratch dir or ~/repo, older than N min
  danger-queued cmdline holds find..-delete / rm -r / git reset --hard /
                git clean / rm $(..), and cwd is not under a scratch dir

Agent heuristic (is_agent): comm in {claude, codex, eca, aos}; or argv[0..2]
basename in {claude, codex, eca, aos, kernel, .exec, aos-mcp}; or node/bun
with 'claude'/'codex' in its argv.  Exit 0 = nothing, 1 = something listed.
"""
import argparse
import json
import os
import re
import sys
import time

HOME = os.path.realpath(os.path.expanduser("~"))
UID = os.getuid()
CLK = os.sysconf("SC_CLK_TCK")
SHELLS = {"bash", "zsh", "sh", "dash", "fish", "ksh", "ash"}
AGENT_COMM = {"claude", "codex", "eca", "aos"}
AGENT_BASE = {"claude", "codex", "eca", "aos", "kernel", ".exec", "aos-mcp"}
SCRATCH_ROOTS = [HOME + "/aos9/scratch", HOME + "/.aos/scratch", "/tmp"]
ORPHAN_HINTS = [HOME + "/aos9/scratch", HOME + "/.aos/scratch", HOME + "/repo/", "/tmp/"]
DANGER = [
    ("find-delete", re.compile(r"\bfind\b.*\s-delete\b")),
    ("rm-r", re.compile(r"\brm\s+(?:-\S*[rR]\S*|--recursive)\b")),
    ("rm-subst", re.compile(r"\brm\s+[^;|&]*(?:\$\(|`)")),
    ("git-reset-hard", re.compile(r"\bgit\s+reset\s+--hard\b")),
    ("git-clean", re.compile(r"\bgit\s+clean\b")),
]
# redaction: letters go to mail, so anything that could be a secret is masked (see redact)
TGTOKEN = re.compile(r"\d{5,}:[A-Za-z0-9_-]{10,}")           # Telegram bot token shape: <bot id>:<secret>
KEYRUN = re.compile(r"[A-Za-z0-9_+/=.-]{12,}")               # candidate runs; _mask_run decides (>= 20 chars)
BASE = {"danger-queued": 90, "cwd-high": 70, "stuck-child": 50, "orphan": 40}
EXPLAIN = {
    "cwd-high": "agent-launched shell/child sits in a too-high directory",
    "stuck-child": "child of a shell is old and used no CPU in the sample window",
    "orphan": "shell/python/node reparented to init/systemd, cmdline names scratch or repo path",
    "danger-queued": "command text contains a destructive pattern, cwd is outside scratch",
}


def _mask_run(m):
    """One run of key-ish characters. Over-masking is the safe side; a path keeps its short segments so the command
    stays readable: /home/u/aos9/scratch/x/<redacted>/run.sh."""
    run = m.group(0)
    pre = ""
    # NAME=value or --opt=value: keep the name, judge the value (a short name only: a long one is a base64 body + "=")
    kv = re.match(r"-{0,2}[A-Za-z_][A-Za-z0-9_-]{0,18}=(?=[^=])", run)
    if kv:
        pre, run = kv.group(0), run[kv.end():]
    if len(run) < 20:
        return pre + run
    mixed = all(re.search(c, run) for c in ("[a-z]", "[A-Z]", "[0-9]"))
    by_segment = "/".join("<redacted>" if len(s) >= 20 else s for s in run.split("/"))
    if run[0] in "/.":                       # path-like: mask the long segments, unless it also looks like base64
        return pre + ("<redacted>" if mixed and re.search(r"[+=]", run) else by_segment)
    if "/" not in run:                       # one long word, base64 body, JWT: all of it
        return pre + "<redacted>"
    # a/b/c without a leading slash: a relative path, or base64 with slashes. + or =, or upper+lower+digit together,
    # means base64: all of it. Otherwise a path.
    return pre + ("<redacted>" if mixed or re.search(r"[+=]", run) else by_segment)


def redact(s):
    s = TGTOKEN.sub("<redacted>", s)                          # bot id and secret are one thing: 123456789:AA...
    return KEYRUN.sub(_mask_run, s)


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def read_stat(pid):
    raw = read("/proc/%d/stat" % pid)
    if not raw:
        return None
    txt = raw.decode("utf-8", "replace")
    i, j = txt.find("("), txt.rfind(")")
    if i < 0 or j < 0:
        return None
    f = txt[j + 2:].split()
    try:
        return {"comm": txt[i + 1:j], "state": f[0], "ppid": int(f[1]),
                "ticks": int(f[11]) + int(f[12]), "start": int(f[19])}
    except (IndexError, ValueError):
        return None


def snapshot():
    up = float(read("/proc/uptime").split()[0])
    procs = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        try:
            if os.stat("/proc/%d" % pid).st_uid != UID:
                continue
        except OSError:
            continue
        st = read_stat(pid)
        if not st:
            continue
        raw = read("/proc/%d/cmdline" % pid) or b""
        argv = [a.decode("utf-8", "replace") for a in raw.split(b"\0") if a]
        try:
            cwd = os.readlink("/proc/%d/cwd" % pid)
        except OSError:
            cwd = None
        st.update(pid=pid, argv=argv, cmd=" ".join(argv), cwd=cwd,
                  age=max(0.0, up - st["start"] / CLK), kids=[])
        procs[pid] = st
    for p in procs.values():
        q = procs.get(p["ppid"])
        if q:
            q["kids"].append(p["pid"])
    return procs


def is_agent(p):
    if p["comm"] in AGENT_COMM:
        return True
    bases = [os.path.basename(a) for a in p["argv"][:3]]
    if any(b in AGENT_BASE for b in bases):
        return True
    if p["comm"] in ("node", "bun") and any(
            re.search(r"claude|codex", a) for a in p["argv"][:4]):
        return True
    return False


def short(p):
    if p["argv"] and os.path.basename(p["argv"][0]) == ".exec":
        return "aos:" + os.path.basename(os.path.dirname(p["argv"][0]))
    if p["argv"] and len(p["argv"]) > 1 and os.path.basename(p["argv"][0]).startswith("python"):
        return "py:" + os.path.basename(p["argv"][1])
    return p["comm"]


def ancestors(procs, p):
    """Return (chain of short names up to and including nearest agent, found_agent)."""
    chain, seen, cur, found = [], set(), p, False
    while True:
        q = procs.get(cur["ppid"])
        if not q or q["pid"] in seen or q["pid"] == 1:
            break
        seen.add(q["pid"])
        chain.append(short(q))
        if is_agent(q):
            found = True
            break
        cur = q
    return chain, found


def under(path, roots):
    return path is not None and any(path == r or path.startswith(r + "/") for r in roots)


_repo_cache = {}


def repo_count(d):
    if d in _repo_cache:
        return _repo_cache[d]
    n = 0
    try:
        with os.scandir(d) as it:
            for k, e in enumerate(it):
                if k > 3000:
                    break
                try:
                    if e.is_dir(follow_symlinks=False) and os.path.exists(e.path + "/.git"):
                        n += 1
                except OSError:
                    pass
    except OSError:
        pass
    _repo_cache[d] = n
    return n


def in_git_repo(d):
    while d and d not in ("/", HOME):
        if os.path.exists(d + "/.git"):
            return True
        d = os.path.dirname(d)
    return False


def cwd_high_reason(cwd):
    if cwd is None or under(cwd, SCRATCH_ROOTS):
        return None
    if cwd in ("/", HOME, HOME + "/repo"):
        return "cwd is %s" % cwd
    if in_git_repo(cwd):
        return None
    n = repo_count(cwd)
    if n >= 2:
        return "cwd holds %d git repos" % n
    return None


def fmt_age(s):
    s = int(s)
    if s >= 3600:
        return "%dh%02dm" % (s // 3600, s % 3600 // 60)
    return "%dm%02ds" % (s // 60, s % 60)


def main():
    ap = argparse.ArgumentParser(description="read-only agent process patrol")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--minutes", type=float, default=5.0, help="age threshold N (default 5)")
    ap.add_argument("--sample", type=float, default=2.0, help="CPU sample gap seconds")
    a = ap.parse_args()
    limit = a.minutes * 60
    procs = snapshot()
    me = os.getpid()
    hits = []  # (code, pid, detail)

    for p in procs.values():
        if p["pid"] == me:
            continue
        parent = procs.get(p["ppid"])
        shell = p["comm"] in SHELLS
        under_shell = bool(parent and parent["comm"] in SHELLS)
        chain, has_agent = ancestors(procs, p)
        p["chain"], p["has_agent"] = chain, has_agent
        agent = is_agent(p)
        # 1 cwd-high
        if (shell or under_shell) and has_agent and not agent:
            r = cwd_high_reason(p["cwd"])
            if r:
                hits.append(("cwd-high", p["pid"], r))
        # 3 orphan
        if (p["ppid"] == 1 or (parent and parent["comm"] == "systemd")) and \
                (shell or p["comm"].startswith("python") or p["comm"] in ("node", "bun")) \
                and p["age"] > limit and any(h in p["cmd"] for h in ORPHAN_HINTS):
            hits.append(("orphan", p["pid"], "parent=%s" % (parent["comm"] if parent else 1)))
        # 4 danger-queued
        if not agent and not under(p["cwd"], SCRATCH_ROOTS):
            for name, rx in DANGER:
                if rx.search(p["cmd"]):
                    hits.append(("danger-queued", p["pid"], name))
                    break

    # 2 stuck-child: candidates, then sample CPU twice
    cand = [p for p in procs.values()
            if p["pid"] != me and p["ppid"] in procs and procs[p["ppid"]]["comm"] in SHELLS
            and not p["kids"] and p["comm"] not in SHELLS and not is_agent(p)
            and p["age"] > limit and p.get("has_agent")]
    if cand:
        time.sleep(a.sample)
        for p in cand:
            st = read_stat(p["pid"])
            if st and st["start"] == p["start"] and st["ticks"] - p["ticks"] == 0:
                hits.append(("stuck-child", p["pid"], "0 cpu ticks in %.1fs, state %s" % (a.sample, st["state"])))

    # score and sort
    per_pid = {}
    for c, pid, d in hits:
        per_pid.setdefault(pid, set()).add(c)
    rows = []
    for c, pid, d in hits:
        p = procs[pid]
        score = BASE[c] + 5 * (len(per_pid[pid]) - 1) + min(p["age"] / 60.0, 60) * 0.1
        if c == "stuck-child":
            par = per_pid.get(p["ppid"], set())
            if par & {"cwd-high", "danger-queued"}:
                score += 30
        rows.append({"code": c, "pid": pid, "age_s": int(p["age"]), "age": fmt_age(p["age"]),
                     "cwd": redact(p["cwd"] or "?"), "ancestors": p["chain"],
                     "cmd": redact(p["cmd"])[:80], "detail": d, "why": EXPLAIN[c],
                     "score": round(score, 1)})
    rows.sort(key=lambda r: -r["score"])

    if a.json:
        print(json.dumps(rows, indent=1))
    elif not rows:
        print("nothing to report")
    else:
        for r in rows:
            print("%-13s %7d %7s cwd=%s via=%s | %s  [%s]" % (
                r["code"], r["pid"], r["age"], r["cwd"],
                "<".join(r["ancestors"]) or "-", r["cmd"], r["detail"]))
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
