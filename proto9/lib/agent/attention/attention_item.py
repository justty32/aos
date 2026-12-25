# attention_item.py: one item meant for the user: reading it from a call's stdin, the rules that reject it, what it costs to read.
# "The item", "Rejected: bad format", "Costly: note" in aos-spec/agent/attention. check() answers every rule broken at
# once (rule name, English sentence); cost() counts; notes() names where it is dear to read. No model is asked.
import json
import os
import re
import unicodedata

import aos_json
import attention_lang as lang
from attention_std import lang_entry

KEYS = {'title': str, 'text': str, 'figures': list, 'options': list, 'recommend': str, 'why': str, 'steps': list,
        'detail': str}
KINDS = ('decide', 'review', 'do', 'open')
LEVELS = ('low', 'normal', 'high')
FIGURES = ('ascii',)
PUNCT_RE = re.compile(r'[\s,.;:!?，。；：！？、…—\-()（）「」『』\[\]【】]')
LANG_HINT = '(code spans, and names: runs with _ / . : = $ or digits, are not counted)'
LANG = 'lang-'      # the language rule's name is this and the language: lang-zh
FIX_LANG = 'write title and text in {}, conclusion first; put a bare name in backticks'
FIX = {'figure': 'keep every figure line within the column limit, no TAB', 'options': 'a decide needs 2 to 4 options, '
       'each with "key", "text", "then", and "recommend" naming one key', 'steps': 'a do needs 1 to 5 steps',
       'detail': 'give "detail" as the absolute path of a readable file', 'title': 'give one line as "title"',
       'json': 'stdin is one JSON object: title, text, figures, options, recommend, why, steps, detail'}


def cols(s):
    """Columns of a line on a terminal: a wide character (Chinese, full width) is 2, a combining one 0."""
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)


def read(raw):
    """stdin of a call -> (doc, None) or (None, why): one JSON object."""
    try:
        doc = aos_json.loads(raw.decode('utf-8') if isinstance(raw, bytes) else raw)
    except (ValueError, UnicodeDecodeError) as e:
        return None, f'stdin is not JSON ({e})'
    if not isinstance(doc, dict):
        return None, 'stdin is not a JSON object'
    try:
        json.dumps(doc, ensure_ascii=False).encode()
    except (UnicodeEncodeError, RecursionError):      # a lone surrogate: it could be neither kept nor shown
        return None, 'stdin holds half a character (a lone surrogate), or is nested too deep'
    return doc, None


def shape(doc):
    """The json rule: keys known, types right -> the sentences of what is wrong."""
    bad = [f'unknown key "{k}"' for k in doc if k not in KEYS]
    bad += [f'"{k}" must be {"a string" if t is str else "a list"}' for k, t in KEYS.items() if k in doc and not isinstance(doc[k], t)]
    for f in doc.get('figures') if isinstance(doc.get('figures'), list) else ():
        if not (isinstance(f, dict) and isinstance(f.get('type'), str) and set(f) <= {'type', 'text', 'path'}
                and isinstance(f.get('text', ''), str)):
            bad.append('each figure is {"type": "ascii", "text": "..."}')
            break
    for o in doc.get('options') if isinstance(doc.get('options'), list) else ():
        if not (isinstance(o, dict) and set(o) <= {'key', 'text', 'then'} and all(isinstance(v, str) for v in o.values())):
            bad.append('each option is {"key": "...", "text": "...", "then": "..."}')
            break
    if isinstance(doc.get('steps'), list) and not all(isinstance(s, str) and s.strip() for s in doc['steps']):
        bad.append('each step is a non-empty string')
    return bad


def lang_fields(doc):
    """(name, text, must hold a Chinese character) of each field the language rule reads."""
    out = [('title', doc.get('title', ''), True), ('text', doc.get('text', ''), False), ('why', doc.get('why', ''), False)]
    for i, o in enumerate(doc.get('options') or (), 1):
        out += [(f'option {i} text', o.get('text', ''), False), (f'option {i} then', o.get('then', ''), False)]
    return [f for f in out if f[1]]


def check(doc, typ, kind, std, look=True):
    """Every rule this item breaks -> [(rule, sentence)], in the order they are printed; [] = it is well formed.
    look False: "detail" is not tested on the disk."""
    bad = [('json', s) for s in shape(doc)]
    if bad:
        return bad
    t = doc.get('title')
    if not t or not t.strip():
        bad.append(('title', 'no "title" (one line: the conclusion, or the question)'))
    elif '\n' in t or any(unicodedata.category(c) == 'Cc' for c in t):
        bad.append(('title', '"title" must be one line with no control character'))
    elif cols(t) > std['title_cols']:
        bad.append(('title', f'"title" is {cols(t)} columns, at most {std["title_cols"]} (a Chinese character is 2)'))
    need = std.get('lang') or {}
    entry = lang_entry(std)
    if entry:
        share = need.get('share', 0.6)
        for name, text, must in lang_fields(doc):
            if not lang.is_lang(text, entry, share, must):
                bad.append((LANG + need['need'], f'{name} is {lang.percent(text, entry)}% {entry["name"]}, needs {round(share * 100)}% {LANG_HINT}'))
    for i, f in enumerate(doc.get('figures') or (), 1):
        if f['type'] not in FIGURES:
            bad.append(('figure', f'figure {i}: type "{f["type"]}" is not known here ({", ".join(FIGURES)})'))
            continue
        rows = f.get('text', '').split('\n')
        if any('\t' in r for r in rows):
            bad.append(('figure', f'figure {i} has a TAB (use blanks)'))
        wide = max((cols(r) for r in rows), default=0)
        if wide > std['figure_cols']:
            bad.append(('figure', f'figure {i} has a line of {wide} columns, at most {std["figure_cols"]}'))
    opts = doc.get('options') or []
    if typ == 'ask' and kind == 'decide':
        keys = [o.get('key') for o in opts]
        if not 2 <= len(opts) <= 4:
            bad.append(('options', f'kind decide needs 2 to 4 options, got {len(opts)}'))
        elif len(set(keys)) != len(keys) or not all(o.get('key') and o.get('text') and o.get('then') for o in opts):
            bad.append(('options', 'each option needs its own "key", a "text" and a "then" (what choosing it leads to)'))
        if doc.get('recommend') not in keys or not keys:
            bad.append(('options', 'kind decide needs "recommend" (the key of one option)'))
    if typ == 'ask' and kind == 'do' and not 1 <= len(doc.get('steps') or ()) <= 5:
        bad.append(('steps', f'kind do needs 1 to 5 steps, got {len(doc.get("steps") or ())}'))
    d = doc.get('detail')
    if d is not None:
        if not d.startswith('/'):
            bad.append(('detail', '"detail" must be an absolute path'))
        elif not look:
            pass
        elif not os.path.isfile(d) or not os.access(d, os.R_OK):
            bad.append(('detail', f'"detail" {d} is not a readable file'))
        elif os.path.getsize(d) > std['detail_max']:
            bad.append(('detail', f'"detail" {d} is {os.path.getsize(d)} bytes, at most {std["detail_max"]}'))
    return bad


def bad_text(bad, std):
    """What a rejected caller gets: one line a rule broken, then how to fix the first kinds."""
    rules = []
    for r, _ in bad:
        if r not in rules:
            rules.append(r)
    return ''.join(f'bad format {r}: {s}\n' for r, s in bad) + 'fix: ' + '; '.join(
        FIX_LANG.format(lang.write_as(lang_entry(std))) if r.startswith(LANG) else FIX[r] for r in rules[:2]) + '\n'


def words_of(doc):
    """The text the user reads besides the title and the figures, as one list of strings."""
    out = [doc.get('text', ''), doc.get('why', '')] + list(doc.get('steps') or ())
    for o in doc.get('options') or ():
        out += [o.get('text', ''), o.get('then', '')]
    return [s for s in out if s]


def count(s):
    """Characters as the user reads them: a Chinese character is 1, a word of another language 1; code and names are 0."""
    zh, other = lang.zh_count(s)
    return zh + other


def cost(doc):
    """What one item costs to read -> {"chars", "lines", "terms", "figures", "options"}. A figure does not count as
    characters unless more than half of it is Chinese (text put into a figure)."""
    ws = words_of(doc)
    chars = sum(count(s) for s in ws)
    for f in doc.get('figures') or ():
        t = f.get('text', '')
        if count(t) and sum(1 for c in t if lang.is_han(c)) * 2 > count(t):
            chars += count(t)
    text = doc.get('text', '')
    return {'chars': chars, 'lines': len(text.split('\n')) if text else 0, 'terms': sum(lang.zh_count(s)[1] for s in ws),
            'figures': len(doc.get('figures') or ()), 'options': len(doc.get('options') or ())}


def notes(doc, typ, kind, c, std):
    """Where this item is dear to read -> [(name, sentence)]; it is taken all the same."""
    out, ws = [], words_of(doc)
    if (std.get('lang') or {}).get('need') == 'zh' and std.get('hans') == 'note':
        found = [h for s in [doc.get('title', '')] + ws for h in lang.hans(s)]
        if found:
            out.append(('lang-hant', f'simplified characters: {"".join(dict.fromkeys(found))[:20]}'))
    if c['chars'] > std['no_figure_chars'] and not c['figures']:
        out.append(('no-figure', f'{c["chars"]} chars of text and no figure'))
    if not doc.get('detail') and (c['chars'] > std['no_detail_chars'] or (typ == 'ask' and kind == 'review')):
        out.append(('no-detail', 'a review with no "detail" file' if c['chars'] <= std['no_detail_chars'] else
                    f'{c["chars"]} chars of text and no "detail" file'))
    tall = max((len(f.get('text', '').split('\n')) for f in doc.get('figures') or ()), default=0)
    if c['lines'] > std['text_lines'] or tall > std['figure_lines']:
        out.append(('long', f'text of {c["lines"]} lines (over {std["text_lines"]})' if c['lines'] > std['text_lines'] else
                    f'a figure of {tall} lines (over {std["figure_lines"]})'))
    zh = sum(lang.zh_count(s)[0] for s in ws)
    if c['terms'] and c['terms'] > std['terms_share'] * (zh + c['terms']):
        out.append(('terms', f'{c["terms"]} words of another language in {zh + c["terms"]}'))
    hit = [w for w in std.get('avoid') or () if any(w in s for s in [doc.get('title', '')] + ws)]
    if hit:
        out.append(('words', f'words the user asked not to hear: {" ".join(hit)}'))
    run = max((count(p) for s in ws for p in PUNCT_RE.split(lang.CODE_RE.sub(' ', s))), default=0)
    if run > std['long_line']:
        out.append(('long-line', f'{run} characters in a row with no punctuation (over {std["long_line"]})'))
    return out
