"""commit_queue_progress — 把 progress 的 op 照 AGENTS/progress.json 骨架的 $ref 派到存那一鍵的分類檔（categories 與 freeze 兩組都看；鍵跨檔唯一；新鍵要給 category），並在 HEAD 還是舊格式時先排上遷移。"""
import json
import os

import commit_queue_pjson as pjson
from commit_queue_base import EXIT, PROGRESS, Stop

GROUPS = ("categories", "freeze")
UPSERT_WARN = "progress_upsert: use progress_set (whole entry) or progress_set with field"


def bad(msg):
    raise Stop("FAILED", "OpBad", EXIT["invalid"], msg)


def blocked(msg):
    raise Stop("BLOCKED", "OpFailed", EXIT["BLOCKED"], msg)


def load_categories(skel_text):
    """骨架文字 → ({類名: 分類檔路徑（repo 根相對）}, {類名: 組名})。$ref 的 # 以前從骨架所在夾算，不收 # 與絕對路徑；兩組類名不可重複。"""
    try:
        doc = json.loads(skel_text)
        assert isinstance(doc, dict)
    except (ValueError, AssertionError) as e:
        blocked(f"{PROGRESS} is not a JSON object: {e}")
    if not isinstance(doc.get("categories"), dict):
        blocked(f"{PROGRESS} has no 'categories' object")
    paths, group = {}, {}
    for g in GROUPS:
        for name, v in (doc.get(g) or {}).items():
            ref = v.get("$ref") if isinstance(v, dict) else None
            if not isinstance(ref, str) or not ref or "#" in ref or os.path.isabs(ref):
                blocked(f"{PROGRESS}: {g} {name!r} must be {{\"$ref\": \"file.json\"}}")
            if name in paths:
                blocked(f"{PROGRESS}: name {name!r} is in both categories and freeze")
            paths[name], group[name] = os.path.normpath(os.path.join(os.path.dirname(PROGRESS), ref)), g
    return paths, group


def entries(path, text):
    try:
        doc = json.loads(text)
        assert isinstance(doc, dict)
    except (ValueError, AssertionError):
        blocked(f"{path}: not a JSON object")
    return [k for k in doc if not k.startswith("_")]


def migration_ops(read):
    """HEAD 是舊格式（骨架沒有 freeze，或有分類檔是 open 包一層）→ {檔: [遷移 op]}（骨架與每個讀得到的分類檔）；否則 {}。"""
    skel = read(PROGRESS)
    try:
        paths, _ = load_categories(skel) if skel else ({}, {})
        old = bool(skel) and "freeze" not in json.loads(skel)
    except Stop:
        return {}
    found = {}
    for p in paths.values():
        t = read(p)
        if t is not None:
            found[p] = t
            try:
                old = old or pjson.is_old_cat(json.loads(t))
            except (ValueError, AttributeError):
                pass
    if not old:
        return {}
    out = {PROGRESS: [{"op": "progress_migrate", "kind": "hub"}]}
    out.update({p: [{"op": "progress_migrate", "kind": "cat"}] for p in found})
    return out


def prepare(targets, read):
    """build 用：把 targets 裡骨架名下的 progress op 派到分類檔，遷移 op 排在各檔最前面；回警告。read(path)＝HEAD 文字或 None。"""
    mig = migration_ops(read)
    ops = targets.pop(PROGRESS, [])
    warns = []
    if ops:
        def view(path):
            t = read(path)
            return pjson.apply(t, mig[path][0])[0] if t is not None and path in mig else t
        routed, warns = route(ops, view)
        for path, o in routed.items():
            targets[path] = mig.pop(path, []) + targets.get(path, []) + o
    for path, o in mig.items():
        targets[path] = o + targets.get(path, [])
    return warns


def route(ops, read):
    """ops → ({檔: [op…]}, warnings)。read(path) 回（遷移後的）HEAD 文字（沒有就 None）。

    新鍵：category 必給。舊鍵：改在原檔；給的 category 跟原檔不同＝搬家（只收整條 set：原檔刪、新檔加）。
    delete：找到鍵在哪個檔就刪（整條或一個欄位），沒有只警告。desc_set：改骨架。upsert＝整條 set 加警告。同一批 ops 照順序看得到彼此的結果。"""
    skel = read(PROGRESS)
    if skel is None:
        blocked(f"{PROGRESS} not in HEAD")
    cats, group = load_categories(skel)
    owner = {}                                   # 鍵 → 類名
    for name, path in cats.items():
        text = read(path)
        if text is None:
            blocked(f"{path} ({group[name]} {name!r}) not in HEAD")
        for k in entries(path, text):
            if k in owner:
                blocked(f"key {k!r} is in both {owner[k]!r} and {name!r}")
            owner[k] = name
    names = "; ".join(f"{g}: {', '.join(n for n in cats if group[n] == g)}" for g in GROUPS)
    targets, warns = {}, []

    def put(path, op):
        targets.setdefault(path, []).append(op)

    for op in ops:
        kind, key, cat = op["op"], op.get("key"), op.get("category")
        if kind == "progress_desc_set":
            put(PROGRESS, op)
            continue
        if cat is not None and cat not in cats:
            bad(f"{kind}: unknown category {cat!r}; {names}")
        if kind == "progress_upsert":
            if UPSERT_WARN not in warns:
                warns.append(UPSERT_WARN)
            op = dict({"op": "progress_set", "key": key, "value": op["entry"]}, **({"category": cat} if cat else {}))
            kind = "progress_set"
        if kind == "progress_delete":
            if key not in owner:
                warns.append(f"progress_delete: no key {key!r}")
                continue
            put(cats[owner[key]], op)
            if "field" not in op:
                del owner[key]
            continue
        if key not in owner and cat is None:
            bad(f"{kind}: new key {key!r} needs a \"category\" ({names})")
        if key in owner and cat is not None and cat != owner[key]:     # 搬家
            if "field" in op or kind != "progress_set":
                bad(f"{kind}: moving {key!r} to {cat!r} needs a whole-entry progress_set; move first, then edit the field")
            put(cats[owner.pop(key)], {"op": "progress_delete", "key": key})
        owner.setdefault(key, cat)
        put(cats[owner[key]], op)
    return targets, warns
