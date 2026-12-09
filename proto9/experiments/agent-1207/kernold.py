# kernold.py: is a proc of an earlier kernel run still alive on its root? (user 12-09 paragraph 295: a kernel started again starts the procs it lost when it was cut off, but never a second one on the same root) -- used by kernlib.Kernel.launch.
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
