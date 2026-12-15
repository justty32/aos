# aosiface: where the node interface definitions are and finding one by name (home.md rule 16: the folders of AOS_IFACE_DEFS, then $AOS_HOME/iface/; at the top of each, <name>/ or <name>.md) -- for aos-mount --view. A program importing it sets sys.dont_write_bytecode (nothing is written under AOS_HOME, home.md rule 12).
import os

NOT_NAMES = ('README', 'map', 'other')   # a folder's entry, the maps, the folder of the rest (home.md rule 6)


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


def need(name, env, warn):
    """The definition of the node interface name -> its path (links followed). warn(text) is told of each folder that
    is not there (skipped). Raises ValueError (the message says why) when there is none."""
    where = places(env)
    if not where:
        raise ValueError(f'--view {name}: nowhere to look for interface definitions: set AOS_HOME (its iface/ folder) '
                         f'or AOS_IFACE_DEFS (absolute folders split by commas)')
    if name in NOT_NAMES:
        raise ValueError(f'--view {name}: {name} is not a node interface name (README, map and other are not)')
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
        if os.path.isdir(os.path.join(d, name)):
            return os.path.join(d, name)
        if os.path.isfile(os.path.join(d, name + '.md')):
            return os.path.join(d, name + '.md')
    raise ValueError(f'--view {name}: no interface {name} defined (looked for {name}/ and {name}.md in: '
                     f'{", ".join(seen) or "no folder"})')
