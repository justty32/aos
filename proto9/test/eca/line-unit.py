"""line-unit.py <home> <dir>: the unit block of harness eca-line: the settings check's table, the own-flag walk, masking, the two conf readers on a folder,
screen_make's own mode reading and the bus address of a screen under a cap (a real tmux on $TMUX_TMPDIR); prints "ok N" or raises."""
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
home, work = sys.argv[1], sys.argv[2]
sys.path.insert(0, home + '/lib/base')
import aos_path  # noqa: E402,F401
import agentecaopen as OP  # noqa: E402
import aos_cgcap  # noqa: E402
import ecaclaudebase as C  # noqa: E402
import ecaclaudemerge as MS  # noqa: E402
import ecaguardrules as GR  # noqa: E402
import ecaopts as O  # noqa: E402
import ecaquiet as Q  # noqa: E402
import ecascreen as S  # noqa: E402

n = 0


def eq(got, want, what):
    global n
    n += 1
    assert got == want, (what, got, want)


def read(doc, blocking=False, root=''):
    """-> '' when the file is taken, else why not."""
    p = os.path.join(work, 'theirs.json')
    with open(p, 'w') as fh:
        fh.write(doc if isinstance(doc, str) else json.dumps(doc))
    try:
        MS.read(p, blocking, root, 'unit')
    except C.Blocked as e:
        return str(e)
    return ''


def hook(**kw):
    return {'hooks': {'Stop': [{'hooks': [dict({'type': 'command', 'command': 'true'}, **kw)]}]}}


GOOD = {'model': 'm', 'language': 'en', 'outputStyle': 's', 'includeCoAuthoredBy': True, 'autoMemoryEnabled': False, 'alwaysThinkingEnabled': True,
        'cleanupPeriodDays': 1, 'disableAllHooks': False, 'env': {'T_A': ''}, 'hooks': {'Other': [{'matcher': '', 'x': 1, 'hooks': []}]},
        'permissions': {'allow': ['bad('], 'deny': [], 'ask': [], 'additionalDirectories': ['/x'], 'defaultMode': 'dontAsk'}}
for blocking in (False, True):
    eq(read(dict(GOOD, env={}), blocking), '', 'good')
    eq(read(hook(timeout=0.5), blocking), '', 'timeout')
    eq(read(dict(hook(timeout=(1 << 53) - 1), cleanupPeriodDays=(1 << 53) - 1), blocking), '', 'the largest')
    for doc, key in [
        ({'model': 5}, 'model'), ({'model': None}, 'model'), ({'model': ''}, 'model'), ({'language': 1}, 'language'), ({'outputStyle': []}, 'outputStyle'),
        ({'autoMemoryEnabled': 'no'}, 'autoMemoryEnabled'), ({'cleanupPeriodDays': 'x'}, 'cleanupPeriodDays'), ({'cleanupPeriodDays': -1}, 'cleanupPeriodDays'),
        ({'cleanupPeriodDays': True}, 'cleanupPeriodDays'), ({'env': {'T_A': 1}}, "env.'T_A'"), ({'env': None}, 'env'),
        ({'permissions': 'all'}, 'permissions'), ({'permissions': {'allow': 'x'}}, 'permissions.allow'), ({'permissions': {'deny': [1]}}, 'permissions.deny'),
        ({'permissions': {'defaultMode': 1}}, 'permissions.defaultMode'), ({'cleanupPeriodDays': 1 << 53}, 'cleanupPeriodDays'), ({'cleanupPeriodDays': 10 ** 400}, 'cleanupPeriodDays'),
        (hook(timeout=10 ** 400), "hooks.'Stop'[0].hooks[0].timeout"), ({'hooks': {'Stop': 1}}, "hooks.'Stop'"),
        ({'hooks': {'Stop': ['x']}}, "hooks.'Stop'[0]"), ({'hooks': {'Stop': [{'matcher': 1, 'hooks': []}]}}, "hooks.'Stop'[0].matcher"),
        ({'hooks': {'Stop': [{}]}}, "hooks.'Stop'[0].hooks"), (hook(command=''), "hooks.'Stop'[0].hooks[0].command"),
        (hook(timeout=-1), "hooks.'Stop'[0].hooks[0].timeout"), (hook(timeout=True), "hooks.'Stop'[0].hooks[0].timeout"),
        (hook(type=1), "hooks.'Stop'[0].hooks[0].type"),
    ]:
        eq(f'its {key} is not ' in read(doc, blocking), True, (doc, read(doc, blocking)))
for doc, name in [({'zzz': 1}, "'zzz'"), ({'permissions': {'zzz': 1}}, "permissions.'zzz'"), (hook(type='prompt'), "type 'prompt'"),
                  (hook(**{'async': 'yes'}), "hooks[0].'async'"), ({'permissions': {'defaultMode': 'auto'}}, "defaultMode 'auto'")]:
    why = read(doc, True)
    eq(name in why and 'aos does not know its type' in why, True, (doc, why))
    eq(read(doc, False), '', doc)
os.makedirs(os.path.join(work, 'x'), exist_ok=True)
log = os.path.join(work, 'x', 'log')
open(log, 'w').close()
eq(read({'zzz\n' * 99: 1}, False, os.path.join(work, 'x')), '', 'long name')
with open(log) as fh:
    said = fh.read()
eq((said.count('\n'), 'not checked by aos' in said, len(said) < 300), (1, True, True), said)
for doc in ('[' * 100000 + ']' * 100000, '{"a": NaN}', '{"a": 1e999}',
            '{"zzz": ' + '[' * 100000 + ']' * 100000 + '}', '{"zzz": ' + '[' * 100 + ']' * 100 + '}'):
    eq('cannot read it as JSON' in read(doc), True, doc[:20])
eq(read('{"zzz": ' + '[' * 99 + ']' * 99 + '}'), '', '100 deep')
eq(MS.under({'a': {'b\n': 1}}, {'a': {'b\n': 2}})[1], ['a.b\n'], 'lost')

line = ['$AOS_HOME/bin/aos-eca-llm', 'claude', '--eca-kernel', '$AOS_KERNEL/x', '--a2a-wait=z', '--env', 'T_A=1', '--env=T_B=2', '--model', 'm', '--env', 'T_C=3']
eq(O.env_of(line), {'T_A': '1', 'T_B': '2'}, 'env_of')
eq(O.env_of(['/bin/x', 'claude', '--env', 'T_A=1']), {}, 'env_of other')
eq(O.shown(line)[-4:], ['--model', 'm', '--env', 'T_C=***'], 'shown')
eq(O.mask_env(['claude', '--x', '--env=K=v', '--env', 'w']), ['claude', '--x', '--env=K=***', '--env', '***'], 'mask_env')
eq(O.mask_env(['--env', '--env', 'K=v']), ['--env', '--env', 'K=***'], 'mask_env twice')
eq(O.mask_env(['--env', 'K', 'v', '--env=', 'K=v', '--env', '--x', 'w']), ['--env', '***', '***', '--env=***', '***', '--env', '***', '***'], 'mask_env no =')
for f in ('--eca-kernel', '--merge-settings', '--a2a-wait'):
    try:
        O.own_opts([f, '--env=K=sekret'], 'claude')
        said = 'taken'
    except ValueError as e:
        said = str(e)
    eq(('sekret' in said, 'wants' in said), (False, True), said)
eq(O.agent_free(['eca-llm', 'claude', '--claude-carried', '--env', '--a2a', '--fresh', '--model', '--cli-compact']),
   ['eca-llm', 'claude', '--env', '--a2a', '--fresh', '--model', '--cli-compact'], 'agent_free')

x = os.path.join(work, 'f')
for d in ('eca/conf.json', 'eca/guard/conf.json'):
    os.makedirs(os.path.join(x, d), exist_ok=True)
for what, call in [('quiet', lambda: Q.read(x, 600)[1][1]), ('rules', lambda: GR.read(x)[1])]:
    first, fds = call(), len(os.listdir('/proc/self/fd'))
    said = {call() for _ in range(50)}
    eq((said, len(os.listdir('/proc/self/fd'))), ({first}, fds), what)
    eq('not a plain file' in first, True, first)


class Fake(OP.OpenMixin):
    """An agent whose open_check passed, then found the guard's mode at block."""
    cv, proc = threading.Condition(), os.path.join(work, 'f')

    def open_check(self, *a):
        return None


OP.effective_system = lambda agent: ''
OP.G.mode = lambda root: 'block'
for kind, flags, a2a, why in [('codex', [], {}, 'no hook before'), ('claude', ['--settings', '/s'], {}, 'own --settings'),
                              ('claude', [], {'env': {'T_A': '1'}}, '--env T_A')]:
    out = io.StringIO()
    rc = Fake().screen_make(kind, flags, a2a, False, 'n', '', out)
    eq((rc, why in out.getvalue(), 'nothing opened' in out.getvalue()), (1, True, True), out.getvalue())

# the screen's start under a cap: a bus address that ends in ";" (a separator of commands to tmux) reaches the pane and what later panes get
bus = 'unix:path=/nowhere-line-unit;'
os.environ[S.BUS] = bus
aos_cgcap.capped = lambda: '/capped'
name, seen = S.screen_name(work), os.path.join(work, 'pane-bus')
rc, said = S.start(work, name, work, [], f"sh -c 'printf %s \"${S.BUS}\" > {seen}.tmp; mv {seen}.tmp {seen}; sleep 30'")
eq(rc, 0, said)
try:
    for _ in range(100):
        if os.path.exists(seen):
            break
        time.sleep(0.05)
    with open(seen) as fh:
        eq(fh.read(), bus, 'pane bus')
    eq(S.tmux(work, 'show-environment', '-g', S.BUS), (0, f'{S.BUS}={bus}\n'), 'later panes bus')
finally:
    S.tmux(work, 'kill-server')

# ecatmp: what is swept from the temp folder, and when not (now is moved on: a file's change time cannot be set back)
import ecatmp as TM  # noqa: E402

d, later = os.path.join(work, 'tmpd'), time.time() + 11 * 86400


def fill():
    os.makedirs(os.path.join(d, 'tree/sub'), exist_ok=True)
    for f in ('a.py', 'tree/sub/b'):
        with open(os.path.join(d, f), 'w') as fh:
            fh.write('x')
    if not os.path.islink(os.path.join(d, 'out')):
        os.symlink(work, os.path.join(d, 'out'))


def left(now=None):
    TM.sweep(d, now)
    return sorted(os.listdir(d))


def with_job(**how):
    p = subprocess.Popen(['sleep', '60'], **how)
    try:
        return left(later)
    finally:
        p.kill()
        p.wait()


fill()
full = ['a.py', 'out', 'tree']
eq(left(), full, 'sweep new')
eq(with_job(env=dict(os.environ, TMPDIR=d)), full, 'sweep: a job with it as TMPDIR')
eq(with_job(cwd=os.path.join(d, 'tree')), full, 'sweep: a job with its cwd in it')
with open(os.path.join(d, 'a.py')) as fh:
    eq(with_job(stdin=fh), full, 'sweep: a job with a file open in it')
sock = socket.socket(socket.AF_UNIX)
here = os.getcwd()
os.chdir(d)      # a short name: the work folder may be deep
sock.bind('s')
os.chdir(here)
fresh = os.path.join(d, 'tree/sub/fresh')
with open(fresh, 'w'):
    pass
os.utime(fresh, (later, later))
eq(left(later), ['s', 'tree'], 'sweep old: a sock and a tree with one new file stay')
os.unlink(fresh)
eq(left(later), ['s'], 'sweep old tree')
eq(os.path.exists(os.path.join(work, 'f')), True, 'sweep follows no link')
sock.close()
eq(len('/tmp/' + S.screen_name('/x' * 500)) <= 30, True, 'a short path for a deep root')
print('ok', n)
