# aoshelp.py: the answer to `help` at one level of a call, and the refusal of a word that level does not know.
# "help" in aos-spec/base/call: exit 0, one line per word, "<word> TAB <one sentence>"; a word the level does not know:
# exit 2, nothing done, stdout says what the level takes. A level writes its words once, as rows [(word, sentence)], and
# uses both functions with them, so its help and its refusal never disagree. Exit codes: "Common exit codes" there.
from aosargs import UsageError

HELP = 'help'
OK, NOT_DONE, WRONG_CALL = 0, 1, 2      # "Common exit codes" in aos-spec/base/call


def help_text(rows):
    """rows: [(word, sentence)] -> the lines of `help` ("word\\tsentence\\n" each; a TAB or newline in the sentence
    becomes a blank, so each stays one line)."""
    return ''.join(f'{w}\t{" ".join(s.split())}\n' for w, s in rows)


def words_of(rows):
    return ', '.join(w for w, _ in rows)


def unknown_word(word, rows, level=''):
    """The UsageError to raise for a word this level does not know (the server turns it into exit 2 and an "error: "
    text on stdout). level: how the level is named in the text, e.g. "kernel"; '' for the top."""
    at = f'{level} ' if level else ''
    what = f'{at}{word}: not a word this level takes' if word else f'{at or "a call "}needs a word'
    return UsageError(f'{what.strip()} (nothing done). It takes: {words_of(rows)}; "{at}help" says what each does')


def answer_help(argv, rows, out, level=''):
    """argv starts with "help": write help_text(rows) to out and return 0; "help" with more words after it raises
    UsageError (help takes no arguments: exit 2)."""
    if argv[1:]:
        at = f'{level} ' if level else ''
        raise UsageError(f'{at}help takes no arguments (nothing done); call "{at}help" alone')
    out.write(help_text(rows))
    return OK
