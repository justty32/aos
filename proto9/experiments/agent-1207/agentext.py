# agentext.py: how an agent plugs in ext (extdom.py; user 12-09 paragraphs 299, 309-314) and what each switch does -- three levels, a list each (copied from the source on the first start into the agent's own X/ext/meta.json, X/agent/meta.json, X/eca/meta.json, read from there after: ext-common 0.2.0 rule 6): X ext (self.doms: kernel, the domain taken on beside agent; agent, and eca for an eca, it has anyway), X agent ext (self.exts: goal, compact, tools-call, llm-self, aos-mcp), X eca ext (self.eca_exts: eca-a2a); ExtMixin (a mixin of agent.Agent): has_ext / has_dom, the calls, X/ext/.sock, and the switches: kernel (X kernel ..., X/kernel/, AOS_KERNEL for its tools, the procs it started on stop and start; taken on while running: made and served at once), llm-self (AOS_AGENT_SELF for the llm), eca-a2a (eca-llm's own --a2a-unlisted); goal, compact and tools-call are switched where their calls are (agentcalls, agenttools).
import json, os

import kernlib
from agentbase import log
from extdom import ExtList, carried, meta_path, names_of, read_ext, read_meta, unknown, write_meta  # noqa: F401
                                                  # (read_ext: agentsrc takes it from here)

KNOWN = {'meta': ('kernel',), 'agent': ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp'), 'eca': ('eca-a2a',)}
FIXED = ('agent', 'eca')        # X ext: domains known that cannot be taken on while running
UNLISTED = '--a2a-unlisted'     # eca-llm's own flag (ours): eca-a2a is not in the source's eca ext list
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call'}
LISTS = {'X': 'doms', 'agent': 'exts', 'eca': 'eca_exts'}     # level -> the attribute (and its old save.json key)


class ExtMixin:
    """The switch of each extension (user 12-09 paragraph 299): a mixin of agent.Agent. self.exts / self.eca_exts: the
    lists it carries now; read from its own meta.json a level (ext_load), from the source (load_source) on the first start."""

    def has_ext(self, name):
        with self.cv:
            return name in self.exts or name in self.eca_exts

    def has_dom(self, name):
        with self.cv:
            return name in self.doms

    def ext_missing(self, call):
        """The usage line of a call that belongs to something this agent does not carry (rc 2, nothing done)."""
        if call == 'kernel':
            return 'kernel: this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one); nothing done'
        e = CALLS[call]
        where = f'{self.src}/.aosm' if self.src else 'S/.aosm'
        return (f'agent {call}: this agent does not carry the extension {e} (it is not in the "ext" list of the meta '
                f'{where} points "agent" at; "X agent ext add {e}" takes it on); nothing done')

    def ext_plug(self):
        """The three lists of this agent (extdom.ExtList), under its lock, saved after each call: self.extd["X"] (X ext),
        ["agent"] (X agent ext), ["eca"] (X eca ext). Taking on kernel makes and serves the kernel part at once."""
        def can_add():
            return 'the agent is stopping' if self.stopping else ''
        m = getattr(self, 'extdocs', {})
        top = ExtList('X', KNOWN['meta'], lambda: self.doms, self.cv, can_add, self.save, meta=m.get('X'),
                      base=lambda: ['agent'] + (['eca'] if self.eca_cli() is not None else []), fixed=FIXED)
        top.on_add['kernel'] = self.kernel_take_on
        self.extd = {'X': top, 'agent': ExtList('agent', KNOWN['agent'], lambda: self.exts, self.cv, can_add, self.save,
                                                meta=m.get('agent')),
                     'eca': ExtList('eca', KNOWN['eca'], lambda: self.eca_exts, self.cv, can_add, self.save,
                                    meta=m.get('eca'))}
        return self.extd

    def ext_call(self, level, argv, out):
        """The thin entry: "ext ..." at X, "agent ext ...", "eca ext ..." (agentcalls)."""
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
        rule 6; user 12-09 paragraphs 321-323). Not there: an old save.json's doms / exts / eca_exts (moved, they go out
        of save.json at its next write), else the source's list, go in as its "ext" and the file is written. Then a
        warning (status, and a log line) for each name not known."""
        self.extdocs, ws = {}, []
        if self.proc:
            try:
                with open(os.path.join(self.proc, 'agent', 'save.json'), encoding='utf-8') as fh:
                    old = json.load(fh)
            except (OSError, ValueError):
                old = {}
            old = old if isinstance(old, dict) else {}
            for lv, attr in LISTS.items():
                p = meta_path(self.proc, lv)
                doc, bad = read_meta(p)
                ws += bad
                if doc is None:
                    doc = {'ext': names_of(old[attr]) if attr in old else list(getattr(self, attr))}
                    if bad:
                        p = None
                    else:
                        write_meta(p, doc)
                        if attr in old:
                            log(f'moved the {lv} ext list from save.json to {p}')
                with self.cv:
                    setattr(self, attr, carried(doc))
                self.extdocs[lv] = (p, doc)
        with self.cv:
            ws += (unknown(KNOWN['meta'] + FIXED, 'top-level', self.doms) + unknown(KNOWN['agent'], 'agent', self.exts) +
                  unknown(KNOWN['eca'], 'eca', self.eca_exts))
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
            llm, on = list(self.llm), 'eca-a2a' in self.eca_exts
        if not on and E.split_llm(llm) is not None:
            llm.insert(2, UNLISTED)
        return llm

    def ext_a2a(self, opts):
        """eca-llm's own options as the screen sees them (agenteca): eca-a2a off when the source does not list it."""
        with self.cv:
            on = 'eca-a2a' in self.eca_exts
        if opts and opts.get('a2a') and not on:
            import ecalib as E
            opts = dict(opts, a2a=False, off=E.UNLISTED_WHY)
        return opts
