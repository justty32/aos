"""aos_blueprint_run: show and build a blueprint on a running root: check it all first, then add only what is missing.

Every call goes through $AOS_HOME/bin/aos (stdin is the text given, never the caller's). show prints the whole plan and looks at nothing; build prints the same
lines, each after a word saying what happened ('done', 'there' when nothing was needed, 'differs' when what is there
is not what the blueprint says: reported, never changed). build never changes or removes a proc or a folder already
there. Failures: check() returns why; build() raises Stop when it has to stop part way (what was done stays).
"""
import json
import os
import subprocess
import time

import aos_blueprint_src as bsrc
from aos_blueprint import ROOT_LEVEL, Ref, Src, expand, refs_of, root_of, walk
from aos_blueprint_diff import _differs, ns_files, target_of

CALL_TIMEOUT = 60      # s: one 'aos req' call; 'kernel exec' answers once the proc has started
READY_WAIT = 30        # s: how long build waits for a proc just started to answer its first request
READY_STEP = 0.1       # s: between two such questions
NO_ANSWER = 124        # exit code given back when aos did not answer within CALL_TIMEOUT (as timeout(1) does)
HIDDEN = '...'         # printed instead of an env value that may be a secret


class Stop(Exception):
    """build stopped part way; the message says where and what to do. What was done before stays."""


def aos(home, words, stdin=''):
    """Run $AOS_HOME/bin/aos with words, stdin as given (never the caller's). -> (exit code, stdout and stderr joined, stripped)."""
    try:
        r = subprocess.run([os.path.join(home, 'bin', 'aos')] + list(words), capture_output=True, text=True,
                           timeout=CALL_TIMEOUT, input=stdin)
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
        i = o.get('id') if isinstance(o, dict) else None
        if not isinstance(i, str) or i in ('', '.', '..') or '/' in i or not i.isprintable():      # the reply may be anyone's: an id is one folder
            return None, f'{k}: kernel ls -j named a proc whose id is not one plain folder name: {json.dumps(i)[:200]}'
        procs[i] = o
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
    if p.log is not None:
        words += ['--log', p.log]
    for one in ns_files(p, home):
        words += ['--ns', one]
    words += env_words(p, root, show) + (['--'] if p.args else [])
    return words + [target_of(p, home, src_dir), *p.args]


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


def sender_of(letter, root):
    """-> the root the letter is sent from: the path as written, or the root of the proc a ref() names."""
    return root_of(root, letter.sender.proc_ids) if isinstance(letter.sender, Ref) else letter.sender


def sends(p, x, root):
    """-> [(words after 'aos', stdin)] sent to the proc started at x after its ext calls: its goal, then its letters."""
    out = [(['req', x, 'agent', 'goal', 'set'], p.goal)] if p.goal is not None else []
    for m in p.mail:
        words = ['req', sender_of(m, root), 'agent', 'mail', 'send', '--to', x] + ([f'--topic={m.topic}'] if m.topic is not None else [])
        out.append((words + ['--', m.title], m.text))
    return out


def send_line(words, stdin):
    """-> the line of one such call: 'aos ...', and ' <<< "text"' when it has a stdin."""
    return line(words) + (f' <<< {json.dumps(stdin, ensure_ascii=False)}' if stdin else '')


def show(bp, root, home, src_dir):
    """-> the lines of the whole plan: source folders first, then each proc, its ext calls, its goal and letters, parents first."""
    out = [bsrc.describe(s, src_dir) for s in srcs_of(bp)]
    for proc_ids, p in walk(bp.procs):
        x = root_of(root, proc_ids)
        out.append(line(exec_words(root_of(root, proc_ids[:-1]), proc_ids[-1], p, root, home, src_dir, True)))
        for op, table in (('add', p.ext_add), ('rm', p.ext_rm)):
            for level, names in table.items():
                out += [line(ext_words(x, level, op, n)) for n in names]
        out += [send_line(*c) for c in sends(p, x, root)]
    return out


def check(bp, root, home, src_dir):
    """-> list of why (English) the blueprint cannot be built here now; empty when it can. Calls only 'kernel ls' and,
    for a sender of a letter given as a path, 'agent status'. What needs no look at the disk (refs, one src() name with two contents) is checked by aos_blueprint.load()."""
    if not os.path.isfile(os.path.join(home, 'bin', 'aos')):
        return [f'AOS_HOME ({home}) has no bin/aos: not an install']
    out = []
    _, why = kernel_ls(home, root)
    if why:
        out.append(f'the root kernel does not answer; start it with aos-boot {root} ({why})')
    srcs = srcs_of(bp)
    dir_why = _check_src_dir(src_dir, home) if srcs else []
    out += dir_why
    for s in srcs:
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
        out += [f'{where}: ns {f} is not a file' for f in p.ns if not os.path.isfile(expand(f, home))]
        for k in p.env:
            v = os.environ.get(k)
            if v is None:
                out.append(f'{where}: env {k} is not set in this shell; export it first')
            elif '\n' in v or v == '~' or v.startswith('~/'):
                out.append(f'{where}: env {k}: its value has a newline or starts with ~; the kernel refuses it')
    return out + _check_wiring(bp, home)


def folder_of(p, home):
    """-> the folder p starts from: its target, or the base of its src()."""
    return expand(p.target.base if isinstance(p.target, Src) else p.target, home)


def agent_ext(p, home):
    """-> the names in the agent level's "ext" of p once started and given its ext calls: the source folder's meta.json, the
    src() changes, then the proc's ext_add and ext_rm."""
    ext = list(read_ext(folder_of(p, home), 'agent') or [])
    for add, rm in ([(p.target.ext_add, p.target.ext_rm)] if isinstance(p.target, Src) else []) + [(p.ext_add, p.ext_rm)]:
        ext = [n for n in ext if n not in rm.get('agent', ())]
        ext += [n for n in add.get('agent', ()) if n not in ext]
    return ext


def _check_wiring(bp, home):
    """-> why for each goal and letter that cannot be sent: no agent/ in the target, goal not carried, a sender that is not an agent."""
    out, procs, asked = [], dict(walk(bp.procs)), {}
    for proc_ids, p in procs.items():
        where = '/'.join(proc_ids)
        if (p.mail or p.goal is not None) and not os.path.isdir(os.path.join(folder_of(p, home), 'agent')):
            out.append(f'{where}: it has mail or a goal, and {folder_of(p, home)} has no agent/')
        if p.goal is not None and 'goal' not in agent_ext(p, home):
            out.append(f"{where}: goal needs the extension goal at the agent level: add ext_add={{'agent': ['goal']}} (or a source that has it)")
        for i, m in enumerate(p.mail):
            q = procs.get(m.sender.proc_ids) if isinstance(m.sender, Ref) else None
            if q is not None and not os.path.isdir(os.path.join(folder_of(q, home), 'agent')):
                out.append(f"{where}: mail[{i}] from ref({'/'.join(m.sender.proc_ids)!r}): {folder_of(q, home)} has no agent/")
            elif isinstance(m.sender, str):
                rc, text = asked.setdefault(m.sender, aos(home, ['req', m.sender, 'agent', 'status']))
                if rc != 0:
                    out.append(f'{where}: mail[{i}] from {m.sender}: it does not answer agent status (exit {rc}): {text}')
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


def build(bp, root, home, src_dir, say, stopped='stop'):
    """Make the missing source folders, then start the missing procs level by level. say(line) prints one line.
    stopped: what to do at a proc there but stopped or sleeping: 'stop' the build, 'start' it, or 'skip' it.
    -> list of roots started now with kernel exec. Raises Stop (what was done stays), OSError or SrcError from making a folder."""
    for s in srcs_of(bp):
        status, diff = bsrc.make(s, home, src_dir)
        word = {bsrc.MADE: 'done', bsrc.SAME: 'there', bsrc.DIFFERS: 'differs'}[status]
        say(f'{word} {bsrc.describe(s, src_dir)}')
        for d in diff:
            say(f'  {d}')
    started = []
    _level(bp.procs, (), root, home, src_dir, say, started, [], stopped)
    return started


def _level(procs, proc_ids, root, home, src_dir, say, started, left, stopped):
    """left: the proc ids of procs already there that are not the blueprint's, or stopped and skipped or not started; nothing
    under them is built. stopped: see build()."""
    k = root_of(root, proc_ids)
    listed, why = kernel_ls(home, k)
    if why:
        raise Stop(f'stopped at {k}: {why}')
    for proc_id, p in procs.items():
        x, entry = root_of(root, proc_ids + (proc_id,)), listed.get(proc_id)
        words = exec_words(k, proc_id, p, root, home, src_dir, False)
        shown = line(exec_words(k, proc_id, p, root, home, src_dir, True))
        new, other = entry is None, False
        if new:
            if os.path.lexists(x):
                raise Stop(f'stopped at {x}: the kernel does not list {proc_id}, but its folder is there; '
                           'it was left by an earlier run: look at it, move it away yourself, and run build again')
            _refs_built(p, x, left)
            rc, out = aos(home, words)
            if rc != 0:
                raise Stop(f'stopped at {x}: kernel exec failed (exit {rc}): {out}')
            say(f'done {shown}')
            started.append(x)
        elif entry['status'] in ('stopped', 'sleeping') and stopped == 'stop':
            raise Stop(f"stopped at {x}: it is {entry['status']}; nothing was sent to it or below it. "
                       f'If it should run, start it: aos req {k} kernel start {proc_id} '
                       '(or run build with --start, which starts it, or --skip-stopped, which leaves it and builds the rest)')
        elif entry['status'] in ('stopped', 'sleeping') and stopped == 'skip':
            under = f'; the {len(list(walk(p.procs)))} proc(s) the blueprint puts under it are not built' if p.procs else ''
            say(f"skipped {x}: it is {entry['status']}; nothing sent to it{under}")
            left.append(proc_ids + (proc_id,))
            continue
        else:
            diffs, other = _differs(entry, p, home, src_dir, k, x)
            down = entry['status'] in ('stopped', 'sleeping')
            if down and not diffs:
                _start(k, proc_id, x, home, say, shown)
            else:
                say(f'there {shown}')
                if down:      # only a proc without any difference is started (the rule destroy removes by)
                    say(f"differs {x}: it is {entry['status']}; not started")
            for d in diffs:
                say(f'differs {x}: {d}')
            if down and diffs and not other:
                if p.procs:
                    say(f'differs {x}: it does not run; the {len(list(walk(p.procs)))} proc(s) the blueprint puts under it '
                        'are not built')
                left.append(proc_ids + (proc_id,))
                continue
        if other:       # someone else's (a kernel add points into another tree): no ext call, nothing started under it
            if p.ext_add or p.ext_rm:
                say(f'differs {x}: it is not the proc the blueprint describes; its ext calls are not sent')
            if p.procs:
                say(f'differs {x}: it is not the proc the blueprint describes; the {len(list(walk(p.procs)))} proc(s) '
                    'the blueprint puts under it are not built')
            left.append(proc_ids + (proc_id,))
            continue
        if new or entry['status'] in ('stopped', 'sleeping'):      # started now: wait for it before the calls and its children
            _calls(p, x, root, home, say, new)
        else:
            _ext(p, x, False, home, say)
        if p.procs:
            _level(p.procs, proc_ids + (proc_id,), root, home, src_dir, say, started, left, stopped)


def _start(k, proc_id, x, home, say, shown):
    """'kernel start' of a stopped or sleeping proc (build --start). A kernel still waking its children may start it first:
    one that runs by now, before the call or after it failed, is printed as 'there'."""
    def runs():
        listed, _ = kernel_ls(home, k)
        return (listed or {}).get(proc_id, {}).get('status') == 'running'

    words = ['req', k, 'kernel', 'start', proc_id]
    if not runs():
        rc, out = aos(home, words)
        if rc == 0:
            say(f'done {line(words)}')
            return
        if not runs():
            raise Stop(f'stopped at {x}: {line(words)} failed (exit {rc}): {out}')
    say(f'there {shown}')


def _refs_built(p, x, left):
    """Raises Stop when a proc about to be started refs a proc that was not built. A letter's sender is a proc that must
    answer, so the proc in left itself counts; an env value is only a root: it counts when the ref is under one in left."""
    for what, v in refs_of(p):
        itself = what.startswith('mail')
        if any(v.proc_ids[:len(ids)] == ids and (itself or len(v.proc_ids) > len(ids)) for ids in left):
            raise Stop(f"stopped at {x}: {what} = ref({'/'.join(v.proc_ids)!r}) is a proc that is not the blueprint's or is "
                       f"stopped, or one under such a proc, so it was not built or does not run; {x} was not started")


def _calls(p, x, root, home, say, new):
    """A proc just started: wait for 'agent status' or 'ext ls' as needed, send ext calls, goal and letters, then wait
    for 'kernel ls -j' if the proc has children. new False: it was there and only 'kernel start' was sent: ext calls
    as for one that was there, no goal, no letters. A failure raises Stop; the goal and letters not sent are in it, one
    'not sent: <line>' each."""
    calls, sent = sends(p, x, root) if new else [], 0
    try:
        if os.path.isdir(os.path.join(folder_of(p, home), 'agent')) and (calls or p.ext_add or p.ext_rm or p.procs):
            _wait_ready(x, home, ['req', x, 'agent', 'status'], 'agent status')
        elif p.ext_add or p.ext_rm or p.procs:
            _wait_ready(x, home, ['req', x, 'ext', 'ls'], 'ext ls')
        _ext(p, x, new, home, say)
        for words, stdin in calls:
            rc, out = aos(home, words, stdin)
            if rc != 0:
                raise Stop(f'stopped at {x}: {line(words)} failed (exit {rc}): {out}')
            say(f'done {send_line(words, stdin)}')
            sent += 1
        if p.procs:
            _wait_ready(x, home, ['req', x, 'kernel', 'ls', '-j'], 'kernel ls -j')
    except Stop as e:
        raise Stop('\n'.join([str(e)] + [f'not sent: {send_line(*c)}' for c in calls[sent:]])) from None


def _wait_ready(x, home, words, what):
    """Wait until the proc x just started answers the given request."""
    end = time.monotonic() + READY_WAIT
    while True:
        rc, out = aos(home, words)
        if rc == 0:
            return
        if time.monotonic() >= end:
            raise Stop(f'stopped at {x}: {what} did not answer in {READY_WAIT} s (last: exit {rc}: {out})')
        time.sleep(READY_STEP)


def _ext(p, x, new, home, say):
    """A proc started now gets every ext call that is needed. One already there only gets what was never taken away:
    a name in ext-deleted, or an rm, is reported (differs) and not sent, so build does not undo what someone did."""
    for op, table in (('add', p.ext_add), ('rm', p.ext_rm)):
        for level, names in table.items():
            for n in names:
                meta = read_meta(x, level) or {}
                ext, words = meta.get('ext') if isinstance(meta.get('ext'), list) else None, ext_words(x, level, op, n)
                gone = n in (meta.get('ext-deleted') or [])      # rm: off once registered off (a default is in no "ext")
                if ext is not None and (n in ext if op == 'add' else n not in ext and gone):
                    say(f'there {line(words)}')
                    continue
                if not new and op == 'rm':
                    say(f'differs {x}: it may carry {n} at level {level!r}; the blueprint removes it only when it starts it')
                    continue
                if not new and n in (meta.get('ext-deleted') or []):
                    say(f'differs {x}: ext {n} at level {level!r} was taken away (ext-deleted); not added back')
                    continue
                rc, out = aos(home, words)
                if rc != 0:
                    raise Stop(f'stopped at {x}: ext {op} {n} failed (exit {rc}): {out}')
                say(f'done {line(words)}')


def eca_notes(started):
    """-> lines for the roots started now that carry eca: Claude Code asks once whether to trust the folder."""
    return [f'note: {x} carries eca: attach once and answer its first question: aos exec {x} eca open -a'
            for x in started if 'eca' in (read_ext(x, ROOT_LEVEL) or [])]
