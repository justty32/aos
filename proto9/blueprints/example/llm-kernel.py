"""llm-kernel: an llm kernel first, then fsm-text and fsm-image that call it (AOS_LLM_KERNEL points at its root)."""
from aos_blueprint import blueprint, proc, ref

WORK = '/home/you/repo/x'           # what differs on each machine: up here
H = '$AOS_HOME'

blueprint({
    # The shipped src/llm has only the fake model; for a real one make your own (proto9/install/README.md).
    'llm': proc(H + '/src/llm'),
    'text': proc(H + '/src/fsm-text', cwd=WORK, env_set={'AOS_LLM_KERNEL': ref('llm')}),
    'image': proc(H + '/src/fsm-image', cwd=WORK, env_set={'AOS_LLM_KERNEL': ref('llm')}),
})
