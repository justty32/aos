# llmhelp.py: the word `help` for the llm programs we ship ("help" in aos-spec/llm/main): asked, a program prints its words and flags and does nothing else.
import sys

MODEL_ROW = ('--model <name>', 'the model to use this time; a name this llm does not know is refused (exit 2)')
HELP_ROW = ('help', 'print this list and stop: no model call, no stdin read, nothing changed, exit 0')


def asked(argv, value_flags=('--model',)):
    """True when `help` stands on its own in argv: a word that is not the value of a flag in value_flags."""
    return any(a == 'help' and (i == 0 or argv[i - 1] not in value_flags) for i, a in enumerate(argv))


def answer(argv, rows, value_flags=('--model',), out=None):
    """When help is asked: print the rows ("usage TAB sentence" each, then help's own) and return True; else False."""
    if not asked(argv, value_flags):
        return False
    (out or sys.stdout).write(''.join(f'{" ".join(u.split())}\t{" ".join(s.split())}\n' for u, s in list(rows) + [HELP_ROW]))
    return True
