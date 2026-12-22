# Reports mismatched Chinese quotes of headings on other spec pages.
"""Compare quoted headings with their current Chinese text without changing either spec tree."""
import os
import re

from spec_zh_map import specread
from spec_zh_page import CODE_STRIP, QUOTED, kinds

ZH_QUOTE = re.compile(r'\u300c([^\u300d\n]+)\u300d')


def paired_pages(spec, zh):
    for folder, rel_dir, names in specread.walk(spec):
        for name in names:
            rel = specread.join(rel_dir, name)
            if name.endswith('.md') and os.path.isfile(os.path.join(folder, name)) and os.path.isfile(os.path.join(zh, rel)):
                yield rel


def read_pair(spec, zh, rel):
    try:
        return specread.read_lines(os.path.join(spec, rel)), specread.read_lines(os.path.join(zh, rel))
    except specread.CannotTell:
        return None, None


def heading_owners(spec, zh, rels):
    owners = {}
    for rel in rels:
        en, cn = read_pair(spec, zh, rel)
        if en is None or cn is None:
            continue
        eh, ch = specread.headings(en), specread.headings(cn)
        if [lv for _, lv, _ in eh] == [lv for _, lv, _ in ch]:
            for (_, _, title), (_, _, translated) in zip(eh, ch):
                owners.setdefault(title, []).append((rel, translated))
    return owners


def quoted(text):
    return f'\u300c{text}\u300d'


def page_findings(rel, en, cn, owners):
    own = {title for _, _, title in specread.headings(en)}
    prose = '\n'.join(line for _, line in specread.prose(cn))
    ek, ck = kinds(en), kinds(cn)
    paired = {e: c for (e, _), (c, _) in zip(ek, ck)} if len(ek) == len(ck) else {}
    for n, line in specread.prose(en):
        for q in QUOTED.findall(CODE_STRIP(line)):
            if q in own:
                continue
            want = [(owner, quoted(title)) for owner, title in owners.get(q, ()) if owner != rel]
            if not want or any(title in prose for _, title in want):
                continue
            expected = ' or '.join(f'{title} in {owner}' for owner, title in want)
            c = paired.get(n)
            if c is None:
                yield f'{rel}:?: "{q}" is {expected}; no paired Chinese line for English line {n}'
            else:
                actual = ', '.join(quoted(t) for t in ZH_QUOTE.findall(cn[c - 1]))
                detail = f'this line writes {actual}' if actual else 'this line has no Chinese quotes'
                yield f'{rel}:{c}: "{q}" is {expected}; {detail}'


def report(spec, zh, rels):
    pairs = sorted(paired_pages(spec, zh))
    owners = heading_owners(spec, zh, pairs)
    total, changed, checked = 0, 0, 0
    for rel in rels or [p for p in pairs if p != 'readme.md']:
        if not os.path.isfile(os.path.join(zh, rel)):
            print(f'{rel}: skipped (no Chinese page)')
            continue
        en, cn = read_pair(spec, zh, rel)
        if en is None or cn is None:
            print(f'{rel}: skipped (cannot read page pair)')
            continue
        findings = list(page_findings(rel, en, cn, owners))
        for finding in findings:
            print(finding)
        total += len(findings)
        changed += bool(findings)
        checked += 1
    print(f'{total} quoted headings differ in {changed} of {checked} pages (report only)')
    return 0
