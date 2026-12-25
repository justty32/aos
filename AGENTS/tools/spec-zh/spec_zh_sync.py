# Sorts the pages of the Chinese tree (current, stale, hand-written, missing, orphan) and plans what `sync` makes and removes.
"""Hand-written pages (no record row) get a baseline from git history: the newest commit that added or modified the page."""
import os

import spec_zh_rec as zrec


def walk_md(top):
    for folder, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for n in names:
            if n.endswith('.md'):
                yield os.path.relpath(os.path.join(folder, n), top)


def hand_commits(root, zh, rels):
    """-> {rel: commit} the newest commit that added/modified each page (deletions do not count); one git call."""
    want, found = {zh + '/' + r: r for r in rels}, {}
    if not want:
        return found
    out = zrec.git(root, 'log', '--diff-filter=AM', '--no-renames', '--format=%x00%H', '--name-only', '--', zh)
    for chunk in out.split('\0')[1:]:
        lines = chunk.split('\n')
        for name in lines[1:]:
            if name in want and want[name] not in found:
                found[want[name]] = lines[0]
    return found


def hand_blobs(root, spec, commits):
    """-> {rel: English blob at that page's baseline commit, or None when the page did not exist then}."""
    rels = sorted(commits)
    if not rels:
        return {}
    query = ''.join(f'{commits[r]}:{spec}/{r}\n' for r in rels)
    lines = zrec.git(root, 'cat-file', '--batch-check', stdin=query).split('\n')
    return {r: (None if line.endswith(' missing') else line.split()[0]) for r, line in zip(rels, lines)}


def blob_text(root, blob):
    """-> the text of a git blob, or None when the object is not there."""
    if not blob:
        return None
    try:
        return zrec.git(root, 'cat-file', 'blob', blob)
    except RuntimeError:
        return None


def classify(root, spec, zh, rows):
    """-> dict of sorted lists: gen_cur, gen_stale, hand_cur, hand_stale, missing, orphan; and 'old': {rel: old English blob or None}."""
    en = {r for r in walk_md(os.path.join(root, spec)) if r != 'readme.md'}
    zhs = {r for r in walk_md(os.path.join(root, zh)) if r != 'readme.md'}
    rels = sorted(en)
    blob = zrec.blobs(root, [f'{spec}/{r}' for r in rels])
    cur = {r: blob[f'{spec}/{r}'] for r in rels}
    res = {k: [] for k in ('gen_cur', 'gen_stale', 'hand_cur', 'hand_stale', 'missing', 'orphan')}
    old, hand = {}, []
    for rel in rels:
        if rel not in zhs:
            res['missing'].append(rel)
        elif rel in rows:
            fresh = rows[rel][0] == cur[rel]
            res['gen_cur' if fresh else 'gen_stale'].append(rel)
            if not fresh:
                old[rel] = rows[rel][0]
        else:
            hand.append(rel)
    commits = hand_commits(root, zh, hand)
    base = hand_blobs(root, spec, commits)
    for rel in hand:
        fresh = base.get(rel) == cur[rel]
        res['hand_cur' if fresh else 'hand_stale'].append(rel)
        if not fresh:
            old[rel] = base.get(rel)
    res['orphan'] = sorted(zhs - en)
    res['old'] = old
    return res


def old_texts(root, cls):
    """-> {rel: English text the stale Chinese page was made from, or None when it cannot be had}."""
    return {rel: blob_text(root, blob) for rel, blob in cls['old'].items()}


def plan(cls):
    """-> ([(rel, why)] pages to make, [rel] Chinese pages to remove) for sync."""
    todo = [(r, 'missing') for r in cls['missing']] + [(r, 'stale') for r in cls['gen_stale']] + [(r, 'hand-stale') for r in cls['hand_stale']]
    return sorted(todo), list(cls['orphan'])


def show_plan(todo, gone):
    """Print what would be made and removed, with the total."""
    for rel, why in todo:
        print(f'would make {rel} ({why})')
    for rel in gone:
        print(f'would remove {rel} (no English page)')
    print(f'{len(todo)} pages to make, {len(gone)} to remove (dry run: no model call, nothing written)')
