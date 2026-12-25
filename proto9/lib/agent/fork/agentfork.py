# agentfork.py: prepares a stopped agent's saved state from one read of its parent.
import json
import math
import os
import shutil
import stat
import time

import aos_box
from aos_file import write_json
from aos_path import home_unfold
from aos_time import utc_iso
from ecalib import FORK_RECAP
from extdom import read_ext
from extdomreg import KEYS as EXT_KEYS, meta_path, write_meta
from timerclock import next_on_grid

SAVE = os.path.join('agent', 'save.json')
MEDIA = os.path.join('agent', 'media')
TIMERS = os.path.join('agent', 'timer', 'list.json')
CLAUDE_MEMORY = os.path.join('eca', 'claude', 'memory')
GUARD = os.path.join('eca', 'guard')
RESET = {'usage': {'last': None, 'calls': 0, 'known': 0, 'in': 0, 'out': 0},
         'groups': [], 'inbox': [], 'known': [], 'answers': {}, 'heard': []}
OMIT = ('goal', 'mail', 'limit', 'forked', 'log')


def _checked(fd, path, kind=stat.S_ISREG, what='a regular file'):
    """fd, opened as path in the parent, or OSError (fd closed) when it is not of that kind or, for a shut-in parent, lies outside its
    box (aos_box.check_fd): the agent in it could else link something from outside into the child."""
    try:
        if not kind(os.fstat(fd).st_mode):
            raise OSError(f'{path}: not {what}')
        aos_box.check_fd(fd, path)
        return fd
    except OSError:
        os.close(fd)
        raise


def _regular(path, flags):
    """Opener for every file read here."""
    return _checked(os.open(path, flags | os.O_NONBLOCK), path)


def _object(path, optional=False):
    try:
        with open(path, encoding='utf-8', opener=_regular) as f:
            doc = json.load(f)
    except FileNotFoundError:
        if optional:
            return None
        raise
    if not isinstance(doc, dict):
        raise ValueError(f'{path}: expected a JSON object')
    return doc


def _relative(path, root):
    rel = os.path.relpath(path, root)
    return rel if rel not in ('.', '..') and not rel.startswith('..' + os.sep) else None


def _media(history, parent, final):
    source, dest = os.path.join(parent, MEDIA), os.path.join(final, MEDIA)
    real_source = os.path.realpath(source)
    files = {}
    for entry in history:
        for item in entry.get('media') or ():
            if not isinstance(item, dict) or not isinstance(item.get('path'), str):
                raise ValueError('history contains an invalid media path')
            path = home_unfold(item['path'])
            if not os.path.isabs(path):
                continue
            rel = _relative(path, source)
            if rel is None:
                continue
            real = os.path.realpath(path)
            if _relative(real, real_source) is None or _relative(real_source, os.path.realpath(parent)) is None:
                raise ValueError(f'media path leaves the parent media folder: {path}')
            files[rel] = real
            item['path'] = os.path.join(dest, rel)
    return files


def _timers(parent, now):
    path = os.path.join(parent, TIMERS)
    doc = _object(path, optional=True)
    if doc is None:
        return None
    timers = doc.get('timers', [])
    if not isinstance(timers, list) or not all(isinstance(t, dict) for t in timers):
        raise ValueError(f'{path}: expected an array of timer objects')
    kept = []
    for timer in timers:
        period = timer.get('period')
        if period is None:
            continue
        anchor = timer.get('anchor')
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (anchor, period)) or period <= 0:
            raise ValueError(f'{path}: invalid periodic timer grid')
        kept.append(dict(timer, last=None, cannot_call=False, next=next_on_grid(anchor, period, now)))
    removed = doc.get('removed', [])      # the source's timers taken out with rm: the child's starts must not add them again
    if not isinstance(removed, list):
        raise ValueError(f'{path}: expected an array of removed timer names')
    removed = sorted({x for x in removed if isinstance(x, str)})
    return {'n': doc.get('n', 0), 'timers': kept, **({'removed': removed} if removed else {})}


def _changes(current, original):
    return sorted(k for k in current.keys() | original.keys() if current.get(k) != original.get(k))


def _hooks(doc):
    return {f'{event}/{name}': hook for event, hooks in doc.get('hooks', {}).items() for name, hook in hooks.items()}


def _paths(value):
    if isinstance(value, str):
        if value.startswith(('/', '$AOS_HOME/')):
            yield home_unfold(value)
    elif isinstance(value, list):
        for item in value:
            yield from _paths(item)


def _parent_paths(doc, timers, parent, cwd):
    root = os.path.realpath(parent)
    words = [doc.get('llm'), cwd, doc.get('cwd_set'), *doc.get('tools', {}).values()]
    for hook in _hooks(doc).values():
        words.extend((hook.get('target'), hook.get('argv')))
    for timer in (timers or {}).get('timers', ()):
        words.extend((timer.get('target'), timer.get('argv')))
    return sorted({p for p in _paths(words) if os.path.commonpath((root, os.path.realpath(p))) == root})


def _registers(parent):
    """-> {level: the parent's ext register there} for the levels whose list changed since its first start: the child is started from the
    same source, which still has the first list."""
    out = {}
    for level in ('X', 'agent', 'eca'):
        doc = _object(meta_path(parent, level), optional=True) or {}
        if doc.get('ext-added') or doc.get('ext-deleted'):
            out[level] = {k: doc[k] for k in EXT_KEYS if k in doc}
    return out


def _finished(groups, history, proc_id):
    """history without what the saved groups list as added ("Finished rounds only" in aos-spec/agent/fork)."""
    size = len(history)
    if not isinstance(groups, list) or not all(
            isinstance(g, dict) and isinstance(g.get('added'), list) and all(type(i) is int and 0 <= i < size for i in g['added'])
            for g in groups):
        raise ValueError(f'{proc_id}: groups does not say which history entries are open')
    left = {i for g in groups for i in g['added']}
    return [entry for i, entry in enumerate(history) if i not in left]


def prepare(parent, row, final, cwd=None, recap=None, finished=False):
    """Read one listed parent's save and prepare child files and preview lines; raise ValueError or OSError on refusal."""
    from agent import Agent
    from agentfollow import hook_val
    from agentgoal import GOAL_DESC

    proc_id = row['id']
    source = row.get('target')
    if row.get('kind') != 'exec' or not isinstance(source, str) or not os.path.isabs(source):
        raise ValueError(f'{proc_id} is not an exec agent proc')
    exts, warnings = read_ext(source, 'top-level')
    if warnings:
        raise ValueError(warnings[0])
    if not os.path.isdir(source) or 'agent' not in exts:
        raise ValueError(f'{proc_id} does not declare an FSM agent source')
    own_meta = _object(os.path.join(parent, 'meta.json'), optional=True)
    eca = 'eca' in exts or 'eca' in ((own_meta or {}).get('ext') or ())
    if eca and recap is None:
        raise ValueError('eca agents need --recap FILE: a CLI conversation cannot be copied')
    doc = _object(os.path.join(parent, SAVE))
    if not finished and any(doc.get(k, []) != [] for k in ('groups', 'inbox')):
        raise ValueError(f'{proc_id} has open rounds or queued messages: wait, or give --finished to leave them out')
    child = {k: doc[k] for k in Agent.SAVED if k in doc and k not in OMIT and k not in RESET}
    if cwd is not None:
        child.pop('cwd_set', None)
    history = child.get('history', [])
    if not isinstance(history, list) or not all(isinstance(entry, dict) for entry in history):
        raise ValueError(f'{proc_id}: history is not an array of entries')
    left_out = None
    if finished:      # before the recap and the media: neither sees an open round
        total, inbox = len(history), doc.get('inbox')
        history = _finished(doc.get('groups', []), history, proc_id)
        queued = len(inbox) if isinstance(inbox, list) else 0
        left_out = f'left out: history entries of open rounds: {total - len(history)}, queued messages: {queued}'
    if isinstance(child.get('descs'), dict):      # goal set put the parent's goal there; the goal is not copied
        child['descs'] = {k: v for k, v in child['descs'].items() if k != 'goal_done' or not str(v).startswith(GOAL_DESC)}
    now = time.time()
    at = utc_iso(now)
    eca_recap = None
    if recap is not None:
        with open(recap, encoding='utf-8', newline='', opener=_regular) as f:
            text = f.read()
        if eca:
            eca_recap, history = text, []
        else:
            history = [{'role': 'user', 'text': f'(summary of {len(history)} earlier entries, compacted {at})\n{text}'}]
    child['history'] = history
    child.update(RESET, forked={'from': proc_id, 'at': at})
    timers = _timers(parent, now)
    media = _media(history, parent, final)
    original = doc.get('original') or {}
    tools = _changes(doc.get('tools', {}), original.get('tools', {}))
    # in the form the base is kept in: it leaves out a default time limit
    hooks = _changes(*({k: hook_val(h) for k, h in _hooks(d).items()} for d in (doc, original)))
    registers = _registers(parent)
    exts = [('' if level == 'X' else level + ' ') + sign + str(name) for level, doc in registers.items()
            for sign, key in (('+', 'ext-added'), ('-', 'ext-deleted')) for name in doc.get(key) or () if (name in doc.get('ext', ())) == (sign == '+')]
    paths = _parent_paths(child, timers, parent, cwd if cwd is not None else row.get('cwd'))
    preview = [
        'copy: ' + ', '.join(k for k in child if k not in RESET and k != 'forked'),
        'reset: usage, groups, inbox, known, answers, heard, goal, mail, log',
        'history: replaced by the recap for a fresh CLI conversation' if eca else f'history entries: {len(history)}',
        f'media files: {len(media)}',
        'timers kept: ' + (', '.join(t['name'] for t in (timers or {}).get('timers', ())) or 'none'),
        'tools differing from original: ' + (', '.join(tools) or 'none'),
        'hooks differing from original: ' + (', '.join(hooks) or 'none'),
        'ext differing from original: ' + (', '.join(exts) or 'none'),
        'paths into parent: ' + (', '.join(paths) or 'none'),
    ]
    if left_out:
        preview.append(left_out)
    if eca:
        preview.append('eca: claude memory and guard settings copied, session not copied')
    return child, media, timers, eca_recap, registers, preview


def _plain(path, flags):
    return _regular(path, flags | os.O_NOFOLLOW)


def _copy_memory(source, dest, at=None):
    """Copy the folder source to dest without settings*.json and links. at: the open folder source is in. Every folder and file is
    opened in the open folder above it and never through a link: the agent may swap one for a link while this runs."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    name = source if at is None else os.path.basename(source)
    folder = _checked(os.open(name, flags | os.O_DIRECTORY, dir_fd=at), source, stat.S_ISDIR, 'a folder')
    try:
        os.makedirs(dest)
        for name in os.listdir(folder):
            if name.startswith('settings') and name.endswith('.json'):
                continue
            mode = os.stat(name, dir_fd=folder, follow_symlinks=False).st_mode
            path, to = os.path.join(source, name), os.path.join(dest, name)
            if stat.S_ISDIR(mode):
                _copy_memory(path, to, folder)
            elif not stat.S_ISLNK(mode):
                with open(_checked(os.open(name, flags, dir_fd=folder), path), 'rb') as f, open(to, 'xb') as g:
                    shutil.copyfileobj(f, g)
                    g.flush()      # a later write would move the time set below
                    _keep_mode_and_time(f.fileno(), g.fileno())
        _keep_mode_and_time(folder, dest)
    finally:
        os.close(folder)


def _keep_mode_and_time(fd, dest):
    """Give dest (a path or an fd) the mode and times of the open fd."""
    st = os.fstat(fd)
    os.chmod(dest, stat.S_IMODE(st.st_mode))
    os.utime(dest, ns=(st.st_atime_ns, st.st_mtime_ns))


def _copy_guard(stage, parent):
    """The guard's mode and conf.json, so the child keeps the guard."""
    source = os.path.join(parent, GUARD)
    if not os.path.lexists(source):
        return
    if os.path.realpath(source) != os.path.join(os.path.realpath(parent), GUARD):
        raise OSError(f'{source}: guard folder is reached through a link')
    for name in ('mode', 'conf.json'):
        path = os.path.join(source, name)
        if os.path.lexists(path):
            os.makedirs(os.path.join(stage, GUARD), mode=0o700, exist_ok=True)
            with open(path, 'rb', opener=_plain) as f, open(os.path.join(stage, GUARD, name), 'xb') as g:
                shutil.copyfileobj(f, g)


def write_child(stage, child, media, timers, parent, eca_recap, registers):
    """Write prepared files in the kernel's staging directory; raise OSError without publishing it on failure."""
    if not os.path.isdir(stage) or os.path.islink(stage):
        raise OSError(f'{stage}: staging instance is not a directory')
    os.mkdir(os.path.join(stage, 'agent'), 0o700)
    for rel, source in media.items():
        dest = os.path.join(stage, MEDIA, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(source, 'rb', opener=_regular) as f, open(dest, 'xb') as g:
            shutil.copyfileobj(f, g)
    if timers is not None:
        path = os.path.join(stage, TIMERS)
        os.mkdir(os.path.dirname(path))
        write_json(path, timers, ensure_ascii=True)
    if eca_recap is not None:
        os.mkdir(os.path.join(stage, 'eca'), 0o700)
        with open(os.path.join(stage, FORK_RECAP), 'x', encoding='utf-8', newline='') as f:
            f.write(eca_recap)
        source = os.path.join(parent, CLAUDE_MEMORY)
        if os.path.lexists(source):
            if os.path.realpath(source) != os.path.join(os.path.realpath(parent), CLAUDE_MEMORY):
                raise OSError(f'{source}: Claude memory folder is reached through a link')
            _copy_memory(source, os.path.join(stage, CLAUDE_MEMORY))
        _copy_guard(stage, parent)
    for level, doc in registers.items():
        write_meta(meta_path(stage, level), doc)
    write_json(os.path.join(stage, SAVE), child, ensure_ascii=True)
