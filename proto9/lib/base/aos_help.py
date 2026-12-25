# aos_help.py: the answer to `help` at one level of a call (the list, a walk down, an action explained) and the refusal of a word that level does not know.
# "help" in aos-spec/base/call: exit 0, one line a word, "<usage> TAB <one sentence>" (the usage starts with the word).
# "help <word>..." walks down from this level: a word that is a level asks that level's help, an action is explained
# (its line, then a line for each flag or argument it has). A usage of several fixed words ("ctl stop") is explained by all
# of them or by the first ones: "help ctl stop", "ctl stop help". "<action> help" alone explains the action too; to give the
# word "help" itself to an action, put it on stdin or after -- (as "webchat send help"). A level writes its words once,
# as rows [(usage, sentence[, details[, fields]])], details being rows of the same kind, and uses these functions with
# them, so its help and its refusal never disagree. fields: an optional dict of more fields for that call
# (e.g. {'needs': ['tty']}); help never prints it and nothing in base reads it (kept for the tables that carry it), so the
# 4th element may stay out of new tables (give details as () when there are none). Exit codes: "Common
# exit codes" there.
import itertools
import re

from aos_args import UsageError

HELP = 'help'
OK, NOT_DONE, WRONG_CALL = 0, 1, 2      # "Common exit codes" in aos-spec/base/call
HELP_ROW = ('help [WORD...]', 'what this level takes; words after help go down to that level, or explain that action')
FIXED = re.compile(r'[a-z][a-z0-9-]*')      # a word of a usage typed as it is, not "<n>", "[..]", "a|b" or a flag


def word_of(row):
    """The word a row is for: the first word of its usage."""
    return row[0].split()[0]


def help_text(rows):
    """rows -> the lines of `help` ("usage\\tsentence\\n" each; blanks, TABs and newlines inside become one blank, so each
    stays one line of two fields)."""
    return ''.join(f'{" ".join(r[0].split())}\t{" ".join(r[1].split())}\n' for r in rows)


def find(rows, word):
    return next((r for r in rows if word_of(r) == word), None)


def words_of(rows):
    return ', '.join(word_of(r) for r in rows)


def row_of(words, rows):
    """The first row whose usage begins with these words, all of them fixed ones, or None."""
    return next((r for r in rows if list(itertools.takewhile(FIXED.fullmatch, r[0].split()))[:len(words)] == words), None)


def unknown_word(word, rows, level=''):
    """The UsageError to raise for a word this level does not know (the server turns it into exit 2 and an "error: "
    text on stdout). level: how the level is named in the text, e.g. "kernel"; '' for the top. A word the rows do have
    was refused for what came with it, so the text says that and how it is called."""
    at = f'{level} ' if level else ''
    usages = [' '.join(r[0].split()) for r in rows if word_of(r) == word]
    if usages:
        if all(u == word for u in usages):
            return UsageError(f'{at}{word} takes no arguments (nothing done); "{at}help {word}" explains it')
        return UsageError(f'{at}{word}: not with these words (nothing done); usage: {" | ".join(at + u for u in usages)}; '
                          f'"{at}help {word}" explains it')
    what = f'{at}{word}: not a word this level takes' if word else f'{at or "a call "}needs a word'
    return UsageError(f'{what.strip()} (nothing done). It takes: {words_of(rows)}; "{at}help" says what each does')


def answer_help(argv, rows, out, level='', down=None, is_level=None):
    """argv starts with "help". Alone: help_text(rows). "help <word> [more...]": a word is_level says is a level goes on
    as down([word, "help", more...]) (the same call one level lower, so that level answers); an action word with
    nothing after it, or with more of the fixed words of its usage (row_of), is explained (its line, then its details);
    anything else raises UsageError (exit 2)."""
    at = f'{level} ' if level else ''
    if not argv[1:]:
        out.write(help_text(rows))
        return OK
    w, more = argv[1], argv[2:]
    if down is not None and is_level is not None and is_level(w):
        return down([w, HELP] + more)
    row = HELP_ROW if w == HELP else find(rows, w)
    if row is None:
        raise unknown_word(w, rows, level)
    if more:
        row = row_of([w] + more, rows)
    if row is None:
        raise UsageError(f'{at}{w} is an action, with no words under it (nothing done); "{at}help {w}" explains it')
    out.write(help_text([row]) + help_text(row[2] if len(row) > 2 else ()))
    return OK


def action_help(argv, rows, out, level='', is_level=None):
    """"<action> help" -> explain the action (as "help <action>"), 0; so does "help" after two or more fixed words of one
    usage ("ctl stop help"). "<action> help <more>" raises UsageError (exit 2: the word help goes on stdin or after --);
    anything else -> None (the call goes on as usual)."""
    if (len(argv) > 2 and argv[-1] == HELP and argv[0] != HELP and row_of(argv[:-1], rows)
            and not (is_level is not None and is_level(argv[0]))):
        return answer_help([HELP] + argv[:-1], rows, out, level)
    if argv[1:2] != [HELP] or argv[0] == HELP or find(rows, argv[0]) is None or (is_level is not None and is_level(argv[0])):
        return None
    if argv[2:]:
        at = f'{level} ' if level else ''
        raise UsageError(f'{at}{argv[0]} help: help goes right after {argv[0]}, alone (nothing done); to give the word '
                         f'"help" itself, put it on stdin or after --')
    return answer_help([HELP, argv[0]], rows, out, level)


def help_at(argv, rows, out, level='', down=None, is_level=None):
    """The two ways help is asked at a level, in one call: "help ..." (answer_help) or "<action> help" (action_help).
    -> the exit code when it was one of them, None when the call goes on as usual."""
    if argv[:1] == [HELP]:
        return answer_help(argv, rows, out, level, down, is_level)
    return action_help(argv, rows, out, level, is_level) if argv else None


def source_row(domain):
    """The one line a source folder's .exec that takes no words prints for the single word help (a folder that is run
    and given only "help" says what it takes and does nothing; "help" in aos-spec/base/call)."""
    return ('(no words)', f'what kernel exec runs: aos req <a kernel> kernel exec <this folder>; then ask the proc: '
                          f'aos help <its root> {domain}')
