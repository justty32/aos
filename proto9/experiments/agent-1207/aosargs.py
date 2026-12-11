# aosargs.py: the words of a call (from aoslib.py, 12-09: the 300-line limit; the line format and error text now live in aoswire.py, imported here so `from aosargs import *` still gives them) -- the argparse that raises (UsageError, AP), words and flags (parse_words, agent rule 1), base spec call rule 3a's first line (argv_line, read_argv_line, LineError), the "error: " habit (err_text), one_line, the absolute-path check (path_check).
import argparse

import aospath
from aoswire import ERR, LineError, BAD_LINE_RC, argv_line, read_argv_line, bad_line_text, err_text, one_line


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
