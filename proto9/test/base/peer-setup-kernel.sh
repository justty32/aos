#!/usr/bin/env bash
# peer-setup-kernel.sh: check the port's llm words and eca kernel option without a kernel or network.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init peer-setup-kernel "$1" "$2"
mkdir -p "$W"

check() {
  AOS_HOME="$H" python3 -B - "$HERE/../../tool/peer/peer-setup" "$1" <<'P'
import importlib.util
import os
from importlib.machinery import SourceFileLoader
from pathlib import Path
import sys

path, case = sys.argv[1:]
loader = SourceFileLoader('peer_setup', path)
spec = importlib.util.spec_from_loader(loader.name, loader)
setup = importlib.util.module_from_spec(spec)
loader.exec_module(setup)

home, addr = os.environ['AOS_HOME'], '/ports/other'
k = '/tmp/r/kernel/procs/eca-kernel'
head = (Path(setup.template(home)) / 'agent' / 'llm').read_text(encoding='utf-8').split()
allowed = ['--allowedTools'] + [f'Bash({home}/bin/aos exec {addr}/peer {verb})' for verb in ('status', 'ls', 'sync', 'go', 'hold', 'hold *')]
plain = setup.llm_words(home, addr)
with_kernel = setup.llm_words(home, addr, k)

if case == 'no-kernel':
    assert plain == head + allowed, plain
    assert not any(w == '--eca-kernel' or w.startswith('--eca-kernel=') for w in plain), plain
elif case == 'kernel-order':
    assert with_kernel == head[:2] + ['--eca-kernel', k] + head[2:] + allowed, with_kernel
elif case == 'permission-wall':
    assert '--dangerously-skip-permissions' not in plain + with_kernel
elif case == 'read-line':
    live = f'eca-llm claude --eca-kernel {k} --fresh --model haiku --strict-mcp-config --tools Bash --allowedTools "Bash(aos exec /ports/other/peer status)"'
    assert setup.kernel_in(setup.line_words(live)) == k
    assert setup.kernel_in(setup.line_words(live.replace(f'--eca-kernel {k}', f'--eca-kernel={k}'))) == k
    assert setup.kernel_in(setup.line_words(live.replace(f'--eca-kernel {k} ', ''))) == ''
    spaced = k + ' with a blank'
    for flag in (['--eca-kernel', spaced], [f'--eca-kernel={spaced}']):
        line = setup.llm_line(head[:2] + flag + head[2:] + allowed)
        assert setup.kernel_in(setup.line_words(line)) == spaced
elif case == 'reject-relative':
    argv = ['other', '--self', 'here', '--root', '/run/root', '--ports', '/ports', '--repo', '/hub']
    try:
        setup.options(argv + ['--eca-kernel', 'kernel/procs/eca-kernel'])
    except ValueError as exc:
        assert '--eca-kernel must be an absolute path' in str(exc), exc
    else:
        raise AssertionError('relative --eca-kernel accepted')
else:
    raise AssertionError(f'unknown case: {case}')
P
}

for case in no-kernel kernel-order permission-wall read-line reject-relative; do
  t "$case" 0 '' '' check "$case"
done
finish
