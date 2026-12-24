# kernfd.py: the kernel never follows a link inside a proc's root: open_path() and walk() give an O_PATH fd of the very thing checked.
# A proc (one shut in by a namespace too) can write its own root, so a link, a FIFO or a folder it put there must not make the
# kernel, which runs outside, write, delete or bind something else: bwrap binds that fd (nothing changes between the check
# and the use), following links only outside the roots of the kernel's procs; real() is where an fd really is.
import errno, os, stat

import aos_box

PATH_FLAGS = os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC


class LinkError(Exception):
    """Something inside a proc's root is a link (or not what it should be): English, says which path and how to fix it."""


def what(st):
    m = st.st_mode
    return ('a symbolic link' if stat.S_ISLNK(m) else 'a FIFO' if stat.S_ISFIFO(m) else 'a socket' if stat.S_ISSOCK(m)
            else 'a folder' if stat.S_ISDIR(m) else 'a plain file' if stat.S_ISREG(m) else 'a device or other special file')


def refusal(path, st, want, to=None):
    """The English for path (its lstat st) not being want ("a folder", ...); to: where a link leads."""
    s = f'{path} is {what(st)}' + (f' (to {to})' if to is not None else '')
    return (f'{s}, not {want}: inside a proc\'s root nothing is followed through a link and only what it should be is '
            f'used (the proc can write there: it may have put it there to make the kernel, outside, reach something '
            f'else). Nothing was done with it. Move it away (mv {path} {path}.bad) and start it again.')


def real(fd):
    """The real path of what fd is open on."""
    return os.readlink(f'/proc/self/fd/{fd}')


def _step(fd, n, path, dirs, create, inside, sock=False):
    """Open the name n in the folder fd without following it. -> (new fd, or None plus the link's text when it is a
    link and inside is False). sock: when not dirs, a socket is taken too (a listed sock, spec ns/kernel)."""
    try:
        nfd = os.open(n, PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        if not (create and dirs):
            raise
        try:
            os.mkdir(n, 0o700, dir_fd=fd)
        except FileExistsError:
            pass
        nfd = os.open(n, PATH_FLAGS, dir_fd=fd)
    st = os.fstat(nfd)
    if stat.S_ISLNK(st.st_mode):
        to = os.readlink(n, dir_fd=fd)
        os.close(nfd)
        if not inside:
            return None, to
        raise LinkError(refusal(path, st, 'a folder' if dirs else 'a folder or a plain file', to))
    m = st.st_mode
    if stat.S_ISDIR(m) or (not dirs and (stat.S_ISREG(m) or (sock and stat.S_ISSOCK(m)) or not inside)):
        return nfd, None
    os.close(nfd)
    if not inside:      # outside the procs' roots the wrong kind is only a mistake in the path
        raise NotADirectoryError(errno.ENOTDIR, f'{path} is {what(st)}, not a folder')
    raise LinkError(refusal(path, st, 'a folder' if dirs else 'a folder, a plain file or a socket' if sock else 'a folder or a plain file'))


def walk(root, parts, create=False, last_dir=True):
    """An O_PATH fd of root/parts[0]/parts[1]/... where root (a path, opened as it is, or an fd, kept open) is a proc's
    root or a folder inside one: nothing below it is followed (O_NOFOLLOW at each name). Every part but the last must be
    a folder; the last a folder too when last_dir, else a folder or a plain file. create: a missing folder is made
    (0700). Raises LinkError (English) at the first part that is a link or the wrong kind, FileNotFoundError when
    something is missing."""
    fd = os.open(root, os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC) if isinstance(root, str) else os.dup(root)
    path = root if isinstance(root, str) else real(root)
    try:
        for i, n in enumerate(parts):
            path = os.path.join(path, n)
            nfd, _ = _step(fd, n, path, last_dir or i < len(parts) - 1, create, True)
            os.close(fd)
            fd = nfd
        return fd
    except BaseException:
        os.close(fd)
        raise


def open_path(p, procs, last_dir=True, links=None):
    """An O_PATH fd of the absolute path p, the way p is meant: a link on the way is followed (whoever wrote p may go
    through links) until the walk is inside the root of one of this kernel's procs (procs: the real K/kernel/procs; the
    root of a proc is procs/<id>, an added one's link included), or of one shut in that was kept elsewhere ("kernel rm --keep"); from there on nothing is followed. Kinds as walk(), but
    the last may also be a socket: giving another proc's sock lets the proc send it requests (spec ns/kernel).
    links: a list the real place of every link followed is appended to (the caller judges whether the proc could have made it)."""
    fd = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    todo, path, hops = [x for x in p.split('/') if x], '/', 0
    try:
        while todo:
            n = todo.pop(0)
            if n == '.':
                continue
            here = real(fd)
            inside = here.startswith(procs + '/') or aos_box.kept(here)
            if n == '..':
                if inside:
                    raise LinkError(f'{path}/..: ".." inside a proc\'s root is not followed (write the path without it)')
                nfd = os.open('..', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC, dir_fd=fd)
                path = os.path.dirname(path)
            else:
                path = os.path.join(path, n)
                nfd, to = _step(fd, n, path, last_dir or bool(todo), False, inside, True)
                if nfd is None:      # a link outside the procs' roots: follow it
                    if links is not None:
                        links.append(os.path.join(here, n))
                    hops += 1
                    if hops > 40:
                        raise OSError(errno.ELOOP, f'{p}: too many links on the way')
                    todo = [x for x in to.split('/') if x] + todo
                    if to.startswith('/'):
                        os.close(fd)
                        fd, path = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC), '/'
                    else:
                        path = os.path.dirname(path)
                    continue
            os.close(fd)
            fd = nfd
        return fd
    except BaseException:
        os.close(fd)
        raise
