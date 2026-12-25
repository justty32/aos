#!/usr/bin/env python3
"""commit_queue_ops — commit 排隊的共用索引檔操作（日索引、月索引、AGENTS/progress.json）：檢查 op 的形狀、算目標檔、把 op 套到文字上（全部冪等）。"""
import re

import commit_queue_pjson as pjson
from commit_queue_base import EXIT, PROGRESS, Stop

# ---------------------------------------------------------------- 共用索引檔的操作（全部冪等）

def day_path(date):
    return f"thinking/{date[:7]}/{date[8:10]}/README.md"


def month_path(date):
    return f"thinking/{date[:7]}/README.md"


def check_op(op):
    kind = op.get("op")
    need = {"day_upsert": ("date", "name", "link", "summary"), "month_bump": ("date", "segment"), "month_set": ("date",),
            "progress_set": ("key",), "progress_append": ("key",), "progress_upsert": ("key",), "progress_delete": ("key",),
            "progress_desc_set": ("text",)}
    if kind not in need:
        raise Stop("FAILED", "OpBad", EXIT["invalid"],
                   f"unknown op {kind!r} (day_upsert, month_bump, month_set, progress_set, progress_append, progress_delete, progress_upsert, progress_desc_set)")
    if kind == "month_set" and (isinstance(op.get("count"), bool) or not isinstance(op.get("count"), int) or op["count"] < 0):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], "month_set: count must be a non-negative integer")
    for k in need[kind]:
        if kind == "progress_desc_set" and is_lines(op.get(k)):
            continue
        if kind == "progress_desc_set" and isinstance(op.get(k), list):
            raise Stop("FAILED", "OpBad", EXIT["invalid"],
                       f"{kind}: {k} must be a string or a non-empty list of non-empty one-line strings")
        if not isinstance(op.get(k), str) or not op[k].strip():
            raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: {k} missing or empty")
    if "date" in op and not re.fullmatch(r"\d{4}-\d\d-\d\d", op["date"]):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: date must be YYYY-MM-DD")
    for k in ("name", "link", "summary", "segment"):
        if k in op and ("|" in op[k] or "\n" in op[k]):
            raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: {k} must not contain '|' or a newline (use ｜)")
    if kind.startswith("progress_") and kind != "progress_desc_set":
        pjson.check_op(op)
    elif "category" in op or "field" in op:
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: category / field only on progress_* ops")
    return kind


def is_lines(v):
    """非空陣列，每個元素是非空、不含換行的字串：what／next 的大段內文一句一個元素的寫法。"""
    return (isinstance(v, list) and len(v) > 0
            and all(isinstance(x, str) and x.strip() != "" and "\n" not in x for x in v))


def op_target(op):
    if op["op"].startswith("progress_"):
        return PROGRESS      # 先記在骨架；真正的分類檔由 commit_queue_progress.route 照 $ref 派
    return day_path(op["date"]) if op["op"] == "day_upsert" else month_path(op["date"])


def apply_op(text, op):
    """text → (新 text, 警告或 None)。套不上丟 ValueError。"""
    lines = text.split("\n")
    kind = op["op"]
    if kind == "day_upsert":
        new = f"| [{op['name']}]({op['link']}) | {op['summary']} |"
        rows = [i for i, ln in enumerate(lines) if ln.startswith("|")]
        if not rows:
            raise ValueError("no table in day index")
        pat = re.compile(r"^\| \[[^\]]*\]\(" + re.escape(op["link"]) + r"\) \|")
        hit = [i for i in rows if pat.match(lines[i])]
        if len(hit) > 1:
            raise ValueError(f"{len(hit)} rows link to {op['link']}")
        if hit:
            lines[hit[0]] = new
        else:
            lines.insert(rows[-1] + 1, new)
        return "\n".join(lines), None
    if kind == "month_bump":
        date, seg = op["date"], op["segment"]
        key = f"| [{date}]({date[8:10]}/README.md) |"
        pat = re.compile(r"^\| \[(\d{4}-\d\d-\d\d)\]\(\d\d/README\.md\) \|")
        rows = [(i, pat.match(ln).group(1)) for i, ln in enumerate(lines) if pat.match(ln)]
        hit = [i for i, d in rows if d == date]
        if len(hit) > 1:
            raise ValueError(f"{len(hit)} rows for {date}")
        if hit:
            cells = lines[hit[0]].strip()[1:-1].split("|", 2)
            if len(cells) != 3:
                raise ValueError(f"row for {date} is not 3 cells")
            count, summary = cells[1].strip(), cells[2].strip()
            if seg.strip() in [x.strip() for x in summary.split("；")]:
                return text, None
            if not count.isdigit():
                raise ValueError(f"count of {date} is not a number: {count!r}")
            lines[hit[0]] = f"{key} {int(count) + 1} | {summary}；{seg} |"
        else:
            if not rows:
                raise ValueError("no day rows in month index")
            after = [i for i, d in rows if d < date]
            at = (after[-1] + 1) if after else rows[0][0]
            lines.insert(at, f"{key} 1 | {seg} |")
        return "\n".join(lines), None
    if kind == "month_set":
        date = op["date"]
        key = f"| [{date}]({date[8:10]}/README.md) |"
        hit = [i for i, ln in enumerate(lines) if ln.startswith(key)]
        if len(hit) != 1:
            raise ValueError(f"{len(hit)} rows for {date} in month index (month_set needs exactly one)")
        cells = lines[hit[0]].strip()[1:-1].split("|", 2)
        if len(cells) != 3:
            raise ValueError(f"row for {date} is not 3 cells")
        if cells[1].strip() == str(op["count"]):
            return text, None
        lines[hit[0]] = f"{key} {op['count']} | {cells[2].strip()} |"
        return "\n".join(lines), None
    return pjson.apply(text, op)


def apply_ops(text, ops):
    warns = []
    for op in ops:
        text, w = apply_op(text, op)
        if w:
            warns.append(w)
    return text, warns

