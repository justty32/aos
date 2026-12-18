#!/usr/bin/env python3
"""commit_queue_ops — commit 排隊的共用索引檔操作（日索引、月索引、wf/progress.json）：檢查 op 的形狀、算目標檔、把 op 套到文字上（全部冪等）。"""
import datetime
import json
import re

from commit_queue_base import EXIT, PROGRESS, PROGRESS_FIELDS, PROGRESS_KEY_RE, PROGRESS_STATUS, Stop

# ---------------------------------------------------------------- 共用索引檔的操作（全部冪等）

def day_path(date):
    return f"thinking/{date[:7]}/{date[8:10]}/README.md"


def month_path(date):
    return f"thinking/{date[:7]}/README.md"


def check_op(op):
    kind = op.get("op")
    need = {"day_upsert": ("date", "name", "link", "summary"), "month_bump": ("date", "segment"), "month_set": ("date",),
            "progress_upsert": ("key",), "progress_delete": ("key",), "progress_desc_set": ("text",)}
    if kind not in need:
        raise Stop("FAILED", "OpBad", EXIT["invalid"],
                   f"unknown op {kind!r} (day_upsert, month_bump, month_set, progress_upsert, progress_delete, progress_desc_set)")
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
    if kind in ("progress_upsert", "progress_delete") and not PROGRESS_KEY_RE.fullmatch(op["key"]):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: key must be lowercase letters, digits and '-' ({op['key']!r})")
    if "category" in op and (kind not in ("progress_upsert", "progress_delete") or not isinstance(op["category"], str)):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: category must be a string, and only on progress_upsert / progress_delete")
    if kind == "progress_upsert":
        check_progress_entry(op.get("entry"))
    return kind


def is_ref(v):
    """{"$ref": 非空一行字串}，只有這一鍵：what／next 的大段內文搬到 md 時的寫法。"""
    return (isinstance(v, dict) and set(v) == {"$ref"} and isinstance(v["$ref"], str)
            and v["$ref"].strip() != "" and "\n" not in v["$ref"])


def is_lines(v):
    """非空陣列，每個元素是非空、不含換行的字串：what／next 的大段內文一句一個元素的寫法。"""
    return (isinstance(v, list) and len(v) > 0
            and all(isinstance(x, str) and x.strip() != "" and "\n" not in x for x in v))


def check_progress_entry(e):
    def bad(msg):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"progress_upsert: {msg}")
    if not isinstance(e, dict):
        bad("entry must be a JSON object")
    extra = sorted(set(e) - set(PROGRESS_FIELDS))
    if extra:
        bad(f"unknown fields {extra} (allowed: {', '.join(PROGRESS_FIELDS)})")
    long_form = ' or {"$ref": PATH} or a non-empty list of non-empty one-line strings'
    for k in ("title", "status", "what"):
        if k == "what" and (is_ref(e.get(k)) or is_lines(e.get(k))):
            continue
        if k == "what" and isinstance(e.get(k), list):
            bad(f"entry.what must be a string{long_form}")
        if not isinstance(e.get(k), str) or not e[k].strip():
            bad(f"entry.{k} missing or empty")
    for k in ("flow", "next", "since"):
        if k in e and not isinstance(e[k], str) and not (k == "next" and (is_ref(e[k]) or is_lines(e[k]))):
            bad(f"entry.{k} must be a string" + (long_form if k == "next" else ""))
    if "\n" in e["title"]:
        bad("entry.title must be one line")
    if e["status"] not in PROGRESS_STATUS:
        bad(f"entry.status must be one of {', '.join(PROGRESS_STATUS)}")
    if e.get("since") and not re.fullmatch(r"\d{4}-\d\d-\d\d", e["since"]):
        bad("entry.since must be YYYY-MM-DD")
    if "see" in e and (not isinstance(e["see"], list) or not all(isinstance(x, str) and x.strip() for x in e["see"])):
        bad("entry.see must be a list of non-empty strings")


def op_target(op):
    if op["op"].startswith("progress_"):
        return PROGRESS      # 先記在骨架；真正的分類檔由 commit_queue_progress.route 照 $ref 派
    return day_path(op["date"]) if op["op"] == "day_upsert" else month_path(op["date"])


def apply_progress(text, op):
    """progress 的三個 op：upsert／delete 在分類檔（wf/progress/*.json）只動 open 底下那一鍵，desc_set 在骨架（wf/progress.json）只換頂層 _description；其餘鍵與順序照舊；寫回固定 indent=2。"""
    try:
        doc = json.loads(text)
    except ValueError as e:
        raise ValueError(f"{PROGRESS} is not JSON: {e}")
    if not isinstance(doc, dict):
        raise ValueError("progress file is not a JSON object")
    key = op.get("key")
    open_ = doc.get("open")
    if op["op"] == "progress_desc_set":
        doc["_description"] = op["text"]
    elif not isinstance(open_, dict):
        raise ValueError("no 'open' object in this progress file")
    elif op["op"] == "progress_delete":
        if key not in open_:
            return text, f"progress_delete: no key {key!r}"
        del open_[key]
    else:
        e = op["entry"]
        old = open_.get(key) if isinstance(open_.get(key), dict) else {}
        since = e.get("since") or old.get("since") or datetime.date.today().isoformat()
        open_[key] = {k: (since if k == "since" else e.get(k, [] if k == "see" else "")) for k in PROGRESS_FIELDS}
    if json.loads(text) == doc:          # 內容沒變（同一條再交一次）：原文不動
        return text, None
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n", None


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
    return apply_progress(text, op)


def apply_ops(text, ops):
    warns = []
    for op in ops:
        text, w = apply_op(text, op)
        if w:
            warns.append(w)
    return text, warns

