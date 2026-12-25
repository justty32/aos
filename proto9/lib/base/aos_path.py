# aos_path.py: the one place that knows where aos's programs and modules are (DIRS, PROGS, prog()); puts the module folders on sys.path; imports nothing of ours.
# Also home_fold / home_unfold: a path kept in a file as $AOS_HOME/<rest> and back ("Kept paths" in aos-spec/proc/portable).
# It is LIB/base/aos_path.py: LIB is proto9/lib in the repo, $AOS_HOME/lib installed, laid out the same in both, its
# folders named as the spec's domains. An entry finds it by going up from its own real path to the folder holding
# base/aos_path.py, puts that base/ on sys.path and imports it. Moving a file is changing its row here.
import os, sys

# every entry imports this first: from here on nothing it imports is cached into the home ("Programs do not write into it" in aos-spec/base/home)
sys.dont_write_bytecode = True

LIB = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

# the folders of modules, bottom up; they go first on sys.path, in this order (a module is found where it is, not
# through a link)
DIRS = ('base', 'base/req', 'base/ext', 'base/cmd', 'base/spec', 'proc', 'proc/hook', 'proc/kernel', 'proc/ns', 'llm',
        'llm/kernel', 'webchat', 'agent', 'agent/image', 'agent/mail', 'agent/timer', 'agent/goal', 'agent/compact',
        'agent/eca', 'agent/eca/kernel', 'agent/eca/eca-a2a', 'agent/eca/claude', 'agent/eca/steps', 'agent/eca/guard',
        'agent/wca', 'agent/attention', 'agent/butler')

# a program a module runs or writes down -> the folder it is in
PROGS = {
    'aos': 'base/cmd',
    'timerproc': 'agent/timer',
    'mail-exec': 'agent/mail',
    'goal_remind': 'agent/goal',
    'goal_done': 'agent/goal',
    'aos-mcp': 'agent/aos-mcp',
    'eca-attach': 'agent/eca',
    'eca-run': 'agent/eca/kernel',
    'eca-mem-hook': 'agent/eca/kernel',
    'eca-a2a-hook': 'agent/eca/eca-a2a',
    'eca-steps-hook': 'agent/eca/steps',
    'eca-guard-hook': 'agent/eca/guard',
    'ecaclaudehook.py': 'agent/eca/claude',
    'ns-run': 'proc/ns',
    'mail_to_user': 'agent/attention',
    'talk_to_user': 'agent/attention',
}


def where(place):
    """A folder named as in DIRS and PROGS ("agent/mail") -> its absolute path."""
    return os.path.join(LIB, place)


def prog(name):
    """The absolute path of the program name (a key of PROGS); a name not there is an error, never a guess."""
    if name not in PROGS:
        raise KeyError(f'aos_path: no program named {name!r} in PROGS')
    return os.path.join(where(PROGS[name]), name)


def roots():
    """The folders all of aos's programs and modules are in (to bind into a cage): LIB."""
    return [LIB]


_ds = [where(_d) for _d in DIRS]
sys.path[:] = _ds + [_p for _p in sys.path if _p not in _ds]

AOS_DIR = where('base/cmd')
AOS_BIN = prog('aos')


HOME = '$AOS_HOME/'


class HomeUnset(Exception):
    """A kept $AOS_HOME/<rest> was read where AOS_HOME is not an absolute path. Not a ValueError or OSError on purpose:
    the readers that take those for "nothing kept" must not take this for it (they would write the file over)."""


def _home():
    h = os.environ.get('AOS_HOME') or ''
    return os.path.normpath(h) if h.startswith('/') else ''


def home_fold(path):
    """For writing a kept path into a file: one that is literally (normalised, no realpath) under AOS_HOME becomes
    $AOS_HOME/<rest>; anything else (not a string, not under it, AOS_HOME unset) comes back as it was."""
    h = _home()
    if h and isinstance(path, str) and os.path.normpath(path) == path and path.startswith(h.rstrip('/') + '/'):
        return HOME + path[len(h.rstrip('/')) + 1:]
    return path


def home_unfold(s):
    """For reading a kept path from a file: $AOS_HOME/<rest> becomes AOS_HOME's value joined with <rest>; HomeUnset when
    AOS_HOME is not an absolute path. Anything else comes back as it was."""
    if not (isinstance(s, str) and s.startswith(HOME)):
        return s
    h = _home()
    if not h:
        raise HomeUnset(f'"{s}" is kept relative to $AOS_HOME, and AOS_HOME is not set to an absolute path in this env '
                        f'(export AOS_HOME=<the aos install> and start again); nothing was changed')
    return os.path.normpath(os.path.join(h, s[len(HOME):]))
