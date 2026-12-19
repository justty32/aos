# aospath.py: the one place that knows where aos's programs and modules are (DIRS, PROGS, prog()); puts the module folders on sys.path; imports nothing of ours.
# It is LIB/base/aospath.py: LIB is proto9/lib in the repo, $AOS_HOME/lib installed, laid out the same in both, its
# folders named as the spec's domains. An entry finds it by going up from its own real path to the folder holding
# base/aospath.py, puts that base/ on sys.path and imports it. Moving a file is changing its row here.
import os, sys

LIB = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

# the folders of modules, bottom up; they go first on sys.path, in this order (a module is found where it is, not
# through a link)
DIRS = ('base', 'base/req', 'base/ext', 'base/cmd', 'base/iface', 'proc', 'proc/hook', 'proc/kernel', 'proc/ns', 'llm',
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
        raise KeyError(f'aospath: no program named {name!r} in PROGS')
    return os.path.join(where(PROGS[name]), name)


def roots():
    """The folders all of aos's programs and modules are in (to bind into a cage): LIB."""
    return [LIB]


_ds = [where(_d) for _d in DIRS]
sys.path[:] = _ds + [_p for _p in sys.path if _p not in _ds]

AOS_DIR = where('base/cmd')
AOS_BIN = prog('aos')
