"""append: add one segment at the end of the newest part, or open a new part when the newest is over 10240 bytes; under a lock on the aos-原話/ folder, each file written to a temporary file and renamed."""
import errno
import fcntl
import os
import time

from .store import LIMIT, PARTS, PART_RE, Quotes, QuotesError
from .check import OPEN

FIELDS = {"when": True, "where": False, "context": False, "quote": True, "readings": True, "expect": False}
WAIT = 20                                          # seconds to wait for another append to finish


def validate(a):
    """The JSON object of an append -> the same, checked. Every text one line: the parts keep a segment's head on one
    line and each reading on its own line, so a newline cannot be kept as it is -- refused, not joined."""
    if not isinstance(a, dict):
        raise QuotesError("ArgumentsBad", "the input must be a JSON object")
    extra = sorted(k for k in a if k not in FIELDS and k != "dry_run")
    if extra:
        raise QuotesError("ArgumentsBad", "unknown key %s (known: %s)" % (", ".join(extra), ", ".join(FIELDS)))
    for k, need in FIELDS.items():
        if need and k not in a:
            raise QuotesError("ArgumentsBad", "missing %s (required)" % k)
    for k in ("when", "where", "context", "quote"):
        v = a.get(k, "")
        if not isinstance(v, str):
            raise QuotesError("ArgumentsBad", "%s must be a string" % k)
    if "expect" in a and (not isinstance(a["expect"], int) or isinstance(a["expect"], bool)):
        raise QuotesError("ArgumentsBad", "expect must be an integer")
    rs = a["readings"]
    if not isinstance(rs, list) or not rs or not all(isinstance(r, str) and r.strip() for r in rs):
        raise QuotesError("ArgumentsBad", "readings must be a list of at least one non-empty string (each one line under the segment, e.g. \"→ what it changed\")")
    if not a["when"].strip() or not a["quote"]:
        raise QuotesError("ArgumentsBad", "when and quote must not be empty")
    for k in ("when", "where", "context", "quote"):
        if "\n" in a.get(k, "") or "\r" in a.get(k, ""):
            raise QuotesError("Multiline", "%s holds a line break; a segment is one line in the parts (the existing quotes join a multi-line message into one line), so join it yourself, e.g. with a space or ／, and say so in a reading" % k)
    for r in rs:
        if "\n" in r or "\r" in r:
            raise QuotesError("Multiline", "a reading holds a line break; give each line as its own item of readings (start an item with two spaces to nest it)")
    head = "%s，%s。%s" % (a["when"], a.get("where", ""), a.get("context", ""))
    depth = 0
    for ch in head:
        depth += {"（": 1, "）": -1}.get(ch, 0)
        if depth < 0:
            break
    if depth != 0:
        raise QuotesError("ArgumentsBad", "when, where and context together must have matched full-width parentheses （）: they go inside the segment's （…）, and an unmatched one would cut it in the wrong place")
    return a


def head_text(a):
    """（when，where。context他說：） as the parts write it. A context ending in '：' (他答：, 接第 N 段：) is taken as it is."""
    when, where, ctx = a["when"].strip(), a.get("where", "").strip(), a.get("context", "").strip()
    out = when + ("，" + where if where else "")
    if ctx.endswith("："):
        return out + "。" + ctx
    if ctx:
        return out + "。" + ctx + ("" if ctx[-1] in "。！？；" else "。") + "他說："
    return out + "。他說："


def segment_text(n, a):
    lines = ["- 第 %d 段（%s）「%s」" % (n, head_text(a), a["quote"])]
    for r in a["readings"]:
        lines.append(("  " + r) if r.startswith(" ") else ("  - " + r))
    return "".join(x + "\n" for x in lines)


def _lock(folder):
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    end = time.time() + WAIT
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError as e:
            if e.errno not in (errno.EAGAIN, errno.EACCES) or time.time() > end:
                os.close(fd)
                raise QuotesError("Busy", "another append held the lock on %s for over %d s; try again" % (folder, WAIT))
            time.sleep(0.05)


def _write(path, text, like=None):
    """Write the whole file to a temporary file next to it, fsync, rename over it (no half-written file is ever seen)."""
    tmp = os.path.join(os.path.dirname(path), ".%s.tmp-%d" % (os.path.basename(path), os.getpid()))
    mode = os.stat(like or path).st_mode & 0o7777 if os.path.exists(like or path) else 0o644
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.rename(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def plan(q, a):
    """What an append would write: (n, part name, [(path, new text, what)], segment text)."""
    n = q.newest() + 1
    if "expect" in a and a["expect"] != n:
        raise QuotesError("ExpectMismatch", "expected to write segment %d but the next one is %d (someone appended first?); read it with quotes get %d and try again" % (a["expect"], n, n - 1))
    seg = segment_text(n, a)
    if not q.parts:
        raise QuotesError("FormatBad", "no 第N段起.md part in %s/" % PARTS)
    last = q.parts[-1]
    if last.size <= LIMIT:
        text = last.raw if last.raw.endswith("\n") or not last.raw else last.raw + "\n"
        return n, last.name, [(last.path, text + seg, "append segment %d to %s" % (n, last.name))], seg
    name = "第%d段起.md" % n
    new = "aos 規範原話檔的分件：第 %d 段起。\n← [aos-原話](../aos-原話.md)｜上一份 [%s](%s)\n\n" % (n, last.name[:-3], last.name)
    lines = last.raw.split("\n")
    if len(lines) < 2 or not lines[1].startswith("←"):
        raise QuotesError("FormatBad", "%s line 2 is not a navigation line; cannot add 下一份 to it" % last.name)
    if "下一份" in lines[1]:
        raise QuotesError("FormatBad", "%s line 2 already has a 下一份 although it is the newest part; run quotes check" % last.name)
    lines[1] += "｜下一份 [%s](%s)" % (name[:-3], name)
    rows = [r for r in q.rows if PART_RE.match(r[2])]
    if not rows or rows[-1][2] != last.name:
        raise QuotesError("FormatBad", "the last row of the table in aos-原話.md is not %s; run quotes check" % last.name)
    li, label, _, rng, date = rows[-1]
    elines = q.entry.split("\n")
    end = rng
    if rng.endswith("～" + OPEN):
        end = rng[:-len(OPEN)] + str(n - 1)
    elines[li] = "| [%s](aos-原話/%s) | %s | %s |" % (label, last.name, end, date)
    elines.insert(li + 1, "| [%s](aos-原話/%s) | %d～%s | %s |" % (name[:-3], name, n, OPEN, a["when"].split()[0]))
    path = os.path.join(q.root, PARTS, name)
    return n, name, [
        (path, new + seg, "create %s (%s is %d bytes, over %d) with segment %d" % (name, last.name, last.size, LIMIT, n)),
        (last.path, "\n".join(lines), "add 下一份 to line 2 of %s" % last.name),
        (q.entry_path, "\n".join(elines), "close the row of %s (%s) and add a row for %s in aos-原話.md" % (last.name, end, name)),
    ], seg


def append(root, a, dry_run=False):
    """Append one segment; returns the lines to print (the 'appended N part' line, or with dry_run what would be written)."""
    validate(a)
    fd = _lock(os.path.join(root, PARTS))
    try:
        q = Quotes(root)
        n, name, writes, seg = plan(q, a)
        if dry_run:
            out = ["would append %d %s" % (n, name)] + ["would %s" % w[2] for w in writes]
            return out + ["--- segment %d:" % n] + seg.rstrip("\n").split("\n")
        for path, text, _ in writes:
            if not os.path.exists(path):
                like = writes[1][0] if len(writes) > 1 else None
                _write(path, text, like)
            else:
                _write(path, text)
        return ["appended %d %s" % (n, name)]
    finally:
        os.close(fd)
