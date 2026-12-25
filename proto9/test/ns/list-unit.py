#!/usr/bin/env python3
"""list-unit: checks without a box for ns/list.sh: merge does not depend on the file order, and a failed probe is asked again."""
import itertools, os, random, signal, sys, types

sys.path.insert(0, os.path.join(sys.argv[1], 'lib', 'base'))
import aos_path      # noqa: E402,F401  (puts the home's module folders on sys.path)
import aos_sdrun      # noqa: E402
import kernns      # noqa: E402
import nsbwrap      # noqa: E402
import nslist      # noqa: E402

W = sys.argv[2]


def say(name, good, why=''):
    print(('PASS ' if good else 'FAIL ') + name + ('' if good or not why else f'  [{str(why)[:300].encode("ascii", "backslashreplace").decode()}]'))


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


def numbers():
    """cpu and mem: what is taken and refused, without an exception, and the CPUQuota systemd is given."""
    def refused(d):
        try:
            nslist.check('/l', d)
        except nslist.NsError as e:
            return str(e)
        except Exception as e:      # any other one is the fault looked for
            return 'raised ' + type(e).__name__
        return ''
    want = "/l: \"cpu\": a finite number of at least 0.01 (CPUs' worth, e.g. 2 or 0.5)"
    for name, v in (('1e999', float('inf')), ('-1e999', float('-inf')), ('nan', float('nan')), ('zero', 0), ('0.0099', 0.0099), ('0.001', 0.001),
                    ('true', True), ('huge-int', 10 ** 400)):
        got = refused({'cpu': v})
        say('unit-cpu-refused-' + name, got == want, got)
    for v in (0.01, 0.5, 2):
        got = refused({'cpu': v})
        say(f'unit-cpu-taken-{v}', got == '', got)
    got = refused({'mem': '9' * 400 + 'G'})
    say('unit-mem-too-many-digits-refused', got.startswith('/l: "mem": '), got)
    for v, pct in ((0.01, '1'), (0.0125, '1.25'), (0.3333, '33.33'), (0.5, '50'), (0.29, '29'), (1, '100'), (2, '200')):
        got = [w for w in nsbwrap.scope_prefix({'cpu': v}) if w.startswith('CPUQuota=')]
        say(f'unit-cpu-quota-{v}', got == [f'CPUQuota={pct}%'], got)


def read_text():
    """nslist.read: a key written twice, and nesting too deep, are refused."""
    lp = os.path.join(W, 'l.json')

    def why(text):
        with open(lp, 'w') as f:
            f.write(text)
        try:
            nslist.read(lp)
        except nslist.NsError as e:
            return str(e)
        except Exception as e:
            return 'raised ' + type(e).__name__
        return 'taken'
    for name, key, text in (('top', 'net', '{"net":"off","net":"off"}'), ('fs', 'hide', '{"fs":{"hide":["/etc/hostname"],"hide":[]}}'),
                            ('shell', 'net', '{"shell":{"net":"off","net":"on"}}')):
        got = why(text)
        say('unit-read-key-twice-refused-' + name, got == f'{lp}: "{key}" is written twice in one object', got)
    got = why('[' * 400000 + ']' * 400000)
    say('unit-read-too-deep-refused', got == f'{lp}: not JSON that can be read (nested too deep)', got)


def files_and_paths():
    """nslist.read does not wait on a fifo nor read a huge file; a path that is not UTF-8 text is refused in all four keys."""
    class Hung(BaseException):
        pass

    def alarm(*_):
        raise Hung

    def why(ask):
        signal.alarm(5)
        try:
            ask()
        except nslist.NsError as e:
            return str(e)
        except Hung:
            return 'hung'
        except Exception as e:
            return 'raised ' + type(e).__name__
        finally:
            signal.alarm(0)
        return 'taken'
    signal.signal(signal.SIGALRM, alarm)
    fifo, big = os.path.join(W, 'fifo.json'), os.path.join(W, 'big.json')
    if not os.path.exists(fifo):
        os.mkfifo(fifo)
    with open(big, 'w') as f:
        f.write('{' + ' ' * (2 << 20) + '}')
    for name, lp, want in (('fifo', fifo, 'not a regular file'), ('device', '/dev/null', 'not a regular file'),
                           ('too-big', big, 'more than 1048576 bytes')):
        got = why(lambda: nslist.read(lp))
        say('unit-read-refused-' + name, got == f'{lp}: {want}', got)
    bad = '/\ud800'
    for where, d in (('"fs"."ro"', {'fs': {'ro': [bad]}}), ('"fs"."rw"', {'fs': {'rw': [bad]}}),
                     ('"fs"."hide"', {'fs': {'hide': [bad]}}), ('"shell"."sock"', {'shell': {'sock': [bad]}})):
        got = why(lambda: nslist.check('/l', d))
        say('unit-surrogate-refused-' + where.replace('"', ''), got == f'/l: {where}: "/\\ud800": cannot be written in UTF-8', got)
    got = [why(lambda: nslist.check('/l', d)) for d in ({'\ud800': 1}, {'fs': {'\ud800': 1}}, {'shell': {'\ud800': 1}})]
    say('unit-surrogate-key-message-printable', all('\\ud800' in g and '\ud800' not in g for g in got), ascii(got))
    long = '/' + 'a' * 5000
    for k, d in (('hide', {'fs': {'hide': [long]}}), ('ro', {'fs': {'ro': [long]}}), ('sock', {'shell': {'sock': [long]}})):
        got = why(lambda: nslist.check('/l', d))
        say('unit-long-path-refused-' + k, got.endswith(': longer than 4095 bytes'), got[-60:])


def catch_all():
    """kernns.plan: an exception nobody foresaw while a proc's list is worked out is an NsError naming the list file and its type."""
    lp, merge = os.path.join(W, 'empty.json'), nslist.merge
    with open(lp, 'w') as f:
        f.write('{}')

    def boom(lists):
        raise ZeroDivisionError('boom')
    nslist.merge = boom
    try:
        k = types.SimpleNamespace(dir=W, pdir=os.path.join(W, 'procs'))
        kernns.plan(k, '1', {'nsopt': [lp]}, W, ('/bin/true', None), dict)
        got = 'nothing raised'
    except nslist.NsError as e:
        got = str(e)
    except Exception as e:
        got = 'raised ' + type(e).__name__
    finally:
        nslist.merge = merge
    say('unit-plan-unforeseen-is-nserror', got.startswith(lp + ': ') and 'ZeroDivisionError' in got, got)


merge_order()
catch_all()
files_and_paths()
numbers()
read_text()
shell_key()
ipc()
probes()
