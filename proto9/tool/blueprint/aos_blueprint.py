"""aos_blueprint: the words a blueprint is written in (blueprint, proc, src, ref) and loading one blueprint file.

A blueprint is a Python file that imports this module and calls blueprint() exactly once:

    from aos_blueprint import blueprint, proc, src, ref
    blueprint({'work': proc('$AOS_HOME/src/kernel', procs={'main': proc('$AOS_HOME/src/eca-claude', cwd='/abs/dir')})})

Paths are absolute, or start with '$AOS_HOME/' (replaced with the value of AOS_HOME when the lib uses them); no other
'$' word is replaced. Declaration errors raise BlueprintError at the call that is wrong; what only the whole tree
shows (a ref() to a proc not started before, one src() name with two contents) is found by load(). Importing this module does
nothing; calling blueprint() records the tree so that load() can return it.
"""
import os
import re
import runpy
import traceback
from dataclasses import dataclass, field

HOME_WORD = '$AOS_HOME'
ROOT_LEVEL = '.'      # the level of X itself (X/meta.json); other levels are domain names (X/<domain>/meta.json)
# "exec --name" in aos-spec/proc/kernel/exec: letters, digits, _ - . ; not starting with - or . ; 1 to 64 characters
NAME_RE = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$')
ENV_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')        # "exec --env": the name part
EXT_RE = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9_.-]*$')   # an extension or domain name in a meta.json "ext" list
LEVEL_RE = re.compile(r'^[a-z][a-z0-9_-]*(/[a-z][a-z0-9_-]*)*$')
HOOK_RE = re.compile(r'^[A-Za-z0-9_.-]+/(notify|blockable)/[A-Za-z0-9_][A-Za-z0-9_.-]*$')   # <event>/<kind>/<name>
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


@dataclass(frozen=True)
class Blueprint:
    """The whole tree: proc id -> Proc, started under the root kernel, in this order."""
    procs: dict


_recorded = []      # what blueprint() was called with while load() runs a file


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


def ref(path):
    """-> Ref to the proc at 'id/id/...' (proc ids from the top of the blueprint). The lib replaces it with that proc's root."""
    if not isinstance(path, str) or not all(NAME_RE.match(p) for p in path.split('/')):
        _fail('ref', f"{path!r} is not a path of proc ids such as 'work/llm'")
    return Ref(tuple(path.split('/')))


def src(name, base, *, system=None, llm=None, tools_add=None, tools_rm=(), hooks_add=None, hooks_rm=(), ext_add=None,
        ext_rm=None):
    """-> Src: the folder <--src>/<name>, a copy of base with system, llm, tools, hooks and ext changed as given.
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
    return Src(name, base, system, llm, tools, tools_rm, hooks, hooks_rm, add, rm)


def proc(target, *, cwd=None, env=(), env_set=None, ext_add=None, ext_rm=None, procs=None):
    """-> Proc started with 'kernel exec target' (target: a path, or a Src). Raises BlueprintError."""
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
    return Proc(target, cwd, env, env_set, add, rm, _procs(call, procs or {}))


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


def load(path):
    """Run the blueprint file at path. -> (Blueprint, '') or (None, why in English; one line a problem): never raises
    for a mistake in the file (BlueprintError, a wrong keyword or name, unreadable, blueprint() not called exactly once,
    a ref() that names no proc started before, one src() name written with two contents)."""
    del _recorded[:]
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
    problems = check_refs(_recorded[0]) + check_srcs(_recorded[0])
    if problems:
        return None, '\n'.join(f'{path}: {why}' for why in problems)
    return _recorded[0], ''


def check_refs(bp):
    """-> list of why (English) for refs that do not name a proc started before the one using it."""
    order = [proc_ids for proc_ids, _ in walk(bp.procs)]
    seen, out = set(), []
    for proc_ids in order:
        p = _at(bp, proc_ids)
        for k, v in p.env_set.items():
            if isinstance(v, Ref) and v.proc_ids not in seen:
                where = '/'.join(proc_ids)
                if v.proc_ids in order:
                    out.append(f"{where}: env_set[{k!r}] = ref({'/'.join(v.proc_ids)!r}) is started later; move it before")
                else:
                    out.append(f"{where}: env_set[{k!r}] = ref({'/'.join(v.proc_ids)!r}) names no proc of this blueprint")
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
