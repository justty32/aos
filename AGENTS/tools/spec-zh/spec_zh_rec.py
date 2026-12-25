# Git helpers and the record file proto9/spec-zh/.gen of spec-zh: which English blob and commit each Chinese page came from.
"""All git calls run in the repo root; a failed git call raises RuntimeError with git's own message."""
import datetime
import os
import subprocess
import tempfile

HEADER = ('# Pages of this tree made by AGENTS/tools/spec-zh/spec-zh from the English master: page, English blob, English commit, date. '
          'Written by the tool; do not edit.')


def git(root, *args, stdin=None):
    """-> stdout of `git args` run in root."""
    p = subprocess.run(['git', *args], cwd=root, input=stdin, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f'git {args[0]} failed: {p.stderr.strip()}')
    return p.stdout


def repo_root(start):
    """-> the top folder of the repo that holds start."""
    return git(start, 'rev-parse', '--show-toplevel').strip()


def blobs(root, paths):
    """-> {path: git hash-object of the file} for paths relative to root (all in one git call)."""
    if not paths:
        return {}
    out = git(root, 'hash-object', '--stdin-paths', stdin='\n'.join(paths) + '\n').split()
    return dict(zip(paths, out))


def commit_mark(root, path):
    """-> short HEAD hash, with + appended when the file differs from HEAD or is untracked."""
    head = git(root, 'rev-parse', '--short=9', 'HEAD').strip()
    dirty = git(root, 'status', '--porcelain', '--', path).strip()
    return head + ('+' if dirty else '')


def changed_since(root, commit, tree):
    """-> sorted .md paths (relative to root) under tree changed since commit: working tree and untracked files included."""
    named = git(root, 'diff', '--name-only', '--no-renames', commit, '--', tree).split('\n')
    named += git(root, 'ls-files', '--others', '--exclude-standard', '--', tree).split('\n')
    return sorted({n for n in named if n.endswith('.md')})


def read_rec(path):
    """-> {page: (blob, commit, date)} from the record file; {} when there is none."""
    rows = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            for line in f.read().split('\n'):
                cols = line.split('\t')
                if not line.startswith('#') and len(cols) == 4:
                    rows[cols[0]] = tuple(cols[1:])
    return rows


def write_atomic(path, text):
    """Write text to path through a temp file in the same folder and os.replace."""
    folder = os.path.dirname(path) or '.'
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix='.tmp-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_rec(path, rows):
    """Write the record file: the header line, then one sorted TSV row per page."""
    lines = [HEADER] + ['\t'.join((page, *rows[page])) for page in sorted(rows)]
    write_atomic(path, '\n'.join(lines) + '\n')


def today():
    """-> today's date as YYYY-MM-DD."""
    return datetime.date.today().isoformat()
