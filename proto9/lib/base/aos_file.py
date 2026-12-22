# aos_file.py: a file written whole (a temp file in the same folder, then a rename) and JSON read and written that way; "Replace, do not overwrite in place" in aos-spec/impl.
# Error style: write_file and write_json raise OSError (the caller decides); read_json never raises on a missing or bad file.
import errno
import json
import os


def write_file(path, text, tmpdir=None, unique=False):
    """Write the str text to path whole: a temp file, then os.replace, so a reader sees the old file or the new one, never half.
    tmpdir: the folder of the temp file (default: path's own; it must be on the same mount). unique: put the pid in the temp name,
    for writers that may run at once. -> None. Raises OSError (no folder, no room, no right); when the rename fails the temp
    file is removed."""
    name = '.' + os.path.basename(path) + ('.' + str(os.getpid()) if unique else '') + '.tmp'
    tmp = os.path.join(tmpdir or os.path.dirname(path), name)
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    try:
        os.replace(tmp, path)
    except OSError as e:
        os.unlink(tmp)
        # tmpdir may be a mount of its own (PROC/agent shut in by a namespace, kernns.mail_guard): the temp goes beside path then
        if e.errno == errno.EXDEV and tmpdir:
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
