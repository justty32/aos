# agentext.py: how an agent plugs in ext (extdom.py; user 12-09 paragraphs 299, 309-314, 321-323, 333-336) and what each switch does -- a level for X and one for each subdomain registered in DOMS (agent, eca; one place, paragraph 336), a list each in self.extl (copied from the source on the first start into the agent's own X/meta.json, X/<subdomain>/meta.json -- a subdomain's only while it is there -- read from there after: ext-common rule 6): X ext (kernel, taken on beside the subdomains it has), X agent ext (goal, compact, tools-call, llm-self, aos-mcp), X eca ext (eca-a2a, for an eca); ExtMixin (a mixin of agent.Agent): has_ext / has_dom, the calls, X/ext/.sock, and the switches: kernel (X kernel ..., X/kernel/, AOS_KERNEL for its tools, the procs it started on stop and start; taken on while running: made and served at once), llm-self (AOS_AGENT_SELF for the llm), eca-a2a (eca-llm's own --a2a-unlisted); goal, compact and tools-call are switched where their calls are (agentcalls, agenttools).
import json, os

import kernlib
from agentbase import log
from extdom import KEYS, ExtList, carried, first_doc, meta_path, names_of, read_ext, read_meta, unknown, write_meta


# ----- the subdomains with an ext list of their own: registered here and nowhere else (user 12-09 paragraph 336) -----
class Dom:
    """One subdomain of an agent beside agent's own (X <name> ext ...): name; known: the extensions it can take on;
    here(agent): whether the level is there now -- listed in "X ext ls", takes "X <name> ext ...", and its X/<name>/meta.json
    is written only then (paragraph 335: the first start of the level is the first start it is there); old: its key in
    a save.json from before paragraph 321."""

    def __init__(self, name, known, here=None, old=None):
        self.name, self.known, self.here, self.old = name, tuple(known), here or (lambda a: True), old


DOMS = {}       # name -> Dom, in the order "X ext ls" lists them


def register(name, known, here=None, old=None):
    DOMS[name] = Dom(name, known, here, old)
    return DOMS[name]


register('agent', ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp'), old='exts')
register('eca', ('eca-a2a',), here=lambda a: a.eca_cli() is not None, old='eca_exts')
TOP, TOP_OLD = ('kernel',), 'doms'    # X ext: what can be taken on beside the subdomains (kernel, agentext's own below)
UNLISTED = '--a2a-unlisted'     # eca-llm's own flag (ours): eca-a2a is not in the source's eca ext list
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call'}


def read_levels(S):
    """load_source: every level's list from the source folder S (.aosm: "meta" for X's own, "<subdomain>" for each one
    registered) -> ({level: names}, warnings)."""
    out, ws = {}, []
    for lv, key in [('X', 'meta')] + [(n, n) for n in DOMS]:
        out[lv], w = read_ext(S, key)
        ws += w
    return out, ws


class ExtMixin:
    """The switch of each extension (user 12-09 paragraph 299): a mixin of agent.Agent. self.extl: {level: the list it
    carries now} ("X" and each subdomain in DOMS); read from its own meta.json a level (ext_load), from the source
    (load_source) on the first start."""

    def has_ext(self, name):
        with self.cv:
            return any(name in v for lv, v in self.extl.items() if lv != 'X')

    def has_dom(self, name):
        with self.cv:
            return name in self.extl.get('X', ())

    def ext_here(self, name):
        """A registered subdomain that is there now (it takes "X <name> ext ...")."""
        return name in DOMS and bool(DOMS[name].here(self))

    def ext_missing(self, call):
        """The usage line of a call that belongs to something this agent does not carry (rc 2, nothing done)."""
        if call == 'kernel':
            return 'kernel: this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one); nothing done'
        e = CALLS[call]
        where = f'{self.src}/.aosm' if self.src else 'S/.aosm'
        return (f'agent {call}: this agent does not carry the extension {e} (it is not in the "ext" list of the meta '
                f'{where} points "agent" at; "X agent ext add {e}" takes it on); nothing done')

    def ext_plug(self):
        """The lists of this agent (extdom.ExtList), under its lock, saved after each call: self.extd["X"] (X ext), and one
        a subdomain in DOMS (X agent ext, X eca ext, ...). Taking on kernel makes and serves the kernel part at once."""
        def can_add():
            return 'the agent is stopping' if self.stopping else ''
        m = getattr(self, 'extdocs', {})
        lst = lambda lv: lambda: self.extl.setdefault(lv, [])
        top = ExtList('X', TOP, lst('X'), self.cv, can_add, self.save, meta=m.get('X'), fixed=tuple(DOMS),
                      base=lambda: [n for n in DOMS if self.ext_here(n)])
        top.on_add['kernel'] = self.kernel_take_on
        self.extd = {'X': top}
        for n, d in DOMS.items():
            self.extd[n] = ExtList(n, d.known, lst(n), self.cv, can_add, self.save, meta=m.get(n))
        return self.extd

    def ext_call(self, level, argv, out):
        """The thin entry: "ext ..." at X, "<subdomain> ext ..." (agentcalls)."""
        d = getattr(self, 'extd', None) or self.ext_plug()
        return d[level].call(argv, out)

    def ext_serve(self):
        """X/ext/.sock, put with the other sockets of a running agent (taken away with them when it stops)."""
        self.srvs.append(self.ext_plug()['X'].serve(self.proc, 'agent'))
        self.kernel_serve()

    def kernel_take_on(self):
        if self.kernel_open():
            self.kernel_serve()
            self.kernel.log(f'up: {self.proc} (the kernel of agent {self.proc}, taken on while running)')
        log('ext add: kernel (a kernel from now on)')

    def ext_load(self):
        """After the source and save.json are in: each level's list from the agent's own meta.json (ext-common 0.2.0
        rule 6; user 12-09 paragraphs 321-323, 333, 335). Not there (or none of the four keys in it): an old save.json's
        list (moved: it goes out of save.json at its next write), else the source's, as "ext" and "ext-original", written
        only while the level is there. Then a warning (status, and a log line) for each name not known."""
        self.extdocs, ws = {}, []
        if self.proc:
            try:
                with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                    old = json.load(fh)
            except (OSError, ValueError):
                old = {}
            old = old if isinstance(old, dict) else {}
            for lv, ok, here in [('X', TOP_OLD, True)] + [(n, d.old, self.ext_here(n)) for n, d in DOMS.items()]:
                p, tmp = meta_path(self.proc, lv), os.path.join(self.proc, 'agent') if lv == 'X' else None
                doc, bad = read_meta(p)
                ws += bad
                if doc is None or not any(k in doc for k in KEYS):   # X/meta.json: another writer's keys only
                    doc = first_doc(names_of(old[ok]) if ok in old else self.extl.get(lv, []))
                    if bad:
                        p = None
                    elif here:
                        write_meta(p, doc, tmp)
                        if ok in old:
                            log(f'moved the {lv} ext list from save.json to {p}')
                with self.cv:
                    self.extl[lv] = carried(doc)
                self.extdocs[lv] = (p, doc, tmp)
        with self.cv:
            ws += unknown(TOP + tuple(DOMS), 'top-level', self.extl.get('X', []))
            for n, d in DOMS.items():
                ws += unknown(d.known, n, self.extl.get(n, []))
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    # ----- the kernel domain (was the extension as-kernel, ext/as-kernel.md; without it agent rule 27: no X/kernel, its tools ask the kernel over it) -----
    def kernel_env(self):
        """AOS_KERNEL for its tools: itself when it is a kernel too; else the kernel that manages it (the AOS_KERNEL it was
        started with, kernel rule 4), none when it had none."""
        if not self.proc:
            return {}
        if self.kernel is not None:
            return {kernlib.KERNEL_ENV: self.proc}
        return {kernlib.KERNEL_ENV: self.up_kernel} if self.up_kernel else {}

    def kernel_open(self):
        """The kernel part is made only when needed and only once: on a start whose X ext has kernel, or "X ext add
        kernel" while it runs (kernel_take_on, then kernel_serve). True = made now."""
        with self.cv:
            if self.kernel is None and self.proc and self.has_dom('kernel'):
                self.kernel = kernlib.Kernel(self.proc)     # makes X/kernel/procs/
                return True
        return False

    def kernel_serve(self):
        if self.kernel is not None:
            self.kernel.serve()

    def kernel_wake(self):
        """as-kernel rule 2: on a start the procs it started wake before started is sent."""
        if self.kernel is not None:
            self.kernel.log(f'up: {self.proc} (the kernel of agent {self.proc})')
            self.kernel.wake_all()

    def kernel_down(self):
        """as-kernel rule 1: on a stop the procs it started go to sleep (they wake when it starts again)."""
        if self.kernel is not None:
            self.kernel.shutdown()

    # ----- eca-a2a: eca-llm learns it from its argv -----
    def llm_argv(self):
        """The llm argv as called: an eca (eca-llm) whose source does not list eca-a2a gets --a2a-unlisted after the
        CLI's name (agent llm still prints it as set)."""
        import ecalib as E
        with self.cv:
            llm, on = list(self.llm), 'eca-a2a' in self.extl.get('eca', ())
        if not on and E.split_llm(llm) is not None:
            llm.insert(2, UNLISTED)
        return llm

    def ext_a2a(self, opts):
        """eca-llm's own options as the screen sees them (agenteca): eca-a2a off when the source does not list it."""
        with self.cv:
            on = 'eca-a2a' in self.extl.get('eca', ())
        if opts and opts.get('a2a') and not on:
            import ecalib as E
            opts = dict(opts, a2a=False, off=E.UNLISTED_WHY)
        return opts
