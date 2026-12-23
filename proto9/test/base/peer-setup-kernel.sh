#!/usr/bin/env bash
# peer-setup-kernel.sh: check the port's llm words, eca kernel, --under/--name and reruns (kernel requests faked) without a kernel or network.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init peer-setup-kernel "$1" "$2"
mkdir -p "$W"

check() {
  AOS_HOME="$H" python3 -B - "$HERE/../../tool/peer/peer-setup" "$1" "$W" <<'P'
import contextlib
import importlib.util
import io
import os
import shutil
from importlib.machinery import SourceFileLoader
from pathlib import Path
import sys

path, case, work = sys.argv[1:]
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
elif case in ('under-default', 'under-given', 'under-reject'):
    argv = ['other', '--self', 'here', '--root', '/run/root', '--ports', '/ports', '--repo', '/hub']
    if case == 'under-default':
        o = setup.options(argv)
        assert (o['under'], o['name'], o['node']) == ('/run/root', 'peer-other', '/run/root/kernel/procs/peer-other'), o
    elif case == 'under-given':
        under = '/run/root/kernel/procs/peer'
        o = setup.options(argv + ['--under', under, '--name', 'comp-duet'])
        assert (o['root'], o['under'], o['name'], o['node']) == ('/run/root', under, 'comp-duet', under + '/kernel/procs/comp-duet'), o
    else:
        bad = [('--under', v, '--under must be an absolute path') for v in ('', 'kernel/procs/peer', '/run/root/')]
        bad += [('--under', v, '--under must be --root or') for v in ('/run/other', '/run/root/peer', '/run/root/kernel/procs')]
        bad += [('--name', v, '--name (default peer-<machine>)') for v in ('', '.', '..', '-x', 'a/b', 'a b', 'agent', 'x' * 65)]
        for flag, value, why in bad:
            try:
                setup.options(argv + [flag, value])
            except ValueError as exc:
                assert why in str(exc), (flag, value, exc)
            else:
                raise AssertionError(f'{flag} {value!r} accepted')
elif case in ('run-first', 'run-again', 'run-without', 'run-under-down'):
    base = os.path.join(work, case)
    shutil.rmtree(base, ignore_errors=True)
    root, ports = os.path.join(base, 'root'), os.path.join(base, 'ports')
    under = root + '/kernel/procs/peer'
    node = under + '/kernel/procs/comp-duet'
    os.makedirs(under)
    calls, kernels, down = [], {}, set()

    def fake(_home, words, data=b''):
        calls.append(words)
        assert words[0] == 'req', words
        at, what = words[1], words[2:]
        if what == ['state']:
            return (1, 'no answer') if at in down else (0, 'running')
        if what == ['kernel', 'ls', '-l']:
            return 0, '\n'.join('\t'.join(row) for row in kernels.get(at, {}).values())
        if what[:2] == ['kernel', 'exec']:
            name = what[what.index('--name') + 1]
            os.makedirs(f'{at}/kernel/procs/{name}')
            kernels.setdefault(at, {})[name] = (name, 'running', what[-1])
            return 0, ''
        if what == ['agent', 'llm']:
            return 0, setup.llm_line(head)
        if what == ['agent', 'timer', 'ls']:
            return 0, ''
        assert what[:3] in (['agent', 'llm', 'set'], ['agent', 'system', 'set'], ['agent', 'timer', 'add']), words
        return 0, ''

    setup.aos = fake
    plain_argv = ['other', '--self', 'here', '--root', root, '--ports', ports, '--repo', '/hub']
    given = plain_argv + ['--under', under, '--name', 'comp-duet']

    def run(argv):
        del calls[:]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = setup.main(argv)
        return rc, out.getvalue()

    def execs():
        return [c for c in calls if c[2:4] == ['kernel', 'exec']]

    if case == 'run-under-down':
        down.add(under)
        rc, out = run(given)
        assert rc == 1 and f'{under} does not answer' in out, (rc, out)
        assert not execs() and not os.path.exists(ports), (calls, out)
    else:
        rc, out = run(given)
        assert rc == 0, (rc, out)
        assert [(c[1], c[c.index('--name') + 1]) for c in execs()] == [(under, 'comp-duet')], calls
        assert os.readlink(ports + '/other') == node
        assert setup.peeraddr.rel_of(root, node) == 'peer/comp-duet'
        assert setup.peerfile.read_json(node + '/peer/conf.json', {})['root'] == root
        if case == 'run-again':
            rc, out = run(given)
            assert rc == 0 and not execs(), (rc, out, calls)
        elif case == 'run-without':
            rc, out = run(plain_argv)
            assert rc == 1 and not execs(), (rc, out, calls)
            assert not os.path.lexists(root + '/kernel/procs/peer-other'), out
            assert f'--under {under} --name comp-duet' in out and 'nothing changed' in out, out
            assert os.readlink(ports + '/other') == node
else:
    raise AssertionError(f'unknown case: {case}')
P
}

for case in no-kernel kernel-order permission-wall read-line reject-relative under-default under-given under-reject \
    run-first run-again run-without run-under-down; do
  t "$case" 0 '' '' check "$case"
done
finish
