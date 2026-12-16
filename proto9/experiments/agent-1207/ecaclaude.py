# ecaclaude.py: the claude extension of an eca (aos-spec/agent/eca/claude): its level's list, the settings of each CLI start.
# An eca carries claude when its eca-level register (X/eca/meta.json) lists it; the claude level has its own list
# (X eca claude ext ls|add|rm; items memory, compact), registered in X/eca/claude/meta.json, read from
# S/eca/claude/meta.json on its first start ("Items at the claude level" in main). Each start of the CLI (a round off
# screen: eca-llm with ecaclaudellm.py; the screen: ecaa2a.write_settings) gets one settings file of this agent written
# from S and X ("aos declares, the CLI does"): auto memory off, or on in X/eca/claude/memory/ with the memory item
# (memory.md); the inbox refused off screen and in a screen without eca-a2a ("The inbox is only for eca-a2a" in keep.md);
# teammates in-process (keep.md details); S/eca/claude/hooks.json merged after eca's own hooks (hook.md; unreadable:
# Blocked, the CLI is not started); the skills of S/eca/claude/skills/ as the plugin X/eca/claude/plugin/ (skills.md);
# and ecaclaudehook.py on SessionStart, Stop, StopFailure, PostCompact (the three events, hook.md). Nothing of the user's
# own settings is written ("The user's own settings are left alone").
import json
import os
import shlex
import shutil
import subprocess
import time

import extdom as D
from aosargs import UsageError

HERE = os.path.dirname(os.path.realpath(__file__))
HOOK = os.path.join(HERE, 'ecaclaudehook.py')
AOS = os.path.join(HERE, '..', 'aos', 'aos')
if not os.access(AOS, os.X_OK):
    AOS = os.path.join(HERE, '..', '..', 'aos', 'aos')
AOS = os.path.normpath(AOS)
NAME = 'claude'
KNOWN = ('memory', 'compact')      # "Items at the claude level" in main
LEVEL = 'eca claude'
HOOK_EVENTS = ('SessionStart', 'Stop', 'StopFailure', 'PostCompact')    # hook.md details: the three events
PLUGIN = 'plugin'                  # X/eca/claude/plugin/: the skills handed over (skills.md details: --plugin-dir's shape)
PLUGIN_NAME = 'aos'                # a skill <name> is "aos:<name>" in the CLI (seen 12-16 with 2.1.348)
PLUGIN_ENV = 'CLAUDE_CODE_PLUGIN_DIRS'     # the settings' env takes it like --plugin-dir (seen 12-16 with 2.1.348)
EMIT_S = 10
_src = {}


class Blocked(UsageError):
    """The CLI must not be started (hook.md "The CLI's own tools are blocked with the CLI's hooks": hooks.json unreadable)."""


def cdir(root):
    d = os.path.join(root, 'eca', NAME)
    os.makedirs(d, exist_ok=True)
    return d


def path(root, name):
    return os.path.join(cdir(root), name)


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def warn(root, who, msg):
    """One English warning line in X/log ("Say so when it cannot be done" in main); only into a log that is there."""
    import aoslog
    aoslog.append_log(root, f'{now()} {who}: warning: {msg}\n')


def read_json(p, default=None):
    try:
        with open(p, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def write_json(p, doc):
    tmp = os.path.join(os.path.dirname(p), '.' + os.path.basename(p) + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    os.replace(tmp, p)


def drop(p):
    try:
        os.remove(p)
    except OSError:
        pass


def emit(root, name, data):
    """aos req X agent emit <name> with the event JSON (hook.md: only notify; one that cannot be emitted is dropped)."""
    try:
        subprocess.run([AOS, 'req', root, 'agent', 'emit', name], input=json.dumps(data, ensure_ascii=False).encode(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=EMIT_S)
    except (OSError, subprocess.SubprocessError):
        pass


def carried(root):
    """Does the eca carry claude ("Who can add claude" in main): its eca-level register X/eca/meta.json lists it."""
    if not root:
        return False
    doc, _ = D.read_meta(D.meta_path(root, 'eca'))
    return isinstance(doc, dict) and NAME in D.carried(doc)


def source_of(root):
    """S, the agent's source folder (X src), asked once a process."""
    if root not in _src:
        try:
            p = subprocess.run([AOS, 'req', root, 'src'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=EMIT_S)
            s = p.stdout.decode('utf-8', 'replace').strip() if p.returncode == 0 else ''
        except (OSError, subprocess.SubprocessError):
            s = ''
        _src[root] = s if s.startswith('/') and os.path.isdir(s) else ''
    return _src[root]


def level(root, S=None):
    """The claude level's list -> (names, register doc or None when it cannot be written, its path, warnings). The register
    X/eca/claude/meta.json when it has one; else (its first start) S/eca/claude/meta.json's, registered now."""
    p = path(root, 'meta.json')
    doc, bad = D.read_meta(p)
    if doc is not None and any(k in doc for k in D.KEYS):
        names, ws = D.carried(doc), []
    else:
        S = S or source_of(root)
        names, ws = D.read_ext(os.path.join(S, 'eca', NAME), NAME) if S else ([], [])
        if not bad:          # not there, or another writer's keys only: registered now (only once S was found)
            doc = dict(doc or {}, **D.first_doc([n for n in names if n in KNOWN]))
            if S:
                D.write_meta(p, doc)
    return [n for n in names if n in KNOWN], (None if bad else doc), p, bad + ws + D.unknown(KNOWN, NAME, names)


def items(root, S=None):
    return level(root, S)[0] if root else []


def ext_call(root, S, argv, out):
    """X eca claude ext ls | add <name> | rm <name> ("Items at the claude level" in main): counts from the next start of
    the CLI, so taking one on or off is only registering it. Not carried: exit 2, nothing done."""
    if not carried(root):
        out.write('error: eca claude: this eca does not carry claude ("X eca ext ls" has no claude; "X eca ext add claude" '
                  'takes it on); nothing done\n')
        return 2
    names, doc, p, ws = level(root, S)
    for w in ws:
        warn(root, 'eca claude', w)
    lst = D.ExtList(LEVEL, KNOWN, lambda: names, meta=(p, doc) if doc is not None else None)
    return lst.call(argv, out)


def source_hooks(S):
    """S/eca/claude/hooks.json: the "hooks" part of a Claude Code settings file; none: {}; unreadable: Blocked."""
    p = os.path.join(S, 'eca', NAME, 'hooks.json') if S else ''
    if not p or not os.path.lexists(p):
        return {}
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError) as e:
        raise Blocked(f'{p}: cannot read it as JSON ({e}); the CLI was not started (its hooks could not be attached)')
    if not isinstance(d, dict) or not all(isinstance(v, list) for v in d.values()):
        raise Blocked(f'{p}: not a JSON object of event -> list of hook groups; the CLI was not started (its hooks could '
                      'not be attached)')
    return d


def plugin(root, S, who):
    """skills.md: S/eca/claude/skills/<name>/ copied into the plugin X/eca/claude/plugin/ for this start. -> its path, or
    '' (no skills: not an error; a copy that fails: one warning line, no skills this start)."""
    src, dst = os.path.join(S, 'eca', NAME, 'skills') if S else '', path(root, PLUGIN)
    try:
        shutil.rmtree(dst, ignore_errors=True)
        if not src or not os.path.isdir(src):
            return ''
        os.makedirs(os.path.join(dst, '.claude-plugin'))
        write_json(os.path.join(dst, '.claude-plugin', 'plugin.json'),
                   {'name': PLUGIN_NAME, 'description': 'the skills of this aos agent (written at each start; do not edit)'})
        shutil.copytree(src, os.path.join(dst, 'skills'))
    except OSError as e:
        warn(root, who, f'the skills in {src} were not handed to the CLI ({e.strerror or e})')
        shutil.rmtree(dst, ignore_errors=True)
        return ''
    return dst


def own_settings(flags):
    """main details: the llm line carries its own settings file (--settings)."""
    return any(f == '--settings' or f.startswith('--settings=') for f in flags)


def merge(root, doc, a2a, offscreen, who):
    """Fill a settings doc of this agent (eca's own hooks already in doc["hooks"]) for one start of the CLI. Raises
    Blocked when S/eca/claude/hooks.json cannot be read."""
    S = source_of(root)
    extra = source_hooks(S)
    its = items(root, S)
    if 'memory' in its:      # memory.md "The memory item"
        mem = path(root, 'memory')
        os.makedirs(mem, exist_ok=True)
        doc.update(autoMemoryEnabled=True, autoMemoryDirectory=mem)
    else:                    # memory.md "Auto memory is off by default"
        doc['autoMemoryEnabled'] = False
    if offscreen or not a2a:
        doc['crossSessionInbound'] = 'refuse'
    doc['teammateMode'] = 'in-process'
    hooks = doc.setdefault('hooks', {})
    cmd = shlex.quote(HOOK) + ' ' + shlex.quote(root) + (' a2a' if a2a and not offscreen else '')
    for ev in HOOK_EVENTS:      # off the CLI's path (setsid -f): Claude Code -p ends, and ends a hook still running, right
        # after StopFailure (seen 12-16 with 2.1.348); PostCompact's summary is read as soon as the CLI ends: waited for
        c = cmd if ev == 'PostCompact' else f'setsid -f {cmd} >/dev/null 2>&1'
        hooks.setdefault(ev, []).append({'hooks': [{'type': 'command', 'command': c}]})
    for ev, groups in extra.items():
        hooks.setdefault(ev, []).extend(groups)
    plug = plugin(root, S, who)
    if plug and os.environ.get(PLUGIN_ENV):
        warn(root, who, f'{PLUGIN_ENV} is set in the environment already; the skills of S/eca/claude/skills were not '
                        'handed to the CLI')
    elif plug:
        doc['env'] = dict(doc.get('env') or {}, **{PLUGIN_ENV: plug})
    return doc


def screen_merge(root, doc, a2a):
    """ecaa2a: the settings of a screen (doc as eca-a2a wrote it), with claude's when the eca carries it. A lost
    conversation is seen to before this (agenteca.screen_make: ecaclaudellm.screen_session)."""
    if not carried(root):
        return doc
    return merge(root, doc, a2a, False, 'eca open')
