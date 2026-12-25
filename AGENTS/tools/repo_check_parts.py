# repo_check_parts: the git and file parts of repo-check; each part returns its page lines and appends its findings (things wrong) to a list.
import datetime
import os
import re
import subprocess
import time

BIG = 8192
# 鐘的上限：wrapup 120 秒、morning 180 秒。頁（不含 tree）最多 PAGE_BUDGET 秒，tree 收在 TREE_END 秒前，再加寄信 30 秒
PAGE_BUDGET, TREE_END = 80, 145
START = time.monotonic()


def left(cap):
    """這一步最多能等幾秒：cap 與頁剩下的時間取小。"""
    return min(cap, PAGE_BUDGET - (time.monotonic() - START))


def git(repo, *args, timeout=10):
    """回 (返回碼, stdout)；跑不起來回 (None, 說明)。"""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_SSH_COMMAND=os.environ.get(
        "GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=15"))
    t = left(timeout)
    if t < 1:
        return None, "skipped: time budget (%ds) used up" % PAGE_BUDGET
    try:  # quotepath=off：中文檔名照原樣印
        p = subprocess.run(["git", "-c", "core.quotepath=off", "-C", repo, *args], capture_output=True,
                           text=True, stdin=subprocess.DEVNULL, env=env, timeout=t)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    return p.returncode, p.stdout if p.returncode == 0 else (p.stderr.strip() or p.stdout.strip())


def last_line(s):
    s = (s or "").strip().splitlines()
    return s[-1] if s else "no output"


def sync_part(repo, fd):
    out = []
    rc, msg = git(repo, "fetch", "origin", timeout=45)  # 只 fetch；這支腳本沒有拉的路
    fetched = rc == 0
    if not fetched:
        out.append("fetch origin: FAILED (%s)" % last_line(msg))
        fd.append("fetch origin failed: %s" % last_line(msg))
    rc, br = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    br = br.strip() if rc == 0 else "unknown"
    if br != "main":
        out.append("branch: %s (not main)" % br)
        fd.append("branch is %s, not main" % br)
    rc, cnt = git(repo, "rev-list", "--left-right", "--count", "HEAD...origin/main")
    if rc == 0 and len(cnt.split()) == 2:
        mine, theirs = cnt.split()
        out.append("local ahead (not pushed): %s" % mine)
        out.append("remote ahead (not pulled): %s" % (theirs if fetched else "unknown (fetch failed)"))
    else:
        out.append("local/remote ahead: unknown (%s)" % last_line(cnt))
        fd.append("git could not count ahead/behind: %s" % last_line(cnt))
    rc, st = git(repo, "status", "--porcelain")
    if rc == 0:
        lines = [l for l in st.splitlines() if l.strip()]
        new = sum(1 for l in lines if l.startswith("??"))
        out.append("uncommitted: %d (%d changed, %d untracked)" % (len(lines), len(lines) - new, new))
    else:
        out.append("uncommitted: unknown (%s)" % last_line(st))
        fd.append("git status failed: %s" % last_line(st))
    return out


def basis_of(msg):
    """commit 訊息裡「依據：」那一句，到「；線」或行尾為止。"""
    i = msg.find("依據：")
    if i < 0:
        return "(no basis line)"
    s = msg[i + 3:].splitlines()[0] if msg[i + 3:].strip() else ""
    s = re.split(r"；線 ", s)[0].strip()
    return s[:160] + ("…" if len(s) > 160 else "")


def commits_part(repo, day, fd):
    d0 = datetime.datetime.strptime(day, "%Y-%m-%d")
    d1 = d0 + datetime.timedelta(days=1)
    rc, log = git(repo, "log", "HEAD", "--since=" + d0.strftime("%Y-%m-%d 00:00"),
                  "--until=" + d1.strftime("%Y-%m-%d 00:00"), "--format=%h%x1f%s%x1f%B%x1e")
    if rc != 0:
        fd.append("git log failed for %s: %s" % (day, last_line(log)))
        return ["commits on %s: unknown (%s)" % (day, last_line(log))]
    recs = [r.strip("\n").split("\x1f", 2) for r in log.split("\x1e") if r.strip()]
    out = ["commits on %s: %d" % (day, len(recs))]
    for h, subj, body in (r for r in recs if len(r) == 3):
        out.append("- %s %s%s" % (h, subj[:40], "…" if len(subj) > 40 else ""))
        out.append("    basis: %s" % basis_of(body))
        if "依據：" not in body:
            fd.append("commit %s has no 「依據：」: %s" % (h, subj[:40]))
    return out


def quotes_part(repo, day):
    f = os.path.join(repo, "thinking", "quotes", "aos-濃縮版原話", "README.md")
    try:
        heads = [l.rstrip() for l in open(f, encoding="utf-8") if l.startswith("## ")]
    except OSError as e:
        return ["quotes: unknown (%s)" % e.strerror]
    if not heads:
        return ["quotes: no '## ' entry"]
    today = heads[-1][3:].startswith(day[5:])
    return ["quotes last entry: %s (%s)" % (heads[-1][3:], "today" if today else "NOT today")]


def day_index_part(repo, day, fd):
    d = os.path.join(repo, "thinking", day[:7], day[8:10])
    if not os.path.isdir(d):
        return ["day folder thinking/%s/%s: none" % (day[:7], day[8:10])]
    subs = sorted(n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)))
    try:
        idx = open(os.path.join(d, "README.md"), encoding="utf-8").read()
    except OSError:
        fd.append("day index thinking/%s/%s/README.md is missing (%d folders)" % (day[:7], day[8:10], len(subs)))
        return ["day index thinking/%s/%s/README.md: MISSING (%d folders)" % (day[:7], day[8:10], len(subs))]
    miss = [n for n in subs if "(%s/" % n not in idx]
    out = ["day index: %d folders, %d without a row" % (len(subs), len(miss))]
    if miss:
        fd.append("day index: %d folder(s) without a row: %s" % (len(miss), ", ".join(miss)))
    return out + ["- missing row: %s" % n for n in miss]


def big_md_part(repo, fd):
    big = []
    for top in ("AGENTS",):
        for dp, dns, fns in os.walk(os.path.join(repo, top)):
            dns[:] = [x for x in dns if not x.startswith(".") and x not in ("inbox", "source")]      # old letters; aos definitions
            for n in fns:
                p = os.path.join(dp, n)
                if n.endswith(".md") and os.path.isfile(p) and os.path.getsize(p) > BIG:
                    big.append((os.path.relpath(p, repo), os.path.getsize(p)))
    if big:
        fd.append("%d md over %d bytes in AGENTS: %s" % (len(big), BIG, ", ".join(b[0] for b in sorted(big))))
    return ["md over %d bytes in AGENTS: %d" % (BIG, len(big))] + \
        ["- %s %d" % b for b in sorted(big)]
