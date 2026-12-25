# wf_left: `repo-check --wf-left`: list what on this machine still names the old wf/ paths, one per line, then a count. Read-only.
"""Looked at: tracked files outside thinking/, proto8/, wf/ and AGENTS/'s old letters and history; the git hooks; the links in ~/.local/bin;
the timers and name lists of the agents under ~/aos/run; the private repo beside this one (chores timers, work-ns, system texts).
In this repo a name counts only when it goes through one of the links left at the old place (a page long gone that an old note mentions does not
need wf/); outside, every name counts. A place that cannot be read is listed too: unknown is not zero. What this machine does not have is skipped."""
import os
import re
import subprocess

NAMES = "tools|workflows|source|inbox|public|progress|ws|STRUCTURE|WORKFLOWS|HANDOFF"
# after a "/" only in our own forms: other projects have a wf/ of their own
OLD = re.compile(r"(?:(?<![\w/.:-])|(?<=aos/)|(?<=\.\./)|(?<=root/)|(?<=repo/))wf/(?:%s)(?![A-Za-z0-9_-])" % NAMES)
OLD_LINK = re.compile(r"/aos/wf(?:/|$)")
SKIP = ("thinking/", "proto8/", "wf/", "AGENTS/notes/history/", "AGENTS/inbox/done/")
SELF = ("AGENTS/tools/wf_left.py", "AGENTS/notes/deploy/wf-switch.md", "proto9/test/ns/hide.sh")      # this file; the page on the switch; a test's own tree
RUN_FILES = {"list.json", "ns.json", "timers.json", "system.md", "notes_path"}
RUN_SKIP = {"tmp", "logs", "log", "spool", "steps", "history", "jobs", "node_modules", ".git"}


def through_link(repo, text):
    """True when text ("wf/tools/scratch and so on") starts with a path that is there and goes through a link of the old place.
    wf/ws is left out: what still says so means the old private ground that is gone since 12-17, not AGENTS/ws."""
    parts = re.match(r"[\w\u4e00-\u9fff./-]+", text).group(0).rstrip("./").split("/")
    n = next((n for n in range(2, len(parts) + 1) if os.path.islink(os.path.join(repo, *parts[:n]))), 0)
    return n > 0 and parts[1] != "ws" and os.path.lexists(os.path.join(repo, *parts[:n + 1]))


def scan(path, shown, out, repo=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                m = next((m for m in OLD.finditer(line) if not repo or through_link(repo, line[m.start():])), None)
                if m:
                    out.append("%s:%d: %s" % (shown, n, line[max(0, m.start() - 30):m.end() + 50].strip()))
    except FileNotFoundError:
        pass
    except OSError as e:
        out.append("%s: cannot read (%s)" % (shown, e.strerror))


def tracked(repo, name, out, skip=(), linked=None):
    p = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True)
    if p.returncode:
        out.append("%s: cannot list (git exit %d)" % (name or repo, p.returncode))
        return
    for f in p.stdout.decode("utf-8", "replace").split("\0"):
        full = os.path.join(repo, f)
        if f and not f.startswith(skip) and f not in SELF and os.path.isfile(full) and not os.path.islink(full):
            scan(full, name + f, out, linked)


def left(repo):
    home, out = os.path.expanduser("~"), []
    short = lambda p: "~" + p[len(home):] if p.startswith(home + os.sep) else p
    tracked(repo, "", out, SKIP, repo)
    hooks = os.path.join(repo, ".git", "hooks")
    for n in sorted(os.listdir(hooks)) if os.path.isdir(hooks) else []:
        if not n.endswith(".sample"):
            scan(os.path.join(hooks, n), ".git/hooks/" + n, out)
    links = os.path.join(home, ".local", "bin")
    for n in sorted(os.listdir(links)) if os.path.isdir(links) else []:
        p = os.path.join(links, n)
        if os.path.islink(p) and OLD_LINK.search(os.readlink(p)):
            out.append("%s -> %s" % (short(p), short(os.readlink(p))))
    run = os.path.join(home, "aos", "run")
    lost = lambda e: out.append("%s: cannot read (%s)" % (short(e.filename or run), e.strerror))
    for d, ds, ns in os.walk(run, onerror=lost) if os.path.isdir(run) else []:
        ds[:] = sorted(x for x in ds if x not in RUN_SKIP)
        for n in sorted(RUN_FILES & set(ns)):
            if os.path.isfile(os.path.join(d, n)):      # not a pipe or a sock
                scan(os.path.join(d, n), short(os.path.join(d, n)), out)
    beside = [os.path.join(os.path.dirname(os.path.realpath(repo)), "aos-private"), os.path.join(home, "repo", "aos-private")]
    private = next((p for p in beside if os.path.isdir(p)), None)
    if private:
        tracked(private, "aos-private/", out)
    return out


def main(repo):
    out = left(repo)
    print("\n".join(out + ["%d left" % len(out)]))
    return 0
