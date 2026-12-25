# aos_file.py: a file written whole (a temp file in the same folder, then a rename), JSON read and written that way, and a token kept in a file; "Replace, do not overwrite in place" in aos-spec/impl.
# Error style: write_file and write_json raise OSError (the caller decides); read_json never raises on a missing or bad file.
import errno
import json
import os
import secrets


def write_file(path, text, tmpdir=None, unique=False):
    """Write the str text to path whole: a temp file, then os.replace, so a reader sees the old file or the new one, never half.
    tmpdir: the folder of the temp file (default: path's own; it must be on the same mount). unique: put the pid in the temp name,
    for writers that may run at once. -> None. Raises OSError (no folder, no room, no right); when the write or the rename
    fails (for any reason) the temp file is removed."""
    name = '.' + os.path.basename(path) + ('.' + str(os.getpid()) if unique else '') + '.tmp'
    tmp = os.path.join(tmpdir or os.path.dirname(path), name)
    try:
        with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException as e:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        # tmpdir may be a mount of its own (PROC/agent shut in by a namespace, kernns.mail_guard): the temp goes beside path then
        if isinstance(e, OSError) and e.errno == errno.EXDEV and tmpdir:
            write_file(path, text, None, unique)
        else:
            raise


def write_json(path, doc, tmpdir=None, indent=None, ensure_ascii=False, unique=False):
    """Write doc as JSON (one line when indent is None) and a final newline, by write_file. -> None. Raises OSError; TypeError
    for a doc JSON cannot hold (nothing is written then)."""
    write_file(path, json.dumps(doc, ensure_ascii=ensure_ascii, indent=indent) + '\n', tmpdir, unique)


def read_json(path, default=None, kind=None):
    """The JSON value in the file path (UTF-8). A missing or unreadable file, or bad JSON: default. kind (a type or a tuple): a value
    of another type is default too. Never raises on the file."""
    try:
        with open(path, encoding='utf-8') as fh:
            value = json.load(fh)
    except (OSError, ValueError):
        return default
    if kind is not None and not isinstance(value, kind):
        return default
    return value


def own_token(path):
    """The token kept in the file path: made there the first time (32 hex digits, mode 0600), then the same one. ValueError
    (English) when a file is there but empty or not readable; it is left as it is."""
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except FileExistsError:
        try:
            with open(path, encoding='utf-8') as fh:
                t = fh.read().strip()
        except (OSError, ValueError) as e:
            raise ValueError(f'{path} cannot be read ({getattr(e, "strerror", None) or e}); left as it is') from None
        if not t:
            raise ValueError(f'{path} is empty; put a token in it or take it away (a new one is made then)')
        return t
    t = secrets.token_hex(16)
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        fh.write(t + '\n')
    return t
