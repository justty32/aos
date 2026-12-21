"""minimal: one kernel and one eca-claude (Claude Code) working in one folder."""
from aos_blueprint import blueprint, proc, var

WORK = var('work')                  # the work folder (must be there): aos-blueprint … --var work=<folder>

blueprint({
    'work': proc('$AOS_HOME/src/kernel', procs={
        'main': proc('$AOS_HOME/src/eca-claude', cwd=WORK),
    }),
})
