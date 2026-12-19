# tgaos.py: tg and the aos tree: short names of roots, whether a root runs, `aos req` and the two mail calls tg makes.
import json
import os
import stat
import subprocess

import tgbot as T

PROCS = '/kernel/procs/'


def short_name(root):
    """The segments after each kernel/procs/ (…/kernel/procs/repo-aos/kernel/procs/opus -> repo-aos/opus); with none, the last two."""
    if not isinstance(root, str) or not root.startswith('/'):
        return '?'
    if PROCS not in root:
        return '/'.join([p for p in root.split('/') if p][-2:])
    segs = root.split(PROCS)[1:]
    return '/'.join(s.split('/')[0] for s in segs if s)


def tree_root(root):
    return root.split(PROCS)[0] if PROCS in root else None


def first_line(path, n=64):
    """The first word of a small file's first line, or None (only regular files, a few bytes)."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        s = os.read(fd, n).decode('utf-8', 'replace')
    except OSError:
        return None
    finally:
        os.close(fd)
    parts = s.split('\n', 1)[0].split()
    return parts[0] if parts else ''


def is_running(root):
    return bool(root) and first_line(os.path.join(root, 'state')) == 'running'


def aos_bin():
    h = os.environ.get('AOS_HOME')
    return os.path.join(h, 'bin', 'aos') if h else 'aos'


def aos_env():
    return {k: v for k, v in os.environ.items()
            if not (k.startswith('AOS_') and k != 'AOS_HOME') and not k.startswith('CLAUDE_CODE_')}


def aos_req(root, words_, stdin=b'', timeout=60):
    """`aos req <root> <words...>` -> (exit code, stdout+stderr as text); 124 on time out, 127 when aos cannot run."""
    try:
        p = subprocess.run([aos_bin(), 'req', root] + list(words_), input=stdin, env=aos_env(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, 'no answer in %d s' % timeout
    except OSError as e:
        return 127, 'cannot run aos: %s' % (e.strerror or type(e).__name__)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def mail_ls(root, extra):
    """`agent mail ls -j <extra>` of root -> rows (dicts with n); raises T.TgError."""
    rc, out = aos_req(root, ['agent', 'mail', 'ls', '-j'] + list(extra))
    if rc != 0:
        raise T.TgError('mail ls %s: exit %d %s' % (short_name(root), rc, T.one_line(out, 160)))
    rows = []
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get('n'), int):
            rows.append(d)
    return rows


def mail_send(user, flags, letter):
    """`agent mail send -j <flags>` from user, letter (dict with title, text...) on stdin -> (ok, what it said)."""
    rc, out = aos_req(user, ['agent', 'mail', 'send', '-j'] + list(flags), json.dumps(letter, ensure_ascii=False).encode())
    return rc == 0, 'exit %d %s' % (rc, T.one_line(out, 200))
