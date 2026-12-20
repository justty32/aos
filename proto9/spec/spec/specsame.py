# The spec checker's --same-as: two language trees hold the same folders and .md files, each .md with the same heading levels.
"""Programs, their other files, decl.json and the decl/ and test/ folders of files are in the master tree only, so files that are not .md are not compared
("Runnable files" in aos-spec/spec)."""
import os

from specread import headings, is_file_folder, join, read_lines, walk


def shape(root):
    """-> {path from root: heading levels of a .md, or None for a folder}; names starting with "." and files not .md are left out."""
    out = {}
    for folder, rel, names in walk(root):
        for name in names:
            path = os.path.join(folder, name)
            if name.startswith('.') or not (name.endswith('.md') or os.path.isdir(path)) or is_file_folder(path):
                continue
            lines = read_lines(path) if name.endswith('.md') and os.path.isfile(path) else None
            out[join(rel, name)] = lines and [(level, n) for n, level, _ in headings(lines)]
    return out


def check_same(target, other, rep):
    """The two language trees hold the same folders and .md files, and each .md has the same order of heading levels."""
    mine, theirs = shape(target), shape(other)
    for rel in sorted(set(mine) | set(theirs)):
        if rel not in theirs:
            rep.bad(rel, f'not in {other}; the two trees hold the same files and folders')
        elif rel not in mine:
            rep.bad(rel, f'missing; it is in {other}')
        elif mine[rel] is not None and theirs[rel] is not None:
            a, b = mine[rel], theirs[rel]
            diff = next((i for i, (x, y) in enumerate(zip(a, b)) if x[0] != y[0]), min(len(a), len(b)))
            if diff < max(len(a), len(b)):
                line = a[diff][1] if diff < len(a) else a[-1][1] if a else 0
                rep.bad(rel, f'{len(a)} headings here, {len(b)} in {other}; their levels differ from heading {diff + 1} on', line=line)
