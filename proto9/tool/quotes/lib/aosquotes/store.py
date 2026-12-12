"""store: find the quotes files and read them -- the parts (aos-原話/第N段起.md), their segments, and the table of parts in the entry file (aos-原話.md)."""
import os
import re

ENTRY = "aos-原話.md"
PARTS = "aos-原話"
LIMIT = 10240                                      # a part over this takes no new segment (the entry file's rule 2)
PART_RE = re.compile(r"^第(\d+)段起\.md$")
HEAD_RE = re.compile(r"^- 第 (\d+) 段")
ROW_RE = re.compile(r"^\| \[([^\]]*)\]\(aos-原話/([^)]*)\) \| ([^|]*?) \| (.*) \|$")


class QuotesError(Exception):
    """One error line: code and reason."""
    def __init__(self, code, reason):
        Exception.__init__(self, reason)
        self.code = code
        self.reason = reason


def find_root(given=None):
    """The folder holding aos-原話.md and aos-原話/: given (--root), else $QUOTES_ROOT, else proto9/spec of the repo this file is in."""
    root = given or os.environ.get("QUOTES_ROOT") or ""
    if not root:
        d = os.path.dirname(os.path.realpath(__file__))
        while d != os.path.dirname(d):
            for cand in (os.path.join(d, "spec"), os.path.join(d, "proto9", "spec")):
                if os.path.isfile(os.path.join(cand, ENTRY)):
                    return cand
            d = os.path.dirname(d)
        raise QuotesError("RootMissing", "no proto9/spec/%s above %s; give --root or QUOTES_ROOT" % (ENTRY, os.path.dirname(os.path.realpath(__file__))))
    root = os.path.abspath(root)
    if not os.path.isfile(os.path.join(root, ENTRY)) or not os.path.isdir(os.path.join(root, PARTS)):
        raise QuotesError("RootMissing", "%s has no %s and %s/" % (root, ENTRY, PARTS))
    return root


def read_text(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def split_head(line):
    """'- 第 N 段（head）rest' -> (n, head, quote). head is what is in the first parentheses (nested ones kept);
    quote is the rest without a leading '：', and without the outer 「」 when it is one 「…」."""
    m = HEAD_RE.match(line)
    n = int(m.group(1))
    rest = line[m.end():]
    head = ""
    if rest.startswith("（"):
        depth = 0
        for i, ch in enumerate(rest):
            if ch == "（":
                depth += 1
            elif ch == "）":
                depth -= 1
                if depth == 0:
                    head, rest = rest[1:i], rest[i + 1:]
                    break
    if not rest.startswith("「"):
        rest = rest.lstrip("：").lstrip()
    quote = rest[1:-1] if len(rest) >= 2 and rest.startswith("「") and rest.endswith("」") else rest
    return n, head, quote


def reading_of(line):
    """A line under a segment -> its reading: two spaces off, then '- ' off if it is there."""
    r = line[2:]
    return r[2:] if r.startswith("- ") else r


class Segment:
    def __init__(self, part, line, lines):
        self.file = part
        self.line = line                           # 1-based line of the head in the part
        self.lines = lines                         # the raw lines, head first, no newline
        self.n, self.head, self.quote = split_head(lines[0])
        self.readings = [reading_of(x) for x in lines[1:]]

    def text(self):
        return "".join(x + "\n" for x in self.lines)

    def as_json(self):
        return {"n": self.n, "file": self.file, "line": self.line, "head": self.head,
                "quote": self.quote, "readings": self.readings}


class Part:
    def __init__(self, root, name):
        self.name = name
        self.path = os.path.join(root, PARTS, name)
        self.start = int(PART_RE.match(name).group(1))
        self.raw = read_text(self.path)
        self.size = len(self.raw.encode("utf-8"))
        self.lines = self.raw.split("\n")
        if self.lines and self.lines[-1] == "":
            self.lines.pop()
        self.segments = []
        i = 0
        while i < len(self.lines):
            if HEAD_RE.match(self.lines[i]):
                j = i + 1
                while j < len(self.lines) and self.lines[j].startswith(" ") and self.lines[j].strip():
                    j += 1                         # a segment: its head and the indented lines under it, up to a blank or unindented line
                self.segments.append(Segment(name, i + 1, self.lines[i:j]))
                i = j
            else:
                i += 1


class Quotes:
    """Everything read once: parts sorted by their start number, all segments in that order, the entry's table rows."""
    def __init__(self, root):
        self.root = root
        self.entry_path = os.path.join(root, ENTRY)
        names = [x for x in os.listdir(os.path.join(root, PARTS)) if PART_RE.match(x)]
        self.parts = sorted((Part(root, x) for x in names), key=lambda p: p.start)
        self.segments = [s for p in self.parts for s in p.segments]
        self.entry = read_text(self.entry_path)
        self.rows = table_rows(self.entry)

    def newest(self):
        return max((s.n for s in self.segments), default=0)

    def by_number(self):
        d = {}
        for s in self.segments:
            d.setdefault(s.n, s)                   # a duplicate: the first one (check reports the rest)
        return d


def table_rows(entry):
    """The rows of the table under '## 原話' in the entry: (line index, label, file name, range, date). Other rows ignored."""
    rows = []
    lines = entry.split("\n")
    inside = False
    for i, l in enumerate(lines):
        if l.startswith("## "):
            inside = l.strip() == "## 原話"
            continue
        m = ROW_RE.match(l) if inside else None
        if m:
            rows.append((i, m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()))
    return rows


def parse_numbers(tokens):
    """['448', '450-452'] -> [448, 450, 451, 452]; also '450～452'. Raises QuotesError on anything else."""
    out = []
    for t in tokens:
        for w in t.replace(",", " ").split():
            m = re.match(r"^(\d+)(?:[-～~](\d+))?$", w)
            if not m:
                raise QuotesError("ArgumentsBad", "%r is not a segment number or a range N-M" % w)
            a = int(m.group(1))
            b = int(m.group(2)) if m.group(2) else a
            if b < a:
                raise QuotesError("ArgumentsBad", "range %s goes down" % w)
            if b - a > 10000:
                raise QuotesError("ArgumentsBad", "range %s is too long" % w)
            out.extend(range(a, b + 1))
    if not out:
        raise QuotesError("ArgumentsBad", "give a segment number, several, or a range N-M")
    return out


def get(q, numbers):
    """(segments found, numbers missing), in the order asked."""
    d = q.by_number()
    found = [d[n] for n in numbers if n in d]
    missing = [n for n in numbers if n not in d]
    return found, missing


def missing_reason(q, missing):
    shown = ", ".join(map(str, missing[:10])) + (" ... (%d in all)" % len(missing) if len(missing) > 10 else "")
    return "no segment %s (the newest is %d; quotes ls lists the parts)" % (shown, q.newest())


def cut(s, k):
    return s if len(s) <= k else s[:k - 1] + "…"


def find(q, words, everything=False):
    """Segments holding every word (case not counted): in the quote only, or with everything=True in the whole segment."""
    ws = [w.casefold() for w in words]
    out = []
    for s in q.segments:
        hay = ("\n".join(s.lines) if everything else s.quote).casefold()
        if all(w in hay for w in ws):
            out.append(s)
    return out


def find_line(s):
    return "%d\t%s:%d\t%s\t%s" % (s.n, s.file, s.line, cut(s.head, 40), cut(s.quote, 60))
