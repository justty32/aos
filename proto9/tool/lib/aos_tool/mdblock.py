"""mdblock（12-10 從 mdpath.py 拆出來，程式沒改）- mdpath 用的一行一行的小零件：認圍欄、標題、清單、`鍵: 值`、表格、整節只有一個 ```json 區塊；標題範圍怎麼走、get／ls／tree 在 mdpath.py。"""
import json
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HEAD = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*))?$")
ITEM = re.compile(r"^( *)([-*+]|[0-9]{1,9}[.)])(?:( +)(.*))?$")
SEP = re.compile(r"^[ \t]*\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
INT = re.compile(r"^(0|[1-9][0-9]*)$")


class Missing(LookupError):
    """路徑指不到東西。reason 是英文一句（呼叫者接在自己的錯誤代號後面，例 PointerMissing）。"""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _lines(text):
    return [l[:-1] if l.endswith("\r") else l for l in text.split("\n")]


def _fenced(lines):
    """每一行在不在程式碼區塊裡（圍欄那兩行也算在裡面）。"""
    out, mark = [], None
    for l in lines:
        m = FENCE.match(l)
        if mark is None:
            if m:
                mark = m.group(1)
                out.append(True)
            else:
                out.append(False)
        else:
            out.append(True)
            s = l.strip()
            if m and s[0] == mark[0] and len(m.group(1)) >= len(mark) and not s.strip(mark[0]):
                mark = None
    return out


def _title(rest):
    t = (rest or "").strip()
    cut = t.rstrip("#")
    if cut != t and (not cut or cut[-1] in " \t"):
        t = cut.rstrip()
    return t


def _heads(lines):
    """[(行號, 級數, 標題字)]，程式碼區塊裡的不算。"""
    inside, out = _fenced(lines), []
    for i, l in enumerate(lines):
        if not inside[i]:
            m = HEAD.match(l)
            if m:
                out.append((i, len(m.group(1)), _title(m.group(2))))
    return out


def _text(lines, lead=True):
    """幾行 → 一段文字：頭尾空行去掉（lead＝False 不去頭）、有字就結尾一個換行。"""
    a, b = 0, len(lines)
    while b > a and not lines[b - 1].strip():
        b -= 1
    while lead and a < b and not lines[a].strip():
        a += 1
    return "\n".join(lines[a:b]) + "\n" if b > a else ""


def _same(a, b):
    return a.lower() == b.lower() if a.isascii() and b.isascii() else a == b


def _pick(names, tok):
    """names 裡第一個等於 tok 的位置；沒有就第一個 ASCII 不分大小寫相等的；都沒有＝-1。"""
    for i, n in enumerate(names):
        if n == tok:
            return i
    for i, n in enumerate(names):
        if _same(n, tok):
            return i
    return -1


def _indent(l):
    return len(l) - len(l.lstrip(" "))


def _list(lines):
    """幾行裡的第一個清單 → [項的幾行（已去掉記號與縮排）]；沒有＝None。"""
    inside = _fenced(lines)
    start = next((i for i, l in enumerate(lines) if not inside[i] and ITEM.match(l) and _indent(l) <= 3), None)
    if start is None:
        return None
    base = _indent(lines[start])
    items, cur, width = [], None, 0
    i = start
    while i < len(lines):
        l = lines[i]
        m = None if inside[i] else ITEM.match(l)
        if m and len(m.group(1)) == base:
            width = base + len(m.group(2)) + (len(m.group(3)) if m.group(3) and m.group(4) else 1)
            cur = [m.group(4) or ""]
            items.append((cur, width))
        elif inside[i] or not l.strip() or _indent(l) > base:
            cur.append(l[min(width, _indent(l)):] if l.strip() else "")
        elif i > start and lines[i - 1].strip() and not HEAD.match(l) and not (m and len(m.group(1)) < base):
            cur.append(l.lstrip(" "))                   # 接在有字的行後面、沒縮排的續行
        else:
            break
        i += 1
    out = []
    for cur, _w in items:
        while len(cur) > 1 and not cur[-1].strip():
            cur.pop()
        out.append(cur)
    return out


def _colon_end(after):
    """半形冒號後面：行尾、空白，或 `**` 再接行尾或空白（`**鍵:** 值`）才算分隔。"""
    if after.startswith("**"):
        after = after[2:]
    return not after or after[0] in " \t"


def _key(first):
    """清單項的第一行 → (鍵, 冒號後面的字) 或 None。冒號＝半形後面接空白或行尾，或全形；反引號裡的不算。"""
    tick, pos = False, -1
    for i, c in enumerate(first):
        if c == "`":
            tick = not tick
        elif not tick and (c == "\uff1a" or (c == ":" and _colon_end(first[i + 1:]))):
            pos = i
            break
    if pos < 0:
        return None
    key, rest = first[:pos].strip(), first[pos + 1:]
    if rest.startswith("**"):                           # **鍵:** 值
        rest = rest[2:]
    rest = rest.strip()
    if key.startswith("**"):
        key = key[2:]
    if key.endswith("**"):
        key = key[:-2]
    key = key.strip()
    if len(key) >= 2 and key[0] == "`" and key[-1] == "`":
        key = key[1:-1].strip()
    return (key, rest) if key else None


def _cells(line):
    s = line.strip()
    cells, cur, i = [], "", 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if s[i] == "|":
            cells.append(cur)
            cur = ""
        else:
            cur += s[i]
        i += 1
    cells.append(cur)
    if s.startswith("|"):
        cells = cells[1:]
    if cells and s.endswith("|") and not s.endswith("\\|"):
        cells = cells[:-1]
    return [c.strip() for c in cells]


def _table(lines):
    """幾行裡的第一張表 → [[格…]…]（表頭是第 0 列，分隔線不算）；沒有＝None。"""
    inside = _fenced(lines)
    for i in range(len(lines) - 1):
        if inside[i] or inside[i + 1] or "|" not in lines[i] or "-" not in lines[i + 1] or not SEP.match(lines[i + 1]):
            continue
        rows, j = [_cells(lines[i])], i + 2
        while j < len(lines) and not inside[j] and lines[j].strip() and "|" in lines[j]:
            rows.append(_cells(lines[j]))
            j += 1
        return rows
    return None


def _json_block(body):
    """自己的內文整段只有一個 ```json 區塊 → (True, 值)；否則 (False, None)。"""
    a, b = 0, len(body)
    while b > a and not body[b - 1].strip():
        b -= 1
    while a < b and not body[a].strip():
        a += 1
    if b - a < 2:
        return False, None
    m, s = FENCE.match(body[a]), body[b - 1].strip()
    if not m or m.group(2).strip().lower() != "json":
        return False, None
    mark = m.group(1)
    if not (s and s[0] == mark[0] and len(s) >= len(mark) and not s.strip(mark[0])):
        return False, None
    inside = _fenced(body[a:b])
    if not all(inside) or any(FENCE.match(l) and l.strip()[0] == mark[0] and len(FENCE.match(l).group(1)) >= len(mark)
                              and not l.strip().strip(mark[0]) for l in body[a + 1:b - 1]):
        return False, None
    try:
        return True, json.loads("\n".join(body[a + 1:b - 1]))
    except ValueError:
        return False, None
