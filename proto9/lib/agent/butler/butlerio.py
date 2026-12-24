# butlerio.py: what the butler's programs share: one aos request, a JSON-lines file, a folder lock, which roots are in the tree, the user-facing words.
# Used by mailcopy.py (the user's new_mail hook) and mailtranslate.py (the butler's tool); imports nothing of theirs.
import contextlib
import fcntl
import json
import os
import subprocess

import aos_path
from aos_file import read_json
from aos_time import utc_iso

PROCS = '/kernel/procs/'
WORDS = 'butler-words.json'      # the shipped one next to this file; the butler's own in its folder, over it key by key


def now():
    return utc_iso()


def aos(root, words, stdin=b'', timeout=60):
    """One request `aos req <root> <words...>` -> (exit code, stdout as text); 124 when it took longer than timeout,
    127 when aos itself could not be run. stderr (aos's own line on 125, 126, 127) is joined after stdout."""
    try:
        p = subprocess.run([aos_path.AOS_BIN, 'req', root] + list(words), input=stdin, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f'no answer from {root} in {timeout:g} s'
    except OSError as e:
        return 127, f'cannot run {aos_path.AOS_BIN}: {e.strerror or e}'
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def mailbox(root, extra=()):
    """The received letters of root's mailbox, whole, read or not (`agent mail ls --in -a -j`: looking is not reading)
    -> ({n: letter with "n" and "seen"}, None) or (None, why)."""
    rc, out = aos(root, ['agent', 'mail', 'ls', '--in', '-a', '-j'] + list(extra))
    if rc != 0:
        return None, f'mail ls of {root} exited {rc}: {out.strip()[:200]}'
    box = {}
    for line in out.splitlines():
        try:
            l = json.loads(line)
        except ValueError:
            continue
        if isinstance(l, dict) and isinstance(l.get('n'), int):
            box[l['n']] = l
    return box, None


def read_jsonl(path):
    """The objects of a JSON-lines file, in order; a file not there is empty, a line not readable is left out."""
    out = []
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
    except OSError:
        pass
    return out


def append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + '\n')


@contextlib.contextmanager
def locked(folder):
    """Hold folder/lock (made when not there) until the block ends: one holder at a time, the others wait."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'lock'), 'w') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def tree_root(root):
    """The root of the tree a proc is in: what stands before the first /kernel/procs/ of its path (the proc itself
    when it has none)."""
    i = root.find(PROCS)
    return root[:i] if i > 0 else root


def kernel_over(root):
    """The root of the kernel that started this proc (R of R/kernel/procs/<name>), or None."""
    head, name = os.path.split(root.rstrip('/'))
    return head[:-len(PROCS) + 1] if head.endswith(PROCS[:-1]) and name else None


def short(root):
    """A root as a short name for a person to read: the segment before the first kernel/procs, then the one after each
    (".../root/kernel/procs/repo-aos/kernel/procs/alt" -> "root/repo-aos/alt"); no kernel/procs in it: its last two."""
    p = [x for x in str(root).split('/') if x]
    out, i = [], 0
    while i < len(p):
        if p[i] == 'kernel' and p[i + 1:i + 2] == ['procs']:
            out += p[i - 1:i] if not out and i > 0 else []
            out += p[i + 2:i + 3]
            i += 3
        else:
            i += 1
    return '/'.join(out or p[-2:])


def in_tree(root, tree):
    """Is root in this tree: the tree's own root, or a path under <tree>/kernel/procs/. Whether it runs, or is still there, is
    not asked: one that reported and ended wrote its letter all the same."""
    if not isinstance(root, str) or not root.startswith('/'):
        return False
    r = os.path.normpath(root)
    return r == tree or r.startswith(tree + PROCS)


def word(butler, key, **kw):
    """One string written for the user, its {name} parts filled in: <butler>/butler-words.json when it has the key and its
    parts fit, else the shipped one; a key in neither gives the key itself."""
    for folder in (butler, os.path.dirname(os.path.realpath(__file__))):
        s = read_json(os.path.join(folder, WORDS), {}, dict).get(key)
        try:
            if isinstance(s, str):
                return s.format(**kw)
        except (KeyError, IndexError, ValueError, AttributeError, TypeError):      # its own text names a part there is not
            pass
    return key
