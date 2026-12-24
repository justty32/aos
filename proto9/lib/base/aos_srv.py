# aos_srv.py: the fixed links of a kernel (<kernel>/<place>/<role>, $AOS_SRV over the default), the kernels above, which tree a proc serves, the nearest holder; no aos imports.
import os, re

DEFAULT = 'kernel/srv'      # the one place this name is written
ROLE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9._-]{0,63}')      # no "." first: <place>/.<role> is the mark


def place(env=os.environ):
    """$AOS_SRV or DEFAULT, relative to a kernel's root; ValueError (one English sentence) when AOS_SRV cannot be one."""
    value = env.get('AOS_SRV', DEFAULT)
    if os.path.isabs(value) or any(part in ('', '.', '..') for part in value.split('/')):
        raise ValueError(f'$AOS_SRV is "{value}": give a relative path such as {DEFAULT}, or unset it')
    return value


def link(kernel, role, env=os.environ):
    """The path of the fixed link of role in the kernel at kernel."""
    return os.path.join(kernel, place(env), role)


def role_why(name):
    """'' when name can be a role of `kernel srv`, else why not (one English reason)."""
    if ROLE.fullmatch(name):
        return ''
    return (f'"{name}" is not a role name: give 1 to 64 ASCII letters, digits, "_", "-" and ".", '
            'not starting with "-" or "."')


def above(kernel):
    """The kernel root above the kernel at kernel, None when it is a top (textual only: <X>/kernel/procs/<id>)."""
    procs = os.path.dirname(kernel)
    aspect = os.path.dirname(procs)
    if os.path.basename(procs) != 'procs' or os.path.basename(aspect) != 'kernel':
        return None
    return os.path.dirname(aspect)


def chain(kernel):
    """[kernel, the one above it, ... the top], as absolute paths (textual only)."""
    found = [os.path.abspath(kernel)]
    while (up := above(found[-1])) is not None:
        found.append(up)
    return found


def top_of(kernel):
    """The top root above the kernel at kernel: up while the path is exactly <X>/kernel/procs/<id> (textual only);
    ValueError (one English sentence) when what is found has no kernel/ folder."""
    top = chain(kernel)[-1]
    if not os.path.isdir(os.path.join(top, 'kernel')):
        raise ValueError(f'the top root above {kernel} is {top}, which has no kernel/ folder, so there is no tree there')
    return top


def mark(kernel, role, env=os.environ):
    """The path of the mark of role in the kernel at kernel: it says who holds the role there, running or not."""
    return os.path.join(kernel, place(env), '.' + role)


def serves(kernel, e):
    """-> (role, S) for the registry entry e of a proc of the kernel at kernel, S the kernel whose tree it serves; None when
    it has no role. ValueError (one English sentence) when S would be above the top, or the top is no tree."""
    local = e.get('srv_local')
    if local:
        found = chain(kernel)
        if local['up'] >= len(found):
            raise ValueError(f'the kernel it serves is {local["up"]} above {kernel}, and only {len(found) - 1} are there '
                             '(the sub-tree is its own top now)')
        return local['role'], found[local['up']]
    if e.get('srv'):
        return e['srv'], top_of(kernel)
    return None


def role_path(x, env=os.environ):
    """(Y, role) when x, made absolute, is exactly <Y>/<place>/<role>; else None (also with a bad $AOS_SRV)."""
    try:
        where = place(env)
    except ValueError:
        return None
    folder, role = os.path.split(os.path.abspath(x))
    if role_why(role) or not folder.endswith('/' + where):
        return None
    return folder[:-len(where) - 1] or '/', role


def nearest(x, env=os.environ):
    """The path to use for x. When x is <Y>/<place>/<role>: that of the first kernel from Y up where the link or the mark
    is there, the top's when there is none anywhere. x itself, unchanged, when that is its own path or x is no such path."""
    hit = role_path(x, env)
    if hit is None:
        return x
    own, role = hit
    for kernel in chain(own):
        if os.path.lexists(link(kernel, role, env)) or os.path.lexists(mark(kernel, role, env)):
            break
    return x if kernel == own else link(kernel, role, env)


def found(x):
    """nearest(x) when something is there, else x as typed (what is said of a missing one names what was typed)."""
    at = nearest(x)
    return at if os.path.lexists(at) else x


def shell_top(env, home):
    """The tree of a shell with env: the top above $AOS_KERNEL; None for the live tree of the user whose home is home;
    ValueError when $AOS_KERNEL is unset and $AOS_HOME is another install than ~/aos/home."""
    if env.get('AOS_KERNEL'):
        return top_of(env['AOS_KERNEL'])
    other = env.get('AOS_HOME')
    if other and os.path.realpath(other) != os.path.realpath(os.path.join(home, 'aos', 'home')):
        raise ValueError(f'$AOS_HOME is {other}, another install than ~/aos/home, so the tree must be named: give --root')
    return None
