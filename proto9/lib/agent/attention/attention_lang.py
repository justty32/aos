# attention_lang.py: is a field in the wanted language, and does it hold simplified-only characters ("The language rule", "Costly: note" in aos-spec/agent/attention).
# Counting only, no model: the same field gives the same numbers each time. zh_count cuts a field at every border between
# Chinese characters and the rest, drops code spans and the runs that are names (paths, flags, numbers), then counts
# Chinese characters against units of other languages. A language is one entry of the standard's "langs" ({"name", "write",
# "letters"}): lang_count counts the same units, sorted by whether their letters are the entry's; for "letters": ["CJK"]
# that is zh_count. hans lists the characters found in the table hans-only.txt.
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


def run_units(run, has):
    """One run with no Chinese character and no blank in it -> (its units in the wanted language, its other units): none for
    a name, a number or punctuation only; else each kana or hangul character 1, and 1 more when it has any other letter
    (one word, in the language when more than half of those letters are). has(c): is c a letter of the language.
    Punctuation at either end is ignored except for a leading name character."""
    if run.startswith('-'):
        return 0, 0
    punct = ''.join(c for c in set(run) if unicodedata.category(c)[0] in 'PSZC')
    run = run.rstrip(punct)
    run = run.lstrip(''.join(c for c in punct if c not in NAME_CHARS))
    if not run or any(c in NAME_CHARS or c.isdigit() for c in run):
        return 0, 0
    syl = [has(c) for c in run if is_syllable(c)]
    word = [has(c) for c in run if unicodedata.category(c)[0] == 'L' and not is_syllable(c)]
    mine = sum(syl) + (1 if sum(word) * 2 > len(word) else 0)
    return mine, len(syl) + (1 if word else 0) - mine


def other_units(run):
    """The units of a run (run_units), whatever their language."""
    return sum(run_units(run, is_han))


def has_letters(entry):
    """-> has(c): is c a letter of this language: the first word of its Unicode name ("LATIN", "HIRAGANA"; "CJK" for a Chinese
    character) stands in the entry's "letters"."""
    names = {x.upper() for x in entry['letters']}

    def has(c):
        return 'CJK' in names if is_han(c) else bool(names & set(unicodedata.name(c, '').split(' ')[0].split('-')))
    return has


def count_units(text, has):
    """-> (units in the wanted language, other units) of one field; code spans (`...`) are left out first."""
    text = CODE_RE.sub(' ', text or '')
    mine, other, run = 0, 0, ''
    for c in text + ' ':
        if is_han(c) or c.isspace():
            a, b = run_units(run, has) if run else (0, 0)
            mine, other, run = mine + a, other + b, ''
            if is_han(c):
                mine, other = (mine + 1, other) if has(c) else (mine, other + 1)
        else:
            run += c
    return mine, other


def zh_count(text):
    """-> (Chinese characters, units of other languages) of one field."""
    return count_units(text, is_han)


def lang_count(text, entry):
    return count_units(text, has_letters(entry))


def is_lang(text, entry, need=0.6, must_have=False):
    """Is this field in the language of entry: its share is at least `need`; a field with nothing to count passes unless
    must_have (a title needs one unit of the language at least)."""
    mine, other = lang_count(text, entry)
    if mine + other == 0:
        return not must_have
    return mine >= 1 and mine / (mine + other) >= need


def percent(text, entry):
    """The share of the language in one field, in whole percent; 0 when it has nothing to count (names and code only)."""
    mine, other = lang_count(text, entry)
    return round(100 * mine / (mine + other)) if mine + other else 0


def write_as(entry):
    """How the language is said to whoever is to write it ("Traditional Chinese as written in Taiwan")."""
    return entry.get('write') or entry['name']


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
