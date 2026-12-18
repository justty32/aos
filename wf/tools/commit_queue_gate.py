"""commit_queue_gate — 新增 progress 分類時的窄口：新的分類檔與只加 $ref 的骨架可以整檔交，其餘照舊只收 op。"""
import json
import re

from commit_queue_base import EXIT, PROGRESS, Stop

CAT_RE = re.compile(r"wf/progress/([a-z0-9-]+)\.json")
REF_RE = re.compile(r"progress/([a-z0-9-]+)\.json")
ALLOWED = ("only a NEW category may be added through --files: a wf/progress/<slug>.json that is not in HEAD "
           "({_title: non-empty string, open: {...}} with keys unique across all category files), plus wf/progress.json "
           "whose only change is added categories of exactly {\"$ref\": \"progress/<slug>.json\"} pointing at a file in HEAD "
           "or at a new file in the same request; every new category file must be referenced; "
           "to change anything else send --op instead")


def is_gated(p):
    return p == PROGRESS or bool(CAT_RE.fullmatch(p))


def _fail(errs):
    raise Stop("FAILED", "RequestBad", EXIT["invalid"], "; ".join(errs) + f". Allowed: {ALLOWED}")


def _load(text, what, errs):
    try:
        v = json.loads(text)
    except ValueError as e:
        errs.append(f"{what}: not JSON ({e})")
        return None
    if not isinstance(v, dict):
        errs.append(f"{what}: not a JSON object")
        return None
    return v


def _cat_refs(skel, what, errs):
    cats = skel.get("categories")
    if not isinstance(cats, dict):
        errs.append(f"{what}: no 'categories' object")
        return {}
    return cats


def check_new_category(files, targets, head_text, new_text):
    """files＝--files 裡碰到骨架或分類檔的路徑；targets＝這次 op 要改的路徑；
    head_text(path)＝build 用的那個 HEAD 的文字（沒有 None）；new_text(path)＝要交的那份文字。不合就丟 Stop。"""
    errs = []
    new_cats = [p for p in files if p != PROGRESS]
    for p in files:
        if p in targets:
            errs.append(f"{p}: also changed by an --op in the same request; send them separately")
        if p != PROGRESS and head_text(p) is not None:
            errs.append(f"{p}: existing category file (in HEAD); send --op instead of the file")
    if errs:
        _fail(errs)
    hskel_text = head_text(PROGRESS)
    hskel = _load(hskel_text, f"{PROGRESS} in HEAD", errs) if hskel_text is not None else None
    if hskel is None:
        errs.append(f"{PROGRESS} unusable in HEAD")
        _fail(errs)
    hcats = _cat_refs(hskel, f"{PROGRESS} in HEAD", errs)
    owner = {}                                           # 鍵 → 檔（HEAD 的分類檔＋這次的新檔）
    for name, v in hcats.items():
        path = "wf/" + v["$ref"] if isinstance(v, dict) and isinstance(v.get("$ref"), str) else None
        t = head_text(path) if path else None
        d = _load(t, f"{path} in HEAD", errs) if t is not None else None
        if d and isinstance(d.get("open"), dict):
            owner.update({k: path for k in d["open"]})
    for p in new_cats:
        d = _load(new_text(p), p, errs)
        if d is None:
            continue
        if not isinstance(d.get("_title"), str) or not d["_title"].strip() or not isinstance(d.get("open"), dict) \
                or set(d) - {"_title", "open"}:
            errs.append(f"{p}: must be {{\"_title\": non-empty string, \"open\": {{...}}}} and nothing else")
            continue
        for k in d["open"]:
            if k in owner:
                errs.append(f"{p}: key {k!r} already exists in {owner[k]}")
            owner[k] = p
    refs = {"wf/" + v["$ref"] for v in hcats.values() if isinstance(v, dict) and isinstance(v.get("$ref"), str)}
    if PROGRESS in files:
        nskel = _load(new_text(PROGRESS), PROGRESS, errs)
        if nskel is not None:
            ncats = _cat_refs(nskel, PROGRESS, errs)
            if {k: v for k, v in nskel.items() if k != "categories"} != {k: v for k, v in hskel.items() if k != "categories"}:
                errs.append(f"{PROGRESS}: top-level fields other than 'categories' must not change")
            for name, v in hcats.items():
                if ncats.get(name) != v:
                    errs.append(f"{PROGRESS}: existing category {name!r} must stay unchanged")
            for name, v in ncats.items():
                if name in hcats:
                    continue
                ref = v.get("$ref") if isinstance(v, dict) and len(v) == 1 else None
                if not isinstance(ref, str) or not REF_RE.fullmatch(ref):
                    errs.append(f"{PROGRESS}: new category {name!r} must be exactly {{\"$ref\": \"progress/<slug>.json\"}}")
                    continue
                path = "wf/" + ref
                if path in refs:
                    errs.append(f"{PROGRESS}: {path} is already referenced by another category")
                elif head_text(path) is None and path not in new_cats:
                    errs.append(f"{PROGRESS}: {path} is neither in HEAD nor a new file in this request")
                refs.add(path)
    for p in new_cats:
        if p not in refs:
            errs.append(f"{p}: new category file is not referenced by the skeleton ($ref); also submit {PROGRESS} adding it")
    if errs:
        _fail(errs)
