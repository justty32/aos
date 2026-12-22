"""indexline（12-10 從 index.py 拆出來，程式沒改）- index_view 一項印成一行：link 把 index 欄的路徑字串換成完整寫法、resolve／deref 解 {"$ref": …}、text 認兩種 description、line 拼「鍵 TAB description」，entries 數幾項。"""
from aos_tool import jsondoc as aos_json
from aos_tool import mdpath as aos_mdpath
from aos_tool import refpath as aos_refpath
from aos_tool.indexmd import Bad, is_md, md_load, md_one


def link(where, value, key=None):
    """index 裡寫的路徑字串 → N-62 完整寫法（可直接給 index_view 的 index）；不是合法路徑＝None。規則跟 $ref 同一套、同一支（aos_refpath.spot，
    使用者 11-13 晚「$ref和index路徑的規則要相同」，thinking 2026-11/13/ref-path-rules）：# 左邊檔案系統（從這份 json 檔所在的資料夾算）、
    右邊 json 內部（#/＝本檔根、#./＝所在物件、#../＝上一層）。where＝那份 index 表的位置；key＝哪一項（看它的 index 欄），沒給＝where 本身就是這個字串（檔內 _index）。
    所在物件＝字串所在那一格的上一層：檔內 _index 字串＝裝著 _index 的物件；某項的 index 欄＝那一項（_index/KEY）。"""
    f, _, ptr = where.partition("#")
    toks = ptr[1:].split("/") if ptr.startswith("/") and ptr != "/" else []
    if key is not None:
        toks = toks + [key.replace("~", "~0").replace("/", "~1"), "index"]
    try:
        return aos_refpath.shown(*aos_refpath.spot(value, f, toks[:-1] if toks else None))
    except ValueError:
        return None


def entries(n):
    return "%d entr%s" % (n, "y" if n == 1 else "ies")


def text(v):
    """一段文字的兩種寫法 → 字串：字串照用；字串陣列（至少一個元素、每個都是字串）＝用換行接起來的一段；其他＝None（不是一段文字）。"""
    if isinstance(v, str):
        return v
    if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
        return "\n".join(v)
    return None


def is_ref(v):
    return isinstance(v, dict) and "$ref" in v


def deref(where, here, ref):
    """{"$ref": 路徑} → (它指到的值, 那一格的 (檔, token 串))；路徑規則同 aos_refpath.spot、從那份 index 檔所在的夾算；
    指到 json 經 aos-json 讀、指到 .md 經 aos_mdpath 讀。解不開丟 Bad。"""
    try:
        path, toks = aos_refpath.spot(ref["$ref"], where.partition("#")[0], here)
    except ValueError as e:
        raise Bad("DirectiveBad", str(e)) from None
    toks = toks or []
    if is_md(path):
        text = md_load(path, path)
        try:
            return md_one(aos_mdpath.get(text, [x.replace("~1", "/").replace("~0", "~") for x in toks])), (path, toks)
        except aos_mdpath.Missing as e:
            raise Bad("PointerMissing", e.reason) from None
    try:                                                # 解不開只標在那一行（退 0）
        return aos_json.read(aos_json.Target(aos_refpath.shown(path, toks))), (path, toks)
    except aos_json.Failed as e:
        raise Bad(e.code, e.reason) from None


def resolve(key, entry, where):
    """一項 → (那一項, index 欄的 (where, key))：純字串＝description（11-21 第 18 句）；一項或它的 description 是 {"$ref": …}＝解開，
    拿到字串＝description、拿到物件＝那一項（index 欄從它所在的位置算）。解不開丟 Bad。"""
    toks = where.partition("#")[2]
    toks = toks[1:].split("/") if toks.startswith("/") and toks != "/" else []
    me = toks + [key.replace("~", "~0").replace("/", "~1")]
    at = (where, key)
    for field in (None, "description"):
        ref = entry if field is None else (entry.get("description") if isinstance(entry, dict) else None)
        if not is_ref(ref):
            continue
        got, (path, rt) = deref(where, me + ([field] if field else []), ref)
        if isinstance(got, str) or (isinstance(got, list) and text(got) is not None and field):
            entry = dict(entry, description=got) if field else {"description": got}
        elif isinstance(got, dict):
            entry, at = got, (aos_refpath.shown(path, list(rt) + ["index"]), None)
        else:
            raise Bad("TargetBad", "it points to %s, not a description or an entry" % aos_json.kind(got))
    if isinstance(entry, str):
        entry = {"description": entry}
    return entry, at


def line(key, entry, where):
    """一項一行：鍵 TAB description，有 index 欄再接 TAB index: 路徑（只顯示、不往下讀）；index 欄壞了只在這一行標出來，其他項照常。
    $ref 解不開也只標這一行：鍵 TAB bad $ref (原因)。"""
    try:
        entry, (where, at_key) = resolve(key, entry, where)
    except Bad as e:
        return "%s\tbad $ref (%s)" % (key, e.reason.replace("\n", " "))
    desc = text(entry.get("description")) if isinstance(entry, dict) else None
    out = key if not isinstance(desc, str) else "%s\t%s" % (key, desc.replace("\r", " ").replace("\n", " ").replace("\t", " "))
    if not isinstance(entry, dict) or "index" not in entry:
        return out                                      # 項目壞掉或沒有 description：只印鍵（C-48，I14）
    to = link(where, entry["index"], at_key)
    if to is None:
        to = "bad (%s; must be a path string to another index: left of # is the file system, from the folder of this JSON file (sub/_index.json, ../a.json#/_index); right of # is inside JSON: #/a/_index from the root of this file, #./a/_index from the object holding this string, #../ one level up)" % (
            "not a path" if isinstance(entry["index"], str) else aos_json.kind(entry["index"]))
    return "%s%s\tindex: %s" % (out, "" if isinstance(desc, str) else "\t", to)
