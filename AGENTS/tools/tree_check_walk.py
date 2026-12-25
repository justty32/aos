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
USER_NODE_RE = re.compile(r"^user-node (/.*) \((AOS_USER_KERNEL|nearest kernel/procs/user)\)$")
UTC = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
NORMAL_FORMS = tuple(re.compile(p.replace("<UTC>", UTC)) for p in (  # status 第一行以外的正常行，整行照格式才算
    # aos-spec/agent impl.md, "agent status"
    r"round: [^ ,]+(,[^ ,]+)* (llm|tool .+|hook \S+) since <UTC> step [1-9]\d*( deadline <UTC>)?",
    # aos-spec/agent impl.md, "agent status"
    r"compacting: (waiting for a stop between steps|before_llm hooks|waiting for the screen|model call) since <UTC>, asked <UTC>, gives up at <UTC>",
    # aos-spec/agent impl.md, "agent status"
    r"compacting: replacing history since <UTC>, asked <UTC>",
    # aos-spec/agent/eca impl/background.md, "The status line"
    r"background: .+ since <UTC>(: \d+ \(.*\))?",
    # aos-spec/agent/eca impl/yield.md, "The lines shown"
    r"yielded: (no round|[^ ,]+( [^ ,]+)*) since <UTC> \(a person has the screen(; cut after \d+ s)?\)"
    r"(, 1 message waits|, \d+ messages wait)?; (it runs|they run) after the screen is left( or (\d+ min|\d+(\.\d+)? s) quiet)?",
    # aos-spec/agent/attention main-user.md, "user-state"
    r"user-state (afk \(never set\)|(afk|back) since <UTC> \(set by .+\))",
))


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


def user_node(line):
    """status 那行 user-node（aos-spec/agent/attention）：回 (path, how)，不是這個樣子回 None。"""
    m = USER_NODE_RE.match(line.strip())
    return (m.group(1), m.group(2)) if m else None


def odd_status(lines):
    """看 agent status 的各行：回 (state, odd)。state 是不正常的第一行（正常回 None），odd 是認不得的其餘行。"""
    later = [l.strip() for l in lines[1:] if l.strip()]
    odd = [l for l in later if not user_node(l) and not any(r.fullmatch(l) for r in NORMAL_FORMS)]
    fine = lines[0] in ("idle", "busy") or (  # paused 只有在 compact 時算正常
        lines[0] == "paused" and any(l.startswith("compacting: ") and l not in odd for l in later))
    return (None if fine else lines[0]), odd


def check_user_nodes(page):
    """每個不同的 user node 路徑只問一次 attention status；回頁上那幾行，問題與問不到記進 page。"""
    lines, asked = ["user nodes: %d" % len(page.user_nodes)], {}
    for (path, how), who in page.user_nodes.items():
        if path not in asked:
            named = [w for (p, _), ws in page.user_nodes.items() if p == path for w in ws]
            rc, out = aos(path, "attention", "status") if os.path.isdir(path) else (127, "not found")
            asked[path] = "attention answers" if rc == 0 else "reachable, takes no attention calls"
            if rc in (125, 126, 127):
                asked[path] = "NOT reachable"
                page.problems.append("user node %s: %s (named by %s, %d agents)" % (path, out, named[0], len(named)))
            elif rc is None:
                asked[path] = "unknown"
                page.unknown.append("user node %s: %s (named by %s, %d agents)" % (path, out, named[0], len(named)))
        lines.append("- %s (%s): %d agents, %s" % (path, how, len(who), asked[path]))
    return lines


class Page:
    def __init__(self):
        self.problems, self.unknown = [], []
        self.kernels = self.procs = self.agents = self.running = 0
        self.targets = 0
        self.user_nodes = {}  # (path, how) -> 指到它的 agent（where）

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
