"""aos_blueprint_src: makes a source folder of your own (a src() of a blueprint) from its base, or compares it with one there.

The copy is written in a temporary folder beside the destination and renamed into place only when complete, so a
failure leaves no half folder. Links are kept as links: a relative link pointing outside the base becomes absolute
(an older source folder links into the install with '../../lib/...', which breaks once copied elsewhere); one
pointing inside the base stays as it is;
a link to a folder outside the base is copied as a real folder, so the build writes only in its temporary folder. A shipped source folder holds stubs and a meta mapping, no links into the
install: they are copied as the files they are. A tool or hook the blueprint adds from the install is such a stub too. A relative program in agent/llm becomes '$AOS_HOME/...' when it lies in the
install, else absolute. A folder already there is never changed: make() only says whether it is the same; compare() says it
without writing anything in the --src folder (its copy for the comparison is made in the system's temporary folder).
Failures raise OSError (the temporary folder is removed) or SrcError.
"""
import json
import os
import shutil
import stat
import sys
import tempfile

from aos_blueprint import ROOT_LEVEL, expand, unexpand

MADE, MISSING, SAME, DIFFERS = 'made', 'missing', 'same', 'differs'


class SrcError(Exception):
    """The base cannot be turned into the source folder asked for; the message says what and where."""


def dest_of(s, src_dir):
    """The folder this src() is written to."""
    return os.path.join(src_dir, s.name)


def describe(s, src_dir):
    """-> the one line show and build print for this src(): where, from what, what changes."""
    parts = []
    if s.system is not None:
        parts.append('system')
    if s.llm is not None:
        parts.append('llm')
    for what, add, rm in (('tools', s.tools_add, s.tools_rm), ('hooks', s.hooks_add, s.hooks_rm)):
        if add or rm:
            parts.append(what + ' ' + ' '.join(['+' + n for n in add] + ['-' + n for n in rm]))
    for level in list(s.ext_add) + [lv for lv in s.ext_rm if lv not in s.ext_add]:
        words = ['+' + n for n in s.ext_add.get(level, ())] + ['-' + n for n in s.ext_rm.get(level, ())]
        parts.append(f"{'' if level == ROOT_LEVEL else level + ' '}ext {' '.join(words)}")
    if s.timers is not None:
        parts.append('timers ' + (','.join(s.timers) or 'none'))
    return f"write {dest_of(s, src_dir)} from {s.base}: {', '.join(parts) or 'a copy'}"


def check(s, home):
    """-> list of why (English) this src() cannot be made; empty when it can. Reads only."""
    out, base = [], expand(s.base, home)
    call = f'src({s.name!r})'
    if not os.path.isdir(base):
        return [f'{call}: base {s.base} is not a folder']
    for level in list(s.ext_add) + list(s.ext_rm):
        if level != ROOT_LEVEL and not os.path.isdir(os.path.join(base, level)):
            out.append(f'{call}: ext level {level!r}: the base has no folder {level}/')
    for level in list(s.ext_add) + list(s.ext_rm):
        aosm = os.path.join(base, '.aosm') if level == ROOT_LEVEL else os.path.join(base, level, '.aosm')
        if os.path.lexists(aosm):
            out.append(f'{call}: ext level {level!r}: the base has {aosm}, which may point its meta elsewhere; '
                       'the lib edits only meta.json: make that source folder yourself')
    if s.timers is not None and not os.path.isdir(os.path.join(base, 'agent')):
        out.append(f'{call}: timers: the base has no folder agent/ (agent/timer/timers.json goes there)')
    for t in s.tools_rm:
        if not os.path.lexists(os.path.join(base, 'agent', 'tools', t)):
            out.append(f'{call}: tools_rm {t!r}: the base has no agent/tools/{t}')
    for h in s.hooks_rm:
        if not os.path.lexists(os.path.join(base, 'agent', 'hooks', h)):
            out.append(f'{call}: hooks_rm {h!r}: the base has no agent/hooks/{h}')
    for what, table in (('tools_add', s.tools_add), ('hooks_add', s.hooks_add)):
        for n, p in table.items():
            if not os.path.exists(expand(p, home)):
                out.append(f'{call}: {what}[{n!r}] = {p}: not there')
    return out


def compare(s, home, src_dir):
    """Look at <src_dir>/<name>; writes nothing there. -> (MISSING | SAME | DIFFERS, list of differing paths): what the
    blueprint would write is made in a temporary folder of the system, and removed."""
    dest = dest_of(s, src_dir)
    if not os.path.lexists(dest):
        return MISSING, []
    tmp = tempfile.mkdtemp(prefix=f'.{s.name}.')
    try:
        new = os.path.join(tmp, s.name)
        _write(s, home, new)
        diff = _diff(_tree(dest), _tree(new))
        return (DIFFERS, diff) if diff else (SAME, [])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def make(s, home, src_dir):
    """Write <src_dir>/<name> if it is not there; else compare. -> (MADE | SAME | DIFFERS, list of differing paths)."""
    status, diff = compare(s, home, src_dir)
    if status != MISSING:
        return status, diff
    tmp = tempfile.mkdtemp(prefix=f'.{s.name}.', dir=src_dir)      # beside the destination: the rename below stays on one disk
    try:
        new = os.path.join(tmp, s.name)
        _write(s, home, new)
        os.rename(new, dest_of(s, src_dir))
        return MADE, []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _write(s, home, new):
    base = expand(s.base, home)
    _copy(os.path.normpath(base), new)
    agent = os.path.join(new, 'agent')
    if s.llm is None:
        _fix_llm(os.path.join(agent, 'llm'), os.path.join(base, 'agent'), home)
    else:
        _put_text(agent, 'llm', s.llm.strip() + '\n')
    if s.system is not None:
        _put_text(agent, 'system', s.system, as_name='system.md')
    for t in s.tools_rm:
        _remove(os.path.join(agent, 'tools', t))
    for h in s.hooks_rm:
        _remove(os.path.join(agent, 'hooks', h))
    for h in list(s.hooks_rm) + list(s.hooks_add):      # the settings file <name>.json goes with the hook it was for
        if h + '.json' not in s.hooks_add:
            _remove(os.path.join(agent, 'hooks', h + '.json'))
    for sub, table in (('tools', s.tools_add), ('hooks', s.hooks_add)):
        for n, p in table.items():
            link = os.path.join(agent, sub, n)
            _remove(link)
            os.makedirs(os.path.dirname(link), exist_ok=True)
            _put_tool(link, expand(p, home), home)
    for level in list(s.ext_add) + [lv for lv in s.ext_rm if lv not in s.ext_add]:
        _edit_ext(new, level, s.ext_add.get(level, ()), s.ext_rm.get(level, ()))
    if s.timers is not None:
        _put_timers(agent, s.timers)


def _put_timers(agent, timers):
    """agent/timer/timers.json is the timers given (the base's file is replaced, a link to it too)."""
    path = os.path.join(agent, 'timer', 'timers.json')
    _remove(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(timers, ensure_ascii=False, indent=2) + '\n')


def _put_tool(link, target, home):
    """A tool or hook of the blueprint at link: one inside the install is a stub that runs $AOS_HOME/<rest> when it is called
    (what the shipped source folders hold, aos_mt.file_stub_text; "Links into the install" in aos-spec/proc/portable), any other
    one a link to it as before."""
    h = os.path.normpath(home)
    t = os.path.normpath(target)
    if not t.startswith(h + os.sep):
        os.symlink(target, link)
        return
    sys.path.insert(0, os.path.join(h, 'lib', 'base'))
    try:
        import aos_mt
    except ImportError as e:
        raise SrcError(f'{h}/lib/base/aos_mt.py: cannot read it ({e}); it writes the stub for {t}')
    finally:
        sys.path.pop(0)
    with open(link, 'w', encoding='utf-8', newline='\n') as f:
        f.write(aos_mt.file_stub_text(os.path.relpath(t, h), os.path.isdir(t)))
    os.chmod(link, 0o755)


def _copy(base, new, seen=()):
    """Copy the folder base to new (not there yet), keeping links; relative links leaving base become absolute.
    A link to a folder outside base is copied as a real folder (seen: the real paths being copied, to stop a loop):
    _write edits the copy, and an edit through such a link would change a folder the blueprint does not own."""
    seen = seen + (os.path.realpath(base),)
    for dirpath, dirnames, filenames in os.walk(base):
        rel = os.path.relpath(dirpath, base)
        os.makedirs(os.path.normpath(os.path.join(new, rel)))
        for name in dirnames + filenames:
            src, dst = os.path.join(dirpath, name), os.path.normpath(os.path.join(new, rel, name))
            mode = os.lstat(src).st_mode
            if stat.S_ISLNK(mode):
                real = os.path.realpath(src)
                if os.path.isdir(real) and not _inside(real, seen[0]):
                    if real in seen:
                        raise SrcError(f'{src}: a link to {real}, a folder that holds it; cannot copy it as a folder')
                    _copy(real, dst, seen)
                else:
                    os.symlink(_link_target(src, base), dst)
            elif stat.S_ISREG(mode):
                shutil.copyfile(src, dst)
                shutil.copymode(src, dst)
            elif not stat.S_ISDIR(mode):
                raise SrcError(f'{src}: neither a file, a folder nor a link; a source folder holds only those')


def _inside(path, top):
    return path == top or path.startswith(top + os.sep)


def _link_target(link, base):
    target = os.readlink(link)
    if os.path.isabs(target):
        return target
    full = os.path.normpath(os.path.join(os.path.dirname(link), target))
    return target if full == base or full.startswith(base + os.sep) else full


def _fix_llm(path, base_agent, home):
    """A relative program at the start of agent/llm is counted from the base's agent/; write it out in full."""
    if os.path.islink(path) or not os.path.isfile(path):
        return
    with open(path, encoding='utf-8') as f:
        line = f.read()
    text = line.lstrip()
    if text.startswith('"'):
        try:
            word, end = json.JSONDecoder().raw_decode(text)
        except json.JSONDecodeError:
            return                    # the agent reports a line it cannot split; copying it unchanged keeps that
    else:
        end = len(text.split(None, 1)[0]) if text.strip() else 0
        word = text[:end]
    if not word or word.startswith('/') or word.startswith('$'):
        return
    word = unexpand(os.path.normpath(os.path.join(base_agent, word)), home)
    if any(c.isspace() for c in word):
        word = json.dumps(word)
    _put_text(os.path.dirname(path), 'llm', word + text[end:])


def _put_text(folder, name, text, as_name=None):
    """Write folder/<as_name or name>, first removing every file the lookup would read as name (name, name.*)."""
    if os.path.isdir(folder):
        for entry in os.listdir(folder):
            if entry == name or entry.startswith(name + '.'):
                _remove(os.path.join(folder, entry))
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, as_name or name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def _edit_ext(new, level, add, rm):
    folder = new if level == ROOT_LEVEL else os.path.join(new, level)
    path = os.path.join(folder, 'meta.json')
    meta = {}
    if os.path.lexists(path):
        try:
            with open(path, encoding='utf-8') as f:
                meta = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise SrcError(f'{path}: cannot read it as JSON: {e}')
        if not isinstance(meta, dict) or not isinstance(meta.get('ext', []), list):
            raise SrcError(f'{path}: not an object with an "ext" list')
        _remove(path)                 # it may be a link into the base; write a file of our own
    ext = [n for n in meta.get('ext', []) if n not in rm]
    meta['ext'] = ext + [n for n in add if n not in ext]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(meta, ensure_ascii=False) + '\n')


def _remove(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def _tree(top):
    """-> {relative path: ('dir',) | ('link', target) | ('file', bytes, executable)} of the folder top."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(top):
        for name in dirnames + filenames:
            p = os.path.join(dirpath, name)
            rel, mode = os.path.relpath(p, top), os.lstat(p).st_mode
            if stat.S_ISLNK(mode):
                out[rel] = ('link', os.readlink(p))
            elif stat.S_ISDIR(mode):
                out[rel] = ('dir',)
            else:
                with open(p, 'rb') as f:
                    out[rel] = ('file', f.read(), bool(mode & stat.S_IXUSR))
    return out


def _diff(there, wanted):
    """-> sorted lines naming each path where the folder there differs from what the blueprint would write."""
    out = []
    for rel in sorted(set(there) | set(wanted)):
        a, b = there.get(rel), wanted.get(rel)
        if a == b:
            continue
        if a is None:
            out.append(f'{rel}: missing (the blueprint would write it)')
        elif b is None:
            out.append(f'{rel}: extra (the blueprint would not write it)')
        elif a[0] != b[0]:
            out.append(f'{rel}: is a {a[0]}, the blueprint would write a {b[0]}')
        elif a[0] == 'link':
            out.append(f'{rel}: links to {a[1]}, the blueprint would link to {b[1]}')
        else:
            out.append(f'{rel}: content differs')
    return out
