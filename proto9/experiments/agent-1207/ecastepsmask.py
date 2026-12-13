# ecastepsmask.py: what eca-steps-hook masks in a tool_input before it keeps it (12-13, line alt-steps-1213; README.md
# "遮金鑰"): bound(v) first cuts the input to a size masking can do fast (each string to MASK_MAX characters, all strings
# together to MASK_BUDGET, lists and objects to ITEMS_MAX, nesting to DEPTH_MAX), then mask(v) applies MASKS to every
# string and puts *** for the whole value of a key named like a secret. Every pattern is written so that it cannot
# backtrack far: each starts only where a word starts (a look-behind) and every repeat has an upper bound, so the time
# grows with the length of the string, not its square. A white list: a key in free text (a letter's body) is not seen.
# Standard library only.
import re

MASK_MAX = 16384          # characters of one string looked at; the rest is cut before masking (the hook keeps 4 KiB)
MASK_BUDGET = 262144      # characters of all strings together; strings past it are cut to nothing
ITEMS_MAX = 256           # items of a list, keys of an object
DEPTH_MAX = 32            # nesting; deeper becomes "...[deep]"
CUT = '...[cut]'

_N = r'[A-Za-z0-9_]{0,64}'
_WORDS = r'(?:TOKEN|SECRET|PASSWORD|PASSWD|PASSPHRASE|CREDENTIAL|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|_KEY|_PASS|_PWD)'
SECRET_NAME = _N + _WORDS + _N                         # a variable name like a key (case ignored)
_V = r'(?:"[^"\n]{0,4096}"|\'[^\'\n]{0,4096}\'|[^\s;&|"\']{0,4096})'       # a shell value
_JN = r'[A-Za-z0-9_-]{0,64}'
_JWORDS = r'(?:token|secret|password|passwd|passphrase|credential|authorization|api[_-]?key|access[_-]?key|private[_-]?key)'
_JV = (r'(\\"[^"\\\n]{0,4096}\\"|"(?:[^"\\\n]|\\.){0,4096}"|\'[^\'\n]{0,4096}\'|\{[^{}]{0,4096}\}|\[[^\[\]]{0,4096}\]'
       r'|[^\s,}\]]{1,4096})')
_PROGS_P = (r'(?<![A-Za-z0-9_./-])(mysql|mysqldump|mysqladmin|mysqlimport|mysqlshow|mariadb|mariadb-dump|sshpass|'
            r'(?:docker|podman|nerdctl|buildah|skopeo|oras)[ \t]{1,16}login|helm[ \t]{1,16}registry[ \t]{1,16}login)'
            r'(?![A-Za-z0-9_-])([^\n;&|]{0,1024})')
_DASH_P = re.compile(r'(?<=\s)-p([ \t]*)("[^"\n]{0,1024}"|\'[^\'\n]{0,1024}\'|[^\s;&|]{1,1024})')
_STDIN = re.compile(r'--password-stdin|--passphrase-stdin|--pass-stdin|\bchpasswd\b|\bpasswd[ \t]{1,16}--stdin'
                    r'|\bsudo\b[^|;&\n]{0,256}?(?<![A-Za-z0-9_-])-[A-Za-z]{0,8}S')
_ECHO = re.compile(r'[ \t]{0,16}(echo|printf)([ \t]{1,16})([^|;&\n]{1,2048}?)([ \t]{0,16}\|)')


def _quoted_stars(m):
    """1 kept, 2 the value: *** in the value's own quotes."""
    v = m.group(2)
    q = '\\"' if v.startswith('\\"') else v[0] if v[0] in '"\'' else ''
    return m.group(1) + q + '***' + q


def _dash_p(m):
    return m.group(1) + _DASH_P.sub(lambda n: '-p' + n.group(1) + '***', m.group(2))


MASKS = (     # (what, pattern, replacement): applied in this order to every string (README: the table)
    ('PEM private key', re.compile(r'-----BEGIN ([A-Z ]{0,64})PRIVATE KEY-----.*?(?:-----END [A-Z ]{0,64}PRIVATE KEY-----|\Z)',
                                   re.S), r'-----BEGIN \1PRIVATE KEY-----***'),
    ('user:password@ in a URL', re.compile(
        r'(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]{0,32}://[^\s:/@"\']{1,256}:)[^\s"\']{1,256}@'), r'\1***@'),
    ('a user alone in a URL (a token): scheme://***@', re.compile(
        r'(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]{0,32}://)[^\s:/@"\']{1,256}@'), r'\1***@'),
    ('Authorization: / Cookie: / *-Token: / *-Key: header', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])((?:proxy-)?authorization|x-api-key|api-key|cookie|set-cookie|x-auth[A-Za-z0-9-]{0,32}'
        r'|[A-Za-z0-9-]{0,64}-(?:token|key|secret|password|session|auth))([ \t]{0,16}:[ \t]{0,16})[^\r\n"\']{1,4096}'),
     r'\1\2***'),
    ('Bearer / Basic credentials', re.compile(r'(?i)(?<![A-Za-z0-9_])(bearer|basic)[ \t]{1,16}[A-Za-z0-9._~+/=-]{8,8192}'),
     r'\1 ***'),
    ('JWT without Bearer: eyJ....eyJ....', re.compile(
        r'(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{4,8192}\.eyJ[A-Za-z0-9_-]{0,8192}\.?[A-Za-z0-9_-]{0,8192}'), 'eyJ***'),
    ('key=, signature=, sig=, token=... in a URL query', re.compile(
        r'(?i)([?&;][A-Za-z0-9_.-]{0,64}(?:key|sig|signature|secret|password|passwd|pass|pwd|token|auth|credential|session)'
        r'[A-Za-z0-9_.-]{0,64}=)[^&#\s"\'<>]{1,4096}'), r'\1***'),
    ('NAME=value, NAME = value, NAME=\\<newline>value; NAME like *_TOKEN *_KEY *_SECRET *PASSWORD* *_PASS *_PWD',
     re.compile(r'(?i)(?<![A-Za-z0-9_])(' + SECRET_NAME + r')([ \t]{0,16}=[ \t]{0,16})(?:\\\n[ \t]{0,64})?' + _V),
     r'\1\2***'),
    ('"name": value in JSON/YAML (quotes escaped or not; an object or a list whole)', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])(\\?["\']?' + _JN + _JWORDS + _JN + r'\\?["\']?[ \t]{0,16}:[ \t]{0,16})' + _JV),
     _quoted_stars),
    ('.netrc: machine ... login ... password X; a line password X', re.compile(
        r'(?im)((?:^[ \t]{0,64}|\blogin[ \t]{1,16}\S{1,256}[ \t\n]{1,16})password[ \t]{1,16})\S{1,1024}'), r'\1***'),
    ('--password / --pass / --token / --auth / --credentials / -pass pass:... option', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])(--?(?:password|passwd|pass|passin|passout|passphrase|token|api-key|apikey|api_key|secret'
        r'|client-secret|access-token|auth-token|auth|credentials?|private-key|key-password|storepass|keypass)'
        r'(?:=|[ \t]{1,16}))("[^"\n]{0,4096}"|\'[^\'\n]{0,4096}\'|\S{1,4096})'), r'\1***'),
    ('curl -u user:password, --user, --proxy-user: what is after the colon', re.compile(
        r'(?<![A-Za-z0-9_-])(-u|-U|--user|--proxy-user)(=|[ \t]{1,16})(["\']?[^\s:"\']{0,256}:)'
        r'("[^"\n]{0,1024}"|\'[^\'\n]{0,1024}\'|[^\s"\']{1,1024})'), r'\1\2\3***'),
    ('-pXXX / -p XXX after mysql, mariadb, sshpass, docker login...', re.compile(_PROGS_P), _dash_p),
    ('known key shapes: sk-..., ghp_..., github_pat_..., xoxb-..., AKIA..., AIza..., glpat-...', re.compile(
        r'(?<![A-Za-z0-9])(sk-|gh[pousr]_|github_pat_|xox[abprs]-|AKIA|AIza|glpat-)[A-Za-z0-9_-]{12,8192}'), r'\1***'),
)
SECRET_KEY = re.compile(r'(?i)' + SECRET_NAME + r'|' + _JN + _JWORDS + _JN + r'|cookie')


def echo_pipe(s):
    """echo X | docker login --password-stdin, echo X | sudo -S ...: the words of the echo become ***. From each such
    reader back to the pipe before it (within 2 KiB of the same line and command list), then the echo left of it."""
    spans, seen = [], set()
    for h in _STDIN.finditer(s):
        lo = max(h.start() - 2048, 0, *(s.rfind(c, max(h.start() - 2048, 0), h.start()) + 1 for c in ';&\n'))
        p = s.rfind('|', lo, h.start())
        if p < 0 or p in seen:
            continue
        seen.add(p)
        m = _ECHO.match(s, max(s.rfind('|', lo, p) + 1, lo), p + 1)
        if m and (not spans or m.start(3) >= spans[-1][1]):
            spans.append((m.start(3), m.end(3)))
    if not spans:
        return s
    out, k = [], 0
    for a, b in spans:
        out.append(s[k:a] + '***')
        k = b
    return ''.join(out) + s[k:]


def mask_str(s):
    for _, pat, rep in MASKS:
        s = pat.sub(rep, s)
    return echo_pipe(s)


def mask(v):
    """Every string in v masked; the whole value under a key named like a secret becomes ***."""
    if isinstance(v, str):
        return mask_str(v)
    if isinstance(v, dict):
        return {k: ('***' if SECRET_KEY.fullmatch(k) and v[k] is not None and not isinstance(v[k], bool) else mask(x))
                for k, x in v.items()}
    if isinstance(v, list):
        return [mask(x) for x in v]
    return v


def _cut_word(s, n):
    """s cut to n characters, then back to the last space within 256 (so no half of a key is left at the end)."""
    s = s[:n]
    j = max(s.rfind(' ', len(s) - 256), s.rfind('\n', len(s) - 256))
    return (s[:j] if j > 0 else s[:max(0, len(s) - 256)]) + CUT


def bound(v):
    """-> (v cut to what masking can do fast, whether anything was cut)."""
    st = {'left': MASK_BUDGET, 'cut': False}

    def walk(x, depth):
        if depth > DEPTH_MAX:
            st['cut'] = True
            return '...[deep]'
        if isinstance(x, str):
            n = min(MASK_MAX, st['left'])
            if len(x) <= n:
                st['left'] -= len(x)
                return x
            st['cut'], st['left'] = True, st['left'] - n
            return _cut_word(x, n)
        if isinstance(x, dict):
            if len(x) > ITEMS_MAX:
                st['cut'] = True
            return {str(k): walk(x[k], depth + 1) for k in list(x)[:ITEMS_MAX]}
        if isinstance(x, list):
            if len(x) > ITEMS_MAX:
                st['cut'] = True
            return [walk(y, depth + 1) for y in x[:ITEMS_MAX]]
        return x
    return walk(v, 0), st['cut']
