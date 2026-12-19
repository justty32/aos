# agenthelptimer.py: the timer's help rows, made once at start from its declaration aos-spec/agent/timer (timerdecl), or one line saying it could not be read.
# TIMER_ROW is the "timer" row of the agent level (the sentence of the entry "req"); TIMER_ROWS one row a word of the
# agent timer level, in the order written, each as aosdecl.entry_lines prints an entry (usage and sentence, then a line
# for each argument with a usage, stdin, example) with the entry itself as the 4th element, so X/.decl/agent.json
# declares what the interface declares. Not read: both say so in one line, TIMER_WHY says why (the timer logs it once
# when it starts, agenttimer), and the level lets every word go on to timer (agenthelpwords.OPEN): timer still works,
# only its help is not known here.
import os

from aosdecl import entry_lines
from aoshelp import word_of
from timerdecl import ADDRESS, load, words

WORD = 'timer'      # the word the agent mounts it under, at its agent level
UNREAD = (f'its declaration {ADDRESS} could not be read when this agent started (its log says why); '
          f'timer still takes its words')


def rows_of(entries, name):
    """The entries of the declaration name -> (the agent level's row, [the timer level's rows]); ValueError when one
    cannot be a help row (no sentence, or a usage not starting with its word)."""
    top = entries.get('req')
    if not isinstance(top, dict) or not isinstance(top.get('help'), str):
        raise ValueError(f'{name}: no entry "req" with a "help"')
    rows = []
    for w, e in words(entries):
        lines = entry_lines(e, w)
        if word_of(lines[0]) != w or any(not isinstance(h, str) for _, h in lines):
            raise ValueError(f'{name}: the entry "req {w}" has a line without a sentence, or a usage not starting with {w}')
        rows.append((lines[0][0], lines[0][1], lines[1:], e))
    if not rows:
        raise ValueError(f'{name}: no entry "req <word>"')
    return (WORD, top['help']), rows


def help_rows(env):
    """-> (the agent level's row, the timer level's rows, '') from the declaration, or (a row, [one row], why) saying it
    could not be read."""
    entries, name, why = load(env)
    if entries is not None:
        try:
            return rows_of(entries, name) + ('',)
        except ValueError as e:
            why = str(e)
    return (WORD, UNREAD), [('<word>', UNREAD)], f'the help of agent timer is not known: {why}'


TIMER_ROW, TIMER_ROWS, TIMER_WHY = help_rows(os.environ)
