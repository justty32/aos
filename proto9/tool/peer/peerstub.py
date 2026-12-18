# peerstub.py: the stubs under N/root (one folder an agent of the other machine, holding only a mail door) and this machine's own list of agents.
""""Stubs" in aos-spec/other/peer. A stub for the agent at a/b is N/root/a/b with:

  agent/mail/.exec         a link to the shipped delivery program (it finds nobody running and uses agent/mail/spool)
  agent/mail/spool/        where that program puts a letter
  agent/mail/door/spool/   where `mail send` puts a letter itself

A stub is made with mkdir and one symlink, and taken away with rmdir only: anything else found in it stays.
Letters are looked at without following a link, as input nobody vouches for."""
import os

import peeraddr
import peerfile

WHICH = {'door': ('agent', 'mail', 'door', 'spool'), 'spool': ('agent', 'mail', 'spool')}      # the two spools of a stub
LETTER_MAX = 1 << 20      # bytes: the size of a letter through a mail door


def _dir(stubs, rel, *more):
    return os.path.join(stubs, *(rel.split('/') if rel else ()), *more)


def is_stub(stubs, rel):
    return all(os.path.isdir(_dir(stubs, rel, *w)) and not os.path.islink(_dir(stubs, rel, *w)) for w in WHICH.values())


def make(stubs, rel, mail_exec):
    """Make the stub of rel. One already there stays as it is, but for its link when that points somewhere else (an
    install that has moved): it is pointed at mail_exec again, as peer-setup does with N/peer/.exec. Something there
    that is no link stays. Raises OSError."""
    for w in WHICH.values():
        os.makedirs(_dir(stubs, rel, *w), mode=0o700, exist_ok=True)
    link = _dir(stubs, rel, 'agent', 'mail', '.exec')
    if os.path.islink(link) and os.readlink(link) != mail_exec:
        os.unlink(link)
    if not os.path.lexists(link):
        os.symlink(mail_exec, link)


def stubs_there(stubs):
    """-> the sorted paths from N/root of every stub there."""
    out = []

    def walk(rel, depth):
        if is_stub(stubs, rel):
            out.append(rel)
        if depth >= peeraddr.DEPTH_MAX:
            return
        try:
            names = sorted(os.listdir(_dir(stubs, rel)))
        except OSError:
            return
        for n in names:
            d = _dir(stubs, rel, n)
            if n != peeraddr.OWN and peeraddr.name_ok(n) and os.path.isdir(d) and not os.path.islink(d):
                walk(f'{rel}/{n}' if rel else n, depth + 1)
    walk('', 0)
    return sorted(out)


def waiting(stubs, rel):
    """-> [(which, name, bytes)] of the letters waiting in the stub of rel, in the order they came. Names starting
    with "." are a sender's temp files and are left out."""
    out = []
    for which, w in WHICH.items():
        d = _dir(stubs, rel, *w)
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for n in names:
            if n.startswith('.'):
                continue
            try:
                out.append((which, n, os.lstat(os.path.join(d, n)).st_size))
            except OSError:
                pass
    return sorted(out, key=lambda r: r[1])


def read(stubs, rel, which, name):
    """-> (the bytes of one waiting letter, '') or (None, why): not a plain file, larger than a letter, gone."""
    return peerfile.read_plain(_dir(stubs, rel, *WHICH[which], name), LETTER_MAX)


def take_away(stubs, rel, which, name):
    """Delete one waiting letter (the entry itself: a link goes, not what it points to). A folder there is left."""
    try:
        os.unlink(_dir(stubs, rel, *WHICH[which], name))
    except OSError:
        pass


def drop(stubs, rel):
    """Take the stub of rel away when no letter waits in it. -> True when it is gone. Only empty folders are removed,
    upward until one is not empty or N/root is reached."""
    if waiting(stubs, rel):
        return False
    try:
        os.unlink(_dir(stubs, rel, 'agent', 'mail', '.exec'))
    except OSError:
        pass
    for parts in (WHICH['door'], WHICH['door'][:-1], WHICH['spool'], ('agent', 'mail'), ('agent',)):
        try:
            os.rmdir(_dir(stubs, rel, *parts))
        except OSError:
            return False
    while rel:
        try:
            os.rmdir(_dir(stubs, rel))
        except OSError:
            break
        rel = rel.rpartition('/')[0]
    return True


def agents_of(root):
    """This machine's list: the sorted paths from root of every proc whose real folder has agent/mail (a kernel or a
    proc without a mailbox is not listed). A proc named "agent", or one deeper than peeraddr.DEPTH_MAX, is left out
    with what is below it."""
    out, seen = [], set()

    def walk(real, rel, depth):
        try:
            key = os.path.realpath(real)
        except OSError:
            return
        if key in seen:
            return
        seen.add(key)
        if os.path.isdir(os.path.join(real, 'agent', 'mail')):
            out.append(rel)
        procs = os.path.join(real, *peeraddr.BETWEEN)
        if depth >= peeraddr.DEPTH_MAX:
            return
        try:
            names = sorted(os.listdir(procs))
        except OSError:
            return
        for n in names:
            child = f'{rel}/{n}' if rel else n
            if peeraddr.rel_ok(child) and os.path.isdir(os.path.join(procs, n)):
                walk(os.path.join(procs, n), child, depth + 1)
    walk(root, '', 0)
    return sorted(out)
