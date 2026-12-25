# agentsrc.py: an agent source folder S (aos-spec/agent/source): load_source reads its defaults, and the shared listings.
# The defaults: S/agent/llm, system, tools/, hooks/ (a hook's <name>.json: its time limit and argv). The listings are shared by `S agent ...` (agent-src) and the running
# agent (hook ls, tools ls [-j], tools get). SRC_WORDS: the words S itself takes (its help).
import json, os

import aos_lib as L
import aos_json
import aos_later
from agentbase import HOOK_TIMEOUT, check_event, check_hook_event
from extdom import read_ext


# ---------- the words of S ----------

# What S takes, level by level: `S help ...` prints these rows (agent-src).
SRC_WORDS = {(): [('agent', 'the defaults of this agent source, read-only; agent ask runs it once')],
             ('agent',): [('ask [--queue] [--from <abs>] [--image <abs>]... [-t S] [-k] [text...]',
                           'start it once, give it the message (the words, or stdin), print the answer, end it'),
                          ('llm', 'the default model command'), ('system', 'the default system text'),
                          ('tools', 'the default tools: tools ls [-j], tools get <name>'),
                          ('hook', 'the default hooks: hook ls [-a|-l], hook <event> ls [-l]')],
             ('agent', 'tools'): [('ls [-j]', 'the default tools, one a line'), ('get <name>', 'one default tool')],
             ('agent', 'hook'): [('ls [-a|-l]', 'each event and how many hooks it has; -a every hook; -l its time limit too'),
                                 ('<event> ls [-l]', 'the default hooks of one event')]}
for _rows in SRC_WORDS.values():      # help is a word every level takes: listed as the agent's own levels list it
    _rows.append(L.HELP_ROW)


# ---------- the source folder ----------

def read_levels(S, doms):
    """load_source: every level's list from the source folder S, each from its own meta ("What to write in the source
    folder" in aos-spec/base/ext): S/meta.json for X's own, S/<subdomain>/meta.json for each one in doms (the
    subdomains with an ext list of their own, in order: Agent.DOMS), unless that level's .aosm "meta" points
    elsewhere -> ({level: names}, warnings)."""
    out, ws = {}, []
    for lv, d in [('X', S)] + [(n, os.path.join(S, n)) for n in doms]:
        out[lv], w = read_ext(d, 'top-level' if lv == 'X' else lv)
        ws += w
    return out, ws


def load_source(S, doms):
    """Defaults of a source folder S: S/agent/{llm,system,tools/,hooks/<event>/{notify,blockable}/}, and the extensions
    it carries (d['ext']: {level: names}, read_levels over doms). Warnings go to
    d['warnings'] (never stderr here): the running one shows them in its status and logs them when it starts; the links
    to nothing among them are in d['broken'] too, which agent-src prints on stderr for the one-shot S commands."""
    ad = os.path.join(S, 'agent')
    d = {'llm_line': '', 'llm': [], 'system': '', 'history': [], 'tools': {}, 'hooks': {}, 'warnings': [], 'broken': []}
    d['ext'], ws = read_levels(S, doms)     # "Which extensions the source carries" in aos-spec/agent/source: each level's meta (default its meta.json) -> "ext"
    d['warnings'] += ws
    log = d['warnings'].append       # no S/agent/cwd ("agent has no cwd of its own" in aos-spec/agent): the cwd is the proc's, not the agent's
    p, raw, _ = L.read_named(ad, 'llm')
    if p:
        lines = raw.strip().splitlines()
        d['llm_line'] = lines[0].strip() if lines else ''
        try:      # "Written in a file" in aos-spec/base/req: a relative target is from S/agent/, $AOS_... words stay as written
            d['llm'] = aos_later.from_file(d['llm_line'], ad)
            if d['llm']:
                aos_later.replace(d['llm'])      # replaced again at each call: this only warns early (status)
        except aos_later.CannotCall as e:    # agent/source.md: it starts anyway; this one line in status, and each call
            d['llm_warn'] = f'source llm {p}: it cannot be called as things are: {e}'    # fails with it (not "no llm set")
            log(d['llm_warn'])
    p, raw, _ = L.read_named(ad, 'llm-timeout')      # "Where the limit comes from" in aos-spec/agent/timeout: one line, the seconds one llm call may take
    if p:
        try:
            v = float(raw.strip().split()[0])
            if not 0 < v < float('inf'):
                raise ValueError
            d['llm_timeout'] = int(v) if v == int(v) else v
        except (ValueError, IndexError):
            log(f'source llm-timeout skipped: {p}: not a number of seconds more than 0 ({raw.strip()[:40]!r})')
    _, raw, entries = L.read_named(ad, 'system')
    if entries is not None:   # role JSON: role "system" -> the system text, the others -> the starting history
        d['system'] = '\n'.join(e['text'] for e in entries if e['role'] == 'system')
        d['history'] = [{'role': e['role'], 'text': e['text']} for e in entries if e['role'] != 'system']
    else:
        d['system'] = raw
    td_dir = os.path.join(ad, 'tools')
    for n in sorted(os.listdir(td_dir)) if os.path.isdir(td_dir) else []:
        if n.startswith('.'):
            continue
        path = os.path.join(td_dir, n)
        if os.path.islink(path) and not os.path.exists(path):     # a broken link: said plainly
            log(f'source tool skipped: {path}: a link to nothing ({os.readlink(path)})')
            d['broken'].append(d['warnings'][-1])
            continue
        try:
            name = L.read_tooldef(path)['name']
        except ValueError as e:
            log(f'source tool skipped: {e}')
            continue
        if name in d['tools']:      # the first in sorted order wins, the others become warnings
            log(f'source tool skipped: {path}: name "{name}" already taken by {d["tools"][name]} (the first in sorted order)')
            continue
        d['tools'][name] = path
    hd = os.path.join(ad, 'hooks')
    for ev in sorted(os.listdir(hd)) if os.path.isdir(hd) else []:
        bad = check_event(ev) or check_hook_event(ev)
        if bad:
            log(f'source hooks skipped: {os.path.join(hd, ev)}: {bad}')
            continue
        for kind in ('notify', 'blockable'):
            kd = os.path.join(hd, ev, kind)
            if not os.path.isdir(kd):
                continue
            if kind == 'blockable' and not ev.startswith('before_'):
                log(f'source hooks skipped: {kd}: only before_ events can be blockable')
                continue
            names = os.listdir(kd)
            settings = {n for n in names if n.endswith('.json') and n[:-5] in names and not n.startswith('.')}
            for n in sorted(set(names) - settings):
                hp = os.path.join(kd, n)
                if not n.startswith('.') and os.path.islink(hp) and not os.path.exists(hp):    # a broken link: said plainly
                    log(f'source hook {hp}: a link to nothing ({os.readlink(hp)}); it is kept and fails when called')
                    d['broken'].append(d['warnings'][-1])
                if not n.startswith('.'):
                    d['hooks'].setdefault(ev, {})[n] = {'target': os.path.join(kd, n), 'blockable': kind == 'blockable',
                                                       'timeout': HOOK_TIMEOUT}
                    if n + '.json' in settings:
                        try:
                            d['hooks'][ev][n].update(hook_settings(hp + '.json'))
                        except (OSError, ValueError, OverflowError, RecursionError) as e:
                            log(f'source hook settings skipped: {hp}.json: {L.one_line(str(e), 200)}; the hook {n} keeps the defaults')
    return d


def hook_settings(path):
    """S/agent/hooks/<event>/<kind>/<name>.json ("Folder layout" in aos-spec/agent/source): {"timeout": seconds, "argv": [words]},
    each may be left out -> the keys of the hook to set. Raises ValueError (the reason) or OSError; nothing of a wrong file is used."""
    if not os.path.isfile(path):
        raise ValueError('not a file')
    with open(path, encoding='utf-8') as fh:
        v = aos_json.load(fh)
    if not isinstance(v, dict):
        raise ValueError('not a JSON object')
    bad = sorted(set(v) - {'timeout', 'argv'})
    if bad:
        raise ValueError(f'unknown key "{bad[0]}" (the keys are "timeout" and "argv")')
    out = {}
    if 'timeout' in v:
        t = v['timeout']
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 < t < float('inf'):
            raise ValueError('"timeout" is not a number of seconds more than 0')
        out['timeout'] = float(t)      # a whole number too big for that: OverflowError, not used
    if 'argv' in v:
        a = v['argv']
        if not isinstance(a, list) or not all(isinstance(w, str) and '\0' not in w and not any('\ud800' <= c <= '\udfff' for c in w)
                                              for w in a):
            raise ValueError('"argv" is not a list of words')
        why = aos_later.refused(a)
        if why:
            raise ValueError(why)
        if a:
            out['argv'] = a
    return out


def hook_words(h):
    """A hook's program as kept: target and its argv ("Programs to run later" in aos-spec/base/req; "argv" only when given)."""
    return [h['target']] + list(h.get('argv') or [])


def hook_target_text(h):
    """The target column of hook ls: the whole string of words, unreplaced ("Words with $" in the details of aos-spec/base/req)."""
    return aos_later.text(hook_words(h))


def tool_words(v):
    """A tool as kept in tools: a path (no argv, as before) or [target, argv...] ("tools add" with argv)."""
    return [v] if isinstance(v, str) else list(v)


def tool_value(words):
    """The other way: what tools keeps for these words (a path alone stays a string, so a save.json reads as before)."""
    return words[0] if len(words) == 1 else list(words)


def tool_run_words(v):
    """The tool's words as run now, its $AOS_... words replaced from our env ("Words with $" in aos-spec/base/req).
    Raises aos_later.CannotCall."""
    return aos_later.replace(tool_words(v))


def tool_def(v):
    """The tooldef of a kept tool: its words replaced now, then `<target> [argv...] tooldef` (or a folder's tooldef.json;
    "tools" in aos-spec/agent/main/detail.md). Raises ValueError (one that cannot be called too)."""
    try:
        w = tool_run_words(v)
    except aos_later.CannotCall as e:
        raise ValueError(f'{aos_later.text(tool_words(v))}: cannot be called: {e}')
    return L.read_tooldef(w[0], argv=w[1:])


def hook_lines(hooks, all_=False, event=None, long=False):
    """long (hook ls -l): every hook, with its time limit in seconds as a last column."""
    out, all_ = [], all_ or long
    for ev in sorted(hooks):
        hs = hooks[ev]
        if event is not None and ev != event:
            continue
        if not hs:
            continue
        if event is None and not all_:
            out.append(f'{ev}\t{len(hs)}')
            continue
        for n, h in hs.items():
            kind = 'blockable' if h['blockable'] else 'notify'
            tg = hook_target_text(h) + (f'\t{h.get("timeout", HOOK_TIMEOUT):g}' if long else '')
            out.append(f'{n}\t{kind}\t{tg}' if event is not None else f'{ev}\t{n}\t{kind}\t{tg}')
    return ''.join(x + '\n' for x in out)


def tool_jsons(tools, descs=None, warn=None):
    """tools ls -j ("tools ls -j" in aos-spec/agent) -- one tooldef JSON a line, the one sent to the model (name = the registered name,
    description = the --desc one when given); one that cannot be read is left out (warn(msg) when given)."""
    out = ''
    for name, path in tools.items():
        try:
            td = tool_def(path)
        except ValueError as e:
            if warn:
                warn(f'tool "{name}" left out of tools ls -j: {e}')
            continue
        td['name'] = name
        if descs and name in descs:
            td['description'] = descs[name]
        out += json.dumps(td, ensure_ascii=False) + '\n'
    return out


def tool_lines(tools, descs=None):
    out = ''
    for name, path in tools.items():
        try:
            desc = tool_def(path)['description']
        except ValueError as e:
            desc = f'(broken: {e})'
        if descs and name in descs:     # tools add --desc
            desc = descs[name]
        out += f'{name}\t{" ".join(desc.split())}\n'
    return out


def tool_get(tools, name, descs=None):
    if name not in tools:
        return 1, L.err_text(f'no tool named "{name}"')
    try:
        td = tool_def(tools[name])
    except ValueError as e:
        return 1, L.err_text(str(e))
    td['name'] = name
    if descs and name in descs:
        td['description'] = descs[name]
    argv = tool_words(tools[name])[1:]
    if argv:      # the words it was added with, as kept ("Words with $" not replaced)
        td['argv'] = argv
    return 0, json.dumps(td, ensure_ascii=False, indent=2) + '\n'
