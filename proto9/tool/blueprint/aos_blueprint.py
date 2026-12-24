"""aos_blueprint: the words a blueprint is written in (blueprint, proc, src, ref) and loading one blueprint file.

A blueprint is a Python file that imports this module and calls blueprint() exactly once:

    from aos_blueprint import blueprint, proc, src, ref, var
    blueprint({'work': proc('$AOS_HOME/src/kernel', procs={'main': proc('$AOS_HOME/src/eca-claude', cwd=var('work'))})})

var('work') is the value of --var work=<value> given to aos-blueprint (a str, used as it is); a var read but not given, or
given but never read, is a problem of the blueprint.

Paths are absolute, or start with '$AOS_HOME/' (replaced with the value of AOS_HOME when the lib uses them); no other
'$' word is replaced. Declaration errors raise BlueprintError at the call that is wrong; what only the whole tree
shows (a ref() to a proc not started before, one src() name with two contents) is found by load(). Importing this module does
nothing; calling blueprint() records the tree so that load() can return it.
"""
import json
import os
import re
import runpy
import traceback
import unicodedata
from dataclasses import dataclass, field

HOME_WORD = '$AOS_HOME'
ROOT_LEVEL = '.'      # the level of X itself (X/meta.json); other levels are domain names (X/<domain>/meta.json)
# "exec --name" in aos-spec/proc/kernel/exec: letters, digits, _ - . ; not starting with - or . ; 1 to 64 characters
NAME_RE = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$')
ENV_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')        # "exec --env": the name part
EXT_RE = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9_.-]*$')   # an extension or domain name in a meta.json "ext" list
LEVEL_RE = re.compile(r'^[a-z][a-z0-9_-]*(/[a-z][a-z0-9_-]*)*$')
HOOK_RE = re.compile(r'^[A-Za-z0-9_.-]+/(notify|blockable)/[A-Za-z0-9_][A-Za-z0-9_.-]*$')   # <event>/<kind>/<name>
TOPIC_MAX = 80      # "Letters" in aos-spec/agent/mail: a topic is one line of at most 80 characters
LETTER_KEYS = ('from', 'title', 'text', 'topic')
TIMER_NAME_RE = re.compile(r'^[A-Za-z0-9_-]+$')          # an event id ("Events" in aos-spec/proc/hook)
DUR_RE = re.compile(r'^[1-9][0-9]*[smhd]?$')             # D of "timer add" in aos-spec/agent/timer
TIMER_KEYS = ('run', 'every', 'after', 'at', 'missed', 'timeout', 'stdin')    # "Timers from the source" in the same spec
RESERVED_ENV = ('AOS_PROC_SELF', 'AOS_KERNEL', 'AOS_MT_BUSY', 'AOS_OBJ', 'AOS_OP')   # the kernel refuses these


class BlueprintError(ValueError):
    """A blueprint is written wrong; the message says which call, which value, and what to write instead."""


@dataclass(frozen=True)
class Ref:
    """The root folder of another proc of the same blueprint: proc ids from the top, e.g. ('work', 'llm')."""
    proc_ids: tuple


@dataclass(frozen=True)
class Src:
    """A source folder of your own: <--src>/<name>, made from the folder base with the changes below."""
    name: str
    base: str
    system: object = None          # str: the text of agent/system.md; None: keep the base's
    llm: object = None             # str: the one line of agent/llm; None: keep the base's
    tools_add: dict = field(default_factory=dict)  # tool name -> program path: linked in agent/tools/
    tools_rm: tuple = ()                           # tool names taken out of agent/tools/
    hooks_add: dict = field(default_factory=dict)  # '<event>/<kind>/<name>' -> program path: linked in agent/hooks/
    hooks_rm: tuple = ()                           # '<event>/<kind>/<name>' taken out of agent/hooks/
    ext_add: dict = field(default_factory=dict)    # level -> names added to that level's meta.json "ext"
    ext_rm: dict = field(default_factory=dict)     # level -> names taken out of it
    timers: object = None          # dict name -> timer (a copy): the whole agent/timer/timers.json; None: keep the base's


@dataclass(frozen=True)
class Letter:
    """One letter sent to a proc once it is started: from sender (an absolute path, or a Ref), to the proc."""
    sender: object
    title: str
    text: str = ''
    topic: object = None


@dataclass(frozen=True)
class Proc:
    """One proc: started by 'kernel exec' under the kernel of the level above, then given ext add / ext rm."""
    target: object                 # str path, or Src
    cwd: object = None             # str absolute path, or None: the instance folder
    env: tuple = ()                # names whose values come from the shell running the lib (never written in the file)
    env_set: dict = field(default_factory=dict)    # name -> str or Ref: values written in the blueprint
    ext_add: dict = field(default_factory=dict)    # level -> names: 'X ext add n' ('.'), 'X <level> ext add n'
    ext_rm: dict = field(default_factory=dict)     # level -> names: 'X ext rm n', 'X <level> ext rm n'
    procs: dict = field(default_factory=dict)      # proc id -> Proc, started under this one (it must carry kernel)
    mail: tuple = ()               # Letter: sent to this proc right after it is started (not when it was there)
    goal: object = None            # str: 'agent goal set' on this proc right after it is started; None: no goal
    ns: tuple = ()                 # list files for 'kernel exec --ns', in this order: absolute or '$AOS_HOME/...'
    log: object = None             # str: the file name for 'kernel exec --log', at the top level of the instance; None: no log
    args: tuple = ()               # str: the words 'kernel exec' gets after the target, for its program


@dataclass(frozen=True)
class Blueprint:
    """The whole tree: proc id -> Proc, started under the root kernel, in this order."""
    procs: dict


_recorded = []      # what blueprint() was called with while load() runs a file
_vars = None        # the --var values while load() runs a file (None: no file is loading)
_read = set()       # the var names the file has read


def _fail(call, why):
    raise BlueprintError(f'{call}: {why}')


def _path(call, what, value):
    if not isinstance(value, str) or not value:
        _fail(call, f'{what} must be a non-empty string, got {value!r}')
    if value.startswith('$'):
        if value != HOME_WORD and not value.startswith(HOME_WORD + '/'):
            _fail(call, f'{what} {value!r}: only {HOME_WORD}/ at the start is replaced; write an absolute path')
    elif not value.startswith('/'):
        _fail(call, f'{what} {value!r} is relative; write an absolute path or one starting with {HOME_WORD}/')
    return value


def _names(call, what, value, pattern):
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        _fail(call, f'{what} must be a list of strings, got {value!r}')
    for n in value:
        if not isinstance(n, str) or not pattern.match(n):
            _fail(call, f'{what}: {n!r} is not a valid name')
    if len(set(value)) != len(value):
        _fail(call, f'{what}: a name is given twice in {value!r}')
    return tuple(value)


def _levels(call, what, value):
    if not isinstance(value, dict):
        _fail(call, f"{what} must be a dict level -> list of names, e.g. {{'.': ['kernel'], 'agent': ['image']}}")
    out = {}
    for level, names in value.items():
        if level != ROOT_LEVEL and not (isinstance(level, str) and LEVEL_RE.match(level)):
            _fail(call, f"{what}: level {level!r} is neither '.' nor a domain name such as 'agent'")
        out[level] = _names(call, f'{what}[{level!r}]', names, EXT_RE)
    return out


def _overlap(call, add, rm):
    for level in add:
        both = set(add[level]) & set(rm.get(level, ()))
        if both:
            _fail(call, f'level {level!r}: {sorted(both)} is in both ext_add and ext_rm')


def var(name):
    """-> the value (a str, as given) of --var name=<value>. Only while the blueprint file is loading; a var not given is an error."""
    if _vars is None:
        _fail('var', 'can only be called while a blueprint file is loading (aos-blueprint reads the file)')
    if not isinstance(name, str) or not NAME_RE.match(name):
        _fail('var', f'{name!r} is not a var name (letters, digits, _ - . ; not starting with - or .)')
    if name not in _vars:
        _fail(f'var({name!r})', f'not given; add --var {name}=<value>')
    _read.add(name)
    return _vars[name]


def _line(call, what, value, limit=None):
    """value must be one non-empty line of plain text (no TAB or other control character), at most limit characters."""
    if not isinstance(value, str) or not value.strip() or any(unicodedata.category(c) == 'Cc' for c in value):
        _fail(call, f'{what} must be one non-empty line without TAB or other control characters, got {value!r}')
    if limit and len(value) > limit:
        _fail(call, f'{what} is longer than {limit} characters')
    return value


def _mail(call, mail):
    """-> tuple of Letter. Same rules as "Letters" in aos-spec/agent/mail; the title goes after '--', so '-' may start it."""
    if isinstance(mail, (str, dict)) or not isinstance(mail, (list, tuple)):
        _fail(call, f'mail must be a list of dicts {{from, title, text, topic}}, got {mail!r}')
    out = []
    for i, m in enumerate(mail):
        what = f'mail[{i}]'
        if not isinstance(m, dict) or set(m) - set(LETTER_KEYS) or 'from' not in m or 'title' not in m:
            _fail(call, f'{what} must be a dict with the keys from and title, and text, topic if wanted; got {m!r}')
        sender = m['from']
        if not isinstance(sender, Ref):
            if not isinstance(sender, str) or not sender.startswith('/') or any(unicodedata.category(c) == 'Cc' for c in sender):
                _fail(call, f'{what} from must be an absolute path or a ref(), got {sender!r}')
        title = _line(call, f'{what} title', m['title'])
        text = m.get('text', '')
        if not isinstance(text, str):
            _fail(call, f'{what} text must be a string, got {text!r}')
        topic = m.get('topic')
        if 'topic' in m:
            _line(call, f'{what} topic', topic, TOPIC_MAX)
        out.append(Letter(sender, title, text, topic))
    return tuple(out)


def _timers(call, timers):
    """-> a copy of timers (a dict name -> timer) as 'Timers from the source' in aos-spec/agent/timer takes it, or fails."""
    if not isinstance(timers, dict):
        _fail(call, f'timers must be a dict timer name -> dict, got {timers!r}')
    for name, t in timers.items():
        what = f'timers[{name!r}]'
        if not isinstance(name, str) or not TIMER_NAME_RE.match(name):
            _fail(call, f'{what}: the name may have only letters, digits, _ and -')
        if not isinstance(t, dict) or set(t) - set(TIMER_KEYS):
            _fail(call, f'{what} must be a dict with the keys {", ".join(TIMER_KEYS)}; got {t!r}')
        run = t.get('run')
        if not (isinstance(run, str) and run.strip()) and not (isinstance(run, (list, tuple)) and run
                                                                and all(isinstance(w, str) and w for w in run)):
            _fail(call, f'{what} run must be a non-empty string or a non-empty list of non-empty strings, got {run!r}')
        when = [k for k in ('every', 'after', 'at') if k in t]
        if when not in (['every'], ['after'], ['at'], ['every', 'at']):
            _fail(call, f"{what}: give one of every, after, at (at may come with every), got {when or 'none'}")
        for k in when:
            v = t[k]
            kind = 'T: 09:00 or ISO 8601, no blanks' if k == 'at' else 'D: a whole number of seconds, or with s, m, h, d (90, 10m)'
            if not isinstance(v, str) or not v or any(c.isspace() for c in v) or (k != 'at' and not DUR_RE.match(v)):
                _fail(call, f'{what} {k} must be {kind}, got {v!r}')
        if t.get('missed', 'once') not in ('once', 'skip'):
            _fail(call, f'{what} missed must be "once" or "skip", got {t["missed"]!r}')
        if 'timeout' in t and (isinstance(t['timeout'], bool) or not isinstance(t['timeout'], (int, float)) or not t['timeout'] > 0):
            _fail(call, f'{what} timeout must be a number of seconds above 0, got {t["timeout"]!r}')
        if not isinstance(t.get('stdin', ''), str):
            _fail(call, f'{what} stdin must be a string, got {t["stdin"]!r}')
    try:
        return json.loads(json.dumps(timers, ensure_ascii=False))     # a copy: the caller's later changes do not reach it
    except (TypeError, ValueError) as e:
        _fail(call, f'timers cannot be written as JSON: {e}')


def ref(path):
    """-> Ref to the proc at 'id/id/...' (proc ids from the top of the blueprint). The lib replaces it with that proc's root."""
    if not isinstance(path, str) or not all(NAME_RE.match(p) for p in path.split('/')):
        _fail('ref', f"{path!r} is not a path of proc ids such as 'work/llm'")
    return Ref(tuple(path.split('/')))


def src(name, base, *, system=None, llm=None, tools_add=None, tools_rm=(), hooks_add=None, hooks_rm=(), ext_add=None,
        ext_rm=None, timers=None):
    """-> Src: the folder <--src>/<name>, a copy of base with system, llm, tools, hooks, ext and timers changed as given.
    timers (a dict name -> {run, every|after|at, missed, timeout, stdin}) is the whole agent/timer/timers.json; {} writes none.
    Links pointing into the install become absolute; see README.md. Raises BlueprintError."""
    call = f'src({name!r})'
    if not isinstance(name, str) or not NAME_RE.match(name):
        _fail(call, 'the name must be letters, digits, _ - . (not starting with - or .), at most 64')
    _path(call, 'base', base)
    for what, value in (('system', system), ('llm', llm)):
        if value is not None and not isinstance(value, str):
            _fail(call, f'{what} must be a string or None, got {type(value).__name__}')
    if llm is not None and ('\n' in llm.strip() or not llm.strip()):
        _fail(call, 'llm must be one non-empty line')
    tools, hooks = dict(tools_add or {}), dict(hooks_add or {})
    for t, p in tools.items():
        _names(call, 'tools_add', [t], NAME_RE)
        _path(call, f'tools_add[{t!r}]', p)
    for h, p in hooks.items():
        if not isinstance(h, str) or not HOOK_RE.match(h):
            _fail(call, f"hooks_add: {h!r} is not '<event>/notify/<name>' or '<event>/blockable/<name>'")
        _path(call, f'hooks_add[{h!r}]', p)
    tools_rm = _names(call, 'tools_rm', tools_rm, NAME_RE)
    hooks_rm = _names(call, 'hooks_rm', hooks_rm, HOOK_RE)
    if set(tools) & set(tools_rm) or set(hooks) & set(hooks_rm):
        _fail(call, 'a tool or hook is both added and taken out')
    add, rm = _levels(call, 'ext_add', ext_add or {}), _levels(call, 'ext_rm', ext_rm or {})
    _overlap(call, add, rm)
    return Src(name, base, system, llm, tools, tools_rm, hooks, hooks_rm, add, rm, None if timers is None else _timers(call, timers))


def _ns(call, ns):
    """-> tuple of list file paths, in the order given; absolute ones normalised, one path given twice is an error."""
    if isinstance(ns, str) or not isinstance(ns, (list, tuple)):
        _fail(call, f'ns must be a list of list file paths, got {ns!r}')
    out = []
    for f in ns:
        _path(call, 'ns', f)
        f = os.path.normpath(f) if f.startswith('/') else f
        if f in out:
            _fail(call, f'ns: {f!r} is given twice')
        out.append(f)
    return tuple(out)


def _log_name(call, log):
    """The rules of aos_log.log_name_why ("exec --log" in aos-spec/proc/kernel/log): one file name, no path."""
    if log is not None and (not isinstance(log, str) or log in ('', '.', '..') or log.startswith('-')
                            or any(c in log for c in ('/', '\0', '\n'))):
        _fail(call, f"log must be one file name in the instance's top level (no '/', not '.' or '..', not starting with -), got {log!r}")
    return log


def _args(call, args):
    if not isinstance(args, (list, tuple)) or not all(isinstance(a, str) and '\0' not in a for a in args):
        _fail(call, f'args must be a list of strings without NUL, got {args!r}')
    return tuple(args)


def proc(target, *, cwd=None, env=(), env_set=None, ext_add=None, ext_rm=None, procs=None, mail=(), goal=None, ns=(), log=None, args=()):
    """-> Proc started with 'kernel exec target' (target: a path, or a Src). Raises BlueprintError.
    mail: letters [{'from': absolute path or ref(), 'title', 'text', 'topic'}] sent to it once it is started;
    goal: the text of 'agent goal set' on it once it is started (the agent must carry goal).
    ns: list files given to 'kernel exec --ns', in this order (shut in or limited); log: the name given to '--log';
    args: the arguments of the target."""
    call = f'proc({target.name if isinstance(target, Src) else target!r})'
    if not isinstance(target, Src):
        _path(call, 'target', target)
    if cwd is not None:
        _path(call, 'cwd', cwd)
        if cwd.startswith('$'):
            _fail(call, f'cwd {cwd!r}: a cwd inside the install is not allowed; write an absolute path')
        cwd = os.path.normpath(cwd)     # '/a/b/' and '/a/b' are one folder: build compares it with what the kernel lists
    env = _names(call, 'env', env, ENV_RE)
    env_set = dict(env_set or {})
    for k, v in env_set.items():
        _names(call, 'env_set', [k], ENV_RE)
        if not isinstance(v, (str, Ref)) or (isinstance(v, str) and ('\n' in v or v == '~' or v.startswith('~/'))):
            _fail(call, f'env_set[{k!r}] must be a str (no newline, not starting with ~) or a ref(), got {v!r}')
    both = set(env) & set(env_set)
    if both:
        _fail(call, f'{sorted(both)} is in both env and env_set')
    for k in list(env) + list(env_set):
        if k in RESERVED_ENV:
            _fail(call, f'{k} is set by the kernel itself; leave it out')
    add, rm = _levels(call, 'ext_add', ext_add or {}), _levels(call, 'ext_rm', ext_rm or {})
    _overlap(call, add, rm)
    if goal is not None:
        if not isinstance(goal, str) or not goal.strip():
            _fail(call, f'goal must be a non-empty string, got {goal!r}')
        if 'goal' in rm.get('agent', ()):
            _fail(call, "goal is set but ext_rm takes goal out of 'agent'")
    return Proc(target, cwd, env, env_set, add, rm, _procs(call, procs or {}), _mail(call, mail), goal,
                _ns(call, ns), _log_name(call, log), _args(call, args))


def _procs(call, procs):
    if not isinstance(procs, dict):
        _fail(call, 'procs must be a dict proc id -> proc(...)')
    for proc_id, p in procs.items():
        if not isinstance(proc_id, str) or not NAME_RE.match(proc_id):
            _fail(call, f'proc id {proc_id!r}: letters, digits, _ - . (not starting with - or .), at most 64')
        if not isinstance(p, Proc):
            _fail(call, f'procs[{proc_id!r}] must be a proc(...), got {type(p).__name__}')
    lower = [proc_id.lower() for proc_id in procs]
    if len(set(lower)) != len(lower):
        _fail(call, 'two proc ids differ only in letter case (Windows cannot hold both)')
    return dict(procs)


def blueprint(procs):
    """-> Blueprint of the procs under the root kernel, and records it for load(). Call it once per file."""
    b = Blueprint(_procs('blueprint', procs))
    _recorded.append(b)
    return b


def walk(procs, proc_ids=()):
    """Yield (proc_ids, Proc) for every proc, parents before children, in blueprint order."""
    for proc_id, p in procs.items():
        yield proc_ids + (proc_id,), p
        yield from walk(p.procs, proc_ids + (proc_id,))


def load(path, vars=None):
    """Run the blueprint file at path; vars: the --var values, name -> str. -> (Blueprint, '') or (None, why in English;
    one line a problem): never raises for a mistake in the file (BlueprintError, a wrong keyword or name, unreadable,
    blueprint() not called exactly once, a var read and not given or given and not read, a ref() that names no proc
    started before, one src() name written with two contents)."""
    global _vars
    del _recorded[:]
    _read.clear()
    _vars = dict(vars or {})
    try:
        return _load(path)
    finally:
        _vars = None
        _read.clear()


def _load(path):
    try:
        runpy.run_path(os.path.abspath(path), run_name='__blueprint__')
    except BlueprintError as e:
        return None, f'{path}: {e}'
    except OSError as e:
        return None, f'{path}: cannot read it: {e.strerror}'
    except SyntaxError as e:
        return None, f'{path}: line {e.lineno}: {e.msg}'
    except (TypeError, NameError, ImportError, KeyError, AttributeError, ValueError) as e:
        # a wrong keyword or name in the blueprint file: say where in that file, not where it surfaced in the lib
        lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == os.path.abspath(path)]
        where = f'line {lines[-1]}: ' if lines else ''
        return None, f'{path}: {where}{type(e).__name__}: {e}'
    if len(_recorded) != 1:
        return None, f'{path}: calls blueprint() {len(_recorded)} times; call it exactly once'
    problems = [f'--var {n} is given, and the blueprint never reads it with var({n!r})' for n in _vars if n not in _read]
    problems += check_refs(_recorded[0]) + check_srcs(_recorded[0])
    if problems:
        return None, '\n'.join(f'{path}: {why}' for why in problems)
    return _recorded[0], ''


def refs_of(p):
    """-> [(what it is called, Ref)] for the refs a proc holds: env_set values and the senders of its letters."""
    out = [(f'env_set[{k!r}]', v) for k, v in p.env_set.items() if isinstance(v, Ref)]
    return out + [(f'mail[{i}] from', m.sender) for i, m in enumerate(p.mail) if isinstance(m.sender, Ref)]


def check_refs(bp):
    """-> list of why (English) for refs that do not name a proc started before the one using it."""
    order = [proc_ids for proc_ids, _ in walk(bp.procs)]
    seen, out = set(), []
    for proc_ids in order:
        for what, v in refs_of(_at(bp, proc_ids)):
            if v.proc_ids not in seen:
                where, name = '/'.join(proc_ids), '/'.join(v.proc_ids)
                if v.proc_ids in order:
                    out.append(f"{where}: {what} = ref({name!r}) is started later; move it before")
                else:
                    out.append(f"{where}: {what} = ref({name!r}) names no proc of this blueprint")
        seen.add(proc_ids)
    return out


def check_srcs(bp):
    """-> list of why (English) for a src() name written more than once with different contents."""
    first, out = {}, []
    for _, p in walk(bp.procs):
        if isinstance(p.target, Src) and first.setdefault(p.target.name, p.target) != p.target:
            why = f'src({p.target.name!r}) is written twice with different contents; give each its own name'
            out += [why] if why not in out else []
    return out


def _at(bp, proc_ids):
    procs, p = bp.procs, None
    for proc_id in proc_ids:
        p = procs[proc_id]
        procs = p.procs
    return p


def expand(path, home):
    """'$AOS_HOME/x' -> home + '/x'; any other path as it is."""
    if path == HOME_WORD:
        return home
    if path.startswith(HOME_WORD + '/'):
        return home + path[len(HOME_WORD):]
    return path


def unexpand(path, home):
    """An absolute path inside the install -> '$AOS_HOME/...' (home as given or its real path); else as it is."""
    for h in dict.fromkeys([os.path.normpath(home), os.path.realpath(home)]):
        if path == h or path.startswith(h + os.sep):
            return HOME_WORD + path[len(h):]
    return path


def root_of(root, proc_ids):
    """The root folder of the proc at proc_ids under the root kernel's root: root/kernel/procs/a/kernel/procs/b..."""
    return os.path.join(root, *[part for proc_id in proc_ids for part in ('kernel', 'procs', proc_id)])
