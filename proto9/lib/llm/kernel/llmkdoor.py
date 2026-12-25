# llmkdoor.py: the llm part's door X/llm/door/ and its .sock, the small entrance for procs shut in a box: its words, who calls, what stdin may carry.
# aos-spec/llm/kernel/door. Whoever reaches the ordinary .sock can do everything there (a hook runs a program outside the box, hold stops
# everybody, a picture path is opened with L's rights), so the door takes only call, models, presets, status and help, and of a call's stdin
# only what a conversation needs, written anew. A mixin of llmkpart.LLMPart.
import json, os, re

import aos_boxof
import aos_lib as L
import oaicli as C
import proclib as P
from aos_args import CALLER_MAX, caller_fit
from aos_serve import _Every
from humandesk import ID_RE      # a message id: an llm behind may use it as a file name, as human-llm does
from llmkbase import HELP, Bad, caller
from llmkwords import full

DOOR_LINE = 16 << 10   # ours: the first line of a call on the door is at most 16 KiB (a --from of CALLER_MAX bytes fits, written as \uXXXX too),
DOOR_WAIT = 10         # and comes within 10 s;
DOOR_CONNS = 64        # ours: at most 64 calls at once on the door (more: closed unread)
EFFORT_RE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_-]{0,31}')     # ours: --effort goes into the argv of the llm behind
WORD_MAX = 512         # ours: "id" and "name" of a message are text to the model, not files ("from" too: a root, so as long as a root may be)
WORD_SHOWN = 40        # ours: the refused word is cut to 40 characters in the reply and the log
ROLES = ('user', 'assistant', 'tool')
REFS = ('$ref', '$dynamicRef', '$recursiveRef')      # a validator behind may fetch what these point at
NOTHING = 'nothing was sent'

_refused = _Every()


def _text(v):
    return v is None or isinstance(v, str)


def _word(v):
    return v is None or (isinstance(v, str) and len(v) <= WORD_MAX) or (isinstance(v, (int, float)) and not isinstance(v, bool))


def _from(v):
    return v is None or (isinstance(v, str) and len(v) <= CALLER_MAX)


def _id(v):
    return isinstance(v, str) and ID_RE.fullmatch(v) is not None


def _list(v):
    return v is None or isinstance(v, list)      # null is read as no list, as on the other sock


def _any(v):
    return True


# The allow list: place -> {key: (is the value right, what it must be)}. A key not here is left out.
LIST = (_list, 'a list or null')
WORD = (_word, f'a string (at most {WORD_MAX} characters), a number or null')
TEXT = (_text, 'a string or null')
FROM = (_from, f'a string (at most {CALLER_MAX} characters) or null')
AN_ID = 'a message id (1 to 64 of A-Z a-z 0-9 _ - . and not starting with ".")'
ALLOWED = {
    'top': {'system': TEXT, 'history': LIST, 'tools': LIST, 'round': LIST, 'agent': (_any, '')},      # "agent": clean checks it
    'message': {'role': (lambda v: v in ROLES, 'user, assistant or tool'), 'text': TEXT, 'id': WORD, 'name': WORD, 'from': FROM,
                'ok': (lambda v: isinstance(v, bool), 'true or false'),
                'ids': (lambda v: isinstance(v, list) and all(map(_id, v)), f'a list, each {AN_ID}'), 'calls': LIST},
    'call': {'id': WORD, 'name': WORD, 'args': (_any, '')},
    'round': {'id': (_id, AN_ID), 'text': TEXT, 'from': FROM},
    'tool': {'name': (lambda v: isinstance(v, str), 'a string'), 'description': TEXT,
             'inputSchema': (lambda v: v is None or isinstance(v, dict), 'an object or null')},
}


def box_of(pid):
    """Who calls on the door -> '' in no box; else the name of its box, fit for --from ('?': in a box nobody can name)."""
    name = ''
    try:
        if pid:
            name = aos_boxof.boxed_in(pid)
        if not name:      # '' is also "cannot be told": in no box only when it is seen to share our mount namespace
            if pid and os.path.samefile(f'/proc/{pid}/ns/mnt', '/proc/self/ns/mnt'):
                return ''
            return '?'
    except OSError:
        return '?'
    return caller_fit(name)


def check_effort(v):
    """The call's own --effort (not a preset's: that one is L's list's); None: not given."""
    if v is not None and not EFFORT_RE.fullmatch(v):
        raise Bad(f'--effort at this door is 1 to 32 of A-Z a-z 0-9 _ -, not starting with "-": {NOTHING}')


def _pick(obj, place, kind):
    """The object obj cut down to the keys of ALLOWED[kind], each value checked; place: how an error names it."""
    if not isinstance(obj, dict):
        raise Bad(f'{place} must be an object: {NOTHING}')
    out = {}
    for k, v in obj.items():
        if k in ALLOWED[kind]:
            right, what = ALLOWED[kind][k]
            if not right(v):
                raise Bad(f'{place}: "{k}" must be {what}: {NOTHING}')
            out[k] = v
    return out


def _message(e, n):
    place = f'stdin history message {n}'
    out = _pick(e, place, 'message')
    if 'role' not in out:
        raise Bad(f'{place}: "role" must be {ALLOWED["message"]["role"][1]}: {NOTHING}')
    if out.get('calls') is not None:      # an item that is no object is left out, as L does itself (oailib.walk)
        out['calls'] = [_pick(c, f'{place}, call {i}', 'call') for i, c in enumerate(out['calls'], 1) if isinstance(c, dict)]
    return out


def _tool(t, n):
    place = f'stdin tools item {n}'
    out = _pick(t, place, 'tool')
    todo = [out.get('inputSchema')]
    while todo:      # a stack, no recursion: the schema may be nested as deep as JSON can be read
        v = todo.pop()
        if isinstance(v, dict):
            for k in REFS:
                if isinstance(v.get(k), str) and not v[k].startswith('#'):      # no string: a property of that name
                    raise Bad(f'{place}: "{k}" in "inputSchema" may only point into itself (start with "#"): {NOTHING}')
            todo += v.values()
        elif isinstance(v, list):
            todo += v
    return out


def _no_pictures(req):
    """A picture is a path L would open with its own rights: refused before anything looks at it."""
    places = C.with_media(req) + (['the top of stdin'] if req.get('media') else [])
    if not places:
        return
    nums = sorted((int(p.rsplit(' ', 1)[1]) for p in places if p.startswith('history message ')), reverse=True)
    hint = f' (an agent takes them away with {", then ".join(f"agent history rm {n}" for n in nums)}, highest number first)' if nums else ''
    raise Bad(f'no pictures at this door: "media" in {", ".join(places)}: {NOTHING}{hint}')


def clean(req, who):
    """req (a call's stdin, past oailib.shape_why) -> a new dict of the allowed keys only; raises Bad. who: the name of the
    caller's box ('' in none): it is "agent", whatever came."""
    _no_pictures(req)
    out = _pick(req, 'stdin', 'top')
    if out.get('history') is not None:
        out['history'] = [_message(e, n) for n, e in enumerate(out['history'], 1)]
    if out.get('round') is not None:
        out['round'] = [_pick(e, f'stdin round item {n}', 'round') for n, e in enumerate(out['round'], 1)]
    if out.get('tools') is not None:
        out['tools'] = [_tool(t, n) for n, t in enumerate(out['tools'], 1)]
    if who:
        out['agent'] = who
    elif 'agent' in out:
        caller(out, '-')      # a name, also when --from wins over it: it goes on to the model behind
    return out


def raw_of(req):
    """The stdin the model behind gets: written anew from what passed, so a key given twice is read one way by all."""
    try:
        try:
            return json.dumps(req, ensure_ascii=False).encode('utf-8')
        except UnicodeEncodeError:      # a lone surrogate (from a \ud800 in the JSON) has no UTF-8: keep it escaped
            return json.dumps(req, ensure_ascii=True).encode('utf-8')
    except RecursionError:
        raise Bad(f'stdin is nested too deep: {NOTHING}') from None


def _door_row(row):
    """A row of llmkbase.HELP as it holds at the door."""
    if L.word_of(row) == 'help':
        return row[0], row[1] + '; one leading "llm" before a word is taken too ("llm call" is "call")', *row[2:]
    if L.word_of(row) != 'call':
        return row
    here = {'--from <name>': 'who calls, from a caller in no box; a caller in a box is named by its box, whatever this says',
            'stdin': 'the conversation, JSON: only the keys of a conversation are passed on; no pictures'}
    return row[0], row[1], [(k, here.get(k, text)) for k, text in row[2]]


DOOR_HELP = [_door_row(r) for w in ('models', 'presets', 'status', 'call', 'help') for r in HELP if L.word_of(r) == w]


class DoorMixin:
    """The door of the llm part (a mixin of llmkpart.LLMPart)."""

    def door_dir(self):
        return os.path.join(self.dir, 'door')

    def door_open(self):
        """Make the folder X/llm/door/ and serve its .sock. The folder stays when L stops: a box is given the folder, so it
        sees the new .sock of the next start. It cannot be opened: one log line, L runs without it."""
        d = self.door_dir()
        try:
            if os.path.islink(d) or (os.path.lexists(d) and not os.path.isdir(d)):
                os.unlink(d)
            os.makedirs(d, exist_ok=True)
            lim = L.SockLimits(line_max=DOOR_LINE, wait=DOOR_WAIT, conns=DOOR_CONNS)
            self.door_srv = L.serve(os.path.join(d, '.sock'), self.door_dom, self.DOMAIN, lim)
        except OSError as e:
            self.log(f'its door {d} cannot be opened ({e.strerror or e}): running without it')

    def door_dom(self, argv, stdin, out):
        try:
            return self.door_dom1(argv, stdin, out)
        except L.UsageError as e:
            return P.reply(out, 2, self.fail_text(str(e)))

    def door_dom1(self, argv, stdin, out):
        if argv[:1] == ['llm']:      # one leading "llm", so the llm line of the other sock works here too
            argv = argv[1:]
        rc = L.help_at(argv, DOOR_HELP, out)
        if rc is not None:
            return rc
        word, rest = argv[0] if argv else '', argv[1:]
        if word == 'call':
            return self.call(rest, stdin, out, door=box_of(L.peer_pid()))
        if word == 'models' and rest not in ([], ['-j']):
            raise L.UsageError('llm models takes only -j (nothing done)')
        if word in ('presets', 'status') and rest:
            raise L.UsageError(f'llm {word} takes no arguments (nothing done)')
        if word in ('models', 'presets', 'status'):
            return self.dom(argv, stdin, out)
        return self.door_refused(word, out)

    def door_refused(self, word, out):
        """A word the door does not take: exit 2, and one log line at most once a minute: who and the word, no content."""
        word = ''.join(c if c.isprintable() else '?' for c in word[:WORD_SHOWN])
        pid = L.peer_pid()
        box = box_of(pid)
        who = box if box not in ('', '?') else f'pid {pid}'
        _refused.say(self.DOMAIN, f'its door refused "{word}" from {full(who)}')
        return P.reply(out, 2, self.fail_text(f'its door {self.door_dir()} takes only call, models, presets, status and help, '
                                              f'not "{word}": nothing was done'))
