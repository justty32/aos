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
    seen, folders = _levels(proc_file, root, uid)
    if not seen:
        return folders[0]
    return next((f for f in folders if _is_capped(f)), None)


def caps(proc_file='/proc/self/cgroup', root=CGROUP, uid=None):
    """-> (memory bytes or None, cpus or None, how many levels have a cap): the smallest of each over the levels capped()
    looks at; None when capped() is None; 'unseen' when this process's cgroup folder cannot be seen."""
    seen, folders = _levels(proc_file, root, uid)
    if not seen:
        return 'unseen'
    folders = [f for f in folders if _is_capped(f)]
    if not folders:
        return None
    mems, cpus = [], []
    for folder in folders:
        mem, cpu = _words(folder, 'memory.max'), _words(folder, 'cpu.max')
        if mem and mem[0].isdigit():
            mems.append(int(mem[0]))
        if len(cpu) > 1 and cpu[0].isdigit() and cpu[1].isdigit() and int(cpu[1]):
            cpus.append(int(cpu[0]) / int(cpu[1]))
    return min(mems, default=None), min(cpus, default=None), len(folders)


def _levels(proc_file, root, uid):
    """-> (True, the folders whose caps count, nearest first), or (False, [this process's folder]) when it cannot be seen."""
    uid = os.getuid() if uid is None else uid
    try:
        with open(proc_file) as fh:
            own = next((line[3:].strip('\n').strip('/') for line in fh if line.startswith('0::')), None)
    except (OSError, ValueError):
        return True, []
    if own is None:
        return True, []
    if not os.path.isdir(os.path.join(root, own)):
        return False, [os.path.join(root, own)]
    parts = own.split('/') if own else []
    target = _eca_slice(parts, uid) + '/'
    folders = []
    while parts:
        rel = '/'.join(parts)
        if not target.startswith(rel + '/'):
            folders.append(os.path.join(root, rel))
        parts.pop()
    return True, folders


def _eca_slice(parts, uid):
    """aos-eca.slice below the cgroup mount, for a process whose own cgroup is parts."""
    service = f'user@{uid}.service'
    above = parts[:parts.index(service) + 1] if service in parts else ['user.slice', f'user-{uid}.slice', service]
    return '/'.join(above + [SLICE_UNDER])


def eca_slice():
    """The folder of aos-eca.slice of this account, there or not."""
    try:
        with open('/proc/self/cgroup') as fh:
            own = next((line[3:].strip('\n').strip('/') for line in fh if line.startswith('0::')), '')
    except (OSError, ValueError):
        own = ''
    return os.path.join(CGROUP, _eca_slice(own.split('/'), os.getuid()))


def _is_capped(folder):
    return any(_limit(folder, f) not in (None, 'max') for f in ('memory.max', 'cpu.max'))


def _limit(folder, name):
    """The first word of folder/name (cpu.max: the quota), or None (no such file: no such controller there)."""
    words = _words(folder, name)
    return words[0] if words else None


def _words(folder, name):
    """The words of folder/name, [] when it cannot be read."""
    try:
        with open(os.path.join(folder, name)) as fh:
            return fh.read(64).split()
    except (OSError, ValueError):
        return []
