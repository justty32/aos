"""llm-kernel: an llm kernel first, then fsm-text and fsm-image that call it (AOS_LLM_KERNEL points at its root)."""
from aos_blueprint import blueprint, proc, ref, var

WORK = var('work')                  # the work folder (must be there): aos-blueprint … --var work=<folder>
H = '$AOS_HOME'

blueprint({
    # The shipped src/llm has only the model "fake", so text and image start but every ask fails with: unknown model "smart-good".
    # Put your own llm folder here first (B in proto9/install/docs/02-model.md).
    'llm': proc(H + '/src/llm'),
    'text': proc(H + '/src/fsm-text', cwd=WORK, env_set={'AOS_LLM_KERNEL': ref('llm')}),
    'image': proc(H + '/src/fsm-image', cwd=WORK, env_set={'AOS_LLM_KERNEL': ref('llm')}),
})
