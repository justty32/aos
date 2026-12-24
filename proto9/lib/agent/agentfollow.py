# agentfollow.py: `X src diff` and `X src merge` of a running agent, its items against its source's (a mixin of agent.Agent).
# "Following the source" in aos-spec/agent (main/restart.md) and aos-spec/proc/updatable (main.md): the items, the base kept in self.original
# (save.json "original", and each ext level's "ext-original"), the three-way rule, the lines `take|keep|conflict <words>`.
import copy

import aos_lib as L
from agentbase import HOOK_TIMEOUT, log
from agentsrc import load_source, tool_words
from extdom import names_of, write_meta

NOBASE = object()      # no base for an item ("With no base" in aos-spec/proc/updatable); an item that is absent is None
UNREAD = ('usage: src | src diff | src merge ["<item>" ...]   (diff prints what merge would do; merge takes what the source changed '
          'and keeps what was changed here; with items, one quoted argument each, such as "agent tools x", only those, and a '
          'conflict named so takes the source\'s)')


def fold(v):
    """A value with every path under $AOS_HOME folded, so a moved install is no change ("Items and the base")."""
    if isinstance(v, str):
        return L.home_fold(v)
    if isinstance(v, (list, tuple)):
        return [fold(x) for x in v]
    if isinstance(v, dict):
        return {k: fold(x) for k, x in v.items()}
    return v


def decide(b, s, x):
    """The three-way rule ("The three-way rule" in aos-spec/proc/updatable) -> 'take', 'keep', 'conflict' or ''."""
    if b is NOBASE:
        return '' if x == s else 'conflict'
    if s == b:
        return '' if x == b else 'keep'
    if x == b:
        return 'take'
    return '' if x == s else 'conflict'


def base_of(d):
    """The base of the items as the source d (load_source) gives them: what apply_source took."""
    o = {'llm': list(d['llm']), 'system': d['system'], 'tools': dict(d['tools']),
         'hooks': {ev: {n: hook_kept(h) for n, h in hs.items()} for ev, hs in d['hooks'].items()}}
    if d.get('llm_timeout') is not None:
        o['llm_timeout'] = d['llm_timeout']
    return o


def hook_kept(h):
    """What of a hook is compared: the time limit and argv only when they are not the defaults (a base kept before has neither)."""
    return {'target': h['target'], 'blockable': bool(h['blockable']),
            **({'timeout': h['timeout']} if h.get('timeout', HOOK_TIMEOUT) != HOOK_TIMEOUT else {}),
            **({'argv': list(h['argv'])} if h.get('argv') else {})}


def hook_val(h):
    return None if h is None else fold(hook_kept(h))


def tool_val(v):
    return None if v is None else fold(tool_words(v))


class FollowMixin:
    """src diff and src merge: a mixin of agent.Agent."""

    def follow_levels(self):
        return ['X', 'agent'] + [n for n in self.DOMS if n != 'agent' and self.ext_here(n)]

    def follow_ext(self, d):
        """The ext levels as items: [(level, doc, source names, current names, base names or NOBASE)]; 'agent' at X is not an item."""
        ext = getattr(self, 'extd', None) or self.ext_plug()
        out = []
        for lv in self.follow_levels():
            doc = (getattr(self, 'extdocs', {}).get(lv) or (None, None, None))[1]
            known = self.TOP if lv == 'X' else self.DOMS[lv]
            s = [n for n in names_of(d['ext'].get(lv)) if n in known]
            x = [n for n in ext[lv].kept() if n != 'agent']
            b = NOBASE
            if isinstance(doc, dict) and isinstance(doc.get('ext-original'), list):
                b = [n for n in names_of(doc['ext-original']) if n != 'agent']
            out.append((lv, doc, s, x, b))
        return out

    def follow_items(self, d):
        """-> [(decision, words, take)] for every item with a decision; take = ('llm'|'llm-timeout'|'system'|'tools'|'hook'|'ext', ...key)."""
        res = []
        with self.cv:
            o = self.original
            nb = o is None

            def b_of(k, dflt=None):
                return NOBASE if nb else fold(o.get(k, dflt))
            sb = base_of(d)
            add = lambda w, b, s, x, t: res.append((decide(b, s, x), w, t, s))
            add(('agent', 'llm'), b_of('llm', []), fold(sb['llm']), fold(self.llm), ('llm',))
            add(('agent', 'llm-timeout'), b_of('llm_timeout'), fold(sb.get('llm_timeout')), fold(self.llm_timeout), ('llm-timeout',))
            add(('agent', 'system'), b_of('system', ''), fold(sb['system']), fold(self.system), ('system',))
            ot = {} if nb else (o.get('tools') if isinstance(o.get('tools'), dict) else {})
            for n in sorted(set(ot) | set(sb['tools']) | set(self.tools)):
                add(('agent', 'tools', n), NOBASE if nb else tool_val(ot.get(n)), tool_val(sb['tools'].get(n)),
                    tool_val(self.tools.get(n)), ('tools', n))
            oh = {} if nb else (o.get('hooks') if isinstance(o.get('hooks'), dict) else {})
            ev_names = {(e, n) for hs in (oh, sb['hooks'], self.hooks) for e, v in hs.items() for n in v}
            for e, n in sorted(ev_names):
                add(('agent', 'hook', e, n), NOBASE if nb else hook_val(oh.get(e, {}).get(n)), hook_val(sb['hooks'].get(e, {}).get(n)),
                    hook_val(self.hooks.get(e, {}).get(n)), ('hook', e, n))
        for lv, _doc, s, x, b in self.follow_ext(d):
            for n in sorted(set(s) | set(x) | set(b if b is not NOBASE else [])):
                w = ('ext', n) if lv == 'X' else (lv, 'ext', n)
                pres = lambda L_: True if n in L_ else None
                add(w, NOBASE if b is NOBASE else pres(b), pres(s), pres(x), ('ext', lv, n))
        return [(dec, w, t, s) for dec, w, t, s in res if dec]

    def src_lines(self, items):
        return ''.join(f'{dec} {" ".join(w)}\n' for dec, w, _t, _s in items)

    def h_src(self, argv, out):
        """src | src diff | src merge [item ...] ("src diff", "src merge" in aos-spec/proc/updatable); anything more is "Unknown
        calls" (exit 2)."""
        if not argv:
            out.write(self.src + '\n')
            return 0
        if argv != ['diff'] and argv[0] != 'merge':
            raise L.UsageError(f'src {" ".join(argv)}: unknown; nothing done; {UNREAD}')
        d = load_source(self.src, self.DOMS)
        if argv == ['diff']:
            out.write(self.src_lines(self.follow_items(d)))
            return 0
        return self.src_merge(d, out, argv[1:])

    def src_merge(self, d, out, names):
        """names: the items to merge, each the words `src diff` prints in one argument; none: all. An item not named keeps its
        value and its base."""
        with self.follow_lock:
            items = self.follow_items(d)
            named = {' '.join(n.split()) for n in names}
            unknown = sorted(named - {' '.join(w) for _dec, w, _t, _s in items})
            if unknown:
                raise L.UsageError(f'src merge: no item "{unknown[0]}" in what "src diff" prints; nothing done; {UNREAD}')
            chosen = [i for i in items if not named or ' '.join(i[1]) in named]
            left = [t for _dec, w, t, _s in items if named and ' '.join(w) not in named]
            out.write(self.src_lines(chosen))
            failed = []
            for dec, w, t, s in chosen:
                if not (dec == 'take' or dec == 'conflict' and named):      # naming a conflict asks for the source's
                    continue
                why = self.take_item(t, d)
                if why:
                    failed.append((w, t, why))
                    out.write(f'failed {" ".join(w)} {why}\n')
            self.follow_rebase(d, [t for _w, t, _y in failed] + left)
            self.save()
        return 1 if failed else 0

    def take_item(self, t, d):
        """Do one take the way the item's own word does it -> '' or why not."""
        try:
            k = t[0]
            if k == 'ext':
                return self.take_ext(t[1], t[2], d)
            with self.cv:
                if k == 'llm':
                    self.llm = list(d['llm'])
                    self.src_llm = list(d['llm'])
                elif k == 'llm-timeout':
                    self.llm_timeout = d.get('llm_timeout')
                elif k == 'system':
                    self.system = d['system']
                elif k == 'tools':
                    if t[1] in d['tools']:
                        self.tools[t[1]] = d['tools'][t[1]]
                    else:
                        self.tools.pop(t[1], None)
                    self.descs.pop(t[1], None)
                elif k == 'hook':
                    h = d['hooks'].get(t[1], {}).get(t[2])
                    if h is None:
                        self.hooks.get(t[1], {}).pop(t[2], None)
                        if t[1] in self.hooks and not self.hooks[t[1]]:
                            del self.hooks[t[1]]
                    else:
                        self.hooks.setdefault(t[1], {})[t[2]] = copy.deepcopy(h)
            if k == 'llm':
                self.llm_unwarn()
            return ''
        except Exception as e:      # a take that cannot be done is `failed`, the item keeps its value and its base
            return L.one_line(f'{type(e).__name__}: {e}', 200)

    def take_ext(self, lv, name, d):
        """An ext name is taken on or off by the level's own add / rm ("Following the source" in aos-spec/agent)."""
        ext = getattr(self, 'extd', None) or self.ext_plug()
        want = name in [n for n in names_of(d['ext'].get(lv)) if n in (self.TOP if lv == 'X' else self.DOMS[lv])]
        rc, text = ext[lv].add(name) if want else ext[lv].rm(name)
        return L.one_line(text, 200) if rc else ''

    def follow_rebase(self, d, failed):
        """After the takes: the base of every item is what the source has now (one in failed, not taken or not named, keeps its
        old one; with no base at all none is written while such an item is left); each ext level's
        "ext-original" := the source's list, "ext-added" and "ext-deleted" brought into line, written ("The list in the instance")."""
        old = self.original or {}
        new = base_of(d)
        for t in failed:
            k = t[0]
            if k in ('llm', 'system') and k in old:
                new[k] = old[k]
            elif k == 'llm-timeout':
                new.pop('llm_timeout', None)
                if 'llm_timeout' in old:
                    new['llm_timeout'] = old['llm_timeout']
            elif k in ('tools', 'hook'):
                tgt, src = (new['tools'], old.get('tools') or {}) if k == 'tools' else (None, None)
                if k == 'tools':
                    tgt.pop(t[1], None)
                    if t[1] in src:
                        tgt[t[1]] = src[t[1]]
                else:
                    new['hooks'].get(t[1], {}).pop(t[2], None)
                    if t[2] in (old.get('hooks') or {}).get(t[1], {}):
                        new['hooks'].setdefault(t[1], {})[t[2]] = old['hooks'][t[1]][t[2]]
                    if not new['hooks'].get(t[1], True):
                        del new['hooks'][t[1]]
        with self.cv:
            if self.original is not None or all(t[0] == 'ext' for t in failed):
                self.original = new
        ext = getattr(self, 'extd', None) or self.ext_plug()
        bad = {(t[1], t[2]) for t in failed if t[0] == 'ext'}
        for lv, doc, s, x, b in self.follow_ext(d):
            if not isinstance(doc, dict) or b is NOBASE and any(n[0] == lv for n in bad):
                continue
            was = [] if b is NOBASE else b
            orig = [n for n in s if (lv, n) not in bad or n in was] + [n for n in was if (lv, n) in bad and n not in s]
            if lv == 'X':
                orig = ['agent'] + orig
            with self.cv:
                cur = ext[lv].kept()
                doc['ext'] = list(cur)
                doc['ext-original'] = orig
                doc['ext-added'] = [n for n in cur if n not in orig]
                doc['ext-deleted'] = [n for n in orig if n not in cur]
                p, tmp = self.extdocs[lv][0], self.extdocs[lv][2]
                if p:
                    write_meta(p, doc, tmp)
        log('src merge: bases set to the source\'s')
