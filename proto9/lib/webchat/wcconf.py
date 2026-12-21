# wcconf.py: the settings of a webchat proc W, read from S/webchat/conf.json of its source folder S.
# port (0 = any free one, written to W/webchat/port), limit (characters a message, null = none), running (sent at once),
# gap (seconds from the end of one send or rm to the next), timeout (send's default -t), token_file (X-Aos-Bridge must equal its content; null:
# W/webchat/token, made 0600 at W's first start),
# max_sends (sends this W takes after it starts, null = no cap), max_sessions (how many sessions opened by a named sender,
# --from, W knows at once; "Limit on conversations opened under a name" in aos-spec/webchat), features (rm, model,
# effort, hook) and gone (ours: seconds without a heartbeat before a tab that took a job counts as gone).
import json, os, secrets

from wcbase import CONF_DEFAULT, FEATURES


class ConfError(Exception):
    """S/webchat/conf.json is not usable: W does not start (English, said in W/log)."""


def _num(d, k, lo, intonly=False, null=False):
    v = d[k]
    if v is None and null:
        return
    if isinstance(v, bool) or not isinstance(v, int if intonly else (int, float)) or not lo <= v < float('inf'):    # inf and nan are no numbers here
        raise ConfError(f'"{k}" is {"an integer" if intonly else "a number"} >= {lo}' + (' or null' if null else '')
                        + f', not {json.dumps(v)}')


def load(S):
    """-> (the settings, warnings). A missing file is all defaults; a bad one raises ConfError."""
    p = os.path.join(S, 'webchat', 'conf.json')
    d, warns = dict(CONF_DEFAULT), []
    try:
        with open(p, encoding='utf-8') as fh:
            got = json.load(fh)
    except FileNotFoundError:
        warns.append(f'{p} is not there; all settings are the defaults')
        got = {}
    except (OSError, ValueError) as e:
        raise ConfError(f'{p}: not readable JSON ({e})')
    if not isinstance(got, dict):
        raise ConfError(f'{p}: not a JSON object')
    for k, v in got.items():
        if k not in CONF_DEFAULT:
            warns.append(f'{p}: key "{k}" is not one of ours; left alone')
            continue
        d[k] = v
    try:
        _num(d, 'port', 0, intonly=True)
        if d['port'] > 65535:
            raise ConfError('"port" is at most 65535')
        _num(d, 'limit', 1, intonly=True, null=True)
        _num(d, 'running', 1, intonly=True)
        _num(d, 'gap', 0)
        _num(d, 'timeout', 1)
        _num(d, 'max_sends', 0, intonly=True, null=True)
        _num(d, 'max_sessions', 1, intonly=True)
        _num(d, 'gone', 1)
        if d['token_file'] is not None and not isinstance(d['token_file'], str):
            raise ConfError('"token_file" is a path or null')
        f = d['features']
        if not isinstance(f, list) or not all(isinstance(x, str) for x in f):
            raise ConfError('"features" is a list of names')
        bad = [x for x in f if x not in FEATURES]
        if bad:
            raise ConfError(f'"features": unknown {", ".join(bad)} (known: {", ".join(FEATURES)})')
    except ConfError as e:
        raise ConfError(f'{p}: {e}')
    return d, warns


def read_token(conf):
    """The token in token_file (stripped), or None (no token_file: W/webchat/token, own_token)."""
    if not conf['token_file']:
        return None
    with open(conf['token_file'], encoding='utf-8') as fh:
        return fh.read().strip()


def own_token(wdir):
    """No token_file: the token in W/webchat/token (beside W/webchat/port), made at W's first start: 32 hex digits (as the
    pointer file's token in aos-spec/base/req), mode 0600, kept across restarts. Empty or unreadable: ConfError, left as it is."""
    p = os.path.join(wdir, 'token')
    try:
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except FileExistsError:
        try:
            with open(p, encoding='utf-8') as fh:
                t = fh.read().strip()
        except (OSError, ValueError) as e:
            raise ConfError(f'{p} cannot be read ({getattr(e, "strerror", None) or e}); left as it is')
        if not t:
            raise ConfError(f'{p} is empty; put a token in it or take it away (a new one is made then)')
        return t
    t = secrets.token_hex(16)
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        fh.write(t + '\n')
    return t
