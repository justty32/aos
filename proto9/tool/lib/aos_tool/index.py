"""index（12-09 從 proto8/py/aos/index.py 抄來，只改了讀檔那幾處；12-10 照 300 行上限拆出 indexmd.py、indexline.py）- index_view：透過 index（視角）看節點，一行一項「鍵 TAB description」；index 放哪只寫在 spot() 一處。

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

from aos_tool import jsondoc as aos_json
from aos_tool import mdpath as aos_mdpath
from aos_tool import refpath as aos_refpath
from aos_tool import toolio as tool_io
from aos_tool.indexmd import *     # Bad, is_md, md_load, md_text, md_kind, md_table, md_one, MD_SHAPE, md_index, md_natural
from aos_tool.indexline import *     # link, entries, text, is_ref, deref, resolve, line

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


def table(t, shown):
    """明講的那一份：物件＝表；合法路徑字串＝一條連結（不往下讀）；其他＝IndexBad。md 的一格：json 區塊是物件、或字典式清單＝表。"""
    if is_md(t.file):
        return md_index(md_text(t), t.toks, shown)
    v = read(t)
    return checked(v, shown)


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
        with aos_json.open_plain(it.real) as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError, aos_json.Failed):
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
