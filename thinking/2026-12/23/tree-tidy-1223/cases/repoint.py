#!/usr/bin/env python3
# repoint.py: changes the old endpoint paths (eca-kernel, llm-local, llm-proxy) in the `agent llm` line of every agent under a tree to root/llms/...; prints only, unless --do.
"""usage: repoint.py [--do] [--back] [--only eca-kernel|llm-local|llm-proxy] [ROOT]   (default ROOT ~/aos/run/root)
Reads each X/agent/save.json (never writes it); with --do sends `aos req X agent llm set <words>` to those with X/state.
An agent that does not run is listed as "stopped": start it, then run this again. --back: from the new paths to the old."""
import json, os, subprocess, sys

args = sys.argv[1:]
do, back = '--do' in args, '--back' in args
only = args[args.index('--only') + 1] if '--only' in args else None
rest = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] != '--only')]
root = os.path.abspath(rest[0] if rest else os.path.expanduser('~/aos/run/root'))
P = os.path.join(root, 'kernel', 'procs')
NEW = {'eca-kernel': 'eca-kernel', 'llm-local': 'api-local', 'llm-proxy': 'api-proxy'}
pairs = [(f'{P}/{a}', f'{P}/llms/kernel/procs/{b}') for a, b in NEW.items() if only in (None, a)]
if back:
    pairs = [(b, a) for a, b in pairs]
home = os.environ.get('AOS_HOME') or os.path.expanduser('~/aos/home')
env = {k: v for k, v in os.environ.items() if not k.startswith('AOS_')}
env['AOS_HOME'] = home


def swap(w):
    """An argument that is the old path, or a path below it, with the new one; else as it is."""
    for a, b in pairs:
        if w == a or w.startswith(a + '/'):
            return b + w[len(a):]
    return w


def agents(x):
    """Every folder with agent/save.json at or below x, the kernels' procs only; links are not followed."""
    if os.path.isfile(os.path.join(x, 'agent', 'save.json')):
        yield x
    d = os.path.join(x, 'kernel', 'procs')
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else ():
        if not os.path.islink(os.path.join(d, n)):
            yield from agents(os.path.join(d, n))


bad = 0
for x in agents(root):
    with open(os.path.join(x, 'agent', 'save.json')) as fh:
        old = json.load(fh).get('llm') or []
    new = [swap(w) for w in old]
    if new == old:
        continue
    name = x[len(P) + 1:].replace('/kernel/procs/', '/')
    what = ', '.join(w[len(P) + 1:] for w, o in zip(new, old) if w != o)
    if not os.path.exists(os.path.join(x, 'state')):
        print(f'stopped  {name} -> {what}')
        continue
    if not do:
        print(f'would    {name} -> {what}')
        continue
    r = subprocess.run([os.path.join(home, 'bin', 'aos'), 'req', x, 'agent', 'llm', 'set'] + new, env=env, text=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    bad += r.returncode != 0
    print(f'{"set" if r.returncode == 0 else "FAILED"}  {name} -> {what} {r.stdout.strip()[:200]}')
sys.exit(1 if bad else 0)
