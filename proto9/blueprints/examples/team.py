"""team: one work folder, one team: an eca as the window (carrying kernel), two fsm helpers, one from a src() of its own."""
from aos_blueprint import blueprint, proc, src

WORK = '/home/you/repo/x'           # what differs on each machine: up here
H = '$AOS_HOME'

# A source folder of your own, written to <--src>/clerk: fsm-text with another system prompt and the image extension.
clerk = src('clerk', base=H + '/src/fsm-text',
            system='You keep the notes of this repo. Answer mail in one short paragraph.\n',
            ext_add={'agent': ['image']})

blueprint({
    'work': proc(H + '/src/kernel', cwd=WORK, procs={
        # CLAUDE_CONFIG_DIR: the name only; its value comes from the shell running build
        'main': proc(H + '/src/eca-claude', cwd=WORK, env=['CLAUDE_CONFIG_DIR'], ext_add={'.': ['kernel']}),
        # AOS_LLM_KERNEL: the root of a running llm kernel that serves smart-good (see llm-kernel.py)
        'chore': proc(clerk, cwd=WORK, env=['AOS_LLM_KERNEL']),
        'notes': proc(H + '/src/fsm-text', cwd=WORK, env=['AOS_LLM_KERNEL']),
    }),
})
