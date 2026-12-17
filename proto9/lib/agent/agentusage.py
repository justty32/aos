# agentusage.py: the usage of a running agent (aos-spec/agent/tokens); a mixin of agent.Agent.
# Reads a reply's "usage", keeps last and total (in, out, and cache_read, cache_write, fresh when given), fires the event
# llm, answers "agent tokens" (with the cache, turns and ctx numbers when known).
import copy, json

EXTRA = ('cache_read', 'cache_write', 'fresh')      # "Five extra usage keys" in aos-spec/agent/tokens: added up in total too, when a usage has them


def whole(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def extra_text(u, more):
    """The numbers after in and out on a line of X/agent tokens ("tokens" in aos-spec/agent/tokens), only those known, each a TAB field:
    "cache read R write W", "fresh F", then (last only) "turns N", "ctx N" (a "calls" in a last from before is not
    printed: it was the count of the CLI's iterations, which is always 1)."""
    c = ' '.join(f'{n} {u[k]}' for k, n in (('cache_read', 'read'), ('cache_write', 'write')) if whole(u.get(k)))
    f = (['cache ' + c] if c else []) + [f'{k} {u[k]}' for k in ('fresh',) + more if whole(u.get(k))]
    return ''.join('\t' + x for x in f)


def usage_of(reply):
    """The reply's "usage" ("agent reads usage" in aos-spec/agent/tokens) when it is an object whose in and out are whole numbers 0 or more (other keys
    such as "cached", turns, ctx are kept as they are; cache_read, cache_write, fresh are added up too); else
    None (taken as not given: not an error, not guessed)."""
    u = reply.get('usage') if isinstance(reply, dict) else None
    ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    return u if isinstance(u, dict) and ok(u.get('in')) and ok(u.get('out')) else None


class UsageMixin:
    """usage: a mixin of agent.Agent."""

    def llm_done(self, reply, sec, compact=False):
        """A model call that went through (exit 0, a readable reply): last (not for compact's call:
        "compact's usage" in aos-spec/agent/compact) and total; the event llm ("The llm event" in aos-spec/agent/tokens) {"agent", "sec"} (+ "usage" as it is when it has one;
        + "compact": true for compact's call)."""
        u = usage_of(reply)
        with self.cv:
            us = self.usage
            us['calls'] += 1
            if u is not None:
                us['known'] += 1
                us['in'] += u['in']
                us['out'] += u['out']
                for k in EXTRA:      # only when given; a save.json from before has none of these keys
                    if whole(u.get(k)):
                        us[k] = us.get(k, 0) + u[k]
            if not compact:
                us['last'] = copy.deepcopy(u)
        self.fire('llm', {'sec': sec, **({'usage': u} if u is not None else {}), **({'compact': True} if compact else {})})

    def tokens(self, as_json):
        """X agent tokens ("tokens" in aos-spec/agent/tokens)."""
        with self.cv:
            us = copy.deepcopy(self.usage)
        last, k = us['last'], us['known']
        total = {'calls': us['calls'], 'known': k, 'in': us['in'], 'out': us['out'],
                 **{x: us[x] for x in EXTRA if whole(us.get(x))}}
        if as_json:
            return json.dumps({'last': last, 'total': total}, ensure_ascii=False) + '\n'
        s = 'last\t' + (f'{last["in"]}\t{last["out"]}' + extra_text(last, ('turns', 'ctx')) if last else '-\t-') + '\n'
        s += f'total\t{us["calls"]}\t' + (f'{us["in"]}\t{us["out"]}' + extra_text(total, ()) if k else '-\t-') + '\n'
        if us['calls'] > k:
            s += f'({us["calls"] - k} calls without usage)\n'
        return s
