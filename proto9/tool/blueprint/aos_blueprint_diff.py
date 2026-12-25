"""aos_blueprint_diff: what a proc already there differs in from what the blueprint says of it, for build, destroy and read.

Compares only: the line of 'kernel ls -j', the proc's record ns/list.json, the blueprint's list files and an agent's own
answers (aos_blueprint_changed) are read, nothing is changed. The kernel's shared list (<k>/kernel/ns.json) is the kernel's own, never a difference.
"""
import json
import os
import sys

import aos_blueprint_src as bsrc
from aos_blueprint import Src, expand
from aos_blueprint_changed import aos, carries_agent, changed, how_to_see, short_goal, words_of

sys.path.append(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'lib', 'base'))
from aos_box import RECORD_MAX, limits_only  # noqa: E402


def target_of(p, home, src_dir):
    """-> the absolute target 'kernel exec' is given for proc p."""
    return bsrc.dest_of(p.target, src_dir) if isinstance(p.target, Src) else expand(p.target, home)


def ns_files(p, home):
    """-> the list files of p as 'kernel exec --ns' is given them."""
    return [os.path.normpath(expand(f, home)) for f in p.ns]


def own_lists(paths, k):
    """-> paths normalised, in order, each once, without the shared list of the kernel at root k (a file named ns.json whose
    folder is <k>/kernel, links followed): that list is the kernel's own, given to every proc it starts, so it is never part
    of a blueprint and never a difference."""
    kdir = os.path.realpath(os.path.join(k, 'kernel'))
    return list(dict.fromkeys(n for n in map(os.path.normpath, paths)
                              if os.path.basename(n) != 'ns.json' or os.path.realpath(os.path.dirname(n)) != kdir))


def never_started(entry, k, x):
    """-> True when the proc x was registered and never ran ('kernel exec --stopped'): stopped, with no "ran" (every end of a
    run records it), no "ns" (kept from the last start) and no record. One cut off by a kernel crash is sleeping, not
    stopped, until woken."""
    return entry.get('status') == 'stopped' and 'ran' not in entry and 'ns' not in entry and not limited_only(entry, k, x)


def limited_only(entry, k, x):
    """-> True when the proc x (entry: its line of 'kernel ls -j') was started with lists that only limit use and nothing
    names them: no "ns" in the entry, the record x/ns/list.json there."""
    return 'ns' not in entry and os.path.isfile(os.path.join(x, 'ns', 'list.json'))


def _only_limits(path):
    """-> True when the list file path can be read and holds only limits (aos_box.limits_only)."""
    try:
        if not os.path.isfile(path):
            return False
        with open(path, 'rb') as f:
            data = f.read(RECORD_MAX + 1)
        return len(data) <= RECORD_MAX and limits_only(json.loads(data))
    except (OSError, ValueError, RecursionError):
        return False


def _differs(entry, p, home, src_dir, k, x):
    """-> (what the proc x already there (under the kernel at k) differs in, other): other is True when it is not the proc
    the blueprint describes (added with kernel add, or started from another target): no ext call is sent to it and
    nothing the blueprint puts under it is built."""
    out = []
    if entry.get('kind') == 'add':
        return ['it was added with kernel add; the blueprint starts it with kernel exec'], True
    want = target_of(p, home, src_dir)
    other = os.path.normpath(entry.get('target') or '') != os.path.normpath(want)
    if other:
        out.append(f"target is {entry.get('target')}, the blueprint says {want}")
    if _norm(entry.get('cwd')) != _norm(p.cwd) and not _moved_to(entry, p, home, x):
        out.append(f"cwd is {entry.get('cwd')}, the blueprint says {p.cwd}")
    names = sorted(list(p.env) + list(p.env_set))
    if sorted(entry.get('env', [])) != names:
        out.append(f"env names are {sorted(entry.get('env', []))}, the blueprint says {names}")
    if entry.get('log') != p.log:
        out.append(f"log is {entry.get('log')}, the blueprint says {p.log}")
    if entry.get('args', []) != list(p.args):
        out.append(f"args are {entry.get('args', [])!r}, the blueprint says {list(p.args)!r}")
    return out + _ns_differs(entry, p, home, k, x), other


def _moved_to(entry, p, home, x):
    """-> True when the agent x now has the blueprint's cwd, given to it after it was started ('cwd set'): the kernel lists
    the one it was started with."""
    if not p.cwd or entry.get('status') != 'running' or not carries_agent(x):
        return False
    rc, now = aos(home, ['req', x, 'cwd'])
    return rc == 0 and _norm(now) == _norm(p.cwd)


def changed_since(entry, p, home, src_dir, x):
    """-> what was changed on the running agent x after it was started and the blueprint does not say, a line each. For build
    only: destroy still takes such a proc for the blueprint's. A goal the blueprint gives and x has no more (reached,
    cleared) is not a difference: that is how a goal ends."""
    c = changed(home, x, target_of(p, home, src_dir))
    said = {(level, n) for table in (p.ext_add, p.ext_rm) for level, names in table.items() for n in names}
    ext = [f"{'+' if there else '-'}{n}" + ('' if level == '.' else f' ({level})') for level, n, there in c.ext if (level, n) not in said]
    out = []
    if c.names:
        out.append(f'changed after start: {words_of(c)} ({how_to_see(c, x)})')
    if ext:
        out.append(f"changed after start: ext {', '.join(ext)}")
    if cwd_changed(entry, c, x) and _norm(c.cwd) != _norm(p.cwd):
        out.append(f'cwd is now {c.cwd}, the blueprint says {p.cwd}')
    if c.goal is not None and c.goal.strip() != (p.goal or '').strip():
        now = repr(c.goal) if short_goal(c.goal) else f"{len(c.goal)} characters ('aos req {x} agent goal' prints it)"
        out.append(f"goal is now {now}, the blueprint {'has another' if p.goal else 'gives none'}")
    if c.newer:
        out.append(newer_line(c, x))
    if c.why:
        out.append(f"what was changed after start is not known: '{c.why}' failed")
    return out


def newer_line(c, x='X'):
    """-> the words for items only the source changed: a proc started anew has them, this one not until 'src merge'."""
    return f"its source has {c.newer} newer item(s) it did not take ('aos req {x} src diff' names them)"


def cwd_changed(entry, c, x):
    """-> whether the agent's cwd (Changed.cwd) is another than the one the kernel started it with (none: its own folder)."""
    return c.cwd is not None and os.path.realpath(c.cwd) != os.path.realpath(entry.get('cwd') or x)


def _ns_differs(entry, p, home, k, x):
    """-> the difference in --ns lists, if any. The shared list of the kernel is left out on both sides (own_lists); the
    rest is compared in order. Lists that only limit use are not named by 'kernel ls -j': the blueprint's files are read
    then, and all of them must only limit. Of one never started nothing is known."""
    if never_started(entry, k, x):
        return ['it was never started; its --ns lists are not known']
    want = own_lists(ns_files(p, home), k)
    if limited_only(entry, k, x):
        if want:
            if all(map(_only_limits, want)):
                return []
            return [f'it was started with an --ns list that only limits use, the blueprint says {want}']
        if not os.path.lexists(os.path.join(k, 'kernel', 'ns.json')):
            return ['it was started with an --ns list that only limits use; the blueprint gives none']
    have = own_lists(entry.get('ns') or [], k)
    return [f'ns lists are {have}, the blueprint says {want}'] if have != want else []


def _norm(path):
    """A cwd as compared: '/a/b/' is '/a/b'; none stays None."""
    return os.path.normpath(path) if path else None
