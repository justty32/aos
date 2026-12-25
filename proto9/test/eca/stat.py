# Checks eca readings, continuity, and ledger projection on a scratch kernel.
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

OK, FAIL, USAGE = 0, 1, 2
WAIT = 5  # seconds to wait for a kernel, scope, or slot
LOAD, SCOPE = 'eca.load/v1', 'eca.scope/v1'
STAMP = r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z'


class ScopeUnavailable(Exception):
    """The user manager could not create a scope."""


def cmd(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=10)


def out(*argv):
    p = cmd(*argv)
    assert p.returncode == OK, p
    return p.stdout


def until(fn):
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        got = fn()
        if got:
            return got
        time.sleep(0.05)
    raise AssertionError('condition not met within 5 s')


def passed(what):
    print('PASS ' + what, flush=True)


def cpu(path):
    rows = (path / 'cpu.stat').read_text(encoding='utf-8').splitlines()
    return int(dict(r.split() for r in rows)['usage_usec'])


@contextmanager
def scope(work):
    from aos_sdrun import no_expand      # main put the home's lib/base on sys.path
    unit = f'aos-ecastat-{os.getpid()}-1.scope'
    marker = work / 'scope-pid'
    marker.unlink(missing_ok=True)
    try:
        sd = shutil.which('systemd-run') or 'systemd-run'
        p = subprocess.Popen([sd, '--user', '--scope', '--quiet', '--collect', *no_expand(sd), f'--unit={unit}', '--',
                              'sh', '-c', 'echo $$ > "$1"; while :; do :; done', 'scope', str(marker)],
                             start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    except FileNotFoundError as exc:
        raise ScopeUnavailable(str(exc)) from exc
    path = None
    try:
        until(lambda: p.poll() is not None or (marker.is_file() and marker.read_text(encoding='utf-8').strip()))
        if p.poll() is not None:
            raise ScopeUnavailable(p.stderr.read().strip() or f'systemd-run exited {p.returncode}')
        pid = int(marker.read_text(encoding='utf-8'))
        rel, = [r[3:] for r in Path(f'/proc/{pid}/cgroup').read_text(encoding='utf-8').splitlines() if r.startswith('0::')]
        path = Path('/sys/fs/cgroup') / rel.lstrip('/')
        assert path.name == unit, path
        yield path
    finally:
        try:
            cmd('systemctl', '--user', 'stop', unit)
        finally:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            p.communicate(timeout=WAIT)
        if path is not None:
            until(lambda: not path.exists())


def dollar_literal(work, spawner):
    """The CLI gets "$" in its arguments as written, also through the scope eca-run puts it in."""
    name = 'spawn-dollar-literal'
    stub = work / 'spawn-stub'
    said = work / 'spawn-stub.argv'
    said.unlink(missing_ok=True)
    # it stays a moment after writing, so its cgroup can still be read
    stub.write_text(f'#!{sys.executable}\nimport json, sys, time\nwith open(sys.argv[0] + ".argv", "w") as f:\n'
                    '    json.dump(sys.argv[1:], f)\ntime.sleep(1)\n', encoding='utf-8')
    stub.chmod(0o755)
    want = ['${HOME}', '$HOME', '$$', 'a$$b']
    unit = f'aos-ecastat-{os.getpid()}-spawn'
    pid, cgroup, _ = spawner.start(str(stub), ['stub', *want], unit)
    done = False
    try:
        until(lambda: os.waitpid(pid, os.WNOHANG)[0])
        done = True
    finally:
        if not done:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        if cgroup is not None:
            cmd('systemctl', '--user', 'stop', unit + '.scope')
    if cgroup is None:
        print(f'SKIP {name}: no scope', flush=True)
        return
    got = json.loads(said.read_text(encoding='utf-8'))
    if got == want:
        passed(name)
    else:
        print(f'FAIL {name}\n  want {want}\n  got  {got}', flush=True)


def project(fn):
    row = dict(sec=1, cpu_sec=0.123, mem_peak=0, cli='pi', how='turn', **{'from': 't'})
    want = {'cpu_usec': 123000, 'mem_peak': 0, 'cli': 'pi', 'how': 'turn', 'from': 't'}
    assert fn(row) == want
    assert fn(dict(row, cpu_sec=None, mem_peak=None)) == dict(want, cpu_usec=None, mem_peak=None)
    bad = (None, {}, dict(row, sec=None), dict(row, cpu_sec=True), dict(row, cpu_sec=-1),
           dict(row, cpu_sec=float('nan')), dict(row, cpu_sec=float('inf')), dict(row, mem_peak=1.5), dict(row, cli=1))
    assert all(fn(r) is None for r in bad)
    passed('ledger projection')


def trial(work, root, kernel, spec, stat, conn):
    costs = spec / 'agent/eca/kernel/costs'
    types = {LOAD: stat.ops(costs / 'load').t, SCOPE: stat.ops(costs / 'scope').t}
    req = ('aos', 'req', kernel, 'eca-kernel')
    ready = lambda: until(lambda: cmd(*req, 'status').returncode == OK)
    queue = lambda: out(*req, 'queue')
    idle = lambda: until(lambda: queue().startswith('running 0 waiting 0;'))
    ready()

    def rows(fmt):
        result = [json.loads(r) for r in out(*req, 'readings', fmt).splitlines()]
        for r in result:
            stat.check(types[fmt], r)
            assert isinstance(r['epoch'], str) and r['epoch'] and re.fullmatch(STAMP, r['at']), r
        assert [r['series'] for r in result] == sorted({r['series'] for r in result}), result
        return result

    def load(n):
        r, = rows(LOAD)
        assert r['series'] == kernel and r['value']['running'] == n, r
        return r

    def sampled(path, frm='t'):
        def match():
            found = rows(SCOPE)
            assert len(found) <= 1, found
            return next((r for r in found if r['series'] == str(path) and r['value']['from'] == frm), None)
        return until(match)

    def take(stack, path=None, cli='pi', frm='t', *flags):
        c = conn(kernel)
        stack.callback(c.close)
        kind, number, detail = c.ask(['take', cli, '--from', frm, *flags])
        assert kind == 'slot', (number, detail)
        if path is not None:
            c.send(f'scope {path}\n')
        return c, number

    for args in ((), ('unknown',), (LOAD, 'extra')):
        p = cmd(*req, 'readings', *args)
        assert p.returncode == USAGE and f'offered: {LOAD} {SCOPE}' in p.stdout and not p.stderr, p
    passed('readings usage errors')
    assert rows(SCOPE) == [] and load(0)['value']['mem'] == 0
    passed('idle readings')
    for folder in (costs / 'scope', costs / 'load', spec / 'cost/time'):
        out(os.environ['DECL_CHECK'], folder, '--spec', folder)
        passed('check-' + folder.name)

    def ledger():
        return b''.join(p.read_bytes() for p in sorted((Path(kernel) / 'eca-kernel/ledger').glob('????-??-??')))

    def queue_shape():
        head, item = queue().splitlines()
        n, state, age, cli, how, frm, mem, use = item.split('\t')
        assert age.isdigit(), item
        return head, n, state, cli, how, frm, mem, use

    before = ledger()
    with ExitStack() as stack:
        _, n = take(stack)
        want = ('running 1 waiting 0; mem -; cpu -', str(n), 'held', 'pi', 'turn', 't', '-', '-')
        assert queue_shape() == want
        assert rows(SCOPE) == [] and load(1)['value']['mem'] is None
        assert queue_shape() == want and ledger() == before
    passed('unmeasured slot and unchanged queue')
    row, = map(json.loads, until(lambda: ledger()[len(before):]).splitlines())
    assert set(row) == {'t', 'from', 'cli', 'how', 'wait', 'sec', 'mem_peak', 'cpu_sec', 'rc', 'measured'}, row
    assert row['measured'] is False and row['sec'] is not None and all(row[k] is None for k in ('rc', 'mem_peak', 'cpu_sec')), row
    passed('unchanged ledger line shape')
    idle()

    with scope(work) as path, ExitStack() as stack:
        take(stack, path)
        sampled(path)
        a0 = cpu(path)
        a = sampled(path)
        a1 = cpu(path)
        time.sleep(0.15)
        b0 = cpu(path)
        b = sampled(path)
        b1 = cpu(path)
        diff = stat.diff(types[SCOPE], a, b)['value']
        assert 0 < diff['cpu_usec'] <= b1 - a0 and b0 - a1 <= diff['cpu_usec'] and 'mem_peak' not in diff, diff
        passed('fresh CPU diff within external counter bounds')
        c, n = take(stack, path, 'codex', 'new', '--again', '--how', 'screen')
        newer = sampled(path, 'new')
        assert (newer['series'], newer['epoch']) == (b['series'], b['epoch']), newer
        assert (newer['value']['cli'], newer['value']['how']) == ('codex', 'screen'), newer
        mem = lambda: int((path / 'memory.current').read_text(encoding='utf-8'))
        low = mem()
        old_load = load(2)
        high = mem()
        assert min(low, high) <= old_load['value']['mem'] <= max(low, high), old_load
        c.close()
        until(lambda: f'{n}\torphan\t' in queue())
        sampled(path, 'new')
        assert load(2)['value']['mem'] is not None
        passed('duplicate scope counted once, also when orphaned')
        for action in ('kill', 'start'):
            out('aos', 'req', root, 'kernel', action, 'eca-kernel')
        ready()
        take(stack, path, 'pi', 't', '--again')
        restarted = sampled(path)
        new_load = load(1)
        assert stat.diff(types[SCOPE], newer, restarted) is not None
        assert old_load['epoch'] != new_load['epoch'] and stat.diff(types[LOAD], old_load, new_load) is None
        passed('kernel restart keeps scope epoch and renews load epoch')
    idle()
    with scope(work) as path, ExitStack() as stack:
        take(stack, path)
        recreated = sampled(path)
        assert recreated['series'] == restarted['series'] and recreated['epoch'] != restarted['epoch'], recreated
        assert stat.diff(types[SCOPE], restarted, recreated) is None
        passed('recreated scope has a new epoch')


def interrupted(signum, frame):
    raise InterruptedError(f'received signal {signum}')


def main(argv):
    home, work = map(Path, argv[:2])
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(home / 'lib/base'))
    import aos_path  # noqa: F401  (adds installed module paths)
    import aos_stat
    import ecakconn
    import ecakspawn
    import ecakstat

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    spec = home / 'spec' if (home / 'spec').is_dir() else home / 'iface'
    try:
        project(ecakstat.project)
        dollar_literal(work, ecakspawn)
        trial(work, *argv[2:], spec, aos_stat, ecakconn.Conn)
    except ScopeUnavailable as exc:
        print('SKIP cgroup cases: ' + ' '.join(str(exc).splitlines()), flush=True)
    except (AssertionError, OSError, ValueError, subprocess.SubprocessError, ecakconn.Unreachable, aos_stat.OpError) as exc:
        print(f'  | {type(exc).__name__}: {exc}', flush=True)
        return FAIL
    return OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
