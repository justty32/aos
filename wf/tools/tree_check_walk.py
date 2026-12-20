# tree_check_walk: the request, target-check and walk parts of tree-check (talk to a tree read-only, collect problems and unknowns).
import json
import os
import re
import subprocess
import time

AOS_HOME = os.environ.get("AOS_HOME", "")
CLEAN_ENV = {k: os.environ[k] for k in ("HOME", "PATH", "AOS_HOME") if k in os.environ}
NAME_RE = re.compile(r"^\$([A-Za-z_][A-Za-z0-9_]*)(/.*)?$")
TIMEOUT = 10  # 一個請求最多等幾秒
BUDGET = 60  # 全部請求加起來最多幾秒；用完的寫 unknown、頁照印（鐘的上限 120／180 秒，repo-check 等它 100 秒）
START = time.monotonic()


def aos(root, *words):
    """對根基發一個請求；回 (返回碼, stdout)。問不到回 (None, 說明)。"""
    left = BUDGET - (time.monotonic() - START)
    if left < 1:
        return None, "skipped: time budget (%ds) used up" % BUDGET
    try:
        p = subprocess.run([os.path.join(AOS_HOME, "bin", "aos"), "req", root, *words],
                           env=CLEAN_ENV, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=min(TIMEOUT, left))
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    if p.returncode != 0:
        msg = (p.stdout.strip() or p.stderr.strip()).splitlines()
        return p.returncode, msg[-1] if msg else "exit %d" % p.returncode
    return 0, p.stdout


def split_words(line):
    """照 base/req「第一行怎麼寫」切字：空白分隔，以 " 開頭的那塊照 JSON 字串讀。"""
    words, i, n = [], 0, len(line)
    dec = json.JSONDecoder()
    while i < n:
        if line[i].isspace():
            i += 1
            continue
        if line[i] == '"':
            s, i = dec.raw_decode(line, i)
            words.append(s)
        else:
            j = i
            while j < n and not line[j].isspace():
                j += 1
            words.append(line[i:j])
            i = j
    return words


def expand(word):
    """照「帶 $ 的字」換：回 (換好的字, None) 或 (None, 說明)。沒帶 $ 的原樣回。"""
    m = NAME_RE.match(word)
    if not m:
        return word, None
    name = m.group(1)
    if not name.startswith("AOS_"):
        return None, "bad: $%s is never expanded (not AOS_), so this line cannot run" % name
    val = CLEAN_ENV.get(name) if name == "AOS_HOME" else None
    if not val:
        return None, "unknown: needs $%s" % name
    return val + (m.group(2) or ""), None


def check_target(words, base=None):
    """查一行「之後要跑的程式」：回 ("ok"|"missing"|"unknown"|"bad", 說明)。base 是寫在檔裡時那個檔所在的夾。"""
    if not words:
        return "bad", "empty line"
    t, why = expand(words[0])
    if t is None:
        return ("unknown" if why.startswith("unknown") else "bad"), why
    if not os.path.isabs(t):
        if words[0].startswith("$") or base is None:
            return "unknown", "relative target %s, cannot tell where it is from" % words[0]
        t = os.path.normpath(os.path.join(base, t))
    if not os.path.exists(t):
        return "missing", "not found: %s" % t
    if os.path.isfile(t) and not os.access(t, os.X_OK):
        return "missing", "not executable: %s" % t
    # 目標是 aos req <根基> 的，順便看那個根基還在不在（舊路徑最常斷在這裡）
    if os.path.basename(t) == "aos" and len(words) > 2 and words[1] == "req":
        r, why = expand(words[2])
        if r is None:
            return ("unknown" if why.startswith("unknown") else "bad"), "req root: " + why
        if os.path.isabs(r) and not os.path.exists(r):
            return "missing", "req root not found: %s" % r
    return "ok", ""


class Page:
    def __init__(self):
        self.problems, self.unknown = [], []
        self.kernels = self.procs = self.agents = self.running = 0
        self.targets = 0

    def target(self, where, what, words, base=None):
        self.targets += 1
        st, why = check_target(words, base)
        if st in ("missing", "bad"):
            self.problems.append("%s: %s %s (%s)" % (where, what, why, " ".join(words)))
        elif st == "unknown":
            self.unknown.append("%s: %s %s" % (where, what, why))


def ext_of(path):
    rc, out = aos(path, "ext", "ls")
    if rc == 0:
        return out.split()
    try:  # 停著的問不到，退回讀 meta.json
        with open(os.path.join(path, "meta.json")) as f:
            return list(json.load(f).get("ext", []))
    except (OSError, ValueError, AttributeError):
        return None


def ask(page, path, where, *words):
    """發讀的請求；問不到記進 unknown、回 None。"""
    rc, out = aos(path, *words)
    if rc != 0:
        page.unknown.append("%s: %s: %s" % (where, " ".join(words), out))
        return None
    return out


def walk(page, path, where, check_agent, depth=0):
    """path 是一個 kernel 的根基；列它底下每一隻，是 kernel 的再往下走。"""
    page.kernels += 1
    rc, out = aos(path, "kernel", "ls", "-l")
    if rc != 0:
        page.unknown.append("%s: kernel ls -l: %s" % (where or "/", out))
        return
    for l in out.splitlines():
        f = l.split("\t")
        if len(f) < 2:
            continue
        name, state = f[0], f[1]
        src = f[2] if len(f) > 2 else ""
        child = os.path.join(path, "kernel", "procs", name)
        cw = (where + "/" + name) if where else name
        page.procs += 1
        ext = ext_of(child) or []
        if "agent" in ext:
            page.agents += 1
        if state not in ("running", "added"):  # add 進來的照樣去問
            page.problems.append("%s: %s (not checked)" % (cw, state))
            continue
        page.running += 1
        if "agent" in ext:
            check_agent(page, child, cw, src)
        if "kernel" in ext and depth < 20:
            walk(page, child, cw, check_agent, depth + 1)
