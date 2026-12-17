# agent_plug.py: the plugs an Agent is put together from: reading their PLUG tables.
# A plug is an extension's constant PLUG in its own module, plain data (importing the module does nothing): 'name' (the
# extension's name), 'mixins' (its mixins of agent.Agent, a tuple). agent.py, on top, lists the plug modules and puts the
# body's mixins and the plugs' together into Agent; the body names no plug.


def mixins(plugs):
    """The mixins of plugs (PLUG tables), plug by plug in their order -> a tuple."""
    return tuple(m for p in plugs for m in p['mixins'])
