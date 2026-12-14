# kernold.py: is a proc of an earlier kernel run still alive on its root? (user 12-09 paragraph 295: a kernel started again starts the procs it lost when it was cut off, but never a second one on the same root) -- used by kernlib.Kernel.launch; and is anything alive under a root at all (kernel rule 37: kernel rename leaves such a root as it is), used by kernrename.py.
import os
import socket


def pid_on(pid, proc, env_name):
    """pid is alive (not a zombie) and its env has env_name=proc (AOS_PROC_SELF: the kernel gave it that root)."""
    if not pid:
        return False
    try:
        with open(f'/proc/{int(pid)}/stat') as fh:
            if fh.read().rsplit(')', 1)[1].split()[0] == 'Z':
                return False
        with open(f'/proc/{int(pid)}/environ', 'rb') as fh:
            return f'{env_name}={proc}'.encode() in fh.read().split(b'\0')
    except (OSError, ValueError, IndexError):
        return False


def sock_answers(path, timeout=1.0):
    """Something accepts a connection on the unix socket path (a .sock left by a dead proc refuses it)."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(path)
        return True
    except OSError:
        return False
    finally:
        s.close()


def still_there(proc, pid, env_name):
    """-> None when nothing of an earlier run is alive on the root proc; else a short English description of what is:
    the pid kept in the registry (alive, its env says this root), or proc/.sock taking connections."""
    if pid_on(pid, proc, env_name):
        return f'pid {pid} is alive with {env_name}={proc}'
    sp = os.path.join(proc, '.sock')
    if os.path.exists(sp) and sock_answers(sp):
        return f'{sp} takes connections'
    return None


ROOT_ENVS = (b'AOS_PROC_SELF', b'AOS_AGENT_SELF', b'AOS_KERNEL')     # what a kernel, an agent and an eca give what they start


def alive_under(proc, pid, env_name):
    """kernel rule 37: -> None when nothing is alive on the root proc or under it; else a short English description of
    one that is: still_there (the pid kept in the registry, proc/.sock taking connections), or any process of ours whose
    env, as it was started, has AOS_PROC_SELF, AOS_AGENT_SELF or AOS_KERNEL at proc or below it -- a proc that did not
    end cleanly, one a kernel at proc started (still alive after that kernel was cut off), their tools, an eca's CLI in
    a screen left behind. Only /proc entries we may read are looked at; zombies do not count."""
    old = still_there(proc, pid, env_name)
    if old:
        return old
    me, at, below = os.getpid(), proc.encode(), proc.encode() + b'/'
    for n in os.listdir('/proc'):
        if not n.isdigit() or int(n) == me:
            continue
        try:
            with open(f'/proc/{n}/stat') as fh:
                if fh.read().rsplit(')', 1)[1].split()[0] == 'Z':
                    continue
            with open(f'/proc/{n}/environ', 'rb') as fh:
                env = fh.read().split(b'\0')
        except (OSError, ValueError, IndexError):
            continue
        for kv in env:
            k, eq, v = kv.partition(b'=')
            if eq and k in ROOT_ENVS and (v == at or v.startswith(below)):
                return f'pid {n} is alive with {k.decode()}={v.decode("utf-8", "replace")}'
    return None
