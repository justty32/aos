# agent_plug.py: the plugs an Agent is put together from: reading their PLUG tables.
# A plug is an extension's constant PLUG in its own module, plain data (importing the module does nothing): 'name' (the
# extension's name), 'mixins' (its mixins of agent.Agent, a tuple). agent.py, on top, lists the plug modules and puts the
# body's mixins and the plugs' together into Agent; the body names no plug.
# The other keys are 'calls' {path: method}, 'calls_unlocked' {path: method}, and 'help' {'rows': {level: (after, rows)}, 'here': {path: (method, *args)}, 'elsewhere': (word, ...)}.
# 'at' {point: method}: called at the body's points (call); 'saved' {key: after}: kept in save.json (saved). Points: init, status_lines, cwd_set,
# llm_begin, llm_end, llm_after, reply, reply_failed, round_end, stopping_locked, stopping, clear, screen_open, compact_by_cli, compact_cli_start,
# compact_cli_end; at a point the plugs go in their order.


class PlugError(Exception):
    """A PLUG names a method the Agent does not have (Agent.__init__ checks)."""


def mixins(plugs):
    """The mixins of plugs (PLUG tables), plug by plug in their order -> a tuple."""
    return tuple(m for p in plugs for m in p['mixins'])


def method(plugs, key, path):
    """The method the first plug whose PLUG[key] has path (a tuple of words) names there -> str, or None."""
    for p in plugs:
        methods = p.get(key, {})
        if path in methods:
            return methods[path]
    return None


def words(body, plugs):
    """The help table: body {level: rows} with each plug's PLUG help rows laid in -> a new dict. (after, rows): right
    after the row whose first word is after, None at the end; a new level is added. PlugError if after is never there."""
    table = {level: list(rows) for level, rows in body.items()}
    pending = [(level, after, rows) for p in plugs for level, (after, rows) in p.get('help', {}).get('rows', {}).items()]
    while pending:
        later = []
        for level, after, rows in pending:
            if level not in table:
                table[level] = list(rows)
            elif after is None:
                table[level].extend(rows)
            else:
                for i, r in enumerate(table[level]):
                    if r[0].split()[0] == after:
                        table[level][i + 1:i + 1] = rows
                        break
                else:
                    later.append((level, after, rows))
        if len(later) == len(pending):
            level, after, _ = later[0]
            raise PlugError(f'plug help rows after {after!r} at {level}: no such row')
        pending = later
    return table


def here(agent, plugs, path):
    """Whether path is there now: the first plug whose PLUG help 'here' has it says (method, *args); none -> True."""
    for p in plugs:
        paths = p.get('help', {}).get('here', {})
        if path in paths:
            name, *args = paths[path]
            return bool(getattr(agent, name)(*args))
    return True


def call(agent, plugs, point, *args):
    """Call the method each plug's PLUG 'at' names at point, plug by plug in their order -> their results, a list."""
    return [getattr(agent, p['at'][point])(*args) for p in plugs if point in p.get('at', {})]


def saved(body, plugs):
    """The keys kept in save.json: body's with each plug's PLUG 'saved' {key: after} put right after after -> a tuple.
    PlugError if after is not there."""
    keys = list(body)
    for p in plugs:
        for key, after in p.get('saved', {}).items():
            if after not in keys:
                raise PlugError(f"plug {p['name']} saves {key} after {after}: no such key")
            keys.insert(keys.index(after) + 1, key)
    return tuple(keys)


def check(agent, plugs):
    """Every method a PLUG names (calls, calls_unlocked, at, help here) is the agent's, else PlugError (one English line)."""
    for p in plugs:
        names = (*p.get('calls', {}).values(), *p.get('calls_unlocked', {}).values(), *p.get('at', {}).values(),
                 *(v[0] for v in p.get('help', {}).get('here', {}).values()))
        for name in names:
            if not hasattr(agent, name):
                raise PlugError(f"plug {p['name']} names {name}, which the agent does not have")
