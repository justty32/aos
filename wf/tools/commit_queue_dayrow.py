"""commit_queue_dayrow — 從 --files 裡的線 README／討論檔第一行合成日索引的列與月索引的份數（明講的 day_upsert／month_* 排在後面，所以贏）。"""
import re

from commit_queue_base import DAY_TEMPLATE
from commit_queue_ops import apply_ops, day_path, month_path

DIR_RE = re.compile(r"thinking/(\d{4}-\d\d)/(\d\d)/([^/]+)/README\.md")
FILE_RE = re.compile(r"thinking/(\d{4}-\d\d)/(\d\d)/([^/]+)\.md")
PREFIX_RE = re.compile(r"(這夾是.*?紀錄[：:]|這夾是[^：:]*[：:]|This folder is .*?:)")


def synth_ops(files, read_text):
    """--files 的路徑 → ([合成的 day_upsert／month_bump op], 警告)。read_text(path) 回要交的那份文字。"""
    ops, warns = [], []
    for p in files:
        m = DIR_RE.fullmatch(p)
        link = None
        if m:
            link = f"{m.group(3)}/README.md"
        else:
            m = FILE_RE.fullmatch(p)
            if m and m.group(3) != "README":
                link = f"{m.group(3)}.md"
        if not link:
            continue
        month, day, name = m.groups()
        text = read_text(p).lstrip("\ufeff")
        first = text.split("\n", 1)[0].strip()
        summary = PREFIX_RE.sub("", first, count=1).replace("|", "｜").strip() if not first.startswith("#") else ""
        if not summary:
            warns.append(f"{p}: first line is empty or a heading; no day row made (put the one-sentence verdict on line 1)")
            continue
        date = f"{month}-{day}"
        ops.append({"op": "day_upsert", "date": date, "name": name, "link": link, "summary": summary, "synth": True})
        ops.append({"op": "month_bump", "date": date, "segment": name, "synth": True})
    return ops, warns


def put_first(targets, op, target):
    """合成的 op 排在該檔既有 op（明講的）之前，合成的之間保持原順序。"""
    lst = targets.setdefault(target, [])
    n = sum(1 for o in lst if o.get("synth"))
    lst.insert(n, op)


def add_counts(targets, read):
    """build 用：每個有合成日列的日期，算套完日索引 op 後的列數，在月索引該日的 bump 後面加 month_set；回警告。"""
    warns = []
    for date in sorted({o["date"] for lst in targets.values() for o in lst if o.get("synth") and o["op"] == "day_upsert"}):
        dp, mp = day_path(date), month_path(date)
        text = read(dp)
        if text is None:
            text = DAY_TEMPLATE.format(date=date, month=date[:7])
        try:
            text, _ = apply_ops(text, targets[dp])
        except ValueError as e:
            warns.append(f"{dp}: could not count rows ({e}); month count left to month_bump")
            continue
        n = sum(1 for ln in text.split("\n") if ln.startswith("| ["))
        lst = targets.get(mp, [])
        at = max((i for i, o in enumerate(lst) if o.get("synth") and o["date"] == date), default=-1) + 1
        lst.insert(at, {"op": "month_set", "date": date, "count": n, "synth": True})
    return warns
