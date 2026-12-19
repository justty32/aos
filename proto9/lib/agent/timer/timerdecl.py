# timerdecl.py: timer's declaration, aos-spec/agent/timer (its decl.json), read through the reader's own lookup: its entries in the order written, or why it could not be read.
# "Timer" (design of .decl v1): the interface file is the one copy of timer's words. The agent's help rows
# (agenthelptimer) and the timer proc's usage lines (timercmds) are made from it, each read once when its process starts.
# The lookup is aosdeclinc's (AOS_IFACE_DEFS, then $AOS_HOME/iface); an entry written wrong makes the whole file unread
# (no row is guessed).
import aosdeclinc
from aosdeclread import own_entries

ADDRESS = 'aos-spec/agent/timer'


def load(env):
    """-> ({key: fields} of its own entries, in the order written; its name (file and keys), '') or (None, '', why)."""
    got, why = aosdeclinc.resolve(ADDRESS, '', env)
    if not got:
        return None, '', why
    doc, why = aosdeclinc.declaration(*got)
    if doc is None:
        return None, '', why
    name = aosdeclinc.name_of(*got)
    entries, probs = own_entries(doc, name)
    return (None, '', probs[0]) if probs else (entries, name, '')


def words(entries):
    """The words of the timer level: each entry "req <word>" but help, in the order written -> [(word, fields)]."""
    out = []
    for k, e in entries.items():
        w = k.split(' ')
        if len(w) == 2 and w[0] == 'req' and w[1] != 'help':
            out.append((w[1], e))
    return out
