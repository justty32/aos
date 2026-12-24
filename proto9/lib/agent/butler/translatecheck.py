# translatecheck.py: check a translation against its source without a model: is it in the wanted language, and are the names kept as they were.
# Pure functions. The same pair gives the same answer each time. "Kept" means found unchanged in the translation: what
# stood in backticks, paths, and numbers; a translator that rewrites one of them fails the check.
import re

import attention_lang

NEED = 0.6          # the share of the wanted language a translation must have, as the language rule of the attention extension
CODE_RE = re.compile(r'`([^`\n]+)`')
PATH_RE = re.compile(r'(?:[~$\w.\-]+)?/[\w.\-~+@%$]+(?:/[\w.\-~+@%$]*)*')
NUM_RE = re.compile(r'\d+(?:[.,:]\d+)*')
UNTRANSLATABLE = 'UNTRANSLATABLE'      # the one word a translator answers when it cannot translate


def is_path(w):
    """A word with a slash that is a path and not two words joined ("and/or"): it starts at /, ~, . or $, has two
    slashes, or ends in a file name with a dot."""
    return len(w) > 1 and (w[0] in '/~.$' or w.count('/') >= 2 or '.' in w.rsplit('/', 1)[-1])


def kept(source):
    """What a translation of source must hold unchanged, each once, in the order found: the words in backticks, then the
    paths and the numbers outside them."""
    out = []

    def add(s):
        s = s.strip()
        if s and s not in out:
            out.append(s)
    for m in CODE_RE.finditer(source):
        add(m.group(1))
    rest = CODE_RE.sub(' ', source)
    for m in PATH_RE.finditer(rest):
        if is_path(m.group(0)):
            add(m.group(0).rstrip('.,:'))
    for m in NUM_RE.finditer(PATH_RE.sub(lambda m: ' ' if is_path(m.group(0)) else m.group(0), rest)):
        add(m.group(0))
    return out


def why_bad(source, translation, entry):
    """-> None when the translation passes, else one English line saying why not. entry: the wanted language, one of the
    attention standard's "langs"."""
    t = (translation or '').strip()
    if not t:
        return 'the translator answered nothing'
    if t == UNTRANSLATABLE:
        return 'the translator said it cannot translate this'
    if not attention_lang.is_lang(t, entry, NEED, must_have=True):
        return f'the translation is {attention_lang.percent(t, entry)}% {entry["name"]}, needs {round(100 * NEED)}%'
    missing = [k for k in kept(source) if k not in t]
    if missing:
        return 'the translation changed or dropped: ' + ', '.join(missing[:8]) + (' ...' if len(missing) > 8 else '')
    return None
