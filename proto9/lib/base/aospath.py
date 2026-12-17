# aospath.py: the one place that knows where aos's programs and modules are (DIRS, PROGS, prog()); puts the module folders on sys.path; imports nothing of ours.
# It is LIB/base/aospath.py: LIB is proto9/lib in the repo, $AOS_HOME/lib installed, its folders named as the spec's
# domains; laid out the same in both but for two folders that are still where they were: the prototype (repo
# proto9/experiments/agent-1207, installed lib/agent-1207) and the aos command (repo proto9/aos, installed lib/aos).
# An entry finds it by going up from its own real path to the folder holding base/aospath.py, puts that base/ on
# sys.path and imports it. Moving a file is changing its row here (thinking/2026-12/17/promote-1217).
import os, sys

LIB = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
_TOP = os.path.dirname(LIB)                     # proto9 in the repo, $AOS_HOME installed
REPO = os.path.isdir(os.path.join(_TOP, 'experiments'))
_OLD = {'agent-1207': os.path.join(_TOP, 'experiments', 'agent-1207') if REPO else os.path.join(LIB, 'agent-1207'),
        'aos': os.path.join(_TOP, 'aos') if REPO else os.path.join(LIB, 'aos')}

# the folders of modules, bottom up; they go first on sys.path, in this order (a module is found where it is, not
# through an old name's link: install/old-names.tsv)
DIRS = ('base', 'base/req', 'base/ext', 'agent-1207', 'aos')

# a program a module runs or writes down -> the folder it is in
PROGS = {
    'aos': 'aos',
    'timerproc': 'agent-1207',
    'mail-exec': 'agent-1207',
    'goal_remind': 'agent-1207/builtin',
    'goal_done': 'agent-1207/builtin',
    'aos-mcp': 'agent-1207',
    'eca-attach': 'agent-1207',
    'eca-a2a-hook': 'agent-1207',
    'eca-steps-hook': 'agent-1207',
    'eca-guard-hook': 'agent-1207',
    'ecaclaudehook.py': 'agent-1207',
    'ns-run': 'agent-1207',
}


def where(place):
    """A folder named as in DIRS and PROGS ("agent-1207/builtin", "agent/mail") -> its absolute path."""
    first, _, rest = place.partition('/')
    d = _OLD.get(first, os.path.join(LIB, first))
    return os.path.join(d, rest) if rest else d


def prog(name):
    """The absolute path of the program name (a key of PROGS); a name not there is an error, never a guess."""
    if name not in PROGS:
        raise KeyError(f'aospath: no program named {name!r} in PROGS')
    return os.path.join(where(PROGS[name]), name)


def roots():
    """The folders all of aos's programs and modules are in (to bind into a cage): LIB when it is there, and each
    folder of DIRS that is not under it."""
    out = [LIB] if os.path.isdir(LIB) else []
    for d in DIRS:
        p = where(d)
        if os.path.isdir(p) and not any(p == r or p.startswith(r + os.sep) for r in out):
            out.append(p)
    return out


_ds = [where(_d) for _d in DIRS]
sys.path[:] = _ds + [_p for _p in sys.path if _p not in _ds]

AOS_DIR = where('aos')
AOS_BIN = prog('aos')
