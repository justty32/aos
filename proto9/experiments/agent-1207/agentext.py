# agentext.py: which extensions an agent carries (user 12-09 paragraph 299) -- S/.aosm points a domain at its meta ("agent": "agent/meta.json", "eca": "eca/meta.json"; a path from S, or absolute) and that meta's "ext" lists the extensions; no key, no meta file or no "ext" = none carried, only the main line. read_ext reads it; ExtMixin (a mixin of agent.Agent) answers has_ext and does what the switch changes: as-kernel (X kernel ..., X/kernel/, AOS_KERNEL for its tools, the procs it started on stop and start), llm-self (AOS_AGENT_SELF for the llm), eca-a2a (eca-llm's own --a2a-unlisted); goal, compact and tools-call are switched where their calls are (agentcalls, agenttools).
import json, os

import kernlib
from agentbase import log

KNOWN = {'agent': ('goal', 'compact', 'tools-call', 'llm-self', 'as-kernel', 'aos-mcp'), 'eca': ('eca-a2a',)}
UNLISTED = '--a2a-unlisted'     # eca-llm's own flag (ours): eca-a2a is not in the source's eca ext list
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call', 'kernel': 'as-kernel'}


def read_ext(S, domain):
    """S/.aosm -> the meta of `domain` -> its "ext": (the names as written, dropping repeats; warnings). Nothing there
    (no .aosm, not JSON, no key, the meta not there, no "ext") is none and says nothing; a meta or a list written wrong
    is none too, with one warning."""
    try:
        with open(os.path.join(S, '.aosm'), encoding='utf-8') as fh:
            m = json.load(fh)
    except (OSError, ValueError):
        return [], []
    if not isinstance(m, dict) or domain not in m:
        return [], []
    rel = m[domain]
    if not isinstance(rel, str) or not rel:
        return [], [f'{S}/.aosm: "{domain}" is not a path to a meta file; no {domain} extensions carried']
    p = os.path.normpath(rel if os.path.isabs(rel) else os.path.join(S, rel))
    if not os.path.isfile(p):
        return [], []
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError) as e:
        return [], [f'{p}: cannot read it as JSON ({e}); no {domain} extensions carried']
    if not isinstance(d, dict):
        return [], [f'{p}: not a JSON object; no {domain} extensions carried']
    if 'ext' not in d:
        return [], []
    ext = d['ext']
    if not isinstance(ext, list) or not all(isinstance(x, str) for x in ext):
        return [], [f'{p}: "ext" is not a list of names; no {domain} extensions carried']
    out = []
    for x in ext:
        if x not in out:
            out.append(x)
    return out, []


def unknown(domain, names):
    """A warning for each name in the list this prototype does not know (it is left out; the agent starts anyway)."""
    return [f'{domain} extension "{n}" in the source\'s ext list is not known here (known: {", ".join(KNOWN[domain])}); '
            'left out' for n in names if n not in KNOWN[domain]]


class ExtMixin:
    """The switch of each extension (user 12-09 paragraph 299): a mixin of agent.Agent. self.exts / self.eca_exts: the
    lists read from the source (load_source) on the first start, kept across a restart (save.json) like llm and system."""

    def has_ext(self, name):
        with self.cv:
            return name in self.exts or name in self.eca_exts

    def ext_missing(self, call):
        """The usage line of a call that belongs to an extension this agent does not carry (rc 2, nothing done)."""
        e = CALLS[call]
        where = f'{self.src}/.aosm' if self.src else 'S/.aosm'
        return (f'{"agent " if call != "kernel" else ""}{call}: this agent does not carry the extension {e} (it is not '
                f'in the "ext" list of the meta {where} points "agent" at); nothing done')

    def ext_warn_unknown(self):
        """After the source and what was kept are in: a warning (status, and a log line) for each name not known."""
        with self.cv:
            ws = unknown('agent', self.exts) + unknown('eca', self.eca_exts)
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    # ----- as-kernel (ext/as-kernel.md; without it agent rule 27: no X/kernel, its tools ask the kernel over it) -----
    def kernel_env(self):
        """AOS_KERNEL for its tools: itself with as-kernel; else the kernel that manages it (the AOS_KERNEL it was
        started with, kernel rule 4), none when it had none."""
        if not self.proc:
            return {}
        if self.kernel is not None:
            return {kernlib.KERNEL_ENV: self.proc}
        return {kernlib.KERNEL_ENV: self.up_kernel} if self.up_kernel else {}

    def kernel_open(self):
        """The kernel part is made only when needed and only once: on a start that carries as-kernel; a later "become a
        kernel now" (user 12-09 paragraph 300, not a call yet) would be: add 'as-kernel' to self.exts (saved), then
        kernel_open() and kernel_serve() while it runs; nothing else of the agent changes."""
        if self.kernel is None and self.proc and self.has_ext('as-kernel'):
            self.kernel = kernlib.Kernel(self.proc)     # makes X/kernel/procs/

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
