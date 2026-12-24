# aos_refs_change.py: the changing half of aos-refs: what a hit becomes, and doing it (llm lines and links only).
import json
import os
import sys
import time

import aos_srv_held as holding
from aos_refs_scan import aos_home, aos_srv, under, unfold

sys.dont_write_bytecode = True

NOT_RUNNING = 'not running: start it, then run this again'


def aos():
    """(aos_path, aos_req) of the install at $AOS_HOME."""
    base = os.path.join(aos_home(), 'lib', 'base')
    if not os.path.isfile(os.path.join(base, 'aos_path.py')):
        raise ImportError(f'no aos install at {aos_home()} (set AOS_HOME)')
    sys.path.insert(0, base)
    import aos_path
    import aos_req
    return aos_path, aos_req


def answers_state(new):
    """-> '' when new answers "state", else why not."""
    code, text = aos()[1].capture(new, ['state'], timeout=10)
    return '' if code == 0 else (text.strip().split('\n')[-1] or f'exit {code}')


def leads_to(new, old):
    """new is a link (or goes through one) that ends at old."""
    return new != old and under(os.path.realpath(new), os.path.realpath(old)) and os.path.realpath(new) != new


def swap(want, word, new):
    m = want.whole(word)
    return new + m[1] if m else word


def keep_held(scan, new):
    """A link or a mark ".<role>" in the fixed folder of a kernel of the tree, of a role held for that kernel ("kernel srv"),
    is the holder's kernel's: not to repoint. new: NEW or None."""
    if new and leads_to(new, scan.old):      # plan leaves every link alone then
        return
    place, kernels = aos_srv.place(), {}
    for h in scan.hits:
        folder, name = os.path.split(h.get('link', ''))
        kernel = folder[:-len(place) - 1]
        if h['cls'] != 'link' or not folder.endswith('/' + place) or not under(kernel, scan.root):
            continue
        if kernel not in kernels:
            kernels[kernel] = holding.held_in(kernel)
        held, role = kernels[kernel], name.removeprefix('.')
        if role not in held:
            continue
        how = 'leave the link to its kernel'
        if new and os.path.dirname(new).endswith('/kernel/procs'):
            if not aos_srv.above(kernel) or under(new, kernel):      # only a proc below it can serve a sub-tree
                how = holding.held_fix(held, role, new, kernel)
        h.update(do='no', how=how, detail=f'{h["detail"]}: {holding.held_why(held, role)}')


def plan(scan, new):
    """Fill in "new" of every hit: what a yes hit becomes, what to do about a no hit."""
    kept = leads_to(new, scan.old)
    for h in scan.hits:
        if h['cls'] == 'link' and kept:
            h.update(do='none', detail=h['detail'] + ': NEW leads to OLD, left alone')
        elif h['cls'] == 'llm' and h['do'] == 'yes':
            h['new'] = swap(scan.direct, h['word'], new)
        elif h['cls'] == 'link' and h['do'] == 'yes':
            to = swap(scan.direct, h['to'], new)
            h['abs'] = to
            h['new'] = to if os.path.isabs(h['raw']) else os.path.relpath(to, os.path.dirname(h['link']))
        if h['do'] == 'no':
            h['new'] = f'{h["how"]}; the new path is {new}'


def read_llm(holder):
    """The agent's llm words from save.json, word 0 unfolded."""
    with open(os.path.join(holder, 'agent', 'save.json'), encoding='utf-8') as fh:
        words = json.load(fh).get('llm') or []
    return [unfold(words[0])] + words[1:] if words else []


def set_llm(scan, holder, new, req):
    """-> (changed?, a line saying what happened)."""
    words = read_llm(holder)      # reread just before: what is sent is what is there now
    after = [swap(scan.direct, w, new) for w in words]
    if after == words:
        return True, ''
    answered = []
    code, text = req.capture(holder, ['agent', 'llm', 'set'] + after, timeout=60, answered=answered)
    if code != 0:
        why = (text.strip().split('\n')[-1] or f'exit {code}')[:200]
        return False, why if answered else f'{NOT_RUNNING} ({why})'
    want = [os.path.normpath(after[0])] + after[1:]
    end = time.time() + 3
    while True:
        try:
            got = read_llm(holder)
        except (OSError, ValueError):
            got = None
        if got == want:
            n = sum(a != b for a, b in zip(words, after))
            return True, f'{n} word(s) of the llm line'
        if time.time() > end:
            return False, 'set was accepted, but save.json does not show it'
        time.sleep(0.1)


def set_link(h):
    path = h['link']
    folder = os.path.dirname(path)
    place = aos_srv.place()
    if folder.endswith('/' + place):
        kernel = folder[:-len(place) - 1]
        if not under(os.path.normpath(h['abs']), kernel):
            return False, f'a {place} link may not leave its kernel {kernel}'
    tmp = f'{path}.aos-refs-{os.getpid()}'
    try:
        os.symlink(h['new'], tmp)
        os.replace(tmp, path)
    except OSError as e:
        if os.path.islink(tmp):
            os.unlink(tmp)
        return False, e.strerror
    return True, f'now {h["new"]}'


def apply(scan, hits, new):
    """Do the yes hits among hits. -> (lines to print, how many were left)."""
    out, left = [], 0

    def said(ok, what, why):
        nonlocal left
        left += not ok
        out.append(f'changed {what}: {why}' if ok else f'left {what}: {why}')

    holders = sorted({h['holder'] for h in hits if h['cls'] == 'llm' and h['do'] == 'yes'})
    req = aos()[1] if holders else None
    # links first: an llm line set next may go through one
    for h in hits:
        if h['cls'] == 'link' and h['do'] == 'yes':
            ok, why = set_link(h)
            said(ok, h['link'], why)
    for holder in holders:
        try:
            ok, why = set_llm(scan, holder, new, req)
        except (OSError, ValueError) as e:
            ok, why = False, str(e)[:200]
        if why:
            said(ok, holder, why)
    return out, left
