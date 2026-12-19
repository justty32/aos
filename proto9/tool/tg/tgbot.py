# tgbot.py: the bottom of tg: errors, the words file, the env file, the Bot (Telegram calls that never show the token), one-line text.
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
ENV_DEFAULT = '~/.config/aos/tg.env'
LIMIT = 1000            # characters in one message (user 12-13: "一千字最多了")
TG_HARD = 4096          # Telegram's own limit for one text message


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


def one_line(t, n=120):
    """A title: one line, control characters as blanks, at most n characters."""
    t = t if isinstance(t, str) else json.dumps(t, ensure_ascii=False)
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in t).split())[:n]


def cut(text):
    """A message within LIMIT characters: longer text is cut, and says how long it was."""
    if len(text) <= LIMIT:
        return text
    shown = LIMIT - 40
    return text[:shown].rstrip() + '\n' + w('cut', total=len(text), shown=shown)


def out(text):
    sys.stdout.write(text + '\n')
    sys.stdout.flush()
