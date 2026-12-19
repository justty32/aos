# aosiface: finding a node interface definition by name for aos-mount --view: AOS_IFACE_DEFS, then $AOS_HOME/iface/, each a whole tree.
# places() is also where an include's aos-spec/ address is looked up (aosdeclinc, aos-spec/base/decl-include).
# "Finding node interface definitions by name" in aos-spec/base/home. A program importing it sets sys.dont_write_bytecode
# (programs do not write into AOS_HOME: "Programs do not write into it" in aos-spec/base/home).
import os

README = 'readme.md'      # only a folder with one is a definition (a main/ split folder has none)


def places(env):
    """-> [folder, ..] to look in, in order: each item of AOS_IFACE_DEFS (split by commas, empty items skipped), then
    $AOS_HOME/iface/ when AOS_HOME is set. Every item is checked before any is looked in. Raises ValueError."""
    out = []
    for d in env.get('AOS_IFACE_DEFS', '').split(','):
        if not d:
            continue
        if not d.startswith('/'):
            raise ValueError(f'AOS_IFACE_DEFS: "{d}" is not an absolute path (folders split by commas, each an '
                             f'absolute path; a ~ after a comma is not expanded by the shell: write $HOME/...)')
        out.append(d)
    home = env.get('AOS_HOME', '')
    if home:
        if not home.startswith('/'):
            raise ValueError(f'AOS_HOME is not an absolute path: {home}')
        out.append(os.path.join(home, 'iface'))
    return out


def search(top, name):
    """The folders <name>/ with a readme.md anywhere under top (links not followed into: no loops), or the one at the
    path name when it has a /, e.g. proc/kernel. -> [path, ..] sorted; more than one is for the caller to refuse."""
    if '/' in name:
        if any(w in ('', '.', '..') for w in name.split('/')):
            return []
        p = os.path.join(top, name)
        return [p] if os.path.isfile(os.path.join(p, README)) else []
    out = []
    for d, subs, _ in os.walk(top):
        subs[:] = sorted(n for n in subs if not n.startswith('.'))
        if os.path.basename(d) == name and d != top and os.path.isfile(os.path.join(d, README)):
            out.append(d)
    return out


def need(name, env, warn):
    """The definition of the node interface name (or its path in the specs, a/b/name) -> its path. The first folder
    that has it counts; a name in more than one place there is refused ("Finding node interface
    definitions by name" in aos-spec/base/home). warn(text) is told of each folder that is not there
    (skipped). Raises ValueError (the message says why) when there is none."""
    where = places(env)
    if not where:
        raise ValueError(f'--view {name}: nowhere to look for interface definitions: set AOS_HOME (its iface/ folder) '
                         f'or AOS_IFACE_DEFS (absolute folders split by commas)')
    home_i = len(where) - 1 if env.get('AOS_HOME') else -1     # the last one is $AOS_HOME/iface when it is set
    seen = []
    for i, d in enumerate(where):
        if not os.path.isdir(d):
            if i == home_i:
                warn(f'warning: {d} is not a folder; skipped (an install made before it had iface/?)')
            else:
                warn(f'warning: AOS_IFACE_DEFS: {d} is not a folder; skipped')
            continue
        seen.append(d)
        found = search(d, name)
        if len(found) > 1:
            rel = ', '.join(os.path.relpath(p, d) for p in found)
            raise ValueError(f'--view {name}: {name} is in more than one place in {d}: {rel}; write the one you mean '
                             f'as its path, e.g. --view {os.path.relpath(found[0], d)}')
        if found:
            return found[0]
    raise ValueError(f'--view {name}: no interface {name} defined (looked for a folder {name}/ with a readme.md '
                     f'in: {", ".join(seen) or "no folder"})')
