# tgbot.py: what every part of tg shares: the env file, the Bot (Telegram calls that never show the token), state files, the log, `aos req`.
import calendar
import json
import os
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
ENV_DEFAULT = '~/.config/aos/tg.env'
LIMIT = 1000            # characters in one message (user 12-13: "一千字最多了")
TG_HARD = 4096          # Telegram's own limit for one text message
LOG_MAX = 256 * 1024    # bytes of log before its older half is cut away
SENT_MAX = 512 * 1024   # bytes of sent.jsonl, the same
PROCS = '/kernel/procs/'


class Fail(Exception):
    """An error to print as `tg: error: <text>` and exit with code."""
    def __init__(self, text, code=1):
        super().__init__(text)
        self.code = code


def die(text, code=1):
    raise Fail(text, code)


def now_ts():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def load_words():
    """Read tg-words.json (every Chinese string the user sees, by key) once; serve calls it at start, so an edit of the
    file while it runs changes nothing. Not readable: no words (each shows as its key)."""
    global _W
    try:
        with open(os.path.join(HERE, 'tg-words.json'), encoding='utf-8') as f:
            d = json.load(f)
        _W = d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        _W = {}
    return _W


_W = None


def w(key, **kw):
    """The words for key, filled in; a key missing or not fillable gives the key itself (never an exception)."""
    if _W is None:
        load_words()
    s = _W.get(key)
    try:
        return s.format(**kw) if isinstance(s, str) else key
    except (KeyError, IndexError, ValueError):
        return key


def read_env(path, must=True):
    """KEY=VALUE lines of the env file -> dict; {} when not there and not must."""
    d = {}
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                k, v = line.split('=', 1)
                d[k.strip()] = v.strip().strip('\'"')
    except FileNotFoundError:
        if must:
            die('no env file %s' % path, 2)
    return d


class TgError(RuntimeError):
    def __init__(self, text, http=None):
        super().__init__(text)
        self.http = http


class Bot:
    """Telegram Bot API calls; the token is only in the URL, never in a message, log or exception."""

    def __init__(self, token, base=None):
        self._t = token
        self._base = (base or 'https://api.telegram.org').rstrip('/')

    def _clean(self, s):
        return str(s).replace(self._t, '<token>') if self._t else str(s)

    def call(self, method, _http=30, **params):
        data = urllib.parse.urlencode({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                                       for k, v in params.items() if v is not None}).encode()
        req = urllib.request.Request('%s/bot%s/%s' % (self._base, self._t, method), data=data)
        try:
            with urllib.request.urlopen(req, timeout=_http) as r:
                out = json.load(r)
        except urllib.error.HTTPError as e:           # the URL holds the token: never show the exception itself
            try:
                desc = json.load(e).get('description', '')
            except Exception:
                desc = ''
            raise TgError('%s: HTTP %s %s' % (method, e.code, self._clean(desc)[:200]), e.code) from None
        except Exception as e:
            raise TgError('%s: %s' % (method, type(e).__name__)) from None
        if not isinstance(out, dict) or not out.get('ok'):
            raise TgError('%s: %s' % (method, self._clean((out or {}).get('description', 'not ok'))[:200]))
        return out['result']

    def say(self, chat, text):
        """Send one plain-text message (no parse_mode, no link preview) -> message_id."""
        r = self.call('sendMessage', chat_id=chat, text=text, link_preview_options={'is_disabled': True})
        return r['message_id']


def bot_from(env):
    token = env.get('AOS_TG_TOKEN') or die('AOS_TG_TOKEN is not in the env file', 2)
    return Bot(token, env.get('TG_API_BASE') or os.environ.get('TG_API_BASE'))


class State:
    """The state folder: files written tmp-then-rename, mode 0600; the log and sent.jsonl cut at a limit."""

    def __init__(self, folder):
        self.dir = folder

    def path(self, name):
        os.makedirs(self.dir, mode=0o700, exist_ok=True)
        return os.path.join(self.dir, name)

    def write(self, name, text):
        p = self.path(name)
        tmp = '%s.tmp%d' % (p, os.getpid())
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(tmp, p)

    def read(self, name):
        try:
            with open(os.path.join(self.dir, name), encoding='utf-8') as f:
                return f.read()
        except (OSError, UnicodeDecodeError):      # not there, a folder, not readable: as if not there
            return None

    def get(self, name, default):
        s = self.read(name)
        try:
            v = json.loads(s) if s is not None else default
        except (ValueError, RecursionError):
            return default
        return v if isinstance(v, type(default)) else default

    def put(self, name, obj):
        self.write(name, json.dumps(obj, ensure_ascii=False) + '\n')

    def remove(self, name):
        try:
            os.remove(os.path.join(self.dir, name))
        except FileNotFoundError:
            pass

    def append(self, name, line, limit):
        p = self.path(name)
        with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'a', encoding='utf-8') as f:
            f.write(line + '\n')
        if os.path.getsize(p) > limit:      # keep the newer half, whole lines
            s = self.read(name) or ''
            s = s[len(s) // 2:]
            self.write(name, s[s.find('\n') + 1:])

    def log(self, line):
        try:
            self.append('log', now_ts() + ' ' + line.replace('\n', ' ')[:300], LOG_MAX)
        except OSError:             # the log is where errors go: it never adds one of its own
            pass

    def lines(self, name):
        out = []
        for line in (self.read(name) or '').splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                out.append(d)
        return out


def one_line(t, n=120):
    """A title: one line, control characters as blanks, at most n characters."""
    t = t if isinstance(t, str) else json.dumps(t, ensure_ascii=False)
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in t).split())[:n]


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
    """`agent mail ls -j <extra>` of root -> rows (dicts with n); raises TgError."""
    rc, out = aos_req(root, ['agent', 'mail', 'ls', '-j'] + list(extra))
    if rc != 0:
        raise TgError('mail ls %s: exit %d %s' % (short_name(root), rc, one_line(out, 160)))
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
    return rc == 0, 'exit %d %s' % (rc, one_line(out, 200))


def out(text):
    sys.stdout.write(text + '\n')
    sys.stdout.flush()
