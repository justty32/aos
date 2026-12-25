# Repairs a translated page before the checks (code blocks and inline spans the model changed) and runs try + retry.
"""repair(english, zh) -> (zh, number of repairs). Link targets and headings are never repaired."""
import difflib
import re

import spec_zh_call as zcall
import spec_zh_page as page
from spec_zh_words import TARGET

MIN_RATIO = 0.5
NAME_SKIP = re.compile(page.SPAN_RE.pattern + '|' + TARGET.pattern)


def block_ranges(lines):
    """-> [(first, last)] line indexes of each fenced block, fence lines included."""
    out, start = [], None
    for i, line in enumerate(lines):
        if line.lstrip().startswith('```'):
            if start is None:
                start = i
            else:
                out.append((start, i))
                start = None
    return out


def fix_blocks(en, zl):
    """-> (lines, repairs): each zh block replaced by the English one when both pages have as many blocks."""
    eb, zb = block_ranges(en), block_ranges(zl)
    if len(eb) != len(zb):
        return zl, 0
    fixed, n, pos = [], 0, 0
    for (ea, eb_end), (za, zb_end) in zip(eb, zb):
        fixed += zl[pos:za]
        if zl[za:zb_end + 1] != en[ea:eb_end + 1]:
            n += 1
        fixed += en[ea:eb_end + 1]
        pos = zb_end + 1
    return fixed + zl[pos:], n


def fix_spans(en, zl):
    """-> (lines, repairs): for each English span missing from zh, the most similar other zh span is put back."""
    n = 0
    for miss in sorted((page.spans(en) - page.spans(zl)).elements()):
        known = page.spans(en)
        best = None
        for i, line in page.specread.prose(zl):
            for c in page.span_list(line):
                if c not in known:
                    r = difflib.SequenceMatcher(None, c, miss).ratio()
                    if r >= MIN_RATIO and (best is None or r > best[0]):
                        best = (r, i - 1, c)
        if best:
            zl[best[1]] = zl[best[1]].replace(best[2], miss, 1)
            n += 1
    return zl, n


def fix_name(en, zl):
    """-> (lines, repairs): `aos-spec/` outside backticks and link targets in prose becomes `aos規範/`."""
    n = 0
    for i, line in page.specread.prose(zl):
        parts, pos = [], 0
        for match in NAME_SKIP.finditer(line):
            parts.extend((line[pos:match.start()], match.group(0)))
            pos = match.end()
        parts.append(line[pos:])
        n += sum(p.count('aos-spec/') for p in parts[::2])
        zl[i - 1] = ''.join(p.replace('aos-spec/', 'aos規範/') if k % 2 == 0 else p for k, p in enumerate(parts))
    return zl, n


def repair(english, zh):
    """-> (the repaired page text, number of repairs)."""
    zl, a = fix_blocks(english.split('\n'), zh.split('\n'))
    zl, b = fix_spans(english.split('\n'), zl)
    zl, c = fix_name(english.split('\n'), zl)
    return '\n'.join(zl), a + b + c


def translate(english, model, hmap):
    """-> (zh text or None, reasons, tries, last answer, totals, the passing answer): one try and one retry."""
    reasons, last, tot = None, '', {'cost': 0.0, 'in': 0, 'cache': 0, 'out': 0}
    for attempt in (1, 2):
        try:
            got = zcall.call(model, page.build_message(english, hmap, reasons))
        except zcall.CallFailed as e:
            reasons = [f'call failed: {e}']
            continue
        for k in tot:
            tot[k] = zcall.add_usage(tot[k], got[k])
        last, got['fix'] = repair(english, page.clean(got['text'], english))
        reasons = page.check(english, last, hmap)
        if not reasons:
            return last, [], attempt, last, tot, got
    return None, reasons, 2, last, tot, None
