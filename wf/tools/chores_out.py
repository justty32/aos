# chores_out: shared by repo-check, tree-check, scratch-sweep: write the page to a file, mail one short letter when there are findings.
import datetime
import os
import subprocess
import sys

FYI = "FYI only, no reply needed; keep it until the user comes."
MAX_LISTED = 20


def write_page(path, text):
    """Write text to path (parents made) via a temp file in the same folder + os.replace. None, or an error string."""
    path = os.path.abspath(os.path.expanduser(path))
    tmp = "%s.tmp.%d" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return "cannot write %s: %s" % (path, e.strerror or e)
    return None


def mail_env_error(script):
    """English error string when --mail-to cannot work (AOS_HOME or AOS_AGENT_SELF missing), else None."""
    for k in ("AOS_HOME", "AOS_AGENT_SELF"):
        if not os.environ.get(k):
            return "%s: --mail-to needs $%s in the environment (run it from an agent's timer or tool)" % (script, k)
    return None


def mail_findings(to, script, findings, page_path):
    """Send ONE letter about the findings (caller: findings is not empty). Return 0 sent, 1 failed."""
    env = {k: os.environ[k] for k in ("HOME", "PATH", "AOS_HOME", "AOS_AGENT_SELF") if k in os.environ}
    n = len(findings)
    title = "%s %s: %d finding(s)" % (script, datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), n)
    body = [FYI, "", "%d finding(s):" % n] + ["- " + f for f in findings[:MAX_LISTED]]
    if n > MAX_LISTED:
        body.append("- … and %d more" % (n - MAX_LISTED))
    body.append("full page: " + (page_path if page_path else "not written (run %s -o FILE)" % script))
    cmd = [os.path.join(env["AOS_HOME"], "bin", "aos"), "req", env["AOS_AGENT_SELF"], "agent", "mail", "send",
           "--to", to, "--status", "DONE", "--topic", "chores", title]
    try:
        p = subprocess.run(cmd, env=env, input="\n".join(body) + "\n", capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        print("%s: mail send failed: %s" % (script, e), file=sys.stderr)
        return 1
    if p.returncode != 0:
        print("%s: mail send failed (exit %d): %s" % (script, p.returncode, (p.stdout + p.stderr).strip()),
              file=sys.stderr)
        return 1
    return 0
