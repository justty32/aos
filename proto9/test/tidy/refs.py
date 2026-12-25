# refs.py: makes refs.sh's made-up tree and outside places, and reads an agent's llm line out of its save.json.
import json
import os
import subprocess
import sys


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        fh.write(text if isinstance(text, str) else json.dumps(text))


def make(t):
    r, out, repo = f'{t}/root', f'{t}/out', f'{t}/repo'
    procs = f'{r}/kernel/procs'
    old, a = f'{procs}/sol', f'{procs}/a'
    for p in ('sol', 'sol2', 'a', 'b'):
        os.makedirs(f'{procs}/{p}')
    os.makedirs(f'{r}/kernel/srv')
    os.symlink('../procs/sol', f'{r}/kernel/srv/role')
    os.symlink(old, f'{procs}/alias')
    put(f'{r}/kernel/registry.json', {
        'a': {'target': f'{t}/src', 'cwd': old + '/work', 'args': ['status', old], 'env': {'MY_PEER': old + '/SEKRIT', 'OTHER': '/SEKRIT'}},
        'sol2': {'target': '/nowhere', 'cwd': None}})
    put(f'{t}/src/agent/llm', f'run {old}\n')
    put(f'{a}/agent/save.json', {
        'llm': ['/bin/true', '--eca-kernel', old, f'Bash({old} status)', f'{procs}/sol2', f'{old}.x', f'/z{old}'],
        'cwd_set': f'{r}/kernel/srv/role', 'history': [{'text': f'see\n{old} and {old}/x'}]})
    put(f'{a}/agent/timer/list.json', {'timers': [{'argv': ['x', old + '/peer']}]})
    put(f'{a}/eca/slot', {'state': 'held', 'kernel': old, 'pid': 999999999, 'start': '1'})
    put(f'{a}/agent/mail/1', f'from {old}\n')
    put(f'{a}/agent/system.md', f'# sys\nwrite to {old}\n')
    put(f'{procs}/b/agent/system.md', f'{procs}/sol2 {old}.x {old}-y /x{old}\n')
    put(f'{out}/note.sh', f'$R/kernel/procs/sol status\n/home/nobody-here/aos/run/kernel/procs/sol\n'
                          f'{procs}/other/kernel/procs/sol\n{procs}/sol2\n{t}/root2/x/kernel/procs/sol2\n{out}/kernel/procs/sol\n')
    put(f'{t}/extra/also.sh', '$R/kernel/procs/sol\n')
    put(f'{out}/policy.json', {'format': 'watch.policy/1', 'procs': {'sol': {}}})
    put(f'{out}/policy.json.state.json', {'procs': {old: 1}})
    put(f'{out}/elsewhere.json', {'format': 'watch.policy/1', 'procs': {'sol': {}}})
    os.symlink(old, f'{out}/port')
    put(f'{repo}/thinking/x.md', f'{old}\n')
    put(f'{repo}/doc.md', f'at {old} now\nIt is {old}.\n')
    put(f'{repo}/untracked.md', f'at {old} now\n')
    for cmd in (['init', '-q'], ['add', 'thinking/x.md', 'doc.md']):
        subprocess.run(['git', '-C', repo] + cmd, check=True)
    put(f'{t}/crontab', f'R={r}\nB=/opt/aos-watch\n# $R/kernel/procs/sol\n* * * * * $B $R {out}/policy.json\n'
                        f'* * * * * $B $R/kernel/procs/a {out}/elsewhere.json\n* * * * * $B $R/kernel/procs/sol x.json\n')
    put(f'{t}/fakebin/crontab', f'#!/bin/sh\ncat {t}/crontab\n')
    os.chmod(f'{t}/fakebin/crontab', 0o755)


if sys.argv[1] == 'make':
    make(sys.argv[2])
elif sys.argv[1] == 'llm':      # the llm words as one JSON line
    with open(f'{sys.argv[2]}/agent/save.json') as fh:
        print(json.dumps(json.load(fh).get('llm')))
