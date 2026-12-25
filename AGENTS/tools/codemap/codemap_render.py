"""Rendering and budget degrading for codemap: one node to text, then fold and drop detail until it fits."""

MAXLEVEL = 4  # 0 full, 1 cap fns, 2 no fns, 3 no sentences, 4 folded to one line
FLOOR = 2  # folders at most this deep below a root keep their file lines until detail is dropped


def human(n):
    return f'{n}B' if n < 1024 else f'{n / 1024:.1f}K' if n < 1 << 20 else f'{n / (1 << 20):.1f}M'


def render(n, level):
    """Own text of one node at a detail level (children are separate nodes)."""
    cnt, size = n.total()
    if level >= MAXLEVEL or n.flat:
        if n.flat and n.kids:
            cnt, size = n.own()
        if not cnt:
            return ''
        return f'- {n.disp} — {cnt} files, {human(size)}' + (f' — {n.readme}' if n.readme else '') + '\n'
    if not n.files:
        return ''
    out = f'## {n.disp}' + (f' — {n.readme}' if n.readme else '') + '\n'
    if level == 3:
        items = [f'{f[0]} {human(f[1])}' for f in n.files]
        line = 'files:'
        for it in items:
            if len(line) + len(it) > 150:
                out, line = out + line.rstrip(',') + '\n', '  '
            line += ' ' + it + ','
        return out + line.rstrip(',') + '\n'
    for name, sz, sent, fns in n.files:
        line = f'- {name} {human(sz)}' + (f' — {sent}' if sent else '')
        if level < 2 and fns:
            cap = 6 if level == 1 else len(fns)
            line += '  ' + ' '.join(f'{a}:{b}' for a, b in fns[:cap])
            line += f' +{len(fns) - cap}' if len(fns) > cap else ''
        out += line + '\n'
    return out


def visible(n, out):
    out.append(n)
    if n.level < MAXLEVEL or n.flat:
        for k in n.kids:
            visible(k, out)
    return out


def fold_depth(v, lo, hi):
    """Deepest depth in [lo, hi] among visible, unfolded sections, or 0."""
    ds = [n.depth for n in v if not n.flat and n.level < MAXLEVEL and lo <= n.depth <= hi]
    return max(ds, default=0)


def assemble(roots, head, limit):
    """Degrade until it fits: fold deepest folders (depth>FLOOR), then drop detail, then shrink shallow folders to one line each."""
    cache, used = {}, [0]

    def size(n, lv):
        k = (id(n), lv, n.flat)
        if k not in cache:
            cache[k] = render(n, lv).encode()
        return cache[k]

    def vis():
        v = []
        for r in roots:
            visible(r, v)
        return v

    def step(v, phase):
        if phase == 0 or phase == 2:
            d = fold_depth(v, FLOOR + 1, 99) if phase == 0 else fold_depth(v, 0, FLOOR)
            at = [n for n in v if d and n.depth == d and not n.flat and n.level < MAXLEVEL]
            if at:
                c = max(at, key=lambda c: (len(size(c, c.level)), c.disp))
                if phase == 0:
                    c.level = MAXLEVEL
                else:  # shallow folder: its own files become one line, its subfolders stay visible
                    c.flat = True
            return bool(at)
        if phase == 3:  # last resort: a one-line folder hides its subfolders too
            at = [n for n in v if n.flat and n.kids and n.depth > 0]
            if at:
                c = max(at, key=lambda c: (c.depth, len(size(c, c.level)), c.disp))
                c.flat, c.level = False, MAXLEVEL
            return bool(at)
        cands = [n for n in v if not n.flat and n.level < 3]
        if not cands:
            return False
        n = max(cands, key=lambda c: (c not in under, len(size(c, c.level)), c.disp))
        n.level += 1
        return True

    under = set(visible(roots[0], []))
    phase = 0
    while True:
        v = vis()
        total = len(head.encode()) + sum(len(size(n, n.level)) for n in v)
        if total <= limit:
            break
        while not step(v, phase):
            phase += 1
            if phase > 3:
                break
        if phase > 3:
            break
        used[0] = max([used[0], phase + 1] + [n.level for n in v])
    body = b''.join(size(n, n.level) for n in v).decode()
    return head + body, used[0], total <= limit
