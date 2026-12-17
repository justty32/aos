"""aos_blueprint_read: reads a running tree back into the text of a blueprint that builds the same shape.

What it reads, level by level: 'kernel ls -j' (id, target, cwd, env names) and the instance's meta.json of each level
(ext-added, ext-deleted). Targets inside the install are written as '$AOS_HOME/...'. It does not read what changed
after start (llm line, tools, goals, timers), env values (only names: the shell gives them at build), or procs added
with 'kernel add'. A level it cannot read (a stopped kernel) becomes a comment in the text. Reads only; sends only
'kernel ls -j'.
"""
import os

from aos_blueprint import ROOT_LEVEL, unexpand
from aos_blueprint_run import kernel_ls, read_meta

INDENT = '    '


def read(root, home):
    """-> (lines of the blueprint text, list of why for the parts that could not be read)."""
    missing = []
    body = _level(root, home, 1, missing)
    head = [f'"""Read back from {root} by aos-blueprint read; env values come from the shell that builds it."""',
            'from aos_blueprint import blueprint, proc', '', 'blueprint({']
    return head + body + ['})'], missing


def _level(k, home, depth, missing):
    pad = INDENT * depth
    listed, why = kernel_ls(home, k)
    if why:
        missing.append(why)
        return [f'{pad}# not read: {why}']
    out = []
    for proc_id, entry in listed.items():
        x = os.path.join(k, 'kernel', 'procs', proc_id)
        if entry.get('kind') == 'add':
            out.append(f"{pad}# {proc_id}: added with kernel add ({entry.get('target')}); a blueprint does not write it")
            continue
        args = [repr(unexpand(entry.get('target', ''), home))] + _kwargs(entry, x)
        top = read_meta(x, ROOT_LEVEL)          # an agent that carries kernel says so; a plain kernel has no meta.json
        kernel = os.path.isdir(os.path.join(x, 'kernel')) and (top is None or 'kernel' in (top.get('ext') or []))
        if entry.get('status') != 'running' and kernel:
            out.append(f"{pad}# {proc_id} is {entry.get('status')}: what is under it is not read")
            missing.append(f"{x} is {entry.get('status')}: what is under it is not read")
        children = []
        if entry.get('status') == 'running' and kernel:
            children = _level(x, home, depth + 1, missing)
        if children:
            out.append(f"{pad}{proc_id!r}: proc({', '.join(args)}, procs={{")
            out += children
            out.append(f'{pad}}}),')
        else:
            out.append(f"{pad}{proc_id!r}: proc({', '.join(args)}),")
    return out


def _kwargs(entry, x):
    out = []
    if entry.get('cwd'):
        out.append(f"cwd={entry['cwd']!r}")
    if entry.get('env'):
        out.append(f"env={sorted(entry['env'])!r}")
    add, rm = _ext(x)
    if add:
        out.append(f'ext_add={add!r}')
    if rm:
        out.append(f'ext_rm={rm!r}')
    return out


def _ext(x):
    """-> (level -> names added after start, level -> names removed), from X/meta.json and X/<domain>/meta.json."""
    add, rm = {}, {}
    top = read_meta(x, ROOT_LEVEL) or {}
    levels = [ROOT_LEVEL] + [d for d in top.get('ext', []) + top.get('ext-deleted', []) if isinstance(d, str)]
    for level in dict.fromkeys(levels):
        meta = top if level == ROOT_LEVEL else (read_meta(x, level) or {})
        if meta.get('ext-added'):
            add[level] = [n for n in meta['ext-added'] if n in meta.get('ext', [])]
        if meta.get('ext-deleted'):     # only what the source gave: one added and then removed again is nothing
            rm[level] = [n for n in meta['ext-deleted'] if n in meta.get('ext-original', []) and n not in meta.get('ext', [])]
    return {k: v for k, v in add.items() if v}, {k: v for k, v in rm.items() if v}

