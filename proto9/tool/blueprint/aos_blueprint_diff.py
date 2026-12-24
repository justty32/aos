"""aos_blueprint_diff: what a proc already there differs in from what the blueprint says of it, for build, destroy and read.

Compares only: the line of 'kernel ls -j', the proc's record ns/list.json and the blueprint's list files are read, nothing is
changed. The kernel's shared list (<k>/kernel/ns.json) is the kernel's own, never a difference.
"""
import json
import os
import sys

import aos_blueprint_src as bsrc
from aos_blueprint import Src, expand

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
    if _norm(entry.get('cwd')) != _norm(p.cwd):
        out.append(f"cwd is {entry.get('cwd')}, the blueprint says {p.cwd}")
    names = sorted(list(p.env) + list(p.env_set))
    if sorted(entry.get('env', [])) != names:
        out.append(f"env names are {sorted(entry.get('env', []))}, the blueprint says {names}")
    if entry.get('log') != p.log:
        out.append(f"log is {entry.get('log')}, the blueprint says {p.log}")
    if entry.get('args', []) != list(p.args):
        out.append(f"args are {entry.get('args', [])!r}, the blueprint says {list(p.args)!r}")
    return out + _ns_differs(entry, p, home, k, x), other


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
