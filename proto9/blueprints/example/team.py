"""team: one work folder, one team: an eca as the window (carrying kernel), two fsm helpers, one from a src() of its own; one has a goal, one gets a letter from the window."""
from aos_blueprint import blueprint, proc, ref, src, var

WORK = var('work')                  # the work folder (must be there): aos-blueprint … --var work=<folder>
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
        # goal=: 'agent goal set' once, when build starts it (fsm-text carries the goal extension)
        'chore': proc(clerk, cwd=WORK, env=['AOS_LLM_KERNEL'], goal='Keep NOTES.md of this repo up to date.'),
        # mail=: one letter, sent by main (its report goes back to main); sent once, when build starts notes
        'notes': proc(H + '/src/fsm-text', cwd=WORK, env=['AOS_LLM_KERNEL'],
                      mail=[{'from': ref('work/main'), 'title': 'Hello', 'text': 'Read the README and say what this repo is for.'}]),
    }),
})
