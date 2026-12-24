# aos_cgcap.py: the cgroup with a memory or cpu cap that this process sits in, if any -- so that nothing it starts is moved out from under it.
# The eca's CLI would otherwise leave: eca-run puts it in a scope under aos-eca.slice, and tmux asks systemd for a scope for each pane.
import os

CGROUP = '/sys/fs/cgroup'
SLICE_UNDER = 'aos.slice/aos-eca.slice'      # below <user@UID.service>: where systemd puts --slice=aos-eca.slice


def capped(proc_file='/proc/self/cgroup', root=CGROUP, uid=None):
    """-> the folder of the nearest cgroup at or above this process with a memory.max other than "max", or a cpu.max
    whose quota is not "max". Those that also hold aos-eca.slice do not count: their cap holds for a new scope there
    too. None when there is none, or when this process's cgroup cannot be learned. A cgroup whose folder cannot be seen
    (/sys hidden) counts as capped: its folder is returned, so nothing is moved out of a cap that cannot be read."""
    uid = os.getuid() if uid is None else uid
    try:
        with open(proc_file) as fh:
            own = next((line[3:].strip('\n').strip('/') for line in fh if line.startswith('0::')), None)
    except (OSError, ValueError):
        return None
    if own is None:
        return None
    if not os.path.isdir(os.path.join(root, own)):
        return os.path.join(root, own)
    parts = own.split('/') if own else []
    service = f'user@{uid}.service'
    above = parts[:parts.index(service) + 1] if service in parts else ['user.slice', f'user-{uid}.slice', service]
    target = '/'.join(above + [SLICE_UNDER]) + '/'
    while parts:
        rel = '/'.join(parts)
        if not target.startswith(rel + '/'):
            folder = os.path.join(root, rel)
            if any(_limit(folder, f) not in (None, 'max') for f in ('memory.max', 'cpu.max')):
                return folder
        parts.pop()
    return None


def _limit(folder, name):
    """The first word of folder/name (cpu.max: the quota), or None (no such file: no such controller there)."""
    try:
        with open(os.path.join(folder, name)) as fh:
            words = fh.read(64).split()
    except (OSError, ValueError):
        return None
    return words[0] if words else None
