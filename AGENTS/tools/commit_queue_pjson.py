#!/usr/bin/env python3
"""commit_queue_pjson — progress 檔的 JSON 操作：分類檔的 set／append／delete、骨架的 desc_set，以及舊格式（open 包一層）搬到新格式的遷移。"""
import json

from commit_queue_base import EXIT, PROGRESS_KEY_RE, Stop

MISSING = object()
FREEZE_NAMES = ("paused", "later", "frozen")        # 遷移時搬進骨架 freeze 組的舊類名
DESC = [
    "進度（骨架）：只放還沒完成的事，一鍵一條，完成就刪。categories 是正在進行的，freeze 是凍結的（暫停、以後、凍結）；每類一個"
    "分類檔 AGENTS/progress/<類>.json，用 {\"$ref\": \"progress/<類>.json\"} 指過去，類名在兩組"
    "間不重複。",
    "分類檔是一個 JSON 物件：小寫英數與 - 的鍵是條目，_ 開頭的鍵是備註（_title 是中文類名，可省）。條目的值想寫啥就寫啥（物件、"
    "陣列、字串都行），沒有必填欄位；日期可以不寫，不寫就是上次。",
    "看：AGENTS/tools/progress-view（正在進行的摘要）、progress-view freeze（凍結的）、progress-v"
    "iew <類|鍵>。改：只走 commit-request 的 op：progress_set（整條或一個欄位）、progress_appe"
    "nd（往陣列加一筆）、progress_delete（整條或一個欄位）；新鍵給 category。共用的條目（如 next-reinstal"
    "l）只改自己那個欄位，不整條重送。",
    "11-17 瘦身前的全文在 [留底](../thinking/2026-11/17/session-log-瘦身留底.md)（條目裡「留底 "
    "N」＝其中第 N 條）。連結一律從 AGENTS/ 算起。",
]


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def check_op(op):
    """progress_set／append／delete／upsert 的形狀（key、value、field、category）；不合丟 Stop。"""
    kind = op["op"]

    def bad(msg):
        raise Stop("FAILED", "OpBad", EXIT["invalid"], f"{kind}: {msg}")
    if not PROGRESS_KEY_RE.fullmatch(op["key"]):
        bad(f"key must be lowercase letters, digits and '-' ({op['key']!r})")
    if "category" in op and not isinstance(op["category"], str):
        bad("category must be a string")
    if "field" in op and (not isinstance(op["field"], str) or not op["field"]):
        bad("field must be a non-empty string")
    if kind in ("progress_set", "progress_append") and "value" not in op:
        bad("value is required (any JSON, null included)")
    if kind == "progress_upsert" and "entry" not in op:
        bad("entry is required")
    if kind == "progress_upsert" and "field" in op:
        bad("field is not allowed (use progress_set)")


def is_old_cat(doc):
    """舊格式分類檔：有 open 物件，其餘鍵都是 _ 開頭的備註。"""
    return isinstance(doc.get("open"), dict) and all(k == "open" or k.startswith("_") for k in doc)


def migrate_cat(doc):
    if not is_old_cat(doc):
        return doc
    out = {k: v for k, v in doc.items() if k != "open"}
    for k, v in doc["open"].items():
        out[k] = {f: x for f, x in v.items() if not (x == "" or x == [])} if isinstance(v, dict) else v
    return out


def migrate_hub(doc):
    if "freeze" in doc:
        return doc
    out = {"_description": DESC, "categories": {}, "freeze": {}}
    for name, v in (doc.get("categories") or {}).items():
        out["freeze" if name in FREEZE_NAMES else "categories"][name] = v
    out.update({k: v for k, v in doc.items() if k not in ("_description", "_fields", "categories")})
    return out


def edit(doc, kind, key, field, value):
    """改 doc 裡的一個條目；回警告或 None。欄位操作要求條目是物件。"""
    cur = doc.get(key, MISSING)
    if kind == "progress_delete":
        if field is None:
            if cur is MISSING:
                return f"progress_delete: no key {key!r}"
            del doc[key]
        elif not isinstance(cur, dict) or field not in cur:
            return f"progress_delete: no field {field!r} in {key!r}"
        else:
            del cur[field]
        return None
    holder, slot = doc, key
    if field is not None:
        if cur is MISSING:
            cur = doc[key] = {}
        if not isinstance(cur, dict):
            raise ValueError(f"entry {key!r} is not a JSON object; cannot use field {field!r} (set the whole entry instead)")
        holder, slot = cur, field
    if kind == "progress_set":
        holder[slot] = value
        return None
    old = holder.get(slot, MISSING)
    holder[slot] = [value] if old is MISSING else (old + [value] if isinstance(old, list) else [old, value])
    return None


def apply(text, op):
    """text → (新 text, 警告或 None)。內容沒變就回原文；改了就 indent=2 寫回，其餘鍵與順序照舊。"""
    try:
        doc = json.loads(text)
    except ValueError as e:
        raise ValueError(f"progress file is not JSON: {e}")
    if not isinstance(doc, dict):
        raise ValueError("progress file is not a JSON object")
    kind, warn = op["op"], None
    if kind == "progress_desc_set":
        doc["_description"] = op["text"]
    elif kind == "progress_migrate":
        doc = migrate_hub(doc) if op["kind"] == "hub" else migrate_cat(doc)
    else:
        warn = edit(doc, kind, op["key"], op.get("field"), op.get("value"))
    if json.loads(text) == doc:
        return text, warn
    return dump(doc), warn
