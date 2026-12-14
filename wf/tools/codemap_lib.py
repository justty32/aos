#!/usr/bin/env python3
"""codemap_lib — 檔頭一句話的認法（函式庫，給 index_gen.py 取一句話用；沒有命令列）。

一句話怎麼認（使用者 11-05 裁「逐檔表改生成」，thinking 2026-11-05 arch-refactor 03 § 4）：
  C/C++ 第一行註解；腳本（含 _entry）跳過 shebang 後第一行註解或 docstring；Makefile 第一行註解；
  JSON 取 description／summary／$comment／title，再來是 `_description`（knowledge 的節點）或整份就是一段 md（字串或字串陣列：
  knowledge 的 `_description.json`、aos/rules.md 這類）的第一個標題；`_entry` 形狀（argv）印成「入口：…」；md 取第一個標題。
  開頭若是檔名（或夾名）接 ` - `／` — `／`：`，連檔名一起去掉；`【模組】` 去掉；取到第一個句號。
逐檔 code map 與依賴表 12-14 停了（使用者 12-14 第 689 段刪掉 wf/knowledge），掃描與工具夾併列的部分跟著拿掉。
純標準庫；只讀檔頭，不跑任何程式。
"""
import json
import re


def argv_text(argv):
    out = []
    for a in argv:
        if isinstance(a, dict) and "$env" in a:
            out.append("$" + str(a["$env"]))
        elif isinstance(a, dict) and "$ref" in a:
            out.append("$ref:" + str(a["$ref"]))
        else:
            out.append(str(a))
    return " ".join(out)


def md_title(v):
    """一段 md（字串，或一行一個元素的字串陣列）的第一個標題；沒有標題取第一行有字的；不是這種形狀回 ""。"""
    if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
        v = "\n".join(v)
    if not isinstance(v, str):
        return ""
    rows = [ln.strip() for ln in v.splitlines() if ln.strip()]
    return next((ln.lstrip("#").strip() for ln in rows if ln.startswith("#")), rows[0] if rows else "")


def json_desc(text, entry=False):
    try:
        d = json.loads(text)
    except ValueError:
        return ""
    if isinstance(d, str) or (not entry and isinstance(d, list) and d and all(isinstance(x, str) for x in d)
                              and any(x.startswith("#") for x in d)):
        return md_title(d)                              # 整份就是一段 md（knowledge 的正文檔）
    if isinstance(d, list) and d:
        return ("入口：`" if entry else "argv：`") + argv_text(d) + "`"
    if isinstance(d, dict):
        for k in ("description", "summary", "$comment", "title"):
            if isinstance(d.get(k), str) and d[k].strip():
                return d[k]
        if md_title(d.get("_description")):            # knowledge 的節點：_description 是一段 md
            return md_title(d["_description"])
        if isinstance(d.get("argv"), list):
            return "入口：`" + argv_text(d["argv"]) + "`"
        if isinstance(d.get("_entry"), list):
            return "入口 `" + argv_text(d["_entry"]) + "`；鍵：" + "、".join(k for k in d if k != "_entry")
        if d:
            return "設定（鍵：" + "、".join(list(d)[:6]) + ("…" if len(d) > 6 else "") + "）"
        return "設定（空的 {}：全用預設）"               # 內容就是 {} 的設定檔（程式會讀，不能往裡面加說明鍵）
    return ""


COMMENT = re.compile(r'^\s*(//+|/\*+|\*+(?!/)|#+|--+|;+|"""|\'\'\')\s?(.*)$')


def text_desc(text, path):
    lines = text.splitlines()[:15]
    if path.endswith(".md"):
        first = next((ln.strip() for ln in lines if ln.strip()), "")
        if first and not first.startswith(("#", "←", ">", "[", "|", "<", "```")):
            return first                                # 開頭是一段話的 md（知識庫的頁：最上面那段就是它的簡介；鍵名當標題的頁標題只是 when、steps）
        for ln in lines:
            if ln.startswith("#"):
                return ln.lstrip("#").strip()
        return first if not first.startswith(("←", ">", "[", "|", "<", "```")) else ""
    for i, ln in enumerate(lines):
        s = ln.strip()
        if i == 0 and s.startswith("#!"):
            continue
        if not s or s.startswith("cmake_minimum_required") or re.match(r"#.*?coding[:=]", s):    # 只跳 PEP 263 的編碼宣告；「pi coding agent」這種一句話照收
            continue
        m = COMMENT.match(ln)
        if not m:
            return ""        # 第一個有意義的行就是程式碼：沒有一句話
        body = m.group(2).strip()
        body = re.sub(r'(\*/|"""|\'\'\')\s*$', "", body).strip()
        if body:
            return body
    return ""


def clean(desc, names):
    d = " ".join(desc.split())
    for n in sorted(names, key=len, reverse=True):
        if n and d.startswith(n):
            rest = d[len(n):]
            m = re.search(r"\s+[-—–]\s+|：|:\s", rest)
            if m and m.start() <= 120:
                d = rest[m.end():].strip()
            break
    d = re.sub(r"^【[^】]*】\s*", "", d)
    cut = d.find("。")
    if 0 <= cut < len(d) - 1:
        d = d[:cut + 1]
    if len(d) > 150:
        d = d[:149] + "…"
    return d.replace("|", "\\|")
