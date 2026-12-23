# aos_srv.py: where a kernel keeps its fixed links (<kernel>/<place>/<role>): the one default, $AOS_SRV over it; imports nothing of aos.
import os

DEFAULT = 'kernel/srv'      # the one place this name is written


def place(env=os.environ):
    """$AOS_SRV or DEFAULT, relative to a kernel's root; ValueError (one English sentence) when AOS_SRV cannot be one."""
    value = env.get('AOS_SRV', DEFAULT)
    if os.path.isabs(value) or any(part in ('', '.', '..') for part in value.split('/')):
        raise ValueError(f'$AOS_SRV is "{value}": give a relative path such as {DEFAULT}, or unset it')
    return value


def link(kernel, role, env=os.environ):
    """The path of the fixed link of role in the kernel at kernel."""
    return os.path.join(kernel, place(env), role)
