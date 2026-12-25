# ecaclaudemerge.py: eca-llm --merge-settings F: the person's settings file for Claude Code, checked and merged under the settings aos writes for a start.
# read() is the check (C.Blocked: the CLI is not started, as for hooks.json), at each start; under() the merge, ours
# winning; lay() merges and writes the one warning line. Used by each place that writes a settings file: ecaclaudellm,
# ecallmturn (the guard's alone), ecaa2aset (the screen's).
import json
import os

import ecaclaudebase as C
import ecaopts as O

# The keys aos knows, name -> (check, what is wanted). One known key of a wrong type makes Claude Code drop the whole
# --settings file without a word, aos's hooks too (seen with the real CLI). env, permissions and hooks: see check().
TEXT = (lambda v: isinstance(v, str), 'a string')
FLAG = (lambda v: isinstance(v, bool), 'true or false')
TEXTS = (lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v), 'a list of strings')
BIG = (1 << 53) - 1      # above it a whole number is not exact to Claude Code (JavaScript's MAX_SAFE_INTEGER)
DEEP = 100      # levels of nesting taken: the settings are written indented, so a deep file would grow with its square
MODES = ('default', 'acceptEdits', 'plan', 'bypassPermissions', 'dontAsk')
KNOWN = {'model': (lambda v: isinstance(v, str) and v != '', 'a non-empty string'),
         '$schema': TEXT, 'language': TEXT, 'outputStyle': TEXT,
         'includeCoAuthoredBy': FLAG, 'autoMemoryEnabled': FLAG, 'alwaysThinkingEnabled': FLAG,
         'cleanupPeriodDays': (lambda v: type(v) is int and 1 <= v <= BIG, 'a whole number of 1 or more (up to 2**53 - 1)')}
KNOWN_PERMISSIONS = {'allow': TEXTS, 'deny': TEXTS, 'ask': TEXTS, 'additionalDirectories': TEXTS,
                     'defaultMode': TEXT}      # a mode not in MODES: check() names it as one aos cannot check
OBJECT = 'an object'


def quoted(name):
    """A name from the file as a message may hold it."""
    return repr(name)[:60]


def too_deep(v):
    """True when v is nested more than DEEP levels; no recursion."""
    level = [v] if isinstance(v, (dict, list)) else []
    for _ in range(DEEP):
        level = [x for c in level for x in (c.values() if isinstance(c, dict) else c) if isinstance(x, (dict, list))]
    return bool(level)


def check(d, no):
    """The types of the keys aos knows in d; a wrong one: no(sentence), which raises. -> the names aos cannot check
    (other top-level keys, permissions names and modes, hook types, other keys of a hook), as a message may hold them."""
    unknown = []

    def want(ok, key, what):
        if not ok:
            no(f'its {key} is not {what}')
    for k, v in d.items():
        if k in KNOWN:
            want(KNOWN[k][0](v), k, KNOWN[k][1])
        elif k == 'env':
            want(isinstance(v, dict), k, OBJECT)
            for n, x in v.items():
                want(isinstance(x, str), f'env.{quoted(n)}', 'a string')
        elif k == 'permissions':
            want(isinstance(v, dict), k, OBJECT)
            for n, x in v.items():
                if n in KNOWN_PERMISSIONS:
                    want(KNOWN_PERMISSIONS[n][0](x), f'permissions.{n}', KNOWN_PERMISSIONS[n][1])
                    if n == 'defaultMode' and x not in MODES:
                        unknown.append(f'permissions.defaultMode {quoted(x)}')
                else:
                    unknown.append(f'permissions.{quoted(n)}')
        elif k == 'hooks':
            want(isinstance(v, dict), k, 'an object of event -> list of hook groups')
            for event, groups in v.items():
                at = f'hooks.{quoted(event)}'
                want(isinstance(groups, list), at, 'a list of hook groups')
                for i, group in enumerate(groups):
                    check_group(group, f'{at}[{i}]', want, unknown)
        elif k != 'disableAllHooks':      # read() has its own sentence for it
            unknown.append(quoted(k))
    return unknown


def check_group(group, at, want, unknown):
    """One hook group of the file, named at: its "matcher" and "hooks"; other keys in it are harmless."""
    want(isinstance(group, dict), at, OBJECT)
    want(isinstance(group.get('matcher', ''), str), f'{at}.matcher', 'a string')
    want(isinstance(group.get('hooks'), list), f'{at}.hooks', 'a list of hook objects')
    for j, h in enumerate(group['hooks']):
        here = f'{at}.hooks[{j}]'
        want(isinstance(h, dict), here, OBJECT)
        want(isinstance(h.get('type'), str), f'{here}.type', 'a string')
        if h['type'] != 'command':
            unknown.append(f'{here}.type {quoted(h["type"])}')
            continue
        want(isinstance(h.get('command'), str) and h['command'] != '', f'{here}.command', 'a non-empty string')
        t = h.get('timeout', 1)
        want(type(t) in (int, float) and 0 < t <= BIG, f'{here}.timeout', 'a number over 0 (up to 2**53 - 1)')
        unknown.extend(f'{here}.{quoted(k)}' for k in h if k not in ('type', 'command', 'timeout'))


def read(path, blocking, root='', who=''):
    """The settings file at path as a dict; blocking: the eca guard's mode is block at this start. Raises C.Blocked.
    root, who (a start, not only a look): the keys aos cannot check get their one warning line in X/log."""
    def no(why):
        raise C.Blocked(f'{path}: {why}; the CLI was not started (--merge-settings)')
    try:
        if not os.path.isfile(path):
            no('cannot read it: it is not a file that is there')
        with open(path, encoding='utf-8') as fh:
            d = json.load(fh)
        if too_deep(d):
            no(f'cannot read it as JSON (nested more than {DEEP} deep)')
        json.dumps(d, allow_nan=False)      # NaN or Infinity written back would be no JSON to Claude Code
    except (OSError, ValueError, RecursionError) as e:
        no(f'cannot read it as JSON ({e})')
    if not isinstance(d, dict):
        no('it is not a JSON object')
    if d.get('disableAllHooks', False) is not False:
        no('its "disableAllHooks" would turn off the hooks of aos too; take it out (only false may stand there)')
    unknown = check(d, no)
    env = d.get('env', {})
    for name in sorted(env):
        why = O.env_refused(name)
        if why:
            no(f'its "env" may not set {quoted(name)}: {why}')
    if env and blocking:
        no(f'the eca guard blocks (X/eca/guard/mode says block) and its "env" sets {" ".join(map(quoted, sorted(env)))}, which can '
           'change how the CLI runs; give them to the whole proc with kernel exec --env, take them out, or set the mode to log or off')
    if unknown and blocking:
        no(f'{", ".join(unknown)}: aos does not know its type; a wrong one would make Claude Code drop all hooks, the guard\'s too; '
           'take it out, or set the mode to log or off')
    if unknown and root:
        C.warn(root, who, f'--merge-settings: {", ".join(unknown)}: not checked by aos; if one has a wrong type Claude Code drops '
                          'this whole file, the hooks of aos too')
    return d


def under(doc, theirs):
    """doc (ours) with theirs under it -> (the merged doc, the dotted keys where theirs lost to another value of ours).
    Object with object: key by key; list with list (hooks groups): ours first, then theirs; else ours stays."""
    lost = []

    def go(ours, thr, head):
        out = dict(ours)
        for k, v in thr.items():
            if k not in out:
                out[k] = v
            elif isinstance(out[k], dict) and isinstance(v, dict):
                out[k] = go(out[k], v, f'{head}{k}.')
            elif isinstance(out[k], list) and isinstance(v, list):
                out[k] = out[k] + v
            elif out[k] != v:
                lost.append(head + k)
        return out
    return go(doc, theirs, ''), lost


def lay(root, who, doc, theirs):
    """under(), with one warning line in X/log when something of theirs lost."""
    out, lost = under(doc, theirs)
    if lost:
        C.warn(root, who, f'--merge-settings: the settings aos writes win over the file\'s: {", ".join(map(quoted, lost))}')
    return out
