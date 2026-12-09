"""index（12-09 從 proto8/py/aos/index.py 抄來，只改了讀檔那幾處）- index_view：透過 index（視角）看節點，一行一項「鍵 TAB description」；index 放哪只寫在 spot() 一處。

使用者 11-12（thinking 2026-11/12/index-tools）：「index工具那塊，主要做視角就好，修改這塊應該不用做，因為他就是json，直接用json工具就好」、
「path和index可以同時給，指定的那一份有的，會覆蓋掉天然那份。開工吧」。
只讀 index 寫的內容：不查被描述的節點在不在、不附型別大小、不往上找、不解析鍵（圖紙 01 代定 I1～I19、施工結果 02 代定）。
三種給法：只 path＝看節點天然位置那份；只 index＝只看指定的那份；兩個都給＝天然那份為底、疊上指定那份，同名的鍵整項以指定那份為準。
天然那份有兩處（11-12 metainfo，使用者「index_view也要認_metainfo。」，N-69 推薦讀法、M15）：_metainfo 裡的 index 為底、
疊上獨立的 _index；再給 index 就是三層，後面蓋前面，都是逐項整項覆蓋。只有獨立那份時輸出跟以前逐字一樣。
讀檔經 aos_json（aos-json get），錯照轉它最後一行（C-52 例外 ⑤）；`[no index]`、`[no entry]`、`[more]`、`[index link]` 退 0。
指到另一份 index 的路徑（11-12 晚，使用者「除了description之外，還可以放index，值必須是字串，必須是路徑，指向另一個_index或_index.json。」
「json object內的_index這個key……我希望能支援字串，同樣也是路徑」「不跟着往下走。路徑相對...以_index, _index.json的位置爲準。」）：
每項的 index 欄、檔內 _index 是字串，都只顯示路徑、不往下讀；路徑規則跟 $ref 同一支 aos_refpath.spot，只在 link() 接（thinking 2026-11/13/ref-path-rules）。
description 可以是字串、也可以是字串陣列（一行一個元素；使用者 11-13「AI可以隨便寫，也可以按照推薦用字串陣列」，thinking 2026-11/13/text-as-string-array）：只寫在 text()。
md（11-21 晚，thinking 2026-11/21/知識庫-骨架加md-規劃-1121 的 01、10）：一項可以是純字串（＝description）或 {"$ref": 路徑}（解開再印，只在 resolve()）；
夾沒有 _index.json 時才讀 _index.md（整份當字典式清單）；節點是 .md 或 x.md#/標題：天然那份＝範圍裡叫 _index（沒有才 index）的標題底下的字典式清單；
index 參數也可指到 md 的一格（json 區塊是物件、或字典式清單）。md 一律經 aos_mdpath 讀（不經 aos-json），只在 md_*() 幾支。
proto9 改的（12-09）：json 檔改由 jsondoc 讀（proto8 是叫 C++ 的 aos-json）；相對路徑照 cwd 算（不再有 $AOS_WS）；錯誤行只印 stdout；
上限只看參數 limit（不再看環境變數 AOS_JSON_MAX_ITEMS）。下面註解裡的 aos-json 都是指 jsondoc。"""
import json
import os

from aostool import jsondoc as aos_json
from aostool import mdpath as aos_mdpath
from aostool import refpath as aos_refpath
from aostool import toolio as tool_io

NAME = "index_view"
VIEW_NOT_FACTS = "An index is a view, not a listing: use ls or json_ls to see what is really there."


def spot(t):
    """節點 → 天然那份 index 的兩個位置（裡面、外面；腦的寫法）。全系統只有這裡知道 _metainfo／_index 這些名字。"""
    if not t.ptr and os.path.isdir(t.real):             # 資料夾：DIR/_metainfo.json 的 index 鍵、DIR/_index.json 整份
        return os.path.join(t.file, "_metainfo.json") + "#/index", os.path.join(t.file, "_index.json")
    return t.shown(t.ptr + "/_metainfo/index"), t.shown(t.ptr + "/_index")   # 整份 json 檔：FILE#/_index；json 內的物件：FILE#/PTR/_index


def read(t):
    """讀一格；讀不到照 jsondoc 的代號與原因印錯誤行。"""
    try:
        return aos_json.read(t)
    except aos_json.Failed as e:
        tool_io.die(e.code, e.reason)


SHAPE = "an index must be a JSON object {KEY: {\"description\": ...}}, or (as _index inside a JSON file) a path string to another index"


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


def table(t, shown):
    """明講的那一份：物件＝表；合法路徑字串＝一條連結（不往下讀）；其他＝IndexBad。md 的一格：json 區塊是物件、或字典式清單＝表。"""
    if is_md(t.file):
        return md_index(md_text(t), t.toks, shown)
    v = read(t)
    return checked(v, shown)


class Bad(Exception):
    """讀不到（md 或 $ref）：code 是錯誤代號、reason 英文一句。"""
    def __init__(self, code, reason):
        super().__init__(code, reason)
        self.code, self.reason = code, reason


def is_md(f):
    return f.endswith(".md")


def md_load(real, shown):
    """一份 md 的全文；不在＝Bad(FileMissing)，讀不了＝Bad(FileBad)。"""
    try:
        with open(real, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise Bad("FileMissing", "%s does not exist" % shown) from None
    except IsADirectoryError:
        raise Bad("FileBad", "%s is a folder, not a markdown file" % shown) from None
    except (OSError, UnicodeDecodeError) as e:
        raise Bad("FileBad", "%s cannot be read (%s)" % (shown, getattr(e, "strerror", None) or type(e).__name__)) from None


def md_text(t):
    try:
        return md_load(t.real, t.file)
    except Bad as e:
        tool_io.die(e.code, e.reason)


def md_kind(text, toks):
    """md 的一格是哪一種（scope＝標題的範圍；body／item／value／row／json）；尋不到丟 aos_mdpath.Missing。"""
    return aos_mdpath._walk(text, list(toks))[0]


def md_table(text, toks):
    """md 的一格當 index 表：json 區塊是物件＝表；字典式清單（有 `鍵: 值` 的項）＝{鍵: 值}，標題的範圍看它自己的內文（`_`）；都不是＝None。尋不到丟 Missing。"""
    v = aos_mdpath.get(text, toks)
    if isinstance(v, dict):
        return v
    if not isinstance(v, str):
        return None
    base = list(toks) + (["_"] if md_kind(text, toks) == "scope" else [])
    names = [n for n in aos_mdpath.ls(text, base) if not aos_mdpath.INT.match(n)]   # 沒有鍵的項只有號碼，不算
    if not names:
        return None
    out = {}
    for n in names:
        if n not in out:                                # 鍵重複拿第一個（同 mdpath）
            out[n] = md_one(aos_mdpath.get(text, base + [n]))
    return out


def md_one(v):
    """md 讀出來的文字結尾那個換行不算一句話的一部分（印成一行時不留尾巴空白）。"""
    return v.rstrip("\n") if isinstance(v, str) else v


MD_SHAPE = "in markdown an index is a ```json block holding an object, or a list of `key: value` items"


def md_index(text, toks, where):
    """md 的一格當明講的 index：尋不到＝PointerMissing、不是表＝IndexBad。"""
    try:
        tab = md_table(text, toks)
    except aos_mdpath.Missing as e:
        tool_io.die("PointerMissing", "%s: %s" % (where, e.reason))
    if tab is None:
        tool_io.die("IndexBad", "%s is not an index; %s" % (where, MD_SHAPE))
    return tab


def md_natural(t):
    """節點是 .md 或 x.md#/標題：天然那份＝那個範圍裡叫 _index 的標題（沒有才看 index）。回同 natural()。"""
    text = md_text(t)
    try:
        here = md_kind(text, t.toks)
    except aos_mdpath.Missing as e:
        tool_io.die("PointerMissing", "%s: %s" % (t.shown(), e.reason))
    if here == "scope":
        for name in ("_index", "index"):
            try:
                if md_kind(text, t.toks + [name]) != "scope":
                    continue
            except aos_mdpath.Missing:
                continue
            where = t.shown(t.ptr + "/" + name)
            return [(where, md_index(text, t.toks + [name], where))], None, None, None
    return [], ("%s has no heading _index or index (to see its headings: json_ls %s)" % (t.shown(), t.shown())), None, None


def checked(v, where):
    if isinstance(v, dict) or (isinstance(v, str) and link(where, v) is not None):
        return v
    tool_io.die("IndexBad", "%s is %s; %s" % (where, "a string that is not a path" if isinstance(v, str) else aos_json.kind(v), SHAPE))


def whole(where):
    """整份檔的內容；檔不在＝None（沒有），讀不了照轉 aos-json 的錯。"""
    it = aos_json.Target(where)
    return read(it) if os.path.exists(it.real) else None


def dig(v, keys, where, text=False):
    """順著 keys 往下取；中途不是物件或沒有那個鍵＝None（這一處沒有）；取到的不是物件＝IndexBad（指明哪一處）。
    text：檔內的 _index 也可以是指到另一份 index 的路徑字串（11-12 晚）；資料夾的 _index.json 整份不收字串。"""
    for k in keys:
        if not isinstance(v, dict) or k not in v:
            return None
        v = v[k]
    if text:
        return checked(v, where)
    if not isinstance(v, dict):
        tool_io.die("IndexBad", "%s is %s; an index must be a JSON object {KEY: {\"description\": ...}}" % (where, aos_json.kind(v)))
    return v


def soft(meta, name):
    """_metainfo 裡的 index（使用者 11-12「_metainfo.json 壞掉時，index_view 對那個資料夾不該直接報錯。」）：
    回 (表或 None, 略過時的一句或 None)。_metainfo 不在或沒有 index＝(None, None)；不是物件、index 不是物件＝略過、不報錯。"""
    if meta is None:
        return None, None
    if not isinstance(meta, dict):
        return None, "%s is not an object, skipped" % name
    if "index" not in meta:
        return None, None
    if not isinstance(meta["index"], dict):
        return None, "%s index is not an object, skipped" % name
    return meta["index"], None


def meta_file(where):
    """資料夾的 _metainfo.json 整份；不在＝None，讀不了＝NO（交給 soft 前先換成略過的句子）。不經 aos-json，讀壞了不報錯。"""
    it = aos_json.Target(where)
    try:
        with open(it.real, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return NO


NO = object()


def natural(path):
    """天然那份：回 ([(位置, 表)…] 有的那幾層、裡面在前, 沒有時的句子, 上一層提示或 None, 略過的句子或 None)。節點本身不在或不是 JSON＝照轉 aos-json 的錯。
    沒有時的句子帶一句「上一層的 index 怎麼看這個節點」（只是提示，工具不自己往上找，I10）；只講獨立那份（11-12 M21）。
    裡面那份（_metainfo）壞了只略過、在標頭說一句；獨立那份壞了照舊報錯。"""
    t = aos_json.Target(path)
    if is_md(t.file) and not os.path.isdir(t.real):
        return md_natural(t)
    inside, outside = spot(t)
    if t.ptr:
        up, item = t.shown(t.parent_ptr()), t.toks[-1]
    else:
        bare = t.file.rstrip("/") or t.file
        up, item = os.path.dirname(bare) or ".", os.path.basename(bare)
    about = 'What the index of %s says about it: {"path": "%s", "key": "%s"}' % (up, up, item)
    if not t.ptr and os.path.isdir(t.real):             # 資料夾：兩份都是檔（裡面那份再取 index 鍵）
        m = meta_file(inside.rsplit("#", 1)[0])
        mine, skipped = (None, "_metainfo.json could not be read, skipped") if m is NO else soft(m, "_metainfo.json")
        o = whole(outside)
        found = [(inside, mine), (outside, None if o is None else dig(o, [], outside))]
        alt = os.path.join(t.file, "_index.md")         # 沒有 _index.json 才看 _index.md（11-21 第 18 句）；有 json 就完全不看 md
        if o is None and os.path.isfile(alt):
            found[1] = (alt, md_index(md_text(aos_json.Target(alt)), [], alt))
    else:
        node = read(aos_json.Target(t.shown()))
        if not isinstance(node, dict):
            if not t.ptr:
                item += "#"
            return [], ("%s is %s, it cannot hold _index. Entries about its items may sit in a parent's index (keys like %s/0): try index_view %s"
                        % (t.shown(), aos_json.kind(node), item, up)), None, None
        mine, skipped = soft(node.get("_metainfo"), "_metainfo")
        found = [(inside, mine), (outside, dig(node, ["_index"], outside, text=True))]
    layers = [(w, v) for w, v in found if v is not None]
    if not layers:
        return [], "%s does not exist" % outside, about, skipped
    return layers, None, None, skipped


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


def main(here):
    """index_view 的 .exec 叫這裡；here＝工具自己的夾（讀 tooldef.json 驗參數）。路徑寫錯（jsondoc.Failed）照錯誤行印。"""
    tool_io.start(NAME)
    args = tool_io.arguments(here)
    try:
        view(args)
    except aos_json.Failed as e:
        tool_io.die(e.code, e.reason)


def view(args):
    given = [k for k in ("path", "index") if k in args]
    if not given:
        tool_io.die("ArgumentsBad", "give path (a node), index (one index table), or both")
    for k in given + (["key"] if "key" in args else []):
        if not isinstance(args[k], str) or not args[k]:
            tool_io.die("ArgumentsBad", "%s must be a non-empty string" % k)
    offset = args.get("offset", 0)
    if type(offset) is not int or offset < 0:
        tool_io.die("ArgumentsBad", "offset must be a non-negative integer")
    cap = aos_json.limit(args, "limit", aos_json.MAX_ITEMS)
    layers, missing, about, skipped = [], None, None, None
    if "path" in args:
        layers, missing, about, skipped = natural(args["path"])
    if "index" in args:
        layers = layers + [(args["index"], table(aos_json.Target(args["index"]), args["index"]))]
    if not layers:
        print("[no index] %s. %s%s" % (missing, about + ". " if about else "", VIEW_NOT_FACTS))
        return
    links = [(w, link(w, v)) for w, v in layers if isinstance(v, str)]
    layers = [(w, v) for w, v in layers if isinstance(v, dict)]
    if not layers:                                      # 只有連結：印路徑、不往下讀（使用者「不跟着往下走」）
        print("\n".join('[index link] %s points to %s (not followed; to read it: {"index": "%s"})' % (w, to, to) for w, to in links))
        return
    rows = {}
    for w, v in layers:
        rows.update((k, (e, w)) for k, e in v.items())  # 同名的鍵整項以後面那層為準；前面那層的順序在前、只在後面那層的接在後面
    names = [w for w, _ in layers]
    head = names[0] if len(names) == 1 else "%s (on the same key %s wins)" % (
        " + ".join(names), names[-1] if len(names) == 2 else "the later one")
    head = "[index] %s, %s" % (head, entries(len(rows)))
    if missing and "index" in args:
        head += " (natural index: %s)" % missing
    for w, to in links:
        head += " (%s points to %s, not followed)" % (w, to)
    if skipped:
        head += " (%s)" % skipped                       # 壞掉的 _metainfo 只略過，標頭說一句（不帶絕對路徑）
    out = [head]
    if "key" in args:
        k = args["key"]
        out.append(line(k, *rows[k]) if k in rows else "[no entry] %s" % k)
    else:
        lines = [line(k, e, w) for k, (e, w) in rows.items()]
        out += aos_json.page(lines, len(lines), offset, cap)
    print("\n".join(out))
