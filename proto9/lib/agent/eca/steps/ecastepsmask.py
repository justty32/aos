# ecastepsmask.py: what eca-steps-hook masks in a tool_input before it keeps it (README.md "遮金鑰").
# bound(v) first cuts the input to a size masking can do fast (each string to MASK_MAX characters, all strings together to MASK_BUDGET,
# lists and objects to ITEMS_MAX, nesting to DEPTH_MAX), then mask(v) applies MASKS to every string and puts *** for
# the whole value of a key named like a secret. Every pattern is written so that it cannot backtrack far: each starts
# only where a word starts (a look-behind) and every repeat has an upper bound, so the time grows with the length of
# the string, not its square; the rules written as functions (NAME=value read as a shell word by word_end, curl -d
# fields) only go forward. The value's own quotes and the = are kept (*** in place of what was between them), so the
# view reads the command as it was. A white list: a key in free text (a letter's body) is not seen. fit(v) then cuts a
# masked value to INPUT_MAX bytes of JSON (eca-steps-hook's steps record and X/eca/usage.jsonl keep the same). Standard
# library only.
import json, re

MASK_MAX = 16384          # characters of one string looked at; the rest is cut before masking (the hook keeps 4 KiB)
MASK_BUDGET = 262144      # characters of all strings together; strings past it are cut to nothing
ITEMS_MAX = 256           # items of a list, keys of an object
DEPTH_MAX = 32            # nesting; deeper becomes "...[deep]"
CUT = '...[cut]'
INPUT_MAX = 4096          # bytes of a tool_input (as JSON) kept

_N = r'[A-Za-z0-9_]{0,64}'
_WORDS = r'(?:TOKEN|SECRET|PASSWORD|PASSWD|PASSPHRASE|CREDENTIAL|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|_KEY|_PASS|_PWD)'
SECRET_NAME = _N + _WORDS + _N                         # a variable name like a key (case ignored)
_JN = r'[A-Za-z0-9_-]{0,64}'
_JWORDS = r'(?:token|secret|password|passwd|passphrase|credential|authorization|api[_-]?key|access[_-]?key|private[_-]?key)'
_JV = (r'(?!\*\*\*)(\\"[^"\\\n]{0,4096}\\"|"(?:[^"\\\n]|\\.){0,4096}"|\'[^\'\n]{0,4096}\'|\{[^{}]{0,4096}\}'
       r'|\[[^\[\]]{0,4096}\]|[^\s,}\]]{1,4096})')
_QV = r'("[^"\n]{0,1024}"|\'[^\'\n]{0,1024}\'|[^\s;&|]{1,1024})'      # a value: quoted, or a bare word
_PROGS = re.compile(     # programs that take a password in an option of their own: the rest of their command
    r'(?<![A-Za-z0-9_.-])(mysql|mysqldump|mysqladmin|mysqlimport|mysqlshow|mariadb|mariadb-dump|sshpass|7z|7za|7zr|unrar'
    r'|mongo|mongosh|(?:docker|podman|nerdctl|buildah|skopeo|oras)[ \t]{1,16}login|helm[ \t]{1,16}registry[ \t]{1,16}login'
    r'|zip|unzip|redis-cli|ssh-keygen|curl)(?![A-Za-z0-9_-])((?:"[^"\n]{0,1024}"|\'[^\'\n]{0,1024}\'|[^\n;&|"\']){0,1024})')
_PFLAG = re.compile(r'(?<=\s)(-[pPaNb])([ \t]*)' + _QV)
FLAG_OF = {'zip': '-P', 'unzip': '-P', 'redis-cli': '-a', 'ssh-keygen': '-N -P', 'curl': '-b'}     # the others: -p
_STDIN = re.compile(r'--password-stdin|--passphrase-stdin|--pass-stdin|--with-token|\bchpasswd\b|\bpasswd[ \t]{1,16}--stdin'
                    r'|\bsudo\b[^|;&\n]{0,256}?(?<![A-Za-z0-9_-])-[A-Za-z]{0,8}S')
_ECHO = re.compile(r'[ \t]{0,16}(echo|printf)([ \t]{1,16})([^|;&\n]{1,2048}?)([ \t]{0,16}\|)')
_NAME_EQ = re.compile(r'(?i)(?<![A-Za-z0-9_])(' + SECRET_NAME + r')([ \t]{0,16}=[ \t]{0,16})(?:\\\n[ \t]{0,64})?')
_FIELD = r'[A-Za-z0-9_.\[\]-]{0,64}(?:key|sig|signature|secret|password|passwd|pass|pwd|token|auth|credential|session)'
_DATA = re.compile(r'(?i)(?<![A-Za-z0-9_-])(-d|-F|--data(?:-raw|-binary|-urlencode|-ascii)?|--form(?:-string)?|--post-data'
                   r'|--body-data)(=|[ \t]{1,16}|)(["\']?' + _FIELD + r'[A-Za-z0-9_.\[\]-]{0,64}=)')
_CONT = re.compile(r'\\\n|(?<=\|)[ \t]{0,16}\n')      # a line that goes on: \<newline>, |<newline>


def _stars_for(v):
    """*** for the value v, in its own quotes when it is one quoted string; nothing for nothing."""
    if not v:
        return ''
    if len(v) > 1 and v[0] in '"\'' and v[-1] == v[0] and v[0] not in v[1:-1]:
        return v[0] + '***' + v[0]
    return '***'


def _quoted_stars(m):
    """1 kept, 2 the value: *** in the value's own quotes."""
    v = m.group(2)
    q = '\\"' if v.startswith('\\"') else v[0] if v[0] in '"\'' else ''
    return m.group(1) + q + '***' + q


def _prog_flag(m):
    """mysql ... -pX, zip ... -P X, redis-cli ... -a X, ssh-keygen -N X, curl ... -b X: the value in its own quotes."""
    flags = FLAG_OF.get(m.group(1), '-p').split()
    return m.group(1) + _PFLAG.sub(lambda n: n.group(1) + n.group(2) + _stars_for(n.group(3)) if n.group(1) in flags
                                   else n.group(), m.group(2))


def word_end(s, i, cap=4096, inside=''):
    """Where the shell word that starts at s[i] ends: quotes, $(...), ${...} and `...` are matched (a ) inside quotes
    does not close), at most cap characters on; a quote or a $( not closed by then: to the end of the line (more).
    inside: the quotes the word sits in (curl -d "TOKEN=x"): the first of them closes it."""
    n, j, stack, shut = min(len(s), i + cap), i, [], True
    while j < n:
        c = s[j]
        if c == '\\':
            j += 2
        elif c in inside and not stack and j > i:
            return j
        elif c in '"\'`':
            k = j + 1
            while k < n and s[k] != c:
                k += 2 if s[k] == '\\' and c != "'" else 1
            if k >= n:
                shut = False
                break
            j = k + 1
        elif c == '$' and s[j + 1:j + 2] in ('(', '{'):
            stack.append(')' if s[j + 1] == '(' else '}')
            j += 2
        elif stack:
            if c in '({':
                stack.append(')' if c == '(' else '}')
            elif c == stack[-1]:
                stack.pop()
            j += 1
        elif c in ' \t\n;&|<>()' and (not inside or c == '\n'):      # in "...": to its closing quote
            return j
        else:
            j += 1
    if shut and not stack and j >= len(s):
        return len(s)
    e = s.find('\n', n)
    return len(s) if e < 0 else e


def name_eq(s):
    """NAME=value with NAME like a key: the whole value (quotes, $(...), `...`, ${...} matched) becomes ***."""
    out, k = [], 0
    for m in _NAME_EQ.finditer(s):
        if m.start() < k or s.startswith('***', m.end()):
            continue
        line = s[max(s.rfind('\n', 0, m.start()) + 1, m.start() - 4096):m.start()]
        b = word_end(s, m.end(), inside=''.join(q for q in '"\'' if line.count(q) % 2))
        out.append(s[k:m.start()] + m.group(1) + m.group(2) + _stars_for(s[m.end():b]))
        k = b
    return ''.join(out) + s[k:] if out else s


def data_fields(s):
    """curl -d "pass=X", --data 'token=X&...', -F secret=X: the value of the first field (later ones: the query rule)."""
    out, k = [], 0
    for m in _DATA.finditer(s):
        if m.start() < k:
            continue
        q, j = m.group(3)[:1], m.end()
        stop = '&\n' + (q if q in '"\'' else ' \t;|')
        while j < len(s) and j - m.end() < 4096 and s[j] not in stop:
            j += 1
        out.append(s[k:m.end()] + ('***' if j > m.end() else ''))
        k = j
    return ''.join(out) + s[k:] if out else s


MASKS = (     # (what, pattern or None, replacement or a function of the string): in this order; the first item of each says what it masks
    ('PEM private key', re.compile(r'-----BEGIN ([A-Z ]{0,64})PRIVATE KEY-----.*?(?:-----END [A-Z ]{0,64}PRIVATE KEY-----|\Z)',
                                   re.S), r'-----BEGIN \1PRIVATE KEY-----***'),
    ('user:password@ in a URL', re.compile(
        r'(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]{0,32}://[^\s:/@"\']{1,256}:)[^\s"\']{1,256}@'), r'\1***@'),
    ('a user alone in a URL (a token): scheme://***@', re.compile(
        r'(?i)(?<![a-z0-9+.-])([a-z][a-z0-9+.-]{0,32}://)[^\s:/@"\']{1,256}@'), r'\1***@'),
    ('Authorization: / Cookie: / *-Token: / *-Key: header', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])((?:proxy-)?authorization|x-api-key|api-key|cookie|set-cookie|x-auth[A-Za-z0-9-]{0,32}'
        r'|[A-Za-z0-9-]{0,64}-(?:token|key|secret|password|session|auth))([ \t]{0,16}:[ \t]{0,16})(?!\*\*\*)'
        r'[^\r\n"\']{1,4096}'), r'\1\2***'),
    ('Bearer / Basic credentials', re.compile(r'(?i)(?<![A-Za-z0-9_])(bearer|basic)[ \t]{1,16}[A-Za-z0-9._~+/=-]{8,8192}'),
     r'\1 ***'),
    ('JWT without Bearer: eyJ....eyJ....', re.compile(
        r'(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{4,8192}\.eyJ[A-Za-z0-9_-]{0,8192}\.?[A-Za-z0-9_-]{0,8192}'), 'eyJ***'),
    ('key=, signature=, sig=, token=... in a URL query', re.compile(
        r'(?i)([?&;][A-Za-z0-9_.-]{0,64}(?:key|sig|signature|secret|password|passwd|pass|pwd|token|auth|credential|session)'
        r'[A-Za-z0-9_.-]{0,64}=)[^&#\s"\'<>]{1,4096}'), r'\1***'),
    ('NAME=value, NAME = value, NAME=\\<newline>value; NAME like *_TOKEN *_KEY *_SECRET *PASSWORD* *_PASS *_PWD; '
     'the whole value: quotes, $(...), `...`, ${...}', None, name_eq),
    ('set NAME value with NAME like a key (npm config set ...:_authToken X, aws configure set ..._key X)', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])(set[ \t]{1,16}[^\s=]{0,256}?(?:token|secret|password|passwd|passphrase|credential'
        r'|api_?key|access_?key|private_?key|_key|_pass|_pwd)[A-Za-z0-9_]{0,64}[ \t]{1,16})(?![-|&;<>])' + _QV),
     _quoted_stars),
    ('"name": value in JSON/YAML (quotes escaped or not; an object or a list whole)', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])(\\?["\']?' + _JN + _JWORDS + _JN + r'\\?["\']?[ \t]{0,16}:[ \t]{0,16})' + _JV),
     _quoted_stars),
    ('.netrc: machine ... login ... password X; a line password X (a line also after a written \\n)', re.compile(
        r'(?im)((?:^[ \t]{0,64}|\\n[ \t]{0,64}|\blogin[ \t]{1,16}[^\s\\]{1,256}(?:[ \t\n]|\\n){1,16})password[ \t]{1,16})'
        r'(?![=:]|\*\*\*)((?:\\(?![nt])|["\'](?![\s;&|)]|$)|[^\s"\'\\]){1,1024})'), r'\1***'),
    ('--password / --pass / --token / --auth / --credentials / --cookie / -pass pass:... option', re.compile(
        r'(?i)(?<![A-Za-z0-9_-])(--?(?:password|passwd|pass|passin|passout|passphrase|token|api-key|apikey|api_key|secret'
        r'|client-secret|access-token|auth-token|auth|credentials?|private-key|key-password|storepass|keypass|cookie'
        r'|with-token|oauth2-bearer)(?:=|[ \t]{1,16}))(?![-|&;<>]|\*\*\*)("[^"\n]{0,4096}"|\'[^\'\n]{0,4096}\'|\S{1,4096})'),
     _quoted_stars),
    ('curl -u user:password, -uuser:password, --user, --proxy-user: what is after the colon (user:, a token: the user)',
     re.compile(r'(?<![A-Za-z0-9_-])(-u|-U|--user|--proxy-user)(=|[ \t]{1,16}|)(["\']?)([^\s:"\']{0,256}):'
                r'("[^"\n]{0,1024}"|\'[^\'\n]{0,1024}\'|[^\s"\']{1,1024})?'),
     lambda m: m.group(1) + m.group(2) + m.group(3) + (m.group(4) + ':***' if m.group(5) else '***:')),
    ('curl -d / --data* / -F / --form: a field named like a key (pass=, token=, client_secret=...)', None, data_fields),
    ('-pXXX / -p XXX after mysql, mariadb, sshpass, docker login, 7z...; -P after zip; -a after redis-cli; -N after '
     'ssh-keygen; -b after curl', _PROGS, _prog_flag),
    ('known key shapes: sk-..., ghp_..., github_pat_..., xoxb-..., AKIA..., AIza..., glpat-...', re.compile(
        r'(?<![A-Za-z0-9])(sk-|gh[pousr]_|github_pat_|xox[abprs]-|AKIA|AIza|glpat-)[A-Za-z0-9_-]{12,8192}'), r'\1***'),
)
SECRET_KEY = re.compile(r'(?i)' + SECRET_NAME + r'|' + _JN + _JWORDS + _JN + r'|cookie')


def echo_pipe(s):
    """echo X | docker login --password-stdin, echo X | sudo -S ...: the words of the echo become ***. From each such
    reader back to the pipe before it (within 2 KiB of the same line and command list), then the echo left of it. A line
    that goes on (\\<newline>, |<newline>) counts as the same line."""
    spans, seen, orig = [], set(), s
    s = _CONT.sub(lambda m: ' ' * len(m.group()), s)      # the same length: what is found in s is cut out of orig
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
        return orig
    out, k = [], 0
    for a, b in spans:
        out.append(orig[k:a] + '***')
        k = b
    return ''.join(out) + orig[k:]


def mask_str(s):
    for _, pat, rep in MASKS:
        s = pat.sub(rep, s) if pat else rep(s)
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


def dumps(v):
    try:
        return json.dumps(v, ensure_ascii=False).encode('utf-8')
    except UnicodeEncodeError:       # a lone surrogate (\ud800 in the input): as \u escapes
        return json.dumps(v).encode('ascii')


def shorten(v, cap):
    if isinstance(v, str):
        return v if len(v) <= cap else v[:cap] + CUT
    if isinstance(v, dict):
        return {k: shorten(x, cap) for k, x in v.items()}
    if isinstance(v, list):
        return [shorten(x, cap) for x in v[:64]]
    return v


def fit(v, whole=None, always=False):
    """A masked value cut to INPUT_MAX bytes of JSON: every string cut (half as long each try) until it fits; at last
    {"_cut": the first half of its JSON}. whole: dumps(v) when known. A value that fits already comes back as it is,
    unless always (eca-steps-hook, for a value bound cut: its strings are cut all the same)."""
    whole = dumps(v) if whole is None else whole
    if len(whole) <= INPUT_MAX and not always:
        return v
    cap = INPUT_MAX
    while cap >= 16:
        cap //= 2
        short = shorten(v, cap)
        if len(dumps(short)) <= INPUT_MAX:
            return short
    return {'_cut': whole[:INPUT_MAX // 2].decode('utf-8', 'ignore')}
