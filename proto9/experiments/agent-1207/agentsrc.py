# agentsrc.py: an agent source folder S (spec-1208 agent-src.md, source v0.1.3-0.1.5): load_source reads its defaults (S/agent/llm, system, tools/, hooks/), and the listings shared by `S agent ...` (agent-src) and the running agent (hook ls, tools ls [-j], tools get).
import json, os

import aoslib as L
import aoslater
from agentext import read_levels
from agentbase import HOOK_TIMEOUT, check_event, check_hook_event


# ---------- the source folder (source v0.1.3) ----------

def load_source(S):
    """Defaults of a source folder S: S/agent/{llm,system,tools/,hooks/<event>/{notify,blockable}/}, and the extensions
    it carries (d['ext']: {level: names}, agentext.read_levels). Warnings go to
    d['warnings'] (never stderr here): the running one shows them in its status and logs them when it starts; the links
    to nothing among them are in d['broken'] too, which agent-src prints on stderr for the one-shot S commands."""
    ad = os.path.join(S, 'agent')
    d = {'llm_line': '', 'llm': [], 'system': '', 'history': [], 'tools': {}, 'hooks': {}, 'warnings': [], 'broken': []}
    d['ext'], ws = read_levels(S)     # user 12-09 paragraphs 299, 313, 314: each level's meta (default its meta.json) -> "ext"
    d['warnings'] += ws
    log = d['warnings'].append       # no S/agent/cwd any more (source v0.1.5, part 126): the cwd is the proc's, not the agent's
    p, raw, _ = L.read_named(ad, 'llm')
    if p:
        lines = raw.strip().splitlines()
        d['llm_line'] = lines[0].strip() if lines else ''
        try:      # "Written in a file" in aos-spec/base/req: a relative target is from S/agent/, $AOS_... words stay as written
            d['llm'] = aoslater.from_file(d['llm_line'], ad)
            if d['llm']:
                aoslater.replace(d['llm'])      # replaced again at each call: this only warns early (status)
        except aoslater.CannotCall as e:    # agent/source.md: it starts anyway; this one line in status, and each call
            d['llm_warn'] = f'source llm {p}: it cannot be called as things are: {e}'    # fails with it (not "no llm set")
            log(d['llm_warn'])
    p, raw, _ = L.read_named(ad, 'llm-timeout')      # agent rule 67: one line, the seconds one llm call may take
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
        if os.path.islink(path) and not os.path.exists(path):     # user 12-09 paragraph 297: said plainly
            log(f'source tool skipped: {path}: a link to nothing ({os.readlink(path)})')
            d['broken'].append(d['warnings'][-1])
            continue
        try:
            name = L.read_tooldef(path)['name']
        except ValueError as e:
            log(f'source tool skipped: {e}')
            continue
        if name in d['tools']:      # user-advice 12-07: the first in sorted order wins, the others become warnings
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
            for n in sorted(os.listdir(kd)):
                hp = os.path.join(kd, n)
                if not n.startswith('.') and os.path.islink(hp) and not os.path.exists(hp):    # user 12-09 paragraph 297
                    log(f'source hook {hp}: a link to nothing ({os.readlink(hp)}); it is kept and fails when called')
                    d['broken'].append(d['warnings'][-1])
                if not n.startswith('.'):
                    d['hooks'].setdefault(ev, {})[n] = {'target': os.path.join(kd, n), 'blockable': kind == 'blockable',
                                                       'timeout': HOOK_TIMEOUT}
    return d


def hook_lines(hooks, all_=False, event=None):
    out = []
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
            out.append(f'{n}\t{kind}\t{h["target"]}' if event is not None else f'{ev}\t{n}\t{kind}\t{h["target"]}')
    return ''.join(x + '\n' for x in out)


def tool_jsons(tools, descs=None, warn=None):
    """agent rule 18: tools ls -j -- one tooldef JSON a line, the one sent to the model (name = the registered name,
    description = the --desc one when given); one that cannot be read is left out (warn(msg) when given)."""
    out = ''
    for name, path in tools.items():
        try:
            td = L.read_tooldef(path)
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
            desc = L.read_tooldef(path)['description']
        except ValueError as e:
            desc = f'(broken: {e})'
        if descs and name in descs:     # v0.1.4 tools add --desc
            desc = descs[name]
        out += f'{name}\t{" ".join(desc.split())}\n'
    return out


def tool_get(tools, name, descs=None):
    if name not in tools:
        return 1, L.err_text(f'no tool named "{name}"')
    try:
        td = L.read_tooldef(tools[name])
    except ValueError as e:
        return 1, L.err_text(str(e))
    td['name'] = name
    if descs and name in descs:
        td['description'] = descs[name]
    return 0, json.dumps(td, ensure_ascii=False, indent=2) + '\n'
