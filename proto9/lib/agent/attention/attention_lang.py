# attention_lang.py: is a field Chinese, and does it hold simplified-only characters ("The language rule", "Costly: note" in aos-spec/agent/attention).
# Counting only, no model: the same field gives the same numbers each time. zh_count cuts a field at every border between
# Chinese characters and the rest, drops code spans and the runs that are names (paths, flags, numbers), then counts
# Chinese characters against units of other languages. hans lists the characters found in the table hans-only.txt.
import os
import re
import unicodedata

NAME_CHARS = set('_/.:=$~@')        # a run holding one of these (or a digit, or starting with "-") is a name, not a word
TABLE = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'hans-only.txt')
CODE_RE = re.compile(r'`[^`]*`')
_hans = None


def is_han(c):
    """A Chinese character (a CJK ideograph; kana and hangul are not)."""
    o = ord(c)
    return (0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0xF900 <= o <= 0xFAFF or 0x20000 <= o <= 0x323AF)


def is_syllable(c):
    """Kana or hangul: one character is one unit of another language."""
    o = ord(c)
    return 0x3040 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF or 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF


def other_units(run):
    """One run with no Chinese character and no blank in it -> its units of another language: 0 for a name, a number or
    punctuation only; else each kana or hangul character 1, and 1 more when it has any other letter (one word).
    Punctuation at either end is ignored except for a leading name character."""
    if run.startswith('-'):
        return 0
    punct = ''.join(c for c in set(run) if unicodedata.category(c)[0] in 'PSZC')
    run = run.rstrip(punct)
    run = run.lstrip(''.join(c for c in punct if c not in NAME_CHARS))
    if not run:
        return 0
    if any(c in NAME_CHARS or c.isdigit() for c in run):
        return 0
    syl = sum(1 for c in run if is_syllable(c))
    word = any(unicodedata.category(c)[0] == 'L' and not is_syllable(c) for c in run)
    return syl + (1 if word else 0)


def zh_count(text):
    """-> (Chinese characters, units of other languages) of one field; code spans (`...`) are left out first."""
    text = CODE_RE.sub(' ', text or '')
    zh, other, run = 0, 0, ''
    for c in text + ' ':
        if is_han(c) or c.isspace():
            zh += 1 if is_han(c) else 0
            other += other_units(run) if run else 0
            run = ''
        else:
            run += c
    return zh, other


def zh_ratio(text):
    """-> the share of Chinese in one field, 0..1; None when it has nothing to count (names and code only)."""
    zh, other = zh_count(text)
    return None if zh + other == 0 else zh / (zh + other)


def is_zh(text, need=0.6, must_have=False):
    """Is this field Chinese: its share is at least `need`; a field with nothing to count passes unless must_have
    (a title needs one Chinese character at least)."""
    zh, other = zh_count(text)
    if zh + other == 0:
        return not must_have
    return zh >= 1 and zh / (zh + other) >= need


def hans_table():
    global _hans
    if _hans is None:
        try:
            with open(TABLE, encoding='utf-8') as fh:
                _hans = {c for line in fh if not line.startswith('#') for c in line if is_han(c)}
        except OSError:
            _hans = set()
    return _hans


def hans(text):
    """The simplified-only characters in a field, each once, in the order found (code spans left out)."""
    t, out = hans_table(), []
    for c in CODE_RE.sub(' ', text or ''):
        if c in t and c not in out:
            out.append(c)
    return out
