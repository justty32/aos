"""indexmd（12-10 從 index.py 拆出來，程式沒改）- index_view 讀 md 的那幾支：md_load／md_text 讀全文、md_table／md_index 把 md 的一格當 index 表、md_natural 找 .md 節點天然那份；讀不到的錯 Bad 也在這。"""
from aos_tool import jsondoc
from aos_tool import mdpath as aos_mdpath
from aos_tool import toolio as tool_io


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
        with jsondoc.open_plain(real) as f:
            return f.read()
    except jsondoc.Failed as e:
        raise Bad(e.code, e.reason) from None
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
