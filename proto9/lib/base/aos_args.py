# aos_args.py: the words of a call: the argparse that raises (UsageError, AP), words and flags (parse_words), the absolute-path check.
# parse_words: "say" in aos-spec/agent. The first line (argv_line, read_argv_line, LineError: "The first line" in
# aos-spec/base/req), the "error: " habit (err_text) and one_line live in aos_wire.py and are imported here, so
# `from aos_args import *` gives them too.
import argparse, os

import aos_later
import aos_path
from aos_wire import ERR, LineError, BAD_LINE_RC, argv_line, read_argv_line, bad_line_text, err_text, one_line


class UsageError(Exception):
    """why: argparse's own message alone (set by AP.error, '' elsewhere), for a caller that words the whole line itself (oaicli)."""
    def __init__(self, *args, why=''):
        super().__init__(*args)
        self.why = why


class AP(argparse.ArgumentParser):
    """argparse that raises UsageError instead of printing to stderr and exiting (a server must not exit)."""
    def __init__(self, prog, **kw):
        super().__init__(prog=prog, add_help=False, **kw)

    def error(self, message):
        raise UsageError(f'{self.prog}: {message}\n{self.format_usage().strip()}', why=message)

    def exit(self, status=0, message=None):
        raise UsageError(message or self.format_usage().strip())


def parse_words(p, argv, key='text'):
    """Words on argv ("say" in aos-spec/agent; agent say/ask, and the same for every subcommand that
    takes words: goal set, mail send, compact): a word starting with "-" is a flag wherever it is (a flag with a value
    eats the next word), the other words are the words; after the first "--" all is words. p has a positional key
    (nargs="*"). argparse's parse_intermixed_args does not keep what follows "--" as words (Python 3.12), so that part
    is cut off first."""
    head, tail = (argv[:argv.index('--')], argv[argv.index('--') + 1:]) if '--' in argv else (argv, [])
    a = p.parse_intermixed_args(head)
    setattr(a, key, list(getattr(a, key)) + list(tail))
    return a


def path_check(what, t, not_unix):
    """Commands that take absolute paths only (kernel exec/add, llm set, tools add, hook add). "How absolute paths are
    recognized" in aos-spec/proc: "/" first -- starting with "/" is an absolute unix path, "://" or not (/data/a://b is one);
    not starting with "/" and having "://" is not a unix path; anything else (./x, ../x, x) is relative.
    not_unix: the English for the second case. -> (exit code, English stdout) or None."""
    if t.startswith('/'):
        return None
    if '://' in t:
        return 1, f'{what}: "{t}" is not a unix path (it does not start with "/" and has "://"); {not_unix}'
    return 2, (f'{what}: "{t}" is a relative path; only absolute paths are taken here (a relative one would be read '
               f'from the cwd of whoever runs this, not yours). Give an absolute path instead, e.g. $(realpath {t})')


def parse_later(p, argv):
    """"Registered by a request" in aos-spec/base/req, for an action with flags of its own (tools add, hook add):
    `[flags] [--] <target> [argv...]`. After the first "--" every word is target and argv, not parsed; without "--"
    the flags may come before or after the one target, and a second word is refused (argv needs "--").
    -> (the parsed flags, the words)."""
    if '--' in argv:
        i = argv.index('--')
        a, words = p.parse_args(argv[:i]), list(argv[i + 1:])
        if not words:
            raise UsageError(f'{p.prog}: no target after "--"\n{p.format_usage().strip()}')
        return a, words
    a, extra = p.parse_known_args(argv)
    if not extra or len(extra) > 1 or extra[0].startswith('-'):
        raise UsageError(f'{p.prog}: give one target, or "--" then the target and its argv ("--" is needed for argv)\n'
                         f'{p.format_usage().strip()}')
    return a, extra


def later_words(what, words, not_unix):
    """"Registered by a request" in aos-spec/base/req: a word of the not-replaced kind ($HOME/x) anywhere -> 2; target
    is an absolute path (tidied, as before) or a replaced word ($AOS_..., kept as written) -> (the words to keep, None),
    else (None, (exit code, English))."""
    why = aos_later.refused(words)
    if why:
        return None, (2, f'{what}: {why}; nothing registered')
    t = words[0]
    if not aos_later.is_replaced(t):
        bad = path_check(what, t, not_unix)
        if bad:
            return None, bad
        t = os.path.normpath(t)
    return [t] + list(words[1:]), None
