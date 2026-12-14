"""append: add one segment at the end of the newest part, or open a new part when the segment would take the newest over 8192 bytes (counting the 下一份 link it gets then); refuse the same quote with the same when as one of the newest 20 segments (a resent request) unless "again"; finish a split an earlier append left half done; under a lock on the aos-原話/ folder, each file written to a temporary file and renamed."""
import errno
import fcntl
import os
import re
import time

from .store import ENTRY, LIMIT, PARTS, PART_RE, Quotes, QuotesError
from .check import OPEN

FIELDS = {"when": True, "where": False, "context": False, "quote": True, "readings": False, "expect": False, "again": False}
WAIT = 20                                          # seconds to wait for another append to finish
RECENT = 20                                        # how many of the newest segments a new one is compared with (Duplicate)


def validate(a):
    """The JSON object of an append -> the same, checked. Every text one line: the parts keep a segment's head on one
    line and each reading on its own line, so a newline cannot be kept as it is -- refused, not joined."""
    if not isinstance(a, dict):
        raise QuotesError("ArgumentsBad", "the input must be a JSON object")
    extra = sorted(k for k in a if k not in FIELDS and k != "dry_run")
    if extra:
        raise QuotesError("ArgumentsBad", "unknown key %s (known: %s)" % (", ".join(extra), ", ".join(FIELDS)))
    for k in ("when", "where", "context", "quote"):  # a line break first: it says the most about what to do
        v = a.get(k)
        if isinstance(v, str) and ("\n" in v or "\r" in v):
            raise QuotesError("Multiline", "%s holds a line break; a segment is one line in the parts (the existing quotes join a multi-line message into one line), so join it yourself, e.g. with a space or ／, and say so in a reading" % k)
    rs = a.get("readings")
    for i, r in enumerate(rs if isinstance(rs, list) else []):
        if isinstance(r, str) and ("\n" in r or "\r" in r):
            raise QuotesError("Multiline", "a reading (readings[%d]) holds a line break; give each line as its own item of readings (start an item with two spaces to nest it)" % i)
    for k, need in FIELDS.items():
        if need and k not in a:
            raise QuotesError("ArgumentsBad", "missing %s (required)" % k)
    for k in ("when", "where", "context", "quote"):
        v = a.get(k, "")
        if not isinstance(v, str):
            raise QuotesError("ArgumentsBad", "%s must be a string" % k)
    if "expect" in a and (not isinstance(a["expect"], int) or isinstance(a["expect"], bool)):
        raise QuotesError("ArgumentsBad", "expect must be an integer")
    if "again" in a and not isinstance(a["again"], bool):
        raise QuotesError("ArgumentsBad", "again must be true or false")
    rs = a.get("readings", [])
    if not isinstance(rs, list) or not all(isinstance(r, str) and r.strip() for r in rs):
        raise QuotesError("ArgumentsBad", "readings must be a list of non-empty strings (optional; each one line under the segment, only to correct a typo or to stop a misreading)")
    if not a["when"].strip() or not a["quote"]:
        raise QuotesError("ArgumentsBad", "when and quote must not be empty")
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
    """when，where。context as the parts write it inside the segment's （…） (user 12-14: the date, 家機 or 公司, and at
    most one sentence of what came before); a trailing 。 or ： of the context is dropped."""
    when, where, ctx = a["when"].strip(), a.get("where", "").strip(), a.get("context", "").strip().rstrip("。：")
    out = when + ("，" + where if where else "")
    return out + ("。" + ctx if ctx else "")


def segment_text(n, a):
    lines = ["- 第 %d 段（%s）「%s」" % (n, head_text(a), a["quote"])]
    for r in a.get("readings", []):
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


def _date(head):
    """The date for a new row of the table: the first word of when ("12-04 08:00" -> "12-04")."""
    return re.split(r"[\s，。]", head.strip(), 1)[0]


def _close_and_add(q, rows, prev, end_n, name, start, date):
    """The entry's text with prev's row closed at end_n (if it says （還在寫）) and a row for name right under it."""
    li, label, _, rng, pdate = rows[-1]
    elines = q.entry.split("\n")
    end = rng[:-len(OPEN)] + str(end_n) if rng.endswith("～" + OPEN) else rng
    elines[li] = "| [%s](%s) | %s | %s |" % (label, prev.name, end, pdate)
    elines.insert(li + 1, "| [%s](%s) | %d～%s | %s |" % (name[:-3], name, start, OPEN, date))
    return "\n".join(elines), end


def _next_link(name):
    return "｜下一份 [%s](%s)" % (name[:-3], name)


def _add_next(prev, name):
    """prev's text with ｜下一份 to name added to its line 2."""
    lines = prev.raw.split("\n")
    lines[1] += _next_link(name)
    return "\n".join(lines)


def unfinished(q):
    """An earlier append that opened a new part writes three files, in this order: (1) the new part, (2) the entry's
    table, (3) 下一份 on line 2 of the part before. Killed in between, (1) is there (get, find, ls already see the
    segment) and (2) or (3) is missing (check reports it). -> [(path, new text, what)] that finishes it; [] if nothing to."""
    if len(q.parts) < 2:
        return []
    last, prev = q.parts[-1], q.parts[-2]
    if not last.segments:
        return []
    out = []
    rows = [r for r in q.rows if PART_RE.match(r[2])]
    if last.name not in [r[2] for r in rows] and rows and rows[-1][2] == prev.name and prev.segments:
        text, end = _close_and_add(q, rows, prev, prev.segments[-1].n, last.name, last.start, _date(last.segments[0].head))
        out.append((q.entry_path, text, "closed the row of %s (%s) and added a row for %s in %s" % (prev.name, end, last.name, ENTRY)))
    nav = prev.lines[1] if len(prev.lines) > 1 else ""
    if nav.startswith("←") and "下一份" not in nav:
        out.append((prev.path, _add_next(prev, last.name), "added 下一份 to line 2 of %s" % prev.name))
    return out


def duplicate(q, a):
    """The segment among the newest RECENT whose quote and when are the same as a's (a resent request), or None.
    Same quote: equal after taking the white space off both ends, nothing else. Same when: its head starts with when."""
    if a.get("again"):
        return None
    quote = a["quote"].strip()
    for s in sorted(q.segments, key=lambda x: x.n)[-RECENT:][::-1]:
        if s.quote.strip() == quote and s.when_is(a["when"]):
            return s
    return None


def plan(q, a):
    """What an append would write: (n, part name, [(path, new text, what)], segment text). The order of the writes
    is the order unfinished() counts on: the new part, the entry, the part before."""
    n = q.newest() + 1
    d = duplicate(q, a)
    if d:
        raise QuotesError("Duplicate", "the same quote with the same when is already segment %d (%s:%d); nothing written (a resent request? if he really said it again, send it with \"again\": true)" % (d.n, d.file, d.line))
    if "expect" in a and a["expect"] != n:
        raise QuotesError("ExpectMismatch", "expected to write segment %d but the next one is %d (someone appended first?); read it with quotes get %d and try again" % (a["expect"], n, n - 1))
    seg = segment_text(n, a)
    if not q.parts:
        raise QuotesError("FormatBad", "no 第N段起.md part in %s/" % PARTS)
    last = q.parts[-1]
    room = len(_next_link("第%d段起.md" % (n * 10)).encode("utf-8"))  # the 下一份 it gets when the next part opens (one digit to spare)
    if last.size + len(seg.encode("utf-8")) + room <= LIMIT:
        text = last.raw if last.raw.endswith("\n") or not last.raw else last.raw + "\n"
        return n, last.name, [(last.path, text + seg, "append segment %d to %s" % (n, last.name))], seg
    name = "第%d段起.md" % n
    new = "aos 規範原話檔的分件：第 %d 段起。\n← [aos-原話](README.md)｜上一份 [%s](%s)\n\n" % (n, last.name[:-3], last.name)
    if len(last.lines) < 2 or not last.lines[1].startswith("←"):
        raise QuotesError("FormatBad", "%s line 2 is not a navigation line; cannot add 下一份 to it" % last.name)
    if "下一份" in last.lines[1]:
        raise QuotesError("FormatBad", "%s line 2 already has a 下一份 although it is the newest part; run quotes check" % last.name)
    rows = [r for r in q.rows if PART_RE.match(r[2])]
    if not rows or rows[-1][2] != last.name:
        raise QuotesError("FormatBad", "the last row of the table in %s is not %s; run quotes check" % (ENTRY, last.name))
    entry, end = _close_and_add(q, rows, last, n - 1, name, n, _date(a["when"]))
    path = os.path.join(q.root, PARTS, name)
    return n, name, [
        (path, new + seg, "create %s (%s is %d bytes; with segment %d it would be over %d)" % (name, last.name, last.size, n, LIMIT)),
        (q.entry_path, entry, "close the row of %s (%s) and add a row for %s in %s" % (last.name, end, name, ENTRY)),
        (last.path, _add_next(last, name), "add 下一份 to line 2 of %s" % last.name),
    ], seg


def append(root, a, dry_run=False):
    """Append one segment; returns the lines to print (the 'appended N part' line, or with dry_run what would be
    written), after a note line if it first finished a split an earlier append left half done."""
    validate(a)
    fd = _lock(os.path.join(root, PARTS))
    try:
        q = Quotes(root)
        fix = unfinished(q)
        if fix:
            q = Quotes(root, {path: text for path, text, _ in fix})
        n, name, writes, seg = plan(q, a)
        notes = ["note: quotes append: %s an earlier unfinished split (%s)" % ("would finish" if dry_run else "finished", "; ".join(w[2] for w in fix))] if fix else []
        if dry_run:
            out = notes + ["would append %d %s" % (n, name)] + ["would %s" % w[2] for w in writes]
            return out + ["--- segment %d:" % n] + seg.rstrip("\n").split("\n")
        for path, text, _ in fix + writes:
            _write(path, text, None if os.path.exists(path) else q.parts[-1].path)
        return notes + ["appended %d %s" % (n, name)]
    finally:
        os.close(fd)
