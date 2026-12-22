# aos_wire.py: the wire format of a request, both sides: the first line, the reply in frames o, e, x, the line when it is not whole.
# The first line: argv_line, read_argv_line; frames: frame, trailer, Unframe, unframe.
import json, os, re


ERR = 'error: '      # err_text's prefix (bad_line_text uses err_text)


class LineError(ValueError):
    """The first line (the argv) of a call over .sock or .in/.out is not well formed ("The first line" in aos-spec/base/req)."""


BAD_LINE_RC = 2      # a first line that is not well formed: nothing done, exit 2 (the spec says "not 0"; 2 is ours)
_JSON = json.JSONDecoder()      # strict: a raw control character inside a quoted argument is not a JSON string


def _quoted(a):
    """The caller's side of "The first line" in aos-spec/base/req: an argument with a blank (any white space: TAB,
    newline too), an empty one, or one starting with " is written as a JSON string; any other as it is."""
    if a == '' or a.startswith('"') or any(ch.isspace() for ch in a):
        return json.dumps(a, ensure_ascii=False)
    return a


def argv_line(argv):
    """The caller's side of "The first line" in aos-spec/base/req: the first line written to .sock or .in -- the arguments joined with
    one blank, each written by _quoted, then a newline. Bytes. read_argv_line reads it back to the same list."""
    return (' '.join(_quoted(a) for a in argv) + '\n').encode()


def read_argv_line(line):
    """The receiving side of "The first line" in aos-spec/base/req: the first line (str, its newline taken off or not)
    -> the argv list. Arguments are split on white space (a run of it is one gap, any at the ends is nothing: as it
    always was); a piece that starts with " is read as a JSON string up to its closing ", which must be followed by
    white space or the end of the line; a " anywhere else is a plain character (a"b is a"b). Raises LineError (English)
    when the quote is not closed, the closing " is followed by another character, or an escape is wrong -- also for an
    argument that would hold a NUL or a lone surrogate (\\u0000, \\ud800-\\udfff: no program can be given that; ours)."""
    line = line[:-1] if line.endswith('\n') else line
    argv, i, n = [], 0, len(line)
    while True:
        while i < n and line[i].isspace():
            i += 1
        if i >= n:
            return argv
        if line[i] != '"':
            j = i
            while j < n and not line[j].isspace():
                j += 1
            argv.append(line[i:j])
            i = j
            continue
        try:
            s, j = _JSON.raw_decode(line, i)
        except ValueError as e:
            what = getattr(e, 'msg', str(e))
            what = what[:-3] if what.endswith(' at') else what      # "Invalid control character at"
            if what.startswith('Unterminated string'):
                raise LineError(f'argument {len(argv) + 1} (character {i + 1}): its opening " is not closed before the '
                                'end of the line') from None
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): not a valid JSON string ({what} at '
                            f'character {getattr(e, "pos", i) + 1})') from None
        if j < n and not line[j].isspace():
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): its closing " is followed by '
                            f'{line[j]!r} at character {j + 1}; a blank or the end of the line must come next') from None
        if '\0' in s or any(0xd800 <= ord(ch) <= 0xdfff for ch in s):
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): holds a NUL or a lone surrogate, which no '
                            'program can be given as an argument')
        argv.append(s)
        i = j


def bad_line_text(why):
    """What the side that receives says about a first line that is not well formed ("The first line" in aos-spec/base/req): nothing was done."""
    return err_text(f'the first line (the argv) is not well formed: {why}. Nothing was done. An argument with a blank, '
                    f'a newline or a leading ", or an empty one, is written as a JSON string ("a b", "", "say \\"hi\\""); '
                    'only double quotes count ("The first line" in aos-spec/base/req)')


def err_text(text):
    """The stdout of a failed command: line 1 starts with "error: " (added unless it is there already). Only a habit of
    ours: the exit code tells failure, over .sock and .in/.out too."""
    text = text if text.endswith('\n') else text + '\n'
    return text if text.startswith(ERR) else ERR + text


def one_line(text, n=None):
    """Newlines and runs of blanks become one blank (a reason that has to fit on one line); cut at n characters."""
    t = ' '.join(str(text).split())
    return t if n is None else t[:n]


NO_TRAILER = 125     # "Incomplete reply" in aos-spec/base/req: the reply is not whole (no closing frame, not in frames) -> the caller's own exit code
HEAD_MAX = 32        # a frame head ("o 12\n") is at most 32 bytes, its newline in
N_MAX = 2147483647   # the largest n of an o or e frame; more is a head not understood
CHUNK = 65536        # ours: a sender cuts what it writes into frames of at most this much (not in the spec)
HEAD_RE = re.compile(rb'([oex]) (0|[1-9][0-9]*)\n')


# ----- "Exit codes and frames" in aos-spec/base/req: the reply in frames "o n\n<n bytes>" (stdout), "e n\n<n bytes>" (stderr), last "x N\n" (the closing frame) -----

def trailer(rc):
    """The closing frame a server sends last: "x N\n", N the exit code (decimal 0-255; anything else is sent as 1)."""
    return b'x %d\n' % (rc if isinstance(rc, int) and 0 <= rc <= 255 else 1)


def frame(kind, b):
    """One o or e frame (kind b'o' or b'e') holding b; b'' for no bytes (a frame of 0 bytes means nothing)."""
    return b'%s %d\n' % (kind, len(b)) + b if b else b''


class Unframe:
    """The caller's side ("How the caller receives"), as the reply comes: feed(b) hands the data of o frames to out and of e frames to err
    (to out when err is None) at once, not waiting for a frame to be whole. end() -> (N, None) when the reply ended right
    after its closing frame, else (None, why) -- why is None when it just ended before the closing frame, or an English
    reason when it is not in frames (a head not understood, bytes after the closing frame). last: the last byte handed
    on (to either), for whoever adds a line after it."""
    def __init__(self, out, err=None):
        self.out, self.err = out, err or out
        self.head, self.left, self.kind, self.n, self.bad, self.last = b'', 0, None, None, None, b''

    def feed(self, b):
        i, nb = 0, len(b)
        while i < nb and self.bad is None:
            if self.n is not None:
                self.bad = 'there are bytes after its closing frame'
            elif self.left:
                take = b[i:i + self.left]
                i += len(take)
                self.left -= len(take)
                (self.out if self.kind == b'o' else self.err)(take)
                self.last = take[-1:]
            else:
                j = b.find(b'\n', i, i + HEAD_MAX - len(self.head))
                if j < 0:
                    self.head += b[i:i + HEAD_MAX - len(self.head)]
                    i = nb
                    if len(self.head) >= HEAD_MAX:
                        self.bad = f'a frame head longer than {HEAD_MAX} bytes'
                    continue
                head, self.head, i = self.head + b[i:j + 1], b'', j + 1
                m = HEAD_RE.fullmatch(head)
                k, v = (m.group(1), int(m.group(2))) if m else (None, None)
                if m is None or (k == b'x' and v > 255) or v > N_MAX:
                    self.bad = f'a frame head not understood: {head[:HEAD_MAX]!r}'
                elif k == b'x':
                    self.n = v
                else:
                    self.kind, self.left = k, v

    def end(self):
        if self.bad is not None:
            return None, self.bad
        if self.n is None:
            return None, None
        return self.n, None


def unframe(b):
    """A whole reply (bytes) -> (N or None, why, the o data, the e data, both in the order they came). N and why as
    Unframe.end()."""
    o, e, both = [], [], []
    u = Unframe(lambda x: (o.append(x), both.append(x)), lambda x: (e.append(x), both.append(x)))
    u.feed(b)
    n, why = u.end()
    return n, why, b''.join(o), b''.join(e), b''.join(both)


def root_of(target):
    """The root a .sock / .in-.out target belongs to (N/.sock, N.sock, N/., N. -> N): where its log would be, if it keeps
    one (N/log or N/log.*, "Finding the file" in aos-spec/proc/log; none unless asked with --log, "exec --log" in
    aos-spec/proc/kernel/log)."""
    for suf in ('/.sock', '.sock', '/.', '.'):
        if target.endswith(suf):
            return target[:-len(suf)]
    return target


def no_trailer_text(target, newline_first=False, root=None, why=None):
    """The English line a caller adds when a reply is not whole (on a line of its own): it ended without its closing
    frame, or (why given) it is not in frames. root: the root the caller was given; when that root is itself the socket
    file ("sock" in aos-spec/base/req), there is no root folder to find a log in, so no log path is made up."""
    what = (f'is not in frames ({why})' if why else 'ended without its closing frame "x N"')
    head = (('\n' if newline_first else '') +
            f'the reply from {target} {what} (request spec "Incomplete reply"), so this call counts as failed (exit {NO_TRAILER}). '
            'The other side may have crashed or cut the reply short' + (', or speaks an older format; ' if why else '; '))
    if root is not None and os.path.abspath(root) == target:
        return head + 'the root is itself a socket file, so there is no <root>/log to point at; ask whoever runs it.\n'
    r = os.path.abspath(root) if root is not None else root_of(target)     # a .sock the meta "mapping" points at: X's log
    return head + f'see its log, if it keeps one: aos req {r} log\n'
