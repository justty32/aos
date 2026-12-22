# kernnsneed: what a proc shut in needs to run, given read only.
import os

import aos_path
import nslist
from nslist import NsError


def link_chain(path, limit=40):
    """-> ([(link path, its content)], the real path): path walked as running it would, every link on the way (also
    among the folders) followed. Each link path has a real parent. More than limit links: NsError (like ELOOP)."""
    todo, cur, links = [c for c in path.split('/') if c not in ('', '.')][::-1], '/', []
    if not path.startswith('/'):
        cur = os.getcwd()
    while todo:
        c = todo.pop()
        if c == '..':
            cur = os.path.dirname(cur)
        elif os.path.islink(os.path.join(cur, c)):
            lp = os.path.join(cur, c)
            to = os.readlink(lp)
            links.append((lp, to))
            if len(links) > limit:
                raise NsError(f'{path}: too many levels of symbolic links')
            cur = '/' if to.startswith('/') else cur
            todo += [x for x in to.split('/') if x not in ('', '.')][::-1]
        else:
            cur = os.path.join(cur, c)
    return links, cur


def needed(m_target):
    """-> (paths, links). paths, to give read only: the program's real file, the folders of aos's programs and modules
    (aos_path.roots(): all of lib/, a source folder's .exec leads there), the source folder, $AOS_HOME, sys. Not the
    folder a plain program sits in: only the file itself. links: [(path, content)] of every link on the way to the
    program (as link_chain walks it), which the kernel makes inside as the same links."""
    prog, src = m_target
    links, real = link_chain(prog)
    out = [real] + aos_path.roots()
    out += [src] if src else []
    home = os.environ.get('AOS_HOME', '')
    out += [home] if home.startswith('/') and os.path.isdir(home) else []
    out += nslist.place_paths('sys')
    return list(dict.fromkeys(os.path.normpath(p) for p in out)), links
