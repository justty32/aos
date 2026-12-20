# kernnsneed: what a proc shut in needs to run, given read only.
import os

import aospath
import nslist


def needed(m_target):
    """What it needs to run, read only: the target, its source folder, the program and every link on the way to it, the
    folders of aos's programs and modules (aospath.roots(): all of lib/, a source folder's .exec leads there), $AOS_HOME,
    sys. Not the folder a plain program sits in: only the target itself."""
    prog, src = m_target
    out = [os.path.realpath(prog)] + aospath.roots()
    out += [src] if src else []
    hop, n = prog, 0
    while os.path.islink(hop) and n < 40:
        out.append(os.path.normpath(hop))
        hop, n = os.path.normpath(os.path.join(os.path.dirname(hop), os.readlink(hop))), n + 1
    home = os.environ.get('AOS_HOME', '')
    out += [home] if home.startswith('/') and os.path.isdir(home) else []
    out += nslist.place_paths('sys')
    return list(dict.fromkeys(os.path.normpath(p) for p in out))
