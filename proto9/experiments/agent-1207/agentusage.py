# agentusage.py: the usage of a running agent (agent rules 38-42): read a reply's "usage", keep last and total, fire the event llm, "agent tokens"; a mixin of agent.Agent.
import copy, json


def usage_of(reply):
    """agent rule 38: the reply's "usage" when it is an object whose in and out are whole numbers 0 or more (other keys
    such as "cached" are kept as they are, not looked at); else None (taken as not given: not an error, not guessed)."""
    u = reply.get('usage') if isinstance(reply, dict) else None
    ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    return u if isinstance(u, dict) and ok(u.get('in')) and ok(u.get('out')) else None


class UsageMixin:
    """usage (agent rules 38-42): a mixin of agent.Agent."""

    def llm_done(self, reply, sec, compact=False):
        """A model call that went through (exit 0, a readable reply): agent rules 38, 39 -- last (not for compact's call:
        compact rule 11) and total; rule 41 -- the event llm {"agent", "sec"} (+ "usage" as it is when it has one;
        + "compact": true for compact's call, compact rule 12)."""
        u = usage_of(reply)
        with self.cv:
            us = self.usage
            us['calls'] += 1
            if u is not None:
                us['known'] += 1
                us['in'] += u['in']
                us['out'] += u['out']
            if not compact:
                us['last'] = copy.deepcopy(u)
        self.fire('llm', {'sec': sec, **({'usage': u} if u is not None else {}), **({'compact': True} if compact else {})})

    def tokens(self, as_json):
        """agent rule 40: X agent tokens."""
        with self.cv:
            us = copy.deepcopy(self.usage)
        last, k = us['last'], us['known']
        if as_json:
            return json.dumps({'last': last, 'total': {'calls': us['calls'], 'known': k, 'in': us['in'], 'out': us['out']}},
                              ensure_ascii=False) + '\n'
        s = 'last\t' + (f'{last["in"]}\t{last["out"]}' if last else '-\t-') + '\n'
        s += f'total\t{us["calls"]}\t' + (f'{us["in"]}\t{us["out"]}' if k else '-\t-') + '\n'
        if us['calls'] > k:
            s += f'({us["calls"] - k} calls without usage)\n'
        return s
