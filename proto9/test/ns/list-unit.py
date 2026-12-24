#!/usr/bin/env python3
"""list-unit: checks without a box for ns/list.sh: merge does not depend on the file order, and a failed probe is asked again."""
import itertools, os, random, sys

sys.path.insert(0, os.path.join(sys.argv[1], 'lib', 'base'))
import aos_path      # noqa: E402,F401  (puts the home's module folders on sys.path)
import aos_sdrun      # noqa: E402
import nsbwrap      # noqa: E402
import nslist      # noqa: E402

W = sys.argv[2]


def say(name, good, why=''):
    print(('PASS ' if good else 'FAIL ') + name + ('' if good or not why else f'  [{str(why)[:300]}]'))


def meaning(m):
    """A merged list without the order of its arrays."""
    return {k: meaning(v) if isinstance(v, dict) else sorted(v) if isinstance(v, list) else v for k, v in m.items()}


def shell_key():
    """"shell": what check takes and refuses, and how two lists merge (it is kept in the record)."""
    def why(v):
        try:
            nslist.check('/l', {'shell': v})
        except nslist.NsError as e:
            return str(e)
        return ''
    try:
        got = nslist.check('/l', {'shell': {'net': 'on', 'sock': ['/no/such//x.sock', 'home/a']}})
    except nslist.NsError as e:
        got = str(e)
    say('shell-key-taken', got == {'shell': {'net': 'on', 'sock': ['/no/such/x.sock', 'home/a']}}, got)
    bad = {'"shell" is a JSON object': [], '"shell"."net": one of': {'net': 'yes'}, 'is not a key of shell': {'socks': []},
           '"shell"."sock": a JSON array': {'sock': '/x'}, 'not an absolute path': {'sock': ['x']}, 'has ".." in it': {'sock': ['/a/../b']}}
    wrong = [(w, why(v)) for w, v in bad.items() if w not in why(v)]
    say('shell-key-refused', not wrong, wrong)
    a, b = {'shell': {'net': 'on', 'sock': ['/a']}}, {'shell': {'sock': ['/b', '/a']}}
    for name, lists, want in (('adds-up', [a, b], {'net': 'on', 'sock': ['/a', '/b']}),
                              ('off-wins', [a, {'shell': {'net': 'off'}}], {'net': 'off', 'sock': ['/a']}),
                              ('no-more-than-its-agent', [a, {'net': 'off'}], {'net': 'off', 'sock': ['/a']})):
        got = [nslist.merge([(str(i), d) for i, d in enumerate(ls)])[0].get('shell') for ls in (lists, lists[::-1])]
        say('shell-merge-' + name, all(g and meaning(g) == meaning(want) for g in got), got)


def merge_order():
    paths = ['/a', '/a/b', '/a/b/c', '/a/b/c/d', '/a/e', '/f', '/f/g']
    rnd = random.Random(1224)
    bad = None
    for _ in range(600):
        lists = []
        for i in range(rnd.randint(2, 4)):
            if rnd.random() < 0.15:
                lists.append((f'{i}', rnd.choice([{}, {'mem': '1G'}, {'cpu': 2}])))
                continue
            fs = {k: rnd.sample(paths, rnd.randint(0, 2)) for k in ('ro', 'rw', 'hide')}
            if rnd.random() < 0.5:
                fs['rest'] = rnd.choice(nslist.RESTS)
            lists.append((f'{i}', {'fs': fs}))
        got = [meaning(nslist.merge([(lp, d) for lp, d in p])[0]) for p in itertools.permutations(lists)]
        if any(g != got[0] for g in got):
            bad = lists
            break
    say('unit-merge-independent-of-file-order', bad is None, bad)
    m = nslist.merge([('1', {}), ('2', {'mem': '1G'})])[0]
    say('unit-merge-empty-list-beside-limits-stays-shut-in', m.get('fs') == {'rest': 'open'}, m)
    m = nslist.merge([('1', {'mem': '1G'})])[0]
    say('unit-merge-limits-alone-get-no-fs', 'fs' not in m, m)


def ipc():
    hidden, bare, opened = {'fs': {'rest': 'hidden'}}, {'fs': {}}, {'fs': {'rest': 'open'}}
    for name, lists, want in (('hidden-default-own', [hidden], True), ('fs-alone-default-own', [bare], True), ('open-default-shared', [opened], False),
                              ('no-fs-default-shared', [{'net': 'off'}], False), ('hidden-shared', [dict(hidden, ipc='shared')], False),
                              ('another-file-cannot-open', [hidden, {'ipc': 'shared'}], True), ('another-file-cannot-open-2', [{'ipc': 'shared'}, bare], True),
                              ('own-wins', [dict(opened, ipc='shared'), {'ipc': 'own'}], True), ('shared-beside-limits', [dict(hidden, ipc='shared'), {'mem': '1G'}], False)):
        m = nslist.merge([(str(i), d) for i, d in enumerate(lists)])[0]
        say('unit-ipc-' + name, nsbwrap.own_ipc(m) is want, m)


def fake(name, body):
    """A program of that name, first on PATH: it fails until W/<name>.works is there."""
    d = os.path.join(W, 'fakebin')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), 'w') as f:
        f.write(f'#!/bin/sh\necho x >> "{W}/{name}.calls"\n[ -e "{W}/{name}.works" ] || exit 1\n{body}\n')
    os.chmod(os.path.join(d, name), 0o755)
    os.environ['PATH'] = d + ':' + os.environ['PATH']


def calls(name):
    try:
        with open(f'{W}/{name}.calls') as f:
            return len(f.readlines())
    except OSError:
        return 0


def probes():
    fake('systemd-run', 'echo "systemd 255"')
    fake('bwrap', 'exit 0')
    sd = os.path.join(W, 'fakebin', 'systemd-run')
    for label, ask, prog in (('cgroup', lambda: nsbwrap._cgroup_why({'mem': '1G'}), 'systemd-run'),
                             ('bwrap', lambda: nsbwrap._bwrap_why(False, False), 'bwrap'),
                             ('systemd-version', lambda: '' if aos_sdrun.no_expand(sd) else 'no answer', 'systemd-run')):
        for f in (f'{W}/{prog}.works', f'{W}/{prog}.calls'):
            if os.path.exists(f):
                os.unlink(f)
        if label == 'systemd-version':
            aos_sdrun._asked.clear()
        else:      # no_expand has its own memory; the scope probe calls it too
            aos_sdrun._asked.clear()
        first = ask()
        open(f'{W}/{prog}.works', 'w').close()
        second = ask()
        say(f'unit-{label}-failure-asked-again', bool(first) and not second, (first, second))
        n = calls(prog)
        third = ask()
        say(f'unit-{label}-success-asked-once', not third and calls(prog) == n, (third, n, calls(prog)))


merge_order()
shell_key()
ipc()
probes()
