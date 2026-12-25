# ecaquiet.py: the quiet time that ends a hold ("When the hold ends" in aos-spec/agent/eca): X/eca/conf.json's "quiet_s" and the words shown for it.
import json
import math
import os
import stat

CONF_MAX = 1 << 20        # bytes of X/eca/conf.json read


def plain(path):
    """The bytes of a plain file (at most CONF_MAX), opened without waiting; OSError, or ValueError when it is something else."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):      # the bare fd: open() on a folder would not close it
            raise ValueError('not a plain file')
        with open(fd, 'rb', closefd=False) as f:
            return f.read(CONF_MAX)
    finally:
        os.close(fd)


def read(root, default):
    """X/eca/conf.json {"quiet_s": N or null} -> (the seconds of quiet that end a hold, None: never, what is wrong or None).
    No file or no key: default; a wrong file: default too. What is wrong is (the bytes read, the sentence). The file is
    opened without waiting, so a FIFO there holds nobody."""
    path = os.path.join(root, 'eca', 'conf.json')
    data = b''
    try:
        data = plain(path)
        conf = json.loads(data)
        if not isinstance(conf, dict):
            raise ValueError('not a JSON object')
        q = conf.get('quiet_s', default)
        if q is not None and (isinstance(q, bool) or not isinstance(q, (int, float)) or not (q > 0 and math.isfinite(q))):
            raise ValueError('quiet_s is neither a number over 0 nor null')
    except FileNotFoundError:
        q = default
    except (OSError, ValueError, OverflowError, RecursionError) as e:
        return default, (data, f'{path}: {str(getattr(e, "strerror", None) or e)[:200]}; the quiet time is {default} s')
    return q, None


def words(q):
    """The words for a quiet time of q seconds: '30 min quiet' for whole minutes, else '90 s quiet'."""
    n = int(q) if q == int(q) else q
    return f'{n // 60} min quiet' if n % 60 == 0 else f'{n} s quiet'


def or_words(h):
    """' or N min quiet' of a line shown where the quiet time counts for the hold h, else ''."""
    q = h.get('quiet')
    return f' or {words(q)}' if h['a2a'] and not h['escaped'] and q is not None else ''
