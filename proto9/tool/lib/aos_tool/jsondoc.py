"""jsondoc：照 `檔#/指標` 讀 JSON 或 markdown 檔的一格，給 json_get、json_ls、index_view 用（取代 proto8 的 aos-json get／ls 與 py/aos/json.py 裡它們用到的那幾段）。

proto8 的 json_get／json_ls 是殼，真正讀檔的是 C++ 的 aos-json（proto8/cpp/aos-json 的 read.cpp、list.cpp）；proto9 只用 Python 標準庫，
所以把那兩支的讀法照抄成 Python，輸出照舊（值一行緊湊 JSON、`[too big]`、ls 第一行型別與大小、一行一個孩子、`[more]`）。
只讀不寫；不穿 $ref、不解指示詞（proto8 簡單組本來就不做）。路徑：`x.json` 整份、`x.json#/a/0` 照 RFC 6901；相對路徑照 cwd 算。
.md 經 mdpath 讀（標題當鍵，規則見 mdpath.py 開頭）。"""
import json
import os
import stat

from aos_tool import fsguard, mdpath, toolio

MAX_BYTES, MAX_ITEMS = 8000, 200
FILE_MAX = 1 << 20      # 一份檔最多讀 1 MiB（前例：mail 只讀 1 MiB 內的一般檔）；更大的拒，叫人改用分頁的 read_file


class Failed(Exception):
    """讀不到：code 是錯誤代號，reason 英文一句。"""
    def __init__(self, code, reason):
        super().__init__(code, reason)
        self.code, self.reason = code, reason


class Target:
    """一整串路徑切成：檔（照給的字面）、指標（"" ＝整份）、token 串。"""
    def __init__(self, path):
        cut = path.find("#")
        self.file, ptr = (path, "") if cut < 0 else (path[:cut], path[cut + 1:])
        if not self.file:
            raise Failed("PointerBad", "%s: no file name before # (write FILE#/POINTER, e.g. cfg.json#/a)" % path)
        if cut >= 0 and not ptr.startswith("/"):
            raise Failed("PointerBad", "%s: after # the pointer must start with / (FILE alone is the whole file)" % path)
        self.ptr = ptr
        self.real = self.file
        self.toks = [t.replace("~1", "/").replace("~0", "~") for t in ptr[1:].split("/")] if ptr else []

    def shown(self, ptr=None):
        ptr = self.ptr if ptr is None else ptr
        return self.file + ("#" + ptr if ptr else "")

    def parent_ptr(self):
        return self.ptr[:self.ptr.rfind("/")]


def esc(key):
    return key.replace("~", "~0").replace("/", "~1")


def open_plain(file):
    """開一般檔來讀（UTF-8 文字）。連結跟到底；不是一般檔（FIFO、/dev/zero、socket…）在開之前就擋、超過 FILE_MAX 也擋：Failed FileBad，不去讀（讀了會卡住或吃光記憶體）。
    開檔用 O_NONBLOCK，開完再 fstat 一次：stat 到 open 之間被換成 FIFO 也不會卡在 open。不在＝FileNotFoundError 照丟。"""
    def refuse(mode):
        if stat.S_ISDIR(mode):
            return Failed("FileBad", "%s is a directory" % file)
        return Failed("FileBad", "%s is a %s, not a plain file; only plain files are read" % (file, fsguard.kind(mode)))
    st = os.stat(file)
    if not stat.S_ISREG(st.st_mode):
        raise refuse(st.st_mode)
    fd = os.open(file, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise refuse(st.st_mode)
        if st.st_size > FILE_MAX:
            raise Failed("FileBad", "%s is %d bytes, more than %d (1 MiB) read whole; read it a part at a time with read_file"
                         % (file, st.st_size, FILE_MAX))
        return os.fdopen(fd, encoding="utf-8")
    except BaseException:
        os.close(fd)
        raise


def load(file):
    """("md", 全文) 或 ("json", 值)。第一行 #! 跳過（同 aos-json：設定檔可以當入口）。"""
    try:
        with open_plain(file) as f:
            text = f.read()
    except FileNotFoundError:
        raise Failed("FileMissing", "file not found: %s" % file) from None
    except (OSError, UnicodeDecodeError) as e:
        raise Failed("FileBad", "cannot read %s: %s" % (file, getattr(e, "strerror", None) or type(e).__name__)) from None
    if file.endswith(".md"):
        return "md", text
    if text.startswith("#!"):
        text = text.partition("\n")[2]
    try:
        return "json", json.loads(text)
    except ValueError:
        raise Failed("FileBad", "%s is not JSON" % file) from None


def walk(v, toks, t):
    """JSON 值裡照 token 串往下走；走不到丟 PointerMissing（說到哪一層、有什麼）。"""
    for n, tok in enumerate(toks):
        here = "/" + "/".join(esc(x) for x in toks[:n]) if n else "the document"
        if isinstance(v, dict):
            if tok not in v:
                names = list(v)
                raise Failed("PointerMissing", "no such pointer: %s (%s has no key %s%s)" % (
                    t.shown(), here, json.dumps(tok, ensure_ascii=False),
                    "; it has: " + ", ".join(names[:20]) if names else "; it is an empty object"))
            v = v[tok]
        elif isinstance(v, list):
            if not (tok == "0" or (tok.isdigit() and tok[0] != "0")) or int(tok) >= len(v):
                raise Failed("PointerMissing", "no such pointer: %s (%s is an array of %d items; %s is not an index of it)"
                             % (t.shown(), here, len(v), tok))
            v = v[int(tok)]
        else:
            raise Failed("PointerMissing", "no such pointer: %s (%s is %s, nothing to go into)" % (t.shown(), here, kind(v)))
    return v


def read(t, ptr=None):
    """t 那一格（或同一份檔的另一個指標 ptr）的值。"""
    toks = t.toks if ptr is None else [x.replace("~1", "/").replace("~0", "~") for x in ptr[1:].split("/")] if ptr else []
    what, doc = load(t.real)
    if what == "md":
        try:
            return mdpath.get(doc, toks)
        except mdpath.Missing as e:
            raise Failed("PointerMissing", "no such pointer: %s (%s)" % (t.shown(ptr), e.reason)) from None
    return walk(doc, toks, t)


def compact(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def kind(v):
    return ("null" if v is None else "boolean" if isinstance(v, bool) else "number" if isinstance(v, (int, float))
            else "string" if isinstance(v, str) else "array" if isinstance(v, list) else "object")


def size(v):
    """型別＋自然長度（物件 keys、陣列 items、字串 chars）；純值直接是值。"""
    n = {"object": "key", "array": "item", "string": "char"}.get(kind(v))
    return "%d %s%s" % (len(v), n, "" if len(v) == 1 else "s") if n else compact(v)


def columns(v):
    """--long 的欄：型別 TAB 大小（容器與字串再多一欄 bytes）。"""
    out = kind(v) + "\t" + size(v)
    if isinstance(v, (dict, list, str)):
        out += "\t%d bytes" % len(compact(v).encode())
    return out


def page(lines, total, offset, cap, hint=None):
    """分頁＋`[more]` 行。"""
    shown = lines[offset:offset + cap]
    if offset + cap < total:
        shown.append("[more] %d to %d of %d shown; %s" % (offset, offset + len(shown) - 1, total,
                                                       hint or 'next: "offset": %d' % (offset + cap)))
    return shown


def limit(args, key, default):
    if key not in args:
        return default
    if type(args[key]) is not int or args[key] < 1:
        toolio.die("ArgumentsBad", "%s must be a positive integer" % key)
    return args[key]


def members(v, ptr):
    if isinstance(v, dict):
        return [(ptr + "/" + esc(k), x) for k, x in v.items()]
    if isinstance(v, list):
        return [(ptr + "/" + str(i), x) for i, x in enumerate(v)]
    return []


def rows_of(v, ptr, depth, long, rows):
    """json_ls 的行：前序、depth 層內的子孫，每行是相對那一格的指標段（`states/think/next`）。"""
    for p, x in members(v, ptr):
        rows.append(p[1:] + ("\t" + columns(x) if long else ""))
        if depth > 1:
            rows_of(x, p, depth - 1, long, rows)


def md_rows(text, toks, ptr, depth, long, rows):
    """md 的行：那一格底下的名字（mdpath.ls），值用 mdpath.get 取；文字再照 md 往下、json 值照 json 往下。"""
    for name in mdpath.ls(text, toks):
        sub, p = toks + [name], ptr + "/" + esc(name)
        try:
            x, got = mdpath.get(text, sub), True
        except mdpath.Missing:
            x, got = None, False
        rows.append(p[1:] + ("\t" + columns(x) if long and got else ""))
        if depth > 1 and got:
            if isinstance(x, (dict, list)):
                rows_of(x, p, depth - 1, long, rows)
            elif isinstance(x, str):
                md_rows(text, sub, p, depth - 1, long, rows)


def do_get(args, t):
    v = read(t)
    text = compact(v)
    cap = limit(args, "max_bytes", MAX_BYTES)
    if args.get("full") or len(text.encode()) <= cap:
        return text
    return ('[too big] %s, %s, %d bytes (max_bytes %d). List it: json_ls %s. Or get a deeper path, or give "full": true.'
            % (kind(v), size(v), len(text.encode()), cap, t.shown()))


def do_ls(args, t):
    offset, depth = args.get("offset", 0), args.get("depth", 1)
    if type(offset) is not int or offset < 0:
        toolio.die("ArgumentsBad", "offset must be a non-negative integer")
    if type(depth) is not int or depth < 1:
        toolio.die("ArgumentsBad", "depth must be a positive integer")
    cap, long = limit(args, "limit", MAX_ITEMS), bool(args.get("long"))
    what, doc = load(t.real)
    v = read(t)
    if what == "md" and isinstance(v, str):
        names = mdpath.ls(doc, t.toks)
        if names:                                        # md 的文字底下有名字：當成一個物件列
            rows = []
            md_rows(doc, t.toks, "", depth, long, rows)
            head = "object, %d key%s" % (len(names), "" if len(names) == 1 else "s")
            return "\n".join([head] + page(rows, len(rows), offset, cap))
    head = kind(v) + (", " if isinstance(v, (dict, list, str)) else " ") + size(v)
    if isinstance(v, list) and v:
        head += " (index 0..%d)" % (len(v) - 1)
    if not isinstance(v, (dict, list)):
        return head
    rows = []
    rows_of(v, "", depth, long, rows)
    return "\n".join([head] + page(rows, len(rows), offset, cap))


def main(op, here):
    """json_get／json_ls 的 .exec 叫這裡：op＝get 或 ls，here＝工具自己的夾（讀 tooldef.json 驗參數）。"""
    toolio.start("json_" + op)
    args = toolio.arguments(here)
    try:
        t = Target(args["path"])
        print({"get": do_get, "ls": do_ls}[op](args, t))
    except Failed as e:
        toolio.die(e.code, e.reason)
