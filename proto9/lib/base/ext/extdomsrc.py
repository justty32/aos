# extdomsrc.py: one level's ext list as written in a source folder (read_ext: its .aosm "meta", then meta.json), with warnings.
# "What to write in the source folder" in aos-spec/base/ext.
import os

import aos_json
from aos_mt import aosm_meta
from extdomreg import names_of

DEFAULT = 'meta.json'       # a source folder's level with no "meta" in its .aosm: this file in the level's folder ("What to write in the source folder" in aos-spec/base/ext)


def read_ext(d, level):
    """One level's list from a source folder (d: the folder of that level, e.g. S or S/agent; "What to write in the source folder" in aos-spec/base/ext): (the
    names as written, dropping repeats; warnings). Its meta is d/meta.json unless d/.aosm's "meta" points elsewhere: a
    string, or an object's "." entry (aos_mt.aosm_meta: from d, absolute as it is, $AOS_HOME/ replaced). No .aosm, no
    "meta" in it, or an object with no "." is not written: d/meta.json. A .aosm not read as a JSON object: one warning,
    then d/meta.json. A "meta" written wrong (empty, a number, null, $AOS_HOME/ with AOS_HOME unset, ...): one warning,
    none. The meta not there, or no "ext" in it, is none and says nothing (a "meta" pointing at a file not there does
    not fall back to d/meta.json); a meta or a list written wrong is none too, with one warning."""
    ws = []
    a = os.path.join(d, '.aosm')
    try:
        with open(a, encoding='utf-8') as fh:
            m = aos_json.load(fh)
    except FileNotFoundError:
        m = {}
    except (OSError, ValueError) as e:
        m, ws = {}, [f'{a}: cannot read it as JSON ({e}); taking the {level} ext list from {DEFAULT}']
    if not isinstance(m, dict):
        m, ws = {}, [f'{a}: not a JSON object; taking the {level} ext list from {DEFAULT}']
    p, why = aosm_meta(m, d)
    if why:
        return [], [f'{a}: {why}; nothing in the {level} ext list']
    p = p or os.path.join(d, DEFAULT)
    if not os.path.isfile(p):
        return [], ws
    try:
        with open(p, encoding='utf-8') as fh:
            doc = aos_json.load(fh)
    except (OSError, ValueError) as e:
        return [], ws + [f'{p}: cannot read it as JSON ({e}); nothing in the {level} ext list']
    if not isinstance(doc, dict):
        return [], ws + [f'{p}: not a JSON object; nothing in the {level} ext list']
    if 'ext' not in doc:
        return [], ws
    if not isinstance(doc['ext'], list) or not all(isinstance(x, str) for x in doc['ext']):
        return [], ws + [f'{p}: "ext" is not a list of names; nothing in the {level} ext list']
    return names_of(doc['ext']), ws
