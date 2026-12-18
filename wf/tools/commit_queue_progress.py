"""commit_queue_progress — 把 progress_upsert／progress_delete 的 op 照 wf/progress.json 骨架的 $ref 派到存那一鍵的分類檔（鍵跨檔唯一；新鍵要給 category）。"""
import json
import os

from commit_queue_base import EXIT, PROGRESS, Stop


def bad(msg):
    raise Stop("FAILED", "OpBad", EXIT["invalid"], msg)


def blocked(msg):
    raise Stop("BLOCKED", "OpFailed", EXIT["BLOCKED"], msg)


def load_categories(skel_text):
    """骨架文字 → {類名: 分類檔路徑（repo 根相對）}。$ref 照 refpath 慣例：# 左邊從骨架所在夾算，不收 # 以後。"""
    try:
        cats = json.loads(skel_text).get("categories")
    except (ValueError, AttributeError) as e:
        blocked(f"{PROGRESS} is not a JSON object: {e}")
    if not isinstance(cats, dict) or not cats:
        blocked(f"{PROGRESS} has no 'categories' object")
    out = {}
    for name, v in cats.items():
        ref = v.get("$ref") if isinstance(v, dict) else None
        if not isinstance(ref, str) or not ref or "#" in ref or os.path.isabs(ref):
            blocked(f"{PROGRESS}: category {name!r} must be {{\"$ref\": \"file.json\"}}")
        out[name] = os.path.normpath(os.path.join(os.path.dirname(PROGRESS), ref))
    return out


def route(ops, read):
    """ops → ({檔: [op…]}, warnings)。read(path) 回 HEAD 那份文字（沒有就 None）。

    upsert 舊鍵：改在原檔；若給的 category 跟原檔不同，就是搬家（原檔刪、新檔加）。upsert 新鍵：category 必給。
    delete：找到鍵在哪個檔就刪；沒有只警告。desc_set：改骨架。同一批 ops 照順序看得到彼此的結果。"""
    skel = read(PROGRESS)
    if skel is None:
        blocked(f"{PROGRESS} not in HEAD")
    cats = load_categories(skel)
    owner = {}                                   # 鍵 → 類名
    for name, path in cats.items():
        text = read(path)
        if text is None:
            blocked(f"{path} (category {name!r}) not in HEAD")
        try:
            keys = json.loads(text)["open"]
            assert isinstance(keys, dict)
        except (ValueError, KeyError, TypeError, AssertionError):
            blocked(f"{path}: not a JSON object with 'open'")
        for k in keys:
            if k in owner:
                blocked(f"key {k!r} is in both {owner[k]!r} and {name!r}")
            owner[k] = name
    targets, warns = {}, []

    def put(path, op):
        targets.setdefault(path, []).append(op)

    for op in ops:
        kind, key, cat = op["op"], op.get("key"), op.get("category")
        if kind == "progress_desc_set":
            put(PROGRESS, op)
            continue
        if cat is not None and cat not in cats:
            bad(f"{kind}: unknown category {cat!r}; categories: {', '.join(cats)}")
        if kind == "progress_delete":
            if key not in owner:
                warns.append(f"progress_delete: no key {key!r}")
                continue
            put(cats[owner.pop(key)], op)
            continue
        if key not in owner and cat is None:
            bad(f"progress_upsert: new key {key!r} needs a \"category\" (one of: {', '.join(cats)})")
        if key in owner and cat is not None and cat != owner[key]:     # 搬家
            put(cats[owner.pop(key)], {"op": "progress_delete", "key": key})
        owner.setdefault(key, cat)
        put(cats[owner[key]], op)
    return targets, warns
