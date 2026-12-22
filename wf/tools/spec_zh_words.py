# Word checks of spec-zh on a Chinese page: line 1 starts in Chinese, no leftover English phrases, no banned words.
"""word_reasons(first line, prose lines) -> reasons; the prose lines are the ones outside code blocks."""
import re

from spec_zh_map import specread

CJK_START = re.compile('[\u4e00-\u9fff]')
SPAN = specread.CODE_RE
TARGET = re.compile(r'\]\([^)]*\)')
ENGLISH = re.compile(r"[A-Za-z][A-Za-z'-]*(?:[ ,][A-Za-z][A-Za-z'-]*){3,}")
BANNED = {'計時器': 'timer stays English', '日誌': 'log stays English', '程序': 'write 程式 or 行程'}
QUOTE = re.compile('「([A-Za-z0-9 ,\'-]+)」')


def word_reasons(first, prose, kept=()):
    """-> reasons for: a first line not starting with a CJK character, 4+ English words in a row, banned words."""
    bad = []
    if not first or not CJK_START.match(first):
        bad.append('line 1 must be all Chinese, starting like 這份是…; do not keep "This file is"')
    found = []
    for line in prose:
        found += [m.group(0) for m in ENGLISH.finditer(TARGET.sub(']', SPAN.sub('', line)))]
    if found:
        bad.append('untranslated English: ' + ' '.join(f'"{m}"' for m in found[:3]))
    text = '\n'.join(prose)
    for x in [x for x in QUOTE.findall(SPAN.sub('', text)) if (' ' in x or x[0].isupper()) and x not in kept][:3]:
        bad.append(f'translate the heading in 「{x}」')
    hit = [f'{w} ({why})' for w, why in BANNED.items() if w in text]
    if hit:
        bad.append('banned words: ' + ', '.join(hit))
    return bad
