# oaicli.py: what the direct llms on an OpenAI-format chat completions endpoint share (aos-spec/llm/impl.md "The three that
# call an upstream directly", "Flags of the direct programs"): the flags (--url and --model required, --key-file or
# --key-env, --fresh, --tell-cwd, --effort, --temperature, --max-tokens, --timeout; for chat completions --response-format and --tool-choice), the key (never printed: *** in all output), one
# POST (10 s to connect, apart from --timeout), the upstream's errors ("too fast" with its wait only when it gives one) and
# main() for llm/openai-text (images: None, text only) and llm/openai-image (images: oaimedia). start (the argv, key and stdin
# part), post and http_check are shared with llm/openai-image-gen too. llm-kernel uses post and answer for a model with
# "openai" in its record: the same error handling.
import http.client, json, os, re, socket, stat, sys, threading, urllib.parse

import aos_args
import llmhelp
import oailib as O
import oaimask

CWD_LINE = ('Your work folder is {}. Give tools file names relative to it, for example "todo.md", with no leading / or $.')      # --tell-cwd
CONNECT_TIMEOUT = 10      # s to connect (and for TLS), counted apart from --timeout (the wait for the answer)
ENV_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
FLAT_HIDDEN = ('(body not shown: read without its NULs to mask the key, it is not JSON but holds a \\, where an '
               'escape could hide the key)')


OAI_VALUE_FLAGS = ('--url', '--model', '--key-file', '--key-env', '--effort', '--temperature', '--max-tokens', '--timeout')
OAI_ROWS = (
    ('--url <endpoint>', 'required: the whole endpoint URL, nothing is appended'),
    ('--model <name>', 'required: the upstream\'s real model name'),
    ('--key-file <file>', 'the key is in this file, readable only by its owner'),
    ('--key-env <variable>', 'the key is in this environment variable'),
    ('--fresh', 'send only this round\'s messages: every round is a new conversation'),
    ('--tell-cwd', 'add a line to the system text that names the folder the tools run in; off when not given'),
    ('--effort <level>', 'the thinking level'),
    ('--temperature <number>', 'sampling temperature'),
    ('--max-tokens <number>', 'maximum output tokens'),
    ('--timeout <seconds>', 'maximum seconds to wait for the answer (default 120)'),
)

CHAT_FLAGS = ('--response-format', '--tool-choice')      # of the llms on chat completions: main() here; not openai-image-gen
CHAT_ROWS = (
    ('--response-format <file>', 'the format the answer is held to: a JSON object in this file, sent as "response_format"'),
    ('--tool-choice <choice>', 'auto, none, required, or the name of the one tool to call; sent only with tools'),
)


class Failed(Exception):
    """A call that cannot be answered: text = the English reason, rc = the exit code (1: try later, 2: a wrong call),
    heard = the upstream answered (an HTTP error, or an error object with HTTP 200): only then a note on images helps.
    kind = its class, never its words (the llm kernel's notices count by it): 'unreachable', 'timeout', 'too fast',
    'HTTP <status>' or 'other'."""

    def __init__(self, text, rc=1, heard=False, kind='other'):
        super().__init__(text)
        self.text, self.rc, self.heard, self.kind = text, rc, heard, kind


def key_bad(key):
    """Why a key cannot go in a header (a blank, a control character, non-ASCII, " or \\), or None. The English never
    holds the key: http.client would print the whole header when it refuses one."""
    if any(not 0x21 <= ord(c) <= 0x7e or c in '"\\' for c in key):
        return ('it holds a blank, a line break, a control character, a non-ASCII character, " or \\ (the key itself is '
                'not printed)')
    return None


def mask(s, key):
    """The key as ***, where it stands and inside a JSON text's strings once decoded (oaimask): an upstream's error body
    may hold it escaped."""
    return oaimask.mask(s, key) if key else s


def post(url, body, key, timeout, where, cancel=None):
    """POST body (JSON) to the whole endpoint url (no path added), the key, when there is one, as "Authorization: Bearer".
    -> (status, {header lowercased: value}, raw bytes), or None when cancel (a threading.Event) is set meanwhile (the
    connection is cut). Raises Failed (1) when it cannot be reached. where: how the url is named in the English."""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ('http', 'https') or not u.hostname:
        raise Failed(f'{where} is not an http:// or https:// URL', 2)
    try:
        port = u.port
    except ValueError:
        raise Failed(f'{where} has a bad port', 2)
    path = (u.path or '/') + (('?' + u.query) if u.query else '')
    head = {'Content-Type': 'application/json'}
    if key:
        head['Authorization'] = 'Bearer ' + key
    data = json.dumps(body, ensure_ascii=False).encode()
    res = {}

    def go():
        cls = http.client.HTTPSConnection if u.scheme == 'https' else http.client.HTTPConnection
        try:
            conn = res['conn'] = cls(u.hostname, port, timeout=CONNECT_TIMEOUT)
            try:
                conn.connect()
            except socket.timeout:
                res['err'], res['kind'] = f'no connection to {where} within {CONNECT_TIMEOUT} s', 'unreachable'
                return
            res['connected'] = True
            conn.sock.settimeout(timeout)
            conn.request('POST', path, data, head)
            r = conn.getresponse()
            res['ok'] = (r.status, {k.lower(): v for k, v in r.getheaders()}, r.read())
        except socket.timeout:
            res['err'], res['kind'] = f'no answer from {where} within {timeout:g} s (--timeout)', 'timeout'
        except (OSError, http.client.HTTPException) as e:
            res['err'] = f'cannot reach {where} ({type(e).__name__}: {e})'
            res['kind'] = 'other' if res.get('connected') else 'unreachable'      # refused, no route, no such host
        except Exception as e:      # e.g. a header http.client refuses: its words may hold the key, so only the type
            res['err'] = f'cannot send to {where} ({type(e).__name__})'
    if cancel is None:
        go()
    else:
        t = threading.Thread(target=go, daemon=True)
        t.start()
        while t.is_alive():
            if cancel.wait(0.05):
                try:
                    res['conn'].sock.shutdown(socket.SHUT_RDWR)
                except (OSError, AttributeError, KeyError):
                    pass
                t.join(2)
                return None
    if 'err' in res or 'ok' not in res:
        raise Failed(mask(res.get('err') or f'cannot send to {where}', key), kind=res.get('kind', 'other'))
    return res['ok']


def wait_of(headers):
    """The wait the upstream asks for, as it gives it ("7 s", "until <date>"), or None: it is never guessed."""
    ms = headers.get('retry-after-ms', '').strip()
    ra = headers.get('retry-after', '').strip()
    if ra:
        return f'{ra} s' if re.fullmatch(r'\d+(\.\d+)?', ra) else f'until {ra}'
    if re.fullmatch(r'\d+(\.\d+)?', ms):
        return f'{float(ms) / 1000:g} s'
    return None


def body_text(raw, key):
    """An upstream's body (bytes) as text, its key masked. Decoded as json.loads(bytes) does (a BOM off, UTF-16 or 32 by
    its first bytes), so a JSON body is judged JSON as it is. But where the key is in its bytes with the NULs taken out
    (as plain bytes in a body read as UTF-16, it would show as mojibake, got back by encoding it again; as UTF-16 or 32,
    either byte order, its letters with NULs between), and the body is not plain UTF-8 with no NUL, it is read as UTF-8
    with every NUL dropped: the key then stands as it is, and is masked. Read so, text that is not JSON but holds a \\
    (UTF-16 JSON with non-ASCII in it) is not shown at all: an escape there (\\u0031) could hide the key from mask."""
    enc = json.detect_encoding(raw)
    flat = raw.replace(b'\0', b'')
    if key and key.encode() in flat and (enc not in ('utf-8', 'utf-8-sig') or flat != raw):
        flat = flat[2:] if flat[:2] in (b'\xff\xfe', b'\xfe\xff') else flat      # a UTF-16 or 32 BOM off too
        t = flat.decode('utf-8-sig', 'replace')
        return FLAT_HIDDEN if '\\' in t and oaimask.is_json(t) is False else mask(t, key)
    return mask(raw.decode(enc, 'replace'), key)


def well_formed(msg):
    """A reply's message as from_reply reads it: an object, content a string or null, tool_calls null or a list of objects
    whose function is an object with arguments a string, an object or null."""
    if not isinstance(msg, dict) or not isinstance(msg.get('content'), (str, type(None))):
        return False
    calls = msg.get('tool_calls')
    if calls is None:
        return True
    if not isinstance(calls, list):
        return False
    for c in calls:
        f = (c.get('function') or {}) if isinstance(c, dict) else None
        if not isinstance(f, dict) or not isinstance(f.get('arguments'), (str, dict, type(None))):
            return False
    return True


def detail(raw, key, n):
    """An upstream's body as one line, its key masked (body_text), cut to n characters: for a failure's English."""
    return ' '.join(body_text(raw, key).split())[:n]


def http_check(got, key, where, what='a chat completions reply'):
    """The upstream's answer (post's result) -> its body as JSON (whatever JSON it is). Raises Failed (1) for an HTTP error
    (429: "too fast", with its wait when it gives one) or a body that is not JSON; what: how the reply is named then."""
    status, headers, raw = got
    if status == 429:
        w = wait_of(headers)
        raise Failed(f'{where} says too fast (HTTP 429){f"; it asks to wait {w} before the next try" if w else ""}: '
                     f'{detail(raw, key, 500)}', heard=True, kind='too fast')
    if status != 200:
        raise Failed(f'HTTP {status} from {where}: {detail(raw, key, 500)}', heard=True, kind=f'HTTP {int(status)}')
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):      # too deeply nested to read is no reply either
        raise Failed(f'not {what} from {where}: {detail(raw, key, 300)}')


def api_error(full, key, where):
    """An error object sent with HTTP 200 is not a reply: raises Failed (1) when full holds one."""
    err = full.get('error') if isinstance(full, dict) else None
    if err:
        m = err.get('message') if isinstance(err, dict) else err
        code = ', '.join(f'{k} {err[k]}' for k in ('type', 'code') if isinstance(err, dict) and err.get(k) not in (None, ''))
        raise Failed(f'{where} answered with an error (HTTP 200){f" ({code})" if code else ""}: '
                     f'{mask(" ".join(str(m).split()), key)[:500]}', heard=True)


def answer(got, key, where):
    """The upstream's answer (post's result) -> (the whole JSON, choices[0].message). Raises Failed (1) as http_check and
    api_error do, or for anything that is not a chat completions reply."""
    full = http_check(got, key, where)
    if isinstance(full, dict) and not full.get('choices'):
        api_error(full, key, where)
    try:
        msg = full['choices'][0]['message']
    except (KeyError, IndexError, TypeError):
        raise Failed(f'not a chat completions reply from {where}: {detail(got[2], key, 300)}')
    if not well_formed(msg):
        raise Failed(f'not a chat completions reply from {where} (its message is malformed): {detail(got[2], key, 300)}')
    return full, msg


def read_key(key_file, key_env):
    """The key from --key-file (readable only by its owner) or --key-env, or None with neither. Raises Failed (2); the
    English names neither the file nor the variable as given (one may be a key put in the wrong place)."""
    if key_file is not None:
        try:
            fd = os.open(key_file, os.O_RDONLY)
        except OSError as e:
            raise Failed(f'the file given with --key-file cannot be read ({type(e).__name__}); nothing was sent', 2)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise Failed('the file given with --key-file is not a file; nothing was sent', 2)
            if st.st_mode & 0o077:
                raise Failed(f'the file given with --key-file is open to others (mode {st.st_mode & 0o777:o}); it must be '
                             'readable only by its owner (chmod 600); nothing was sent', 2)
            with os.fdopen(fd, encoding='utf-8', errors='replace') as fh:
                fd = None
                key = fh.read().strip()
        finally:
            if fd is not None:
                os.close(fd)
        if not key:
            raise Failed('the file given with --key-file is empty; nothing was sent', 2)
        if key_bad(key):
            raise Failed(f'the key in the file given with --key-file cannot be sent: {key_bad(key)}; nothing was sent', 2)
        return key
    if key_env is not None:
        if not ENV_RE.match(key_env):
            raise Failed('--key-env takes the name of an environment variable, and what was given is not a name '
                         '(not printed); nothing was sent', 2)
        key = os.environ.get(key_env, '').strip()
        if not key:
            raise Failed('the environment variable given with --key-env is not set or empty; nothing was sent', 2)
        if key_bad(key):
            raise Failed(f'the key in the environment variable given with --key-env cannot be sent: {key_bad(key)}; '
                         'nothing was sent', 2)
        return key
    return None


def this_round(history):
    """--fresh: only the messages after the last answered round (an agent's last assistant message of a round carries
    "ids"), so the model sees this round alone."""
    last = -1
    for i, e in enumerate(history):
        if isinstance(e, dict) and e.get('role') == 'assistant' and 'ids' in e:
            last = i
    return history[last + 1:]


def with_media(req):
    """"stdin may carry other keys" in aos-spec/llm: where the call carries images (a non-empty "media"), in the whole
    history as received and in the copies an agent adds in "round" -> ['history message 3', 'round item 1', ...]."""
    out = []
    for key, what in (('history', 'history message'), ('round', 'round item')):
        v = req.get(key)
        for n, e in enumerate(v if isinstance(v, list) else [], 1):
            if isinstance(e, dict) and e.get('media'):
                out.append(f'{what} {n}')
    return out


def tell_cwd(req):
    """--tell-cwd: the request with the work folder's line after its system text. An llm runs in the folder its agent's tools run in. A call
    without tools (a summary) stays as it is."""
    if not req.get('tools'):
        return req
    text = req.get('system') or ''
    return dict(req, system=text + ('\n' if text and not text.endswith('\n') else '') + CWD_LINE.format(os.getcwd()))


def read_format(path):
    """The JSON object in the file given with --response-format. Raises Failed (2)."""
    try:
        with open(path, encoding='utf-8') as fh:
            v = json.load(fh)
    except (OSError, ValueError, RecursionError) as e:
        raise Failed(f'the file given with --response-format cannot be read as JSON ({type(e).__name__}: {e}); nothing was sent', 2)
    if not isinstance(v, dict):
        raise Failed('the file given with --response-format does not hold a JSON object; nothing was sent', 2)
    return v


def tool_choice(word, tools):
    """--tool-choice as chat completions takes it. A name that is not among tools (as sent) raises Failed (2)."""
    if word in ('auto', 'none', 'required'):
        return word
    names = [t['function']['name'] for t in tools]
    if word not in names:
        raise Failed(f'--tool-choice is auto, none, required or the name of a tool of this call ({", ".join(names)}), not "{word}"; '
                     'nothing was sent', 2)
    return {'type': 'function', 'function': {'name': word}}


def parser(prog, more=()):
    p = aos_args.AP(prog, allow_abbrev=False)
    for f in more:
        p.add_argument(f)
    for f in ('--url', '--model', '--key-file', '--key-env', '--effort'):
        p.add_argument(f)
    p.add_argument('--fresh', action='store_true')
    p.add_argument('--tell-cwd', action='store_true')
    p.add_argument('--temperature', type=float)
    p.add_argument('--max-tokens', type=int)
    p.add_argument('--timeout', type=float, default=120)
    return p


def start(prog, images=None, flags=(), rows=()):
    """What every direct llm does first: "help", the flags, the key, stdin read and checked, --fresh. -> (flags, key, the
    request, off, die): off = the messages --fresh left out before the request's history (the numbers in the English
    count the whole history); die(msg, rc) prints the reason on stdout (never the key) and exits. images: None (the llm takes
    only text: a call carrying images is refused, 2) or the oaimedia module. flags, rows: value flags of this llm alone and their help."""
    key = None
    if llmhelp.answer(sys.argv[1:], OAI_ROWS + tuple(rows), OAI_VALUE_FLAGS + tuple(flags)):      # "help" in aos-spec/llm/main: before any flag is checked or stdin read
        sys.exit(0)

    def die(msg, rc=1):
        print(mask(f'{prog}: {msg}', key))     # the reason on stdout ("Exit code" in aos-spec/llm); never the key
        sys.exit(rc)
    usage = (f'usage: {prog} --url <endpoint> --model <name> [--key-file <file> | --key-env <variable>] [--fresh] [--tell-cwd] '
             '[--effort E] [--temperature T] [--max-tokens N] [--timeout S]' + ''.join(f' [{u.split(" ")[0]} {u.split(" ")[1]}]' for u, _ in rows))
    try:
        a = parser(prog, flags).parse_args()
    except aos_args.UsageError as e:
        die(f'{e.why}; {usage}', 2)
    if not a.url:
        die('no --url given: give the whole endpoint URL, for example --url http://localhost:4000/v1/chat/completions '
            f'(there is no default; nothing is added to it); {usage}', 2)
    if not a.model:
        die(f'no --model given: give the upstream\'s real model name; {usage}', 2)
    if a.model.startswith('-') or any(c.isspace() for c in a.model):
        die('a --model name cannot start with "-" or have blanks or TABs in it', 2)
    if a.key_file is not None and a.key_env is not None:
        die('give --key-file or --key-env, not both', 2)
    if not a.timeout > 0:
        die('--timeout is a number of seconds above 0', 2)
    try:
        key = read_key(a.key_file, a.key_env)
    except Failed as e:
        die(e.text, e.rc)
    try:
        req = json.load(sys.stdin)
    except (ValueError, UnicodeDecodeError) as e:
        die(f'stdin is not JSON: {e}', 2)
    if not isinstance(req, dict) or not isinstance(req.get('history') or [], list) \
            or not all(isinstance(e, dict) for e in req.get('history') or []):
        die('stdin must be {"system", "history": [message, ...], "tools"}', 2)
    ns = O.textless(req.get('history') or [])
    if ns:
        die(O.textless_why(ns), 2)
    if not isinstance(req.get('tools') or [], list) or not all(isinstance(t, dict) for t in req.get('tools') or []):
        die('stdin "tools" must be a list of tool definitions (objects)', 2)
    if images is None:       # the whole history as received, before --fresh trims it (aos-spec/llm main)
        got = with_media(req)
        if got:
            die(f'{", ".join(got)} carr{"ies" if len(got) == 1 else "y"} images ("media"), and this llm takes only text: '
                'nothing was sent. Take those images away, or use an llm that takes images (llm/openai-image).', 2)
    off = 0       # --fresh sends the last messages only: they are numbered as the whole history counts them
    if a.fresh and isinstance(req.get('round'), list):
        h = this_round(req.get('history') or [])
        off = len(req.get('history') or []) - len(h)
        req = dict(req, history=h)     # a call with no "round" (a summary) goes whole
    if a.tell_cwd:
        req = tell_cwd(req)
    return a, key, req, off, die


def main(prog, images=None):
    """A direct llm on chat completions: start, one POST, the reply on stdout. images: None (openai-text) or the oaimedia
    module (openai-image)."""
    a, key, req, off, die = start(prog, images, CHAT_FLAGS, CHAT_ROWS)
    try:
        msgs = O.to_messages(req, images.user_content if images else None)
    except O.MediaError as e:
        die(images.refused(e, off) if images else str(e), 2)
    note = images.media_note(req.get('history') or [], off) if images else ''
    body = {'model': a.model, 'messages': msgs}
    tools = O.to_tools(req.get('tools'))
    if tools:
        body['tools'] = tools
    if a.effort:
        body['reasoning_effort'] = a.effort
    if a.temperature is not None:
        body['temperature'] = a.temperature
    if a.max_tokens is not None:
        body['max_tokens'] = a.max_tokens
    try:
        if a.response_format is not None:
            body['response_format'] = read_format(a.response_format)
        if a.tool_choice is not None and tools:
            body['tool_choice'] = tool_choice(a.tool_choice, tools)
        full, msg = answer(post(a.url, body, key, a.timeout, a.url), key, a.url)
    except Failed as e:
        die(e.text + (note if e.heard else ''), e.rc)
    print(mask(json.dumps(O.from_reply(full, msg), ensure_ascii=False), key))
