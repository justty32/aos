"""links: every relative Markdown link in the spec folder leads to a file or folder that is there, and a #fragment to a heading (GitHub's slug) or an id/name anchor in that .md file. Same idea as wf/tools/check_anchors.py, written again here (the product does not depend on wf/)."""
import os
import re
import unicodedata
from collections import defaultdict
from urllib.parse import unquote

from .text import lines

HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")
LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(([^)\n]+)\)")
TAG_RE = re.compile(r"<[^>\n]+>")
ANCHOR_ATTR_RE = re.compile(r"\b(?:id|name)\s*=\s*(['\"])(.*?)\1", re.I)


def no_code_spans(line):
    """Blank `code` spans, keeping positions."""
    out, pos = line, 0
    while True:
        m = re.search(r"`+", out[pos:])
        if not m:
            return out
        start = pos + m.start()
        mark = m.group()
        close = re.search(r"(?<!`)" + re.escape(mark) + r"(?!`)", out[start + len(mark):])
        if not close:
            pos = start + len(mark)
            continue
        end = start + len(mark) + close.end()
        out = out[:start] + " " * (end - start) + out[end:]
        pos = end


def slug(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = "".join(ch for ch in text if unicodedata.category(ch)[0] in "LMN" or ch in "-_" or ch.isspace())
    return re.sub(r"\s", "-", text)


def anchors(path):
    out, counts = set(), defaultdict(int)
    for _, t, fence in lines(path):
        if fence:
            continue
        for tag in TAG_RE.findall(t):
            out.update(mt.group(2) for mt in ANCHOR_ATTR_RE.finditer(tag))
        h = HEADING_RE.match(t)
        if not h:
            continue
        s = slug(re.sub(r"\s+#+\s*$", "", h.group(1)))
        if not s:
            continue
        k = counts[s]
        counts[s] += 1
        out.add(s if k == 0 else "%s-%d" % (s, k))
    return out


def check(m, rep):
    cache = {}
    for d, ds, fs in os.walk(m.root):
        ds.sort()
        for f in sorted(fs):
            if not f.endswith(".md"):
                continue
            src = os.path.join(d, f)
            for n, t, fence in lines(src):
                if fence:
                    continue
                for mt in LINK_RE.finditer(no_code_spans(t)):
                    _one(rep, cache, src, n, mt.group(1))


def _one(rep, cache, src, n, raw):
    target = re.sub(r'\s+"[^"]*"\s*$', "", raw.strip())
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    low = target.lower()
    if re.match(r"^[a-z][a-z0-9+.\-]*:", low) or target.startswith("/"):
        return                                  # a URL (http:, mailto: ...) or an absolute path: not checked
    path, _, frag = target.partition("#")
    dest = src if not path else os.path.normpath(os.path.join(os.path.dirname(src), unquote(path)))
    if not os.path.exists(dest):
        rep.add("links.missing-file", src, n, "link %r: %s is not there" % (target, os.path.relpath(dest, os.path.dirname(src))))
        return
    if not frag or not dest.endswith(".md") or not os.path.isfile(dest):
        return
    if dest not in cache:
        cache[dest] = anchors(dest)
    if unquote(frag) not in cache[dest]:
        rep.add("links.missing-anchor", src, n, "link %r: no heading or anchor #%s in %s" % (target, unquote(frag), os.path.basename(dest)))
