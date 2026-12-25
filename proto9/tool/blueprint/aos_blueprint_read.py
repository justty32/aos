"""aos_blueprint_read: reads a running tree back into the text of a blueprint that builds the same shape.

What it reads, level by level: 'kernel ls -j' (id, target, cwd, env names, log, args, ns lists) and the instance's meta.json of each level
(ext-added, ext-deleted) that the proc rebuilt from its source will have, down to X/eca/claude: a level its parent lists
now, or claude carried by default when the source's llm line is eca-llm claude (llm_cli; build does not carry the llm
line) and not taken off. Targets inside the install are written as '$AOS_HOME/...'. What was
changed on a running agent after start (aos_blueprint_changed asks it): its cwd now and a short goal are written; the llm
line, prompt, tools, hooks, timers, a long goal and what is new in its source are one comment each that names them and the
request that prints them. It does not write env values (only names: the shell gives them at build), or procs added
with 'kernel add', or a kernel's shared list (K/kernel/ns.json; a comment names it). A list that only limits use and
that 'kernel ls -j' does not name becomes a comment, so does a proc never started (its lists are not known). A level it cannot read (a stopped kernel) becomes a comment in the
text. Reads only; sends only requests that read.
"""
import json
import os
import re

from aos_blueprint import LEVEL_RE, ROOT_LEVEL, expand, unexpand
from aos_blueprint_changed import carries_agent, changed, how_to_see, kernel_ls, read_meta, short_goal, words_of
from aos_blueprint_diff import cwd_changed, limited_only, never_started, newer_line, own_lists

INDENT = '    '
# levels a parent may carry without listing them in "ext" ("Claude Code ecas carry claude by default" in
# aos-spec/agent/eca/claude/main): name -> the CLI the source's llm line must run (eca-llm <cli>) for it to be carried
# by default on the rebuilt proc; read when their meta.json is there and the parent has not taken them off
BY_DEFAULT = {'eca': {'claude': 'claude'}}
LLM_NAMES = ('eca-llm', 'aos-eca-llm')     # the names eca-llm goes by (ecalib.LLM_NAMES)
DOLLAR_RE = re.compile(r'\$([A-Za-z_][A-Za-z0-9_]*)(/.*)?', re.S)      # a word replaced at run time (aos_later._WORD)


def read(root, home):
    """-> (lines of the blueprint text, list of why for the parts that could not be read)."""
    missing = []
    body = [_one_line(t) if t.lstrip().startswith('#') else t for t in _level(root, home, 1, missing)]
    head = [f'"""Read back from {root} by aos-blueprint read; env values come from the shell that builds it.',
            "X in a comment is that proc's root: <root>/kernel/procs/<id>, one such step a level.\"\"\"",
            'from aos_blueprint import blueprint, proc', '', 'blueprint({']
    return head + body + ['})'], missing


def _one_line(comment):
    """A comment holds words of the tree as they are (a target, a reason): a line end in one would make the rest code."""
    return ''.join(c if c.isprintable() else repr(c)[1:-1] for c in comment)


def _level(k, home, depth, missing):
    pad = INDENT * depth
    listed, why = kernel_ls(home, k)
    if why:
        missing.append(why)
        return [f'{pad}# not read: {why}']
    out = []
    shared = os.path.join(k, 'kernel', 'ns.json')
    if listed and os.path.lexists(shared):
        out.append(f'{pad}# {shared} is given to every proc of this kernel; a blueprint does not write it')
    for proc_id, entry in listed.items():
        x = os.path.join(k, 'kernel', 'procs', proc_id)
        if entry.get('kind') == 'add':
            out.append(f"{pad}# {proc_id}: added with kernel add ({entry.get('target')}); a blueprint does not write it")
            continue
        c, agent = None, carries_agent(x)
        if agent and entry.get('status') == 'running':
            c = changed(home, x, entry.get('target') or '')
            if c.why:
                missing.append(f"{x}: '{c.why}' failed; what was changed on it is not known")
        args = [repr(unexpand(entry.get('target', ''), home))] + _kwargs(entry, k, x, home, c)
        if limited_only(entry, k, x) and not os.path.lexists(shared):
            out.append(f"{pad}# {proc_id}: started with an --ns list that only limits use; 'kernel ls -j' does not name it")
        if never_started(entry, k, x):
            out.append(f'{pad}# {proc_id}: it was never started; its --ns lists are not known')
        top = read_meta(x, ROOT_LEVEL)          # an agent that carries kernel says so; a plain kernel has no meta.json
        if c:
            out += [f'{pad}# {one}' for one in _since(proc_id, c)]
        kernel = os.path.isdir(os.path.join(x, 'kernel')) and (top is None or 'kernel' in (top.get('ext') or []))
        if entry.get('status') != 'running' and kernel:
            out.append(f"{pad}# {proc_id} is {entry.get('status')}: what is under it is not read" +
                       (', nor what was changed after start' if agent else ''))
            missing.append(f"{x} is {entry.get('status')}: what is under it is not read")
        elif agent and not c and not never_started(entry, k, x):
            out.append(f"{pad}# {proc_id} is {entry.get('status')}: what was changed after start is not read")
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


def _since(proc_id, c):
    """-> the comments on what was changed on an agent after it was started and no word of proc() holds (c: Changed). The
    items are named, never printed: an llm line or a hook may name a key file."""
    out, names = [], words_of(c)
    if 'llm' in c.names:
        rest = names.removeprefix('llm').removeprefix(', ')
        out.append(f"{proc_id}: its llm line was changed after start; a blueprint does not write it"
                   f"{', nor these: ' + rest if rest else ''} ({how_to_see(c)})")
    elif names:
        out.append(f'{proc_id}: changed after start; a blueprint does not write it: {names} ({how_to_see(c)})')
    if c.goal is not None and not short_goal(c.goal):
        out.append(f"{proc_id}: it has a goal of {len(c.goal)} characters, not written here ('aos req X agent goal' prints it)")
    if c.newer:
        out.append(f'{proc_id}: {newer_line(c)}')
    if c.why:
        out.append(f"{proc_id}: what was changed after start is not known: '{c.why}' failed")
    return out


def _kwargs(entry, k, x, home, c):
    """c: Changed of a running agent, else None."""
    out = []
    cwd = c.cwd if c and cwd_changed(entry, c, x) else entry.get('cwd')
    if cwd:
        out.append(f'cwd={cwd!r}')
    if entry.get('env'):
        out.append(f"env={sorted(entry['env'])!r}")
    if entry.get('log'):
        out.append(f"log={entry['log']!r}")
    if entry.get('args'):
        out.append(f"args={entry['args']!r}")
    ns = own_lists(entry.get('ns') or [], k)
    if ns:
        out.append(f'ns={[unexpand(f, home) for f in ns]!r}')
    add, rm = _ext(x, llm_cli(entry.get('target') or '', home))
    if add:
        out.append(f'ext_add={add!r}')
    if rm:
        out.append(f'ext_rm={rm!r}')
    if c and c.goal is not None and short_goal(c.goal):
        out.append(f'goal={c.goal!r}')
    return out


def _ext(x, cli):
    """-> (level -> names added after start, level -> names removed), from X/meta.json and the meta.json of each
    level under it that the rebuilt proc has (X/eca/meta.json, X/eca/claude/meta.json, ...), parents first; cli:
    llm_cli."""
    add, rm = {}, {}
    for level, meta in _levels(x, cli):
        if meta.get('ext-added'):
            add[level] = [n for n in meta['ext-added'] if n in meta.get('ext', [])]
        if meta.get('ext-deleted'):     # every name off now: one carried by default is in no other key; an rm of
            rm[level] = [n for n in meta['ext-deleted'] if n not in meta.get('ext', [])]   # one not carried does nothing
    return {k: v for k, v in add.items() if v}, {k: v for k, v in rm.items() if v}


def _levels(x, cli):
    """-> [(level, its meta.json)] of X's own level and every level under it that the rebuilt proc has: a name its
    parent's "ext" lists now (or carries by default, BY_DEFAULT: the source's llm line runs that CLI, and it is not in
    "ext-deleted") and that keeps a meta.json of its own. A level taken away (eca after 'ext rm eca'; claude on an eca
    whose source runs another CLI) leaves its meta.json on disk; it is not read, or the blueprint would send ext calls
    to a level the rebuilt proc does not have."""
    out, todo = [], [ROOT_LEVEL]
    while todo:
        level = todo.pop(0)
        meta = read_meta(x, level)
        if meta is None:
            continue
        out.append((level, meta))
        ext = meta.get('ext') if isinstance(meta.get('ext'), list) else []
        gone = meta.get('ext-deleted') if isinstance(meta.get('ext-deleted'), list) else []
        ext = ext + [n for n, c in BY_DEFAULT.get(level, {}).items() if c == cli and n not in ext and n not in gone]
        todo += [n if level == ROOT_LEVEL else f'{level}/{n}' for n in ext if isinstance(n, str) and LEVEL_RE.match(n)]
    return out


def llm_cli(target, home):
    """-> the CLI that the source's llm line runs when it is eca-llm <cli> (ecalib.split_llm), else None. The source's
    line, not the instance's: build starts each proc from its source and does not carry the llm line, so a level carried
    by default is there on the rebuilt proc only when the source's line runs that CLI. The line is read as agentsrc
    reads it: the file named llm in the source's agent/ (aos_data.find_named: llm > llm.json > llm.md > llm.txt > other
    llm.*), its first line of text; a relative program is counted from that folder (aos_later.from_file). Of its $AOS_...
    words only $AOS_HOME is replaced (with this install); the others are taken as written: only the program's name
    counts."""
    ad = os.path.join(target, 'agent')
    try:
        names = os.listdir(ad)
        regular = [n for n in names if os.path.isfile(os.path.join(ad, n))]
        name = next((n for n in ('llm', 'llm.json', 'llm.md', 'llm.txt') if n in regular), None) or \
            next(iter(sorted(n for n in regular if n.startswith('llm.'))), None)
        if name is None:
            return None
        with open(os.path.join(ad, name), encoding='utf-8', errors='replace') as f:
            llm = _words((f.read().strip().splitlines() or [''])[0])
    except (OSError, ValueError):
        return None
    if len(llm) < 2:
        return None
    if not DOLLAR_RE.fullmatch(llm[0]) and not llm[0].startswith('/'):
        llm[0] = os.path.join(ad, llm[0])
    return llm[1] if os.path.basename(os.path.realpath(expand(llm[0], home))) in LLM_NAMES else None


def _words(line):
    """The words of one line as aos reads them ("The first line" in aos-spec/base/req): split on white space, a piece
    starting with " is a JSON string. Raises ValueError when it cannot be split."""
    out, i, line = [], 0, line.rstrip('\n')
    while True:
        while i < len(line) and line[i].isspace():
            i += 1
        if i >= len(line):
            return out
        if line[i] == '"':
            w, i = json.JSONDecoder().raw_decode(line, i)
        else:
            j = i
            while j < len(line) and not line[j].isspace():
                j += 1
            w, i = line[i:j], j
        out.append(w)
