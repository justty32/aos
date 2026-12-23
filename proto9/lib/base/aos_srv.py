# aos_srv.py: where a kernel keeps its fixed links (<kernel>/<place>/<role>, $AOS_SRV over the default) and the top root above a kernel; no aos imports.
import os

DEFAULT = 'kernel/srv'      # the one place this name is written
# The roles a proc may be given (`kernel srv`). Names the user approved; adding one is a commit quoting his approval.
ROLES = ('eca-kernel', 'api-proxy', 'api-local')


def place(env=os.environ):
    """$AOS_SRV or DEFAULT, relative to a kernel's root; ValueError (one English sentence) when AOS_SRV cannot be one."""
    value = env.get('AOS_SRV', DEFAULT)
    if os.path.isabs(value) or any(part in ('', '.', '..') for part in value.split('/')):
        raise ValueError(f'$AOS_SRV is "{value}": give a relative path such as {DEFAULT}, or unset it')
    return value


def link(kernel, role, env=os.environ):
    """The path of the fixed link of role in the kernel at kernel."""
    return os.path.join(kernel, place(env), role)


def top_of(kernel):
    """The top root above the kernel at kernel: up while the path is exactly <X>/kernel/procs/<id> (textual only);
    ValueError (one English sentence) when what is found has no kernel/ folder."""
    top = os.path.abspath(kernel)
    while True:
        procs = os.path.dirname(top)
        above = os.path.dirname(procs)
        if os.path.basename(procs) != 'procs' or os.path.basename(above) != 'kernel':
            break
        top = os.path.dirname(above)
    if not os.path.isdir(os.path.join(top, 'kernel')):
        raise ValueError(f'the top root above {kernel} is {top}, which has no kernel/ folder, so there is no tree there')
    return top


def shell_top(env, home):
    """The tree of a shell with env: the top above $AOS_KERNEL; None for the live tree of the user whose home is home;
    ValueError when $AOS_KERNEL is unset and $AOS_HOME is another install than ~/aos/home."""
    if env.get('AOS_KERNEL'):
        return top_of(env['AOS_KERNEL'])
    other = env.get('AOS_HOME')
    if other and os.path.realpath(other) != os.path.realpath(os.path.join(home, 'aos', 'home')):
        raise ValueError(f'$AOS_HOME is {other}, another install than ~/aos/home, so the tree must be named: give --root')
    return None
