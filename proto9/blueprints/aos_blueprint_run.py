"""aos_blueprint_run: show and build a blueprint on a running root: check it all first, then add only what is missing.

Every call goes through $AOS_HOME/bin/aos. show prints the whole plan and looks at nothing; build prints the same
lines, each after a word saying what happened ('done', 'there' when nothing was needed, 'differs' when what is there
is not what the blueprint says: reported, never changed). build never changes or removes a proc or a folder already
there. Failures: check() returns why; build() raises Stop when it has to stop part way (what was done stays).
"""
import json
import os
import subprocess
import time

import aos_blueprint_src as bsrc
from aos_blueprint import ROOT_LEVEL, Ref, Src, check_refs, expand, root_of, walk

CALL_TIMEOUT = 60      # s: one 'aos req' call; 'kernel exec' answers once the proc has started
NO_ANSWER = 124        # exit code given back when aos did not answer within CALL_TIMEOUT (as timeout(1) does)
HIDDEN = '...'         # printed instead of an env value that may be a secret
UP_WAIT = 10.0         # s: at most, for a proc started now to serve X/ext/.sock before ext calls are sent to it
UP_SETTLE = 0.5        # s: after that, for its start to finish taking on what its lists say


class Stop(Exception):
    """build stopped part way; the message says where and what to do. What was done before stays."""


def aos(home, words):
    """Run $AOS_HOME/bin/aos with words. -> (exit code, stdout and stderr joined, stripped)."""
    try:
        r = subprocess.run([os.path.join(home, 'bin', 'aos')] + list(words), capture_output=True, text=True,
                           timeout=CALL_TIMEOUT)
    except subprocess.TimeoutExpired:
        return NO_ANSWER, f'no answer in {CALL_TIMEOUT} s'
    return r.returncode, (r.stdout + r.stderr).strip()


def kernel_ls(home, k):
    """-> ({proc id: the object of 'kernel ls -j'}, '') or (None, why): the procs under the kernel at root k."""
    rc, out = aos(home, ['req', k, 'kernel', 'ls', '-j'])
    if rc != 0:
        return None, f'{k}: kernel ls -j failed (exit {rc}): {out}'
    procs = {}
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            return None, f'{k}: kernel ls -j printed a line that is not JSON: {line}'
        procs[o['id']] = o
    return procs, ''


def read_meta(x, level):
    """-> the object in the instance's meta.json of that level ('.' or a domain), or None when not there or unreadable."""
    path = os.path.join(x, 'meta.json') if level == ROOT_LEVEL else os.path.join(x, *level.split('/'), 'meta.json')
    try:
        with open(path, encoding='utf-8') as f:
            meta = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    return meta if isinstance(meta, dict) else None


def read_ext(x, level):
    """-> the "ext" list of that level's meta.json in the instance, or None."""
    ext = (read_meta(x, level) or {}).get('ext')
    return ext if isinstance(ext, list) else None


def target_of(p, home, src_dir):
    """-> the absolute target 'kernel exec' is given for proc p."""
    return bsrc.dest_of(p.target, src_dir) if isinstance(p.target, Src) else expand(p.target, home)


def env_words(p, root, show):
    """-> the '--env NAME=VALUE' words of p; with show, values that may be secrets are '...'."""
    out = []
    for k in p.env:
        out += ['--env', f'{k}={HIDDEN if show else os.environ[k]}']
    for k, v in p.env_set.items():
        value = root_of(root, v.proc_ids) if isinstance(v, Ref) else (HIDDEN if show else v)
        out += ['--env', f'{k}={value}']
    return out


def exec_words(k, proc_id, p, root, home, src_dir, show):
    """-> the words after 'aos' that start p (id proc_id) under the kernel at k."""
    words = ['req', k, 'kernel', 'exec', '--name', proc_id]
    if p.cwd:
        words += ['--cwd', p.cwd]
    return words + env_words(p, root, show) + [target_of(p, home, src_dir)]


def ext_words(x, level, op, name):
    """-> the words after 'aos' for 'X ext add n' ('.') or 'X <level words> ext add n'."""
    middle = [] if level == ROOT_LEVEL else level.split('/')
    return ['req', x] + middle + ['ext', op, name]


def line(words):
    """-> 'aos ...' as printed by show and build."""
    return ' '.join(['aos'] + words)


def srcs_of(bp):
    """-> [Src] used by the blueprint, each name once, in order of first use."""
    out = {}
    for _, p in walk(bp.procs):
        if isinstance(p.target, Src):
            out.setdefault(p.target.name, p.target)
    return list(out.values())


def show(bp, root, home, src_dir):
    """-> the lines of the whole plan: source folders first, then each proc and its ext calls, parents first."""
    out = [bsrc.describe(s, src_dir) for s in srcs_of(bp)]
    for proc_ids, p in walk(bp.procs):
        x = root_of(root, proc_ids)
        out.append(line(exec_words(root_of(root, proc_ids[:-1]), proc_ids[-1], p, root, home, src_dir, True)))
        for op, table in (('add', p.ext_add), ('rm', p.ext_rm)):
            for level, names in table.items():
                out += [line(ext_words(x, level, op, n)) for n in names]
    return out


def check(bp, root, home, src_dir):
    """-> list of why (English) the blueprint cannot be built here now; empty when it can. Calls only 'kernel ls'."""
    if not os.path.isfile(os.path.join(home, 'bin', 'aos')):
        return [f'AOS_HOME ({home}) has no bin/aos: not an install']
    out = []
    _, why = kernel_ls(home, root)
    if why:
        out.append(f'the root kernel does not answer; start it with aos-boot {root} ({why})')
    out += check_refs(bp)
    srcs = srcs_of(bp)
    dir_why = _check_src_dir(src_dir, home) if srcs else []
    out += dir_why
    for s in srcs:
        twins = [p.target for _, p in walk(bp.procs) if isinstance(p.target, Src) and p.target.name == s.name]
        if any(t != s for t in twins):
            out.append(f'src({s.name!r}) is written twice with different contents; give each its own name')
        out += bsrc.check(s, home)
        if not dir_why and os.path.lexists(bsrc.dest_of(s, src_dir)) and not os.path.isdir(bsrc.dest_of(s, src_dir)):
            out.append(f'src({s.name!r}): {bsrc.dest_of(s, src_dir)} is there and is not a folder')
    for proc_ids, p in walk(bp.procs):
        where = '/'.join(proc_ids)
        if not isinstance(p.target, Src):
            t = expand(p.target, home)
            out += [f'{where}: target {p.target} is not there'] if not os.path.exists(t) else \
                [f'{where}: target {p.target}: {b}' for b in broken_links(t)]
        if p.cwd and not os.path.isdir(p.cwd):
            out.append(f'{where}: cwd {p.cwd} is not a folder')
        for k in p.env:
            v = os.environ.get(k)
            if v is None:
                out.append(f'{where}: env {k} is not set in this shell; export it first')
            elif '\n' in v or v == '~' or v.startswith('~/'):
                out.append(f'{where}: env {k}: its value has a newline or starts with ~; the kernel refuses it')
    return out


def broken_links(s):
    """-> 'link -> where' for each broken link among a source folder's .exec, agent/llm, tools and hooks."""
    if not os.path.isdir(s):
        return []
    paths = [os.path.join(s, '.exec')]
    for top, depth in ((os.path.join(s, 'agent', 'tools'), 1), (os.path.join(s, 'agent', 'hooks'), 3)):
        level = [top]
        for _ in range(depth):
            level = [os.path.join(d, n) for d in level if os.path.isdir(d) for n in sorted(os.listdir(d))]
        paths += level
    return [f'{os.path.relpath(p, s)} -> {os.readlink(p)} is a broken link' for p in paths
            if os.path.islink(p) and not os.path.exists(p)]


def _check_src_dir(src_dir, home):
    if not src_dir:
        return ['the blueprint makes source folders of its own (src()); give the folder for them: --src <folder>']
    if not os.path.isabs(src_dir):
        return [f'--src {src_dir}: give an absolute path']
    if not os.path.isdir(src_dir) or not os.access(src_dir, os.W_OK):
        return [f'--src {src_dir}: not a folder this user can write to']
    real, real_home = os.path.realpath(src_dir), os.path.realpath(home)
    if real == real_home or real.startswith(real_home + os.sep):
        return [f'--src {src_dir} is inside AOS_HOME, which a new install replaces; give a folder outside it']
    return []


def build(bp, root, home, src_dir, say):
    """Make the missing source folders, then start the missing procs level by level. say(line) prints one line.
    -> list of roots started now. Raises Stop (what was done stays), OSError or SrcError from making a folder."""
    for s in srcs_of(bp):
        status, diff = bsrc.make(s, home, src_dir)
        word = {bsrc.MADE: 'done', bsrc.SAME: 'there', bsrc.DIFFERS: 'differs'}[status]
        say(f'{word} {bsrc.describe(s, src_dir)}')
        for d in diff:
            say(f'  {d}')
    started = []
    _level(bp.procs, (), root, home, src_dir, say, started)
    return started


def _level(procs, proc_ids, root, home, src_dir, say, started):
    k = root_of(root, proc_ids)
    listed, why = kernel_ls(home, k)
    if why:
        raise Stop(f'stopped at {k}: {why}')
    for proc_id, p in procs.items():
        x, entry = root_of(root, proc_ids + (proc_id,)), listed.get(proc_id)
        words = exec_words(k, proc_id, p, root, home, src_dir, False)
        shown = line(exec_words(k, proc_id, p, root, home, src_dir, True))
        new = entry is None
        if new:
            if os.path.lexists(x):
                raise Stop(f'stopped at {x}: the kernel does not list {proc_id}, but its folder is there; '
                           'it was left by an earlier run: look at it, move it away yourself, and run build again')
            rc, out = aos(home, words)
            if rc != 0:
                raise Stop(f'stopped at {x}: kernel exec failed (exit {rc}): {out}')
            say(f'done {shown}')
            started.append(x)
            if p.ext_add or p.ext_rm:
                _wait_up(x, say)
        elif entry['status'] in ('stopped', 'sleeping'):
            raise Stop(f"stopped at {x}: it is {entry['status']}; nothing was sent to it or below it. "
                       f'If it should run, start it: aos req {k} kernel start {proc_id}')
        else:
            say(f'there {shown}')
            for d in _differs(entry, p, home, src_dir):
                say(f'differs {x}: {d}')
        _ext(p, x, new, home, say)
        if p.procs:
            _level(p.procs, proc_ids + (proc_id,), root, home, src_dir, say, started)


def _wait_up(x, say):
    """An agent answers on X/.sock before its start has served X/ext/.sock and its kernel: an 'ext add kernel' sent in
    that gap makes the start serve the kernel a second time and the agent exits (seen with src/human). So wait.
    A stopgap for that lib bug, keyed to how the lib serves (no spec says X/ext/.sock comes last): remove it once fixed."""
    end = time.monotonic() + UP_WAIT
    while not os.path.exists(os.path.join(x, 'ext', '.sock')):
        if time.monotonic() > end:
            say(f'note: {x} did not serve X/ext/.sock in {UP_WAIT:g} s; sending its ext calls anyway')
            return
        time.sleep(0.05)
    time.sleep(UP_SETTLE)


def _differs(entry, p, home, src_dir):
    out = []
    if entry.get('kind') == 'add':
        return ['it was added with kernel add; the blueprint starts it with kernel exec']
    want = target_of(p, home, src_dir)
    if os.path.normpath(entry.get('target', '')) != os.path.normpath(want):
        out.append(f"target is {entry.get('target')}, the blueprint says {want}")
    if entry.get('cwd') != p.cwd:
        out.append(f"cwd is {entry.get('cwd')}, the blueprint says {p.cwd}")
    names = sorted(list(p.env) + list(p.env_set))
    if sorted(entry.get('env', [])) != names:
        out.append(f"env names are {sorted(entry.get('env', []))}, the blueprint says {names}")
    return out


def _ext(p, x, new, home, say):
    """A proc started now gets every ext call that is needed. One already there only gets what was never taken away:
    a name in ext-deleted, or an rm, is reported (differs) and not sent, so build does not undo what someone did."""
    for op, table in (('add', p.ext_add), ('rm', p.ext_rm)):
        for level, names in table.items():
            for n in names:
                meta = read_meta(x, level) or {}
                ext, words = meta.get('ext') if isinstance(meta.get('ext'), list) else None, ext_words(x, level, op, n)
                if ext is not None and (n in ext) == (op == 'add'):
                    say(f'there {line(words)}')
                    continue
                if not new and op == 'rm':
                    say(f'differs {x}: it may carry {n} at level {level!r}; the blueprint removes it only when it starts it')
                    continue
                if not new and n in (meta.get('ext-deleted') or []):
                    say(f'differs {x}: {n} at level {level!r} was taken away (ext-deleted); not added back')
                    continue
                rc, out = aos(home, words)
                if rc != 0:
                    raise Stop(f'stopped at {x}: ext {op} {n} failed (exit {rc}): {out}')
                say(f'done {line(words)}')


def eca_notes(started):
    """-> lines for the roots started now that carry eca: Claude Code asks once whether to trust the folder."""
    return [f'note: {x} carries eca: attach once and answer its first question: aos exec {x} eca open -a'
            for x in started if 'eca' in (read_ext(x, ROOT_LEVEL) or [])]
