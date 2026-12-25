# attention_std.py: the standard of one attention folder: the shipped standard.json with the node's own file laid over it, key by key.
# "Two files" in aos-spec/agent/attention: FOLDER/standard.json holds only what differs from the shipped one; a key
# whose value is an object is laid over one level down (so one word of "words" can be changed alone). A file that cannot
# be read as a JSON object, or holds a key the shipped one has not, is broken: Broken is raised and nothing it governs
# is taken until it is fixed; so is one that asks for a language "langs" does not have ("The language rule").
# Nothing here asks a model; the same files give the same standard.
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(HERE)), 'base'))      # imported with this folder alone on the path too
import aos_json  # noqa: E402

SHIPPED = os.path.join(HERE, 'standard.json')
NAME = 'standard.json'
LANG_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}')      # a key of "langs": it stands in the rule's name, lang-<key>


class Broken(Exception):
    """A table of this folder (standard.json, limits.json) cannot be used: the calls it governs answer 1."""


def read_json(path, what):
    """-> the JSON value of path; Broken with the file and the reason when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as fh:
            return aos_json.load(fh)
    except (OSError, ValueError) as e:
        raise Broken(f'{path}: cannot read {what} as JSON ({e}); fix it: nothing it governs is taken until then') from e


def shipped():
    doc = read_json(SHIPPED, 'the shipped standard')
    if not isinstance(doc, dict):
        raise Broken(f'{SHIPPED}: not a JSON object')
    return doc


def langs_why(std):
    """What is wrong with "lang" and "langs" of a standard -> one sentence, or None."""
    langs = std['langs']
    if not isinstance(langs, dict):
        return '"langs" is not an object {"<language>": {"name", "write", "letters"}}'
    for k, e in langs.items():
        letters = e.get('letters') if isinstance(e, dict) else None
        if not (LANG_RE.fullmatch(k) and isinstance(letters, list) and letters and all(isinstance(x, str) and x for x in letters)
                and isinstance(e.get('name'), str) and e['name'].strip() and isinstance(e.get('write', ''), str)):
            return (f'"langs" "{k}" is not {{"name": "Japanese", "letters": ["HIRAGANA", "KATAKANA", "CJK"]}} (and "write", if wanted; '
                    'the key is letters, digits, "-" and "_")')
    lang = std['lang']
    if not lang:
        return None
    if not isinstance(lang, dict):
        return '"lang" is not null or an object {"need": "<language>", "share": 0.6}'
    odd = sorted(set(lang) - {'need', 'share'})
    if odd:
        return f'"lang" has an unknown key "{odd[0]}" (known: need, share)'
    share, need = lang.get('share', 0.6), lang.get('need')
    if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 <= share <= 1:
        return '"share" of "lang" is not a number from 0 to 1'
    return None if need is None else unknown_lang(need, langs)


def unknown_lang(key, langs):
    """The sentence that refuses a language not in langs, naming the known ones; None for a known one."""
    if isinstance(key, str) and key in langs:
        return None
    return f'language {json.dumps(key, ensure_ascii=False)} is not known (known: {", ".join(sorted(langs))}; more go into "langs" of the standard)'


def load(folder):
    """The standard in force for folder: shipped, then FOLDER/standard.json over it key by key -> a dict."""
    std = shipped()
    own = os.path.join(folder, NAME) if folder else None
    if not own or not os.path.exists(own):
        return std
    doc = read_json(own, 'the standard')
    if not isinstance(doc, dict):
        raise Broken(f'{own}: not a JSON object; fix it: nothing it governs is taken until then')
    for k, v in doc.items():
        if k not in std:
            raise Broken(f'{own}: unknown key "{k}" (known: {", ".join(sorted(std))}); fix it: nothing it governs is '
                         'taken until then')
        if isinstance(std[k], dict) and isinstance(v, dict):
            std[k] = dict(std[k], **v)
        else:
            std[k] = v
    why = langs_why(std)
    if why:
        raise Broken(f'{own}: {why}; fix it: nothing it governs is taken until then')
    return std


def lang_entry(std):
    """The entry of "langs" for the language the standard asks for, or None when it asks for none."""
    need = (std.get('lang') or {}).get('need')
    return std['langs'][need] if need else None


def word(std, key, **kw):
    """One of the strings written for the user ("words" of the standard), with {name} parts filled in; a key not there
    gives the key itself, so a missing word shows and nothing crashes."""
    s = (std.get('words') or {}).get(key)
    if not isinstance(s, str):
        return key
    try:
        return s.format(**kw)
    except (KeyError, IndexError, ValueError):
        return s
