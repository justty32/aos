# aosargs.py: the words of a call (from aoslib.py, 12-09: the 300-line limit) -- the argparse that raises (UsageError, AP), words and flags (parse_words, agent rule 1), base spec call rule 3a's first line (argv_line, read_argv_line, LineError), the "error: " habit (err_text), one_line, the absolute-path check (path_check).
import argparse, json


ERR = 'error: '      # our habit only (no longer how a failure is told: that is the exit code, call format v0.0.9 rule 6)


class UsageError(Exception):
    pass


class AP(argparse.ArgumentParser):
    """argparse that raises UsageError instead of printing to stderr and exiting (a server must not exit)."""
    def __init__(self, prog, **kw):
        super().__init__(prog=prog, add_help=False, **kw)

    def error(self, message):
        raise UsageError(f'{self.prog}: {message}\n{self.format_usage().strip()}')

    def exit(self, status=0, message=None):
        raise UsageError(message or self.format_usage().strip())


def parse_words(p, argv, key='text'):
    """Words on argv (hole 179, choice a; agent 0.4.0 rule 1; agent say/ask, and the same for every subcommand that
    takes words: goal set, mail send, compact): a word starting with "-" is a flag wherever it is (a flag with a value
    eats the next word), the other words are the words; after the first "--" all is words. p has a positional key
    (nargs="*"). argparse's parse_intermixed_args does not keep what follows "--" as words (Python 3.12), so that part
    is cut off first."""
    head, tail = (argv[:argv.index('--')], argv[argv.index('--') + 1:]) if '--' in argv else (argv, [])
    a = p.parse_intermixed_args(head)
    setattr(a, key, list(getattr(a, key)) + list(tail))
    return a


class LineError(ValueError):
    """The first line (the argv) of a call over .sock or .in/.out is not well formed (base spec 0.4.0, call rule 3a)."""


BAD_LINE_RC = 2      # a first line that is not well formed: nothing done, exit 2 (rule 3a says "not 0"; ours, round 17)
_JSON = json.JSONDecoder()      # strict: a raw control character inside a quoted argument is not a JSON string


def _quoted(a):
    """Rule 3a, the caller: an argument with a blank (any white space: TAB, newline too), an empty one, or one starting
    with " is written as a JSON string; any other as it is."""
    if a == '' or a.startswith('"') or any(ch.isspace() for ch in a):
        return json.dumps(a, ensure_ascii=False)
    return a


def argv_line(argv):
    """Rule 3a (base spec 0.4.0), the caller's side: the first line written to .sock or .in -- the arguments joined with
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
                    'only double quotes count (base spec, call rule 3a)')


def err_text(text):
    """The stdout of a failed command: line 1 starts with "error: " (added unless it is there already). Only a habit of
    ours since call format v0.0.9: the exit code tells failure, over .sock and .in/.out too."""
    text = text if text.endswith('\n') else text + '\n'
    return text if text.startswith(ERR) else ERR + text


def one_line(text, n=None):
    """Newlines and runs of blanks become one blank (a reason that has to fit on one line); cut at n characters."""
    t = ' '.join(str(text).split())
    return t if n is None else t[:n]


def path_check(what, t, not_unix):
    """Commands that take absolute paths only (kernel exec/add, llm set, tools add, hook add). user-advice 12-07 (part 97,
    decide page question 12 a): "/" first -- starting with "/" is an absolute unix path, "://" or not (/data/a://b is one);
    not starting with "/" and having "://" is not a unix path; anything else (./x, ../x, x) is relative.
    not_unix: the English for the second case. -> (exit code, English stdout) or None."""
    if t.startswith('/'):
        return None
    if '://' in t:
        return 1, f'{what}: "{t}" is not a unix path (it does not start with "/" and has "://"); {not_unix}'
    return 2, (f'{what}: "{t}" is a relative path; only absolute paths are taken here (a relative one would be read '
               f'from the cwd of whoever runs this, not yours). Give an absolute path instead, e.g. $(realpath {t})')
