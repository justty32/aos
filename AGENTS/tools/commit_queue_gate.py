"""commit_queue_gate — 新增 progress 分類時的窄口：新的分類檔與只加 $ref 的骨架可以整檔交，其餘照舊只收 op。"""
import json
import re

from commit_queue_base import EXIT, PROGRESS, PROGRESS_KEY_RE, Stop

CAT_RE = re.compile(r"AGENTS/progress/([a-z0-9-]+)\.json")
REF_RE = re.compile(r"progress/([a-z0-9-]+)\.json")
GROUPS = ("categories", "freeze")
ALLOWED = ("only a NEW category may be added through --files: a AGENTS/progress/<slug>.json that is not in HEAD "
           "(a JSON object whose keys are _notes or lowercase slugs, slugs unique across all category files), plus AGENTS/progress.json "
           "whose only change is added names under categories or freeze of exactly {\"$ref\": \"progress/<slug>.json\"} pointing at a file "
           "in HEAD or at a new file in the same request (names unique across both groups); every new category file must be referenced; "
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


def _group(skel, g):
    v = skel.get(g, {})
    return v if isinstance(v, dict) else {}


def _entries(d):
    return [k for k in d if not k.startswith("_")]


def check_new_category(files, targets, head_text, new_text):
    """files＝--files 裡碰到骨架或分類檔的路徑；targets＝這次 op 要改的路徑；
    head_text(path)＝build 用的那個 HEAD 的文字（沒有 None）；new_text(path)＝要交的那份文字。不合就丟 Stop。"""
    errs = []
    new_cats = [p for p in files if p != PROGRESS]
    for p in files:
        if p in targets:
            errs.append(f"{p}: also changed by an --op (or the old-format migration) in the same request; send them separately")
        if p != PROGRESS and head_text(p) is not None:
            errs.append(f"{p}: existing category file (in HEAD); send --op instead of the file")
    if errs:
        _fail(errs)
    hskel_text = head_text(PROGRESS)
    hskel = _load(hskel_text, f"{PROGRESS} in HEAD", errs) if hskel_text is not None else None
    if hskel is None:
        errs.append(f"{PROGRESS} unusable in HEAD")
        _fail(errs)
    hnames = {g: _group(hskel, g) for g in GROUPS}
    seen0 = set(hnames['categories']) | set(hnames['freeze'])
    owner, refs = {}, set()  # 鍵 → 檔（HEAD 的分類檔＋這次的新檔）；已被指到的檔
    for g in GROUPS:
        for v in hnames[g].values():
            path = "AGENTS/" + v["$ref"] if isinstance(v, dict) and isinstance(v.get("$ref"), str) else None
            t = head_text(path) if path else None
            d = _load(t, f"{path} in HEAD", errs) if t is not None else None
            refs.add(path)
            if d:
                owner.update({k: path for k in _entries(d)})
    for p in new_cats:
        d = _load(new_text(p), p, errs)
        if d is None:
            continue
        for k in d:
            if not k.startswith("_") and not PROGRESS_KEY_RE.fullmatch(k):
                errs.append(f"{p}: key {k!r} must be a lowercase slug or start with '_'")
        for k in _entries(d):
            if k in owner:
                errs.append(f"{p}: key {k!r} already exists in {owner[k]}")
            owner[k] = p
    if PROGRESS in files:
        nskel = _load(new_text(PROGRESS), PROGRESS, errs)
        if nskel is not None:
            same = lambda s: {k: v for k, v in s.items() if k not in GROUPS}
            if same(nskel) != same(hskel):
                errs.append(f"{PROGRESS}: top-level fields other than 'categories' and 'freeze' must not change")
            seen = set(seen0)
            for g in GROUPS:
                nn = _group(nskel, g)
                for name, v in hnames[g].items():
                    if nn.get(name) != v:
                        errs.append(f"{PROGRESS}: existing {g} {name!r} must stay unchanged")
                for name, v in nn.items():
                    if name in hnames[g]:
                        continue
                    ref = v.get("$ref") if isinstance(v, dict) and len(v) == 1 else None
                    if not isinstance(ref, str) or not REF_RE.fullmatch(ref):
                        errs.append(f"{PROGRESS}: new {g} {name!r} must be exactly {{\"$ref\": \"progress/<slug>.json\"}}")
                        continue
                    path = "AGENTS/" + ref
                    if name in seen:
                        errs.append(f"{PROGRESS}: name {name!r} is already used (names are unique across categories and freeze)")
                    if path in refs:
                        errs.append(f"{PROGRESS}: {path} is already referenced by another name")
                    elif head_text(path) is None and path not in new_cats:
                        errs.append(f"{PROGRESS}: {path} is neither in HEAD nor a new file in this request")
                    seen.add(name)
                    refs.add(path)
    for p in new_cats:
        if p not in refs:
            errs.append(f"{p}: new category file is not referenced by the skeleton ($ref); also submit {PROGRESS} adding it")
    if errs:
        _fail(errs)
