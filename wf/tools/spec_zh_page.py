# Page work of spec-zh: the heading map, the user message, cleaning the model's answer and the deterministic checks.
"""Checks return a list of reason strings; an empty list means the Chinese page passes."""
import os
import re
import sys
from collections import Counter

from spec_zh_map import specread, heading_map   # noqa: E402,F401  (heading_map is used by the entry)
from spec_zh_words import word_reasons  # noqa: E402

sys.dont_write_bytecode = True
BEGIN, END = '<<<PAGE-BEGIN>>>', '<<<PAGE-END>>>'
CAP = 80
LIST_RE = re.compile(r'\s*[-*] ')
QUOTED = re.compile(r'"([^"\n]+)"')
# Inline code span (CommonMark): a run of N backticks up to the next run of exactly N.
SPAN_RE = re.compile(r'(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)')
SIMPLIFIED = set('这们个说时发对设为进过还应该样无务档执补顺览录线页图头运给读写转换错误队终调术网词让现见边启动关闭开间题点处话标签记语认证级别确')


def read(path):
    """-> the lines of a file (split on newline); specread.read_lines."""
    return specread.read_lines(path)


def levels(lines):
    return [lv for _, lv, _ in specread.headings(lines)]


def entries_for(english, hmap):
    """-> [(English, Chinese)] for the page's own headings and its quoted strings that the map knows; at most CAP."""
    lines = english.split('\n')
    keys = [t for _, _, t in specread.headings(lines)]
    for _, line in specread.prose(lines):
        keys += QUOTED.findall(CODE_STRIP(line))
    seen, out = set(), []
    for k in keys:
        if k in hmap and k not in seen:
            seen.add(k)
            out.append((k, hmap[k]))
    return out[:CAP]


def CODE_STRIP(line):
    return SPAN_RE.sub('', line)


def build_message(english, hmap, reasons=None):
    """-> the user message: the heading block (if any), the page between markers, and on a retry the failed checks."""
    parts = []
    ents = entries_for(english, hmap)
    if ents:
        parts.append('Heading translations already used in the Chinese tree; use them exactly:\n' + '\n'.join(f'- {a} → {b}' for a, b in ents))
    parts.append(f'{BEGIN}\n{english.rstrip(chr(10))}\n{END}')
    if reasons:
        parts.append('Your previous answer failed these checks; translate the page again and fix them:\n' + '\n'.join(f'- {r}' for r in reasons))
    return '\n'.join(parts) + '\n'


def clean(answer, english):
    """-> the answer without marker lines, blank edges or an outer code fence, ending with one newline."""
    lines = [ln for ln in answer.strip('\n').split('\n') if ln.strip() not in (BEGIN, END)]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) > 1 and lines[0].startswith('```') and lines[-1].strip() == '```' and not english.startswith('```'):
        lines = lines[1:-1]
    return '\n'.join(lines) + '\n'


def fences(lines):
    """-> the fenced blocks as strings, fence lines included."""
    out, cur = [], None
    for line in lines:
        if line.lstrip().startswith('```'):
            if cur is None:
                cur = [line]
            else:
                out.append('\n'.join(cur + [line]))
                cur = None
        elif cur is not None:
            cur.append(line)
    if cur is not None:
        out.append('\n'.join(cur))
    return out


def targets(lines):
    """-> every link target outside code, in order, anchors kept."""
    return [t for _, line in specread.prose(lines) for t in specread.LINK_RE.findall(CODE_STRIP(line))]


def span_list(line):
    return [m.group(0) for m in SPAN_RE.finditer(line)]


def spans(lines):
    return Counter(s for _, line in specread.prose(lines) for s in span_list(line))


def kinds(lines):
    """-> [(line number, kind)] for the non-blank lines: code (inside or on a fence), hN, arrow, table, list or text."""
    out, fenced = [], False
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith('```'):
            fenced = not fenced
            kind = 'code'
        elif fenced:
            kind = 'code'
        elif not line.strip():
            continue
        elif specread.HEAD_RE.fullmatch(line.rstrip()):
            kind = 'h' + str(len(specread.HEAD_RE.fullmatch(line.rstrip()).group(1)))
        else:
            kind = 'arrow' if line.startswith('←') else 'table' if line.startswith('|') else 'list' if LIST_RE.match(line) else 'text'
        out.append((n, kind))
    return out


def structure_reason(en, zl):
    """-> a reason naming the first position where the line kinds differ, or None."""
    ek, zk = kinds(en), kinds(zl)
    for i in range(max(len(ek), len(zk))):
        a, b = ek[i] if i < len(ek) else None, zk[i] if i < len(zk) else None
        if (a and a[1]) != (b and b[1]):
            n = a[0] if a else len(en)
            return (f'line structure differs at English line {n} ("{en[n - 1][:60]}"): English has {a and a[1]}, yours {b and b[1]}; '
                    'keep one Chinese line per English line, in the same order, line 1 stays the sentence saying what the file is')
    return None


def heading_reason(en, zl):
    """-> a reason naming the first English heading that is missing or changed, and the full list of English headings."""
    e, z = levels(en), levels(zl)
    i = next((k for k in range(min(len(e), len(z))) if e[k] != z[k]), min(len(e), len(z)))
    hs = [f'{"#" * lv} {t}' for _, lv, t in specread.headings(en)]
    first = hs[i] if i < len(hs) else 'a heading you added'
    return f'the section "{first}" is missing or changed; keep every heading with its level: ' + ' | '.join(hs)


def check(english, zh, hmap=None):
    """-> the list of reasons why zh is not a faithful translation of english (empty = pass)."""
    en, zl = english.split('\n'), zh.split('\n')
    bad = []
    if levels(en) != levels(zl):
        bad.append(heading_reason(en, zl))
    keep = [t for t in targets(en) if t.split('#')[0].endswith('.md') or '://' in t]
    if targets(zl) != keep:
        bad.append(f'link targets must be exactly {keep} in this order (copy them), yours are {targets(zl)}')
    zspans = ' '.join(spans(zl))
    for t in targets(en):
        name = os.path.basename(t.split('#')[0])
        if t not in keep and name and name not in zspans:
            bad.append(f'the file name {name} must be written in backticks, with no link')
    if fences(en) != fences(zl):
        bad.append(f'code blocks: English has {len(fences(en))}, yours {len(fences(zl))}; copy them byte for byte, none added or dropped')
    lost = spans(en) - spans(zl)
    if lost:
        bad.append('inline code spans missing or fewer than in English: ' + ' '.join(sorted(lost)))
    why = structure_reason(en, zl)
    if why:
        bad.append(why)
    prose = [line for _, line in specread.prose(zl)]
    bad += word_reasons(zl[0], prose, getattr(hmap, 'kept', ()))
    for q in dict.fromkeys(k for _, line in specread.prose(en) for k in QUOTED.findall(CODE_STRIP(line))):
        if hmap and q in hmap and f'「{hmap[q]}」' not in '\n'.join(prose):
            bad.append(f'the quoted heading "{q}" must be written 「{hmap[q]}」 (the listed translation)')
    arrows = [ln for ln in en if ln.startswith('←')]
    if arrows and arrows[0] not in zl:
        bad.append(f'the line "{arrows[0]}" must be copied as it is')
    simp = sorted(set(zh) & SIMPLIFIED)
    if simp:
        bad.append('Simplified characters, write Traditional: ' + ''.join(simp))
    return bad
