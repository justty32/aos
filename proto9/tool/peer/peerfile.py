# peerfile.py: the file helpers the peer modules share: read a file nobody vouches for, read a JSON object, replace a file.
import json
import os
import stat


def read_plain(path, most):
    """-> (the bytes of a plain file of at most `most` bytes, not followed through a link, '') or (None, why in
    English). A FIFO does not block; a link, a folder, a device are refused."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
    except OSError as e:
        return None, f'cannot be opened ({e.strerror})'
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return None, 'not a plain file'
        if st.st_size > most:
            return None, f'larger than {most} bytes'
        with os.fdopen(os.dup(fd), 'rb') as f:
            data = f.read(most + 1)
        if len(data) > most:      # it grew after its size was looked at
            return None, f'larger than {most} bytes'
        return data, ''
    except OSError as e:
        return None, f'cannot be read ({e.strerror})'
    finally:
        os.close(fd)


def read_json(path, default):
    """-> the JSON object in path, or default when it is not there or not a JSON object."""
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return default
    return d if isinstance(d, dict) else default


def replace(path, data):
    """Write data (bytes) as path: a temp file in the same folder, then os.replace. Raises OSError."""
    tmp = f'{path}.{os.getpid()}.tmp'
    try:
        os.unlink(tmp)                # one left by a dead process with this pid; a link is removed, not followed
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o666)
    with os.fdopen(fd, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def write_json(path, d):
    replace(path, (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
