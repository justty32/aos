"""minimal: one kernel and one eca-claude (Claude Code) working in one folder."""
from aos_blueprint import blueprint, proc

WORK = '/home/you/repo/x'           # what differs on each machine: the work folder (must be there)

blueprint({
    'work': proc('$AOS_HOME/src/kernel', procs={
        'main': proc('$AOS_HOME/src/eca-claude', cwd=WORK),
    }),
})
