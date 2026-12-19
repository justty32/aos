# agentecacost.py: what an eca declares its CLI costs (aos-spec/base/cost): eca open holds a slot of the eca kernel, a round (agent say, ask) up to one and its llm time limit.
# "cost 宣告怎麼跟著改" in the eca-kernel plan (thinking 2026-12-19): X/.decl/eca.json's "req eca open" gets
# {"slot": 1, "mem": null} (the screen's CLI holds one slot while it runs; its memory not said yet) and the "1" of its
# "exit" says no slot free too; on an eca, "req agent say" and "req agent ask" get {"slot": [0, 1], "sec": [0, the llm
# time limit]} (a round may start the CLI, which then holds one slot, or answer without it). Fields help never prints
# (the 4th element of a help row, aosdeclw.extra); the agent puts them in through agenthelp.row_here.
OPEN = 'open [--wait [S]]'
ROUND = ('say [flags] <words>', 'ask [flags] [-t S] [-k] <words>')
OPEN_FIELDS = {'exit': {'1': 'not opened: no screen for this llm, a model call running without it, or no slot free'},
               'cost': {'slot': 1, 'mem': None}}


def with_cost(r, limit):
    """A help row of an eca's agent -> the same row with its cost fields when it is eca open, agent say or ask; limit:
    the agent's llm time limit in seconds."""
    if r[0] == OPEN:
        fields = OPEN_FIELDS
    elif r[0] in ROUND:
        fields = {'cost': {'slot': [0, 1], 'sec': [0, int(limit) if limit == int(limit) else limit]}}
    else:
        return r
    more = r[3] if len(r) > 3 and isinstance(r[3], dict) else {}
    return (r[0], r[1], r[2] if len(r) > 2 else (), {**more, **fields}) + tuple(r[4:])
