# agentext.py: how an agent plugs in ext (extdom.py; user 12-09 paragraphs 299, 309-314, 321-323, 333-340) and what each switch does -- a level for X and one for each subdomain registered in DOMS (agent, eca, wca; one place, paragraph 336). A start takes on what the list says (the source's on the first start of a level, after that the level's own register X/meta.json, X/<subdomain>/meta.json) and registers what it really took on (paragraph 340: the register is the result; what is there is told by what is there): X ext (agent always, eca when its llm is eca-llm, kernel when its kernel part is up), X agent ext (goal, compact, tools-call, llm-self, aos-mcp), X eca ext (eca-a2a, for an eca); ExtMixin (a mixin of agent.Agent): has_ext, the calls, X/ext/.sock, and the switches: kernel (X kernel ..., X/kernel/, AOS_KERNEL for its tools, the procs it started on stop and start; taken on while running: made and served at once, the ones it put to sleep woken; taken off: stopped at once, its procs put to sleep, X/kernel/ kept), llm-self (AOS_AGENT_SELF for the llm), eca-a2a (eca-llm's own --a2a-unlisted); goal, compact and tools-call are switched where their calls are (agentcalls, agenttools); ext rm (user 12-11 paragraphs 417, 418): agent, eca, wca cannot be taken off, goal is cleared first, and what still needs the one taken off is said in one more line.
import os

import kernlib
import kernold
import kernreg
from agentbase import log
from extdom import KEYS, ExtList, carried, enlist, first_doc, meta_path, read_ext, read_meta, unknown, write_meta


# ----- the subdomains with an ext list of their own: registered here and nowhere else (user 12-09 paragraph 336) -----
class Dom:
    """One subdomain of an agent (X <name> ext ...): name; known: the extensions it can take on; here(agent): whether it
    is there now, told by what is there (paragraph 340) -- listed in "X ext ls", takes "X <name> ext ...", registered in
    X/meta.json, and its own X/<name>/meta.json is written only then (paragraph 335); absent: why it is not there, for the
    warning when the top-level list names it but it did not come up."""

    def __init__(self, name, known, here=None, absent=''):
        self.name, self.known, self.here, self.absent = name, tuple(known), here or (lambda a: True), absent


DOMS = {}       # name -> Dom, in the order "X ext ls" lists them


def register(name, known, here=None, absent=''):
    DOMS[name] = Dom(name, known, here, absent)
    return DOMS[name]


register('agent', ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp'))
register('eca', ('eca-a2a',), here=lambda a: a.eca_cli() is not None, absent='its llm is not eca-llm')
register('wca', (), here=lambda a: a.wca_llm() is not None, absent='its llm is not webchat-llm with llm-self')
TOP = ('kernel',)    # X ext: what can be taken on beside the subdomains (kernel, agentext's own below)
UNLISTED = '--a2a-unlisted'     # eca-llm's own flag (ours): eca-a2a is not in the source's eca ext list
WCA_LLM = 'webchat-llm'         # agentwca.LLM_NAME (a wca's llm, wca rule 1)
FIXED_WHY = {'agent': 'it is this agent itself',     # X ext rm agent|eca|wca (agent rule 61; ext-common rule 7)
             'eca': 'it is an eca while its llm is eca-llm, as it is; to stop being one, change the llm',
             'wca': 'it is a wca while its llm is webchat-llm with llm-self; to stop being one, change the llm'}
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call'}


def read_levels(S):
    """load_source: every level's list from the source folder S, each from its own meta (ext-common rule 5): S/meta.json
    for X's own, S/<subdomain>/meta.json for each one registered, unless that level's .aosm "meta" points elsewhere ->
    ({level: names}, warnings)."""
    out, ws = {}, []
    for lv, d in [('X', S)] + [(n, os.path.join(S, n)) for n in DOMS]:
        out[lv], w = read_ext(d, 'top-level' if lv == 'X' else lv)
        ws += w
    return out, ws


class ExtMixin:
    """The switch of each extension (user 12-09 paragraph 299): a mixin of agent.Agent. self.extl: {level: what it took
    on} ("X": kernel when its kernel part is up; each subdomain in DOMS: its extensions); the lists come from the source
    (load_source) and are taken on and registered by ext_load."""

    def has_ext(self, name):
        with self.cv:
            return any(name in v for lv, v in self.extl.items() if lv != 'X')

    def ext_here(self, name):
        """A registered subdomain that is there now (it takes "X <name> ext ...")."""
        return name in DOMS and bool(DOMS[name].here(self))

    def ext_missing(self, call):
        """The usage line of a call that belongs to something this agent does not carry (rc 2, nothing done)."""
        if call == 'kernel':
            return 'kernel: this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one); nothing done'
        e = CALLS[call]
        return (f'agent {call}: this agent does not carry the extension {e} ("X agent ext ls" has no {e}; '
                f'"X agent ext add {e}" takes it on); nothing done')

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
        top.on_rm['kernel'] = self.kernel_take_off         # outside the lock: putting its procs to sleep takes up to 5 s
        top.why_fixed.update(FIXED_WHY)
        self.extd = {'X': top}
        for n, d in DOMS.items():
            self.extd[n] = ExtList(n, d.known, lst(n), self.cv, can_add, self.save, meta=m.get(n))
        ag = self.extd['agent']
        ag.on_rm_locked['goal'] = self.goal_take_off       # under the lock: no goal set between clearing it and the rm
        ag.notes.update({'tools-call': self.note_tools_call, 'llm-self': self.note_llm_self,
                         'compact': self.note_compact})
        return self.extd

    # ----- what X agent ext rm says once it is off (ext-common rule 4: not checked, said; user 12-11 paragraph 417) -----
    def note_tools_call(self):
        return 'aos-mcp needs tools-call: the calls it makes fail from now on' if self.has_ext('aos-mcp') else ''

    def note_llm_self(self):
        with self.cv:
            llm = list(self.llm)
        if llm and os.path.basename(llm[0]) == WCA_LLM:       # wca rule 15: no llm-self, no wca (wca_llm() says so already)
            return 'a wca needs llm-self: this agent is no wca from now on ("X wca ..." fails)'
        if self.eca_cli() is not None:
            return 'eca-llm needs llm-self: from its next call it gets no AOS_AGENT_SELF (no kept conversation, no tools)'
        return ''

    def note_compact(self):
        return ('a wca needs compact for an over-long turn: from now on such a turn is retried without compacting, then cut'
                if self.wca_llm() is not None else '')

    def ext_call(self, level, argv, out):
        """The thin entry: "ext ..." at X, "<subdomain> ext ..." (agentcalls)."""
        d = getattr(self, 'extd', None) or self.ext_plug()
        return d[level].call(argv, out)

    def ext_serve(self):
        """X/ext/.sock, put with the other sockets of a running agent (taken away with them when it stops)."""
        self.srvs.append(self.ext_plug()['X'].serve(self.proc, 'agent'))
        self.kernel_serve()

    def kernel_take_on(self):
        """X ext add kernel (ExtList on_add, before it is registered): make and serve the kernel part now -> '' or why not."""
        if not self.proc:
            return 'a one-shot agent cannot be a kernel'
        try:
            if self.kernel_open():
                self.kernel_serve()
                self.kernel.log(f'up: {self.proc} (the kernel of agent {self.proc}, taken on while running)')
                self.kernel.wake_all()      # as-kernel rule 3: taken off and back, the ones it put to sleep wake
        except OSError as e:
            return f'its kernel part could not be made ({e})'
        except (kernreg.Unreadable, kernold.RootTaken) as e:      # its registry cannot be read; another kernel holds its root
            return f'its kernel part could not be made: {e}'
        log('ext add: kernel (a kernel from now on)')
        return ''

    def kernel_take_off(self):
        """X ext rm kernel (ExtList on_rm, before it is unregistered; as-kernel rule 3, kernel rule 24 "when the kernel
        stops"): taken off first under the lock (no X kernel ... starts a proc from then on: those go through X/.sock,
        not X/kernel/), then stopped: X/kernel/*.sock go, the procs it runs go to sleep (up to 5 s); X/kernel/ stays.
        When stopping it fails it is put back, serving again. -> '' or why not."""
        with self.cv:
            k, self.kernel = self.kernel, None
        if k is None:
            return ''       # not one (an rm at the same time took it off)
        try:
            n = k.shutdown()
        except OSError as e:
            with self.cv:
                k.closed, self.kernel = False, k
            try:
                k.serve()
            except OSError:
                pass
            return f'its kernel part could not be stopped ({e})'
        self.kernel_kept = k      # as-kernel rule 3: taken back on, the same one (its names in memory: the registry may be off)
        log(f'ext rm: kernel (no kernel from now on; {n} put to sleep)')
        return ''

    def ext_load(self):
        """After the source and save.json are in (ext-common rules 5-7; user 12-09 paragraphs 321-323, 333-340): each level
        takes on what its list says -- its own register's "ext" when it has one, else (its first start) the source's --
        then registers what it really has: X's register always (agent; eca when its llm is eca-llm, listed or not; kernel
        when its kernel part came up), a subdomain's only while it is there (paragraph 335). A warning (status, and a log
        line) for each name not known, and for a subdomain the top-level list names that is not there."""
        self.extdocs, ws, want = {}, [], {}
        for lv in ['X'] + list(DOMS):
            p = meta_path(self.proc, lv) if self.proc else None
            doc, bad = read_meta(p) if p else (None, [])
            ws += bad
            first = doc is None or not any(k in doc for k in KEYS)      # X/meta.json: another writer's keys only
            want[lv] = list(self.extl.get(lv, [])) if first else carried(doc)
            self.extdocs[lv] = (None if bad else p, None if first else doc,
                                os.path.join(self.proc, 'agent') if lv == 'X' and self.proc else None)
        with self.cv:
            for n, d in DOMS.items():
                ws += unknown(d.known, n, want[n])
                self.extl[n] = [x for x in want[n] if x in d.known]
            ws += unknown(TOP + tuple(DOMS), 'top-level', want['X'])
            ws += [f'"{n}" is in the top-level ext list but it is not there ({DOMS[n].absent}); not registered'
                   for n in want['X'] if n in DOMS and not self.ext_here(n)]
        if 'kernel' in want['X']:
            self.kernel_open()
        with self.cv:
            self.extl['X'] = ['kernel'] if self.kernel is not None else []
            for lv in ['X'] + list(DOMS):
                p, doc, tmp = self.extdocs[lv]
                has = [n for n in DOMS if self.ext_here(n)] + self.extl['X'] if lv == 'X' else self.extl[lv]
                new = doc is None or set(carried(doc)) != set(has)       # same as registered: the file is left as it is
                doc = first_doc(has) if doc is None else doc
                if new:
                    enlist(doc, has)
                    if p and (lv == 'X' or self.ext_here(lv)):
                        write_meta(p, doc, tmp)
                self.extdocs[lv] = (p, doc, tmp)
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    # ----- the kernel domain (was the extension as-kernel, ext/as-kernel.md; without it (as-kernel rules 1, 3): no X/kernel, its tools ask the kernel over it) -----
    def kernel_env(self):
        """AOS_KERNEL for its tools: itself when it is a kernel too; else the kernel that manages it (the AOS_KERNEL it was
        started with, kernel rule 4), none when it had none."""
        if not self.proc:
            return {}
        if self.kernel is not None:
            return {kernlib.KERNEL_ENV: self.proc}
        return {kernlib.KERNEL_ENV: self.up_kernel} if self.up_kernel else {}

    def kernel_open(self):
        """The kernel part is made only when needed and only once: on a start whose list has kernel (ext_load), or "X ext
        add kernel" while it runs (kernel_take_on, then kernel_serve). Taken off and back on while it runs (as-kernel rule
        3): the one taken off comes back, its names as they were (kernel rule 39: with the registry off they are in its
        memory only; its X/kernel/conf.json is not read again). True = made (or brought back) now."""
        with self.cv:
            if self.kernel is None and self.proc:
                k = getattr(self, 'kernel_kept', None)
                if k is not None:
                    self.kernel_kept, k.closed = None, False
                    self.kernel = k
                else:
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
