# attention_std.py: the standard of one attention folder: the shipped standard.json with the node's own file laid over it, key by key.
# "Two files" in aos-spec/agent/attention: FOLDER/standard.json holds only what differs from the shipped one; a key
# whose value is an object is laid over one level down (so one word of "words" can be changed alone). A file that cannot
# be read as a JSON object, or holds a key the shipped one has not, is broken: Broken is raised and nothing it governs
# is taken until it is fixed. Nothing here asks a model; the same files give the same standard.
import json
import os

HERE = os.path.dirname(os.path.realpath(__file__))
SHIPPED = os.path.join(HERE, 'standard.json')
NAME = 'standard.json'


class Broken(Exception):
    """A table of this folder (standard.json, limits.json) cannot be used: the calls it governs answer 1."""


def read_json(path, what):
    """-> the JSON value of path; Broken with the file and the reason when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError) as e:
        raise Broken(f'{path}: cannot read {what} as JSON ({e}); fix it: nothing it governs is taken until then') from e


def shipped():
    doc = read_json(SHIPPED, 'the shipped standard')
    if not isinstance(doc, dict):
        raise Broken(f'{SHIPPED}: not a JSON object')
    return doc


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
    return std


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
