#!/usr/bin/env bash
# p-llm-setup.sh checks llm-setup's option rules, reruns, --source and starting a second X or not (kernel requests faked), without a kernel or network.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-setup "$1" "$2"
mkdir -p "$W"

check() {
  python3 -B - "$HERE/../../tool/llm/llm-setup" "$1" "$W" <<'P'
import contextlib
import importlib.util
import io
import json
import os
import shutil
from importlib.machinery import SourceFileLoader
import sys

path, case, work = sys.argv[1:]
loader = SourceFileLoader('llm_setup', path)
spec = importlib.util.spec_from_loader(loader.name, loader)
setup = importlib.util.module_from_spec(spec)
loader.exec_module(setup)

base = os.path.join(os.path.realpath(work), case)
shutil.rmtree(base, ignore_errors=True)
home, root, repo = (os.path.join(base, x) for x in ('home', 'root', 'repo'))
conf = os.path.join(repo, 'list.json')
for d in (home + '/bin', home + '/src/eca-claude', root, repo):
    os.makedirs(d)
for p, text in ((home + '/bin/aos', ''), (conf, '{}')):
    with open(p, 'w') as f:
        f.write(text)
os.environ['AOS_HOME'] = home

calls, kernels, exts = [], {}, {}


def proc(at, name, state='running', ext=('agent', 'eca'), source=home + '/src/eca-claude'):
    node = f'{at}/kernel/procs/{name}'
    os.makedirs(node, exist_ok=True)
    kernels.setdefault(at, {})[name] = (name, state, source)
    exts[node] = list(ext)
    return node


def fake(_home, words, data=b''):
    calls.append(words)
    assert words[0] == 'req', words
    at, what = words[1], words[2:]
    if what == ['state']:
        return 0, 'running'
    if what == ['kernel', 'ls', '-l']:
        return 0, '\n'.join('\t'.join(row) for row in kernels.get(at, {}).values())
    if what[:2] == ['kernel', 'exec']:
        proc(at, what[what.index('--name') + 1], source=what[-1])
        return 0, ''
    if what == ['ext', 'ls']:
        return 0, '\n'.join(exts[at])
    if what == ['ext', 'add', 'llm']:
        exts[at].append('llm')
        return 0, ''
    assert what in (['llm', 'models'], ['llm', 'presets']), words
    return 0, 'm\tx'


setup.aos = fake


def run(argv):
    del calls[:]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = setup.main(argv)
    return rc, out.getvalue()


def execs():
    return [c for c in calls if c[2:4] == ['kernel', 'exec']]


plain = ['--root', root, '--repo', repo, '--conf', conf]
llms = root + '/kernel/procs/llms'


def first(under):
    os.makedirs(under, exist_ok=True)
    rc, out = run(plain + ['--under', under, '--name', 'api-proxy'])
    assert rc == 0, (rc, out)
    assert [(c[1], c[c.index('--name') + 1]) for c in execs()] == [(under, 'api-proxy')], calls
    assert os.readlink(under + '/kernel/procs/api-proxy/llm/conf.json') == conf


def refused(argv, under):
    rc, out = run(argv)
    assert rc == 2 and not execs(), (rc, out, calls)
    assert f'--under {under} --name api-proxy' in out and 'kernel start' not in out, out


if case == 'first':
    first(llms)
elif case == 'again':
    first(llms)
    rc, out = run(plain + ['--under', llms, '--name', 'api-proxy'])
    assert rc == 0 and not execs() and 'there already' in out, (rc, out, calls)
elif case == 'without':
    first(llms)
    refused(plain, llms)
    assert not os.path.lexists(root + '/kernel/procs/llm-proxy'), 'made'
elif case == 'linked-folder':
    first(llms)
    os.symlink(repo, base + '/via')
    refused(plain[:-1] + [base + '/via/list.json'], llms)
elif case == 'deep':
    deep = root + '/kernel/procs/a/kernel/procs/b/kernel/procs/c'
    first(deep)
    refused(plain, deep)
elif case == 'stopped-old':
    old = proc(root, 'llm-proxy', 'stopped')
    new = proc(llms, 'api-proxy')
    for node in (old, new):
        os.makedirs(node + '/llm')
        os.symlink(conf, node + '/llm/conf.json')
    refused(plain, llms)
elif case == 'bad-list':
    with open(conf, 'w') as f:
        f.write('not json')
    rc, out = run(plain)
    assert rc == 1 and not execs() and 'cannot be read as JSON' in out, (rc, out, calls)
elif case == 'not-agent':
    node = proc(root, 'web', ext=('eca',))
    rc, out = run(plain + ['--name', 'web'])
    assert rc == 1 and 'not an agent' in out and not os.path.lexists(node + '/llm'), (rc, out)
    assert not any(c[2:4] == ['ext', 'add'] for c in calls), calls
elif case == 'options':
    bad = [(['--name', 'help'], 'not be "help"'), (['--window', ''], '--window must be an absolute path'),
           (['--name', '--env'], '--name needs a value'), (['--window', '--root'], '--window needs a value')]
    for more, why in bad:
        rc, out = run(plain + more)
        assert rc == 2 and why in out and not calls, (more, rc, out, calls)
elif case == 'window':
    node = proc(root, 'llm-proxy')
    os.makedirs(node + '/llm')
    with open(node + '/llm/window.json', 'w') as f:
        json.dump({'other': 1}, f)
    rc, out = run(plain + ['--window', '/w'])
    assert rc == 0 and not execs(), (rc, out)
    with open(node + '/llm/window.json') as f:
        assert json.load(f) == {'other': 1, 'window': '/w'}
elif case == 'second':
    first(llms)
    other = llms + '/kernel/procs/api-proxy'
    rc, out = run(plain)
    assert rc == 2 and not execs() and 'give --second' in out, (rc, out, calls)
    for again in (False, True):
        rc, out = run(plain + ['--second'])
        assert rc == 0 and len(execs()) == (0 if again else 1), (rc, out, calls)
        said = [line for line in out.splitlines() if '--second:' in line]
        assert len(said) == 1 and other in said[0] and 'its own queue, ledger and limits' in said[0], out
        assert ('nothing new was started (--name gives another name)' in said[0]) == again, out
    assert os.readlink(root + '/kernel/procs/llm-proxy/llm/conf.json') == conf
    assert os.readlink(other + '/llm/conf.json') == conf
elif case == 'source':
    mine, shipped = base + '/mine', home + '/src/mine'
    for d in (mine + '/agent', shipped + '/agent'):
        os.makedirs(d)
    for given, used, name in ((mine, mine, 'a'), ('$AOS_HOME/src/mine', shipped, 'b')):
        rc, out = run(plain + ['--second', '--name', name, '--source', given])
        assert rc == 0 and [c[-1] for c in execs()] == [used], (rc, out, calls)
        assert f'started from {used}, ' in out, out
    rc, out = run(plain + ['--name', 'a', '--source', mine])
    assert rc == 0 and not execs() and f'from {mine})' in out and 'not applied' not in out, (rc, out)
    rc, out = run(plain + ['--name', 'a', '--source', shipped])
    assert rc == 0 and not execs() and f'from {mine}; not {shipped}, --source is used only when it is started: not applied' in out, (rc, out)
    rc, out = run(plain + ['--name', 'a'])
    assert rc == 0 and f'from {mine}; not {home}/src/eca-claude)' in out and 'not applied' not in out, (rc, out)
elif case == 'second-alone':
    node = proc(root, 'llm-proxy')
    rc, out = run(plain + ['--second'])
    said = [line for line in out.splitlines() if '--second:' in line]
    assert rc == 0 and not execs() and len(said) == 1, (rc, out, calls)
    assert f'{node} is there already, so nothing new was started (--name gives another name)' in said[0], out
elif case == 'source-there':
    proc(root, 'llm-proxy')
    gone = base + '/gone'
    rc, out = run(plain + ['--source', gone])
    assert rc == 0 and not execs() and f'not {gone}, --source is used only when it is started: not applied' in out, (rc, out, calls)
elif case == 'source-slashes':
    os.makedirs(base + '/x/agent')
    rc, out = run(plain + ['--source', '$AOS_HOME/' + base + '/x'])      # "$AOS_HOME//...": not the absolute path after it
    assert rc == 2 and 'must be an absolute path' in out and not calls, (rc, out, calls)
elif case == 'bad-new':
    os.makedirs(base + '/noagent')
    with open(base + '/noagent/agent.txt', 'w') as f:
        f.write('')
    bad = [(['--source', base + '/noagent'], 'with an agent/ in it'), (['--source', base + '/gone'], 'with an agent/ in it'),
           (['--source', '$AOS_HOME/src/eca-claude'], 'with an agent/ in it'), (['--source', 'src/eca-claude'], 'must be an absolute path'),
           (['--source', ''], 'must be an absolute path'), (['--source'], '--source needs a value'),
           (['--source', '--second'], '--source needs a value'), (['--name', '--second'], '--name needs a value'),
           (['--second', 'yes'], 'unknown word "yes"')]
    for more, why in bad:
        rc, out = run(plain + more)
        assert rc == 2 and why in out and not calls, (more, rc, out, calls)
    assert not os.path.lexists(root + '/kernel'), 'something was made'
else:
    raise AssertionError(f'unknown case: {case}')
P
}

for case in first again without linked-folder deep stopped-old bad-list not-agent options window second second-alone source source-there source-slashes bad-new; do
  t "$case" 0 '' '' check "$case"
done
finish
