# aoswire.py: the wire format of a request (shared by the side that sends and the side that receives) -- the first line (argv_line, read_argv_line), the trailer "\0exit N\n" (trailer, split_trailer, Untrail) and the English line when it is missing.
import json, os, re


ERR = 'error: '      # err_text's prefix (bad_line_text uses err_text)


class LineError(ValueError):
    """The first line (the argv) of a call over .sock or .in/.out is not well formed (request spec, rule 3a)."""


BAD_LINE_RC = 2      # a first line that is not well formed: nothing done, exit 2 (rule 3a says "not 0"; ours, round 17)
_JSON = json.JSONDecoder()      # strict: a raw control character inside a quoted argument is not a JSON string


def _quoted(a):
    """Rule 3a, the caller: an argument with a blank (any white space: TAB, newline too), an empty one, or one starting
    with " is written as a JSON string; any other as it is."""
    if a == '' or a.startswith('"') or any(ch.isspace() for ch in a):
        return json.dumps(a, ensure_ascii=False)
    return a


def argv_line(argv):
    """Rule 3a (request spec), the caller's side: the first line written to .sock or .in -- the arguments joined with
    one blank, each written by _quoted, then a newline. Bytes. read_argv_line reads it back to the same list."""
    return (' '.join(_quoted(a) for a in argv) + '\n').encode()


def read_argv_line(line):
    """Rule 3a, the side that receives: the first line (str, its newline taken off or not) -> the argv list. Arguments
    are split on white space (a run of it is one gap, any at the ends is nothing: as it always was); a piece that starts
    with " is read as a JSON string up to its closing ", which must be followed by white space or the end of the line;
    a " anywhere else is a plain character (a"b is a"b). Raises LineError (English) when the quote is not closed, the
    closing " is followed by another character, or an escape is wrong -- also for an argument that would hold a NUL or
    a lone surrogate (\\u0000, \\ud800-\\udfff: no program can be given that; ours, round 17)."""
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
    """What the side that receives says about a first line that is not well formed (rule 3a): nothing was done."""
    return err_text(f'the first line (the argv) is not well formed: {why}. Nothing was done. An argument with a blank, '
                    f'a newline or a leading ", or an empty one, is written as a JSON string ("a b", "", "say \\"hi\\""); '
                    'only double quotes count (request spec, rule 3a)')


def err_text(text):
    """The stdout of a failed command: line 1 starts with "error: " (added unless it is there already). Only a habit of
    ours since call format v0.0.9: the exit code tells failure, over .sock and .in/.out too."""
    text = text if text.endswith('\n') else text + '\n'
    return text if text.startswith(ERR) else ERR + text


def one_line(text, n=None):
    """Newlines and runs of blanks become one blank (a reason that has to fit on one line); cut at n characters."""
    t = ' '.join(str(text).split())
    return t if n is None else t[:n]


NO_TRAILER = 125     # call format v0.0.9 rule 6: the reply ended without its trailer -> the caller's own exit code
HOLD = 16            # a streaming caller holds back the last 16 bytes until the reply ends (the trailer is at most 10)
TRAILER_RE = re.compile(rb'\0exit (0|[1-9][0-9]{0,2})\n')


# ----- rule 6 (v0.0.9): the trailer "\0exit N\n" at the very end of a reply handed over -----

def trailer(rc):
    """What a server sends last: NUL, "exit", a blank, N (decimal 0-255), a newline."""
    return b'\0exit %d\n' % (rc if isinstance(rc, int) and 0 <= rc <= 255 else 1)


def split_trailer(b):
    """(content, N) when b ends with a well-formed trailer, else (b, None). Only the last trailer counts: the last NUL in
    the last HOLD bytes; N over 255, a leading 0 or anything after it = no trailer. The same bytes inside the content
    stay content."""
    i = b.rfind(b'\0', max(0, len(b) - HOLD))
    if i < 0:
        return b, None
    m = TRAILER_RE.fullmatch(b, i)
    if not m or int(m.group(1)) > 255:
        return b, None
    return b[:i], int(m.group(1))


class Untrail:
    """A streaming caller's side of rule 6: pass the reply on as it comes, holding back what may still turn out to be the
    trailer until the end: only from the last NUL among the last HOLD bytes on (a trailer starts with a NUL and is at most
    10 bytes), so a short answer line with no NUL near it goes out at once (chat over .sock stays live).
    end() -> the exit code: N, or NO_TRAILER after writing the English note."""
    def __init__(self, write, target, root=None):
        self.write, self.target, self.root, self.buf, self.last = write, target, root, b'', b''

    def feed(self, b):
        self.buf += b
        i = self.buf.rfind(b'\0', max(0, len(self.buf) - HOLD))
        out, self.buf = (self.buf, b'') if i < 0 else (self.buf[:i], self.buf[i:])
        if out:
            self.last = out[-1:]
            self.write(out)

    def end(self):
        body, n = split_trailer(self.buf)
        if body:
            self.write(body)
            self.last = body[-1:]
        if n is not None:
            return n
        self.write(no_trailer_text(self.target, self.last not in (b'', b'\n'), self.root).encode())
        return NO_TRAILER


def root_of(target):
    """The root a .sock / .in-.out target belongs to (N/.sock, N.sock, N/., N. -> N): where its log would be, if it keeps
    one (proc rule 10: N/log or N/log.*; since 12-14 none unless asked with --log, kernel rule 38)."""
    for suf in ('/.sock', '.sock', '/.', '.'):
        if target.endswith(suf):
            return target[:-len(suf)]
    return target


def no_trailer_text(target, newline_first=False, root=None):
    """The English line a caller adds when a reply ended without its trailer (on a line of its own). root: the root the
    caller was given; when that root is itself the socket file (call format rule 3a), there is no root folder to find a
    log in, so no log path is made up (user-advice 12-07, AI-decided)."""
    head = (('\n' if newline_first else '') +
            f'the reply from {target} ended without its closing "exit N" (request spec, rule 6), so this call '
            f'counts as failed (exit {NO_TRAILER}). The other side may have crashed or cut the reply short; ')
    if root is not None and os.path.abspath(root) == target:
        return head + 'the root is itself a socket file, so there is no <root>/log to point at; ask whoever runs it.\n'
    r = os.path.abspath(root) if root is not None else root_of(target)     # a .sock the meta "mapping" points at: X's log
    return head + f'see its log, if it keeps one: aos req {r} log\n'


def untrail_text(target, b, root=None):
    """A whole reply (bytes) -> (exit code, text): N and the content, or NO_TRAILER and the content plus the note."""
    body, n = split_trailer(b)
    text = body.decode('utf-8', 'replace')
    if n is not None:
        return n, text
    return NO_TRAILER, text + no_trailer_text(target, bool(text) and not text.endswith('\n'), root)
