# agentext.py: how an agent hooks up ext (extdom.py) at X's level and at each subdomain's, and what adding or removing each name does.
# Levels: X ext (agent always; kernel, eca, wca as declared), X agent ext (goal, compact, tools-call, llm-self, aos-mcp, image),
# X eca ext (eca-a2a), X wca ext (none yet). A start takes on what the list says (the source's on a level's first start,
# then the level's own register X/meta.json, X/<subdomain>/meta.json) and registers what it took on.
# Whether it is an eca or a wca is its own declaration: the list names it, nothing else is looked at ("Which agent is an
# eca" in aos-spec/agent/eca/as-eca, "Which agent is a wca" in aos-spec/agent/wca/as-wca). While running anything at X's
# level may be added or removed except agent itself ("What X's level can add and remove" in aos-spec/agent).
# ExtMixin (a mixin of agent.Agent): has_ext, the calls, X/ext/.sock, the switches of kernel (X/kernel/, AOS_KERNEL for
# its tools, its procs put to sleep and woken), eca and wca (their folder and register), llm-self, eca-a2a.
import os

import aoslater
import ecalib
import kernlib
import kernold
import kernreg
from agentbase import log
from extdom import KEYS, ExtList, carried, enlist, first_doc, meta_path, read_ext, read_meta, unknown, write_meta

# The subdomains with an ext list of their own, in the order "X ext ls" lists them; registered here and nowhere else.
# name -> the extensions that level knows.
DOMS = {'agent': ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp', 'image'), 'eca': ('eca-a2a', 'claude'), 'wca': ()}
DECLARED = ('eca', 'wca')        # subdomains that are there only while X's list names them (their own declaration)
TOP = ('kernel',) + DECLARED     # what X ext can add and remove; agent is there anyway and cannot be removed
UNLISTED = '--a2a-unlisted'      # eca-llm's own flag (ours): eca-a2a is not carried at the eca level
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call'}


def read_levels(S):
    """load_source: every level's list from the source folder S, each from its own meta ("What to write in the source
    folder" in aos-spec/base/ext): S/meta.json for X's own, S/<subdomain>/meta.json for each one in DOMS, unless that
    level's .aosm "meta" points elsewhere -> ({level: names}, warnings)."""
    out, ws = {}, []
    for lv, d in [('X', S)] + [(n, os.path.join(S, n)) for n in DOMS]:
        out[lv], w = read_ext(d, 'top-level' if lv == 'X' else lv)
        ws += w
    return out, ws


class ExtMixin:
    """The switch of each extension: a mixin of agent.Agent. self.extl: {level: what it carries} ("X": kernel, eca,
    wca as taken on; each subdomain in DOMS: its extensions); filled by load_source, taken on and registered by
    ext_load."""

    def has_ext(self, name):
        with self.cv:
            return any(name in v for lv, v in self.extl.items() if lv != 'X')

    def ext_here(self, name):
        """A subdomain that is there now (it takes "X <name> ext ..."): agent always, eca and wca while declared."""
        if name == 'agent':
            return True
        with self.cv:
            return name in DECLARED and name in self.extl.get('X', ())

    def ext_missing(self, call):
        """The usage line of a call that belongs to something this agent does not carry (rc 2, nothing done)."""
        if call == 'kernel':
            return 'kernel: this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one); nothing done'
        e = CALLS[call]
        return (f'agent {call}: this agent does not carry the extension {e} ("X agent ext ls" has no {e}; '
                f'"X agent ext add {e}" takes it on); nothing done')

    def ext_plug(self):
        """The lists of this agent (extdom.ExtList), under its lock, saved after each call: self.extd["X"] (X ext), and one
        a subdomain in DOMS (X agent ext, X eca ext, ...)."""
        def can_add():
            return 'the agent is stopping' if self.stopping else ''
        m = getattr(self, 'extdocs', {})
        lst = lambda lv: lambda: self.extl.setdefault(lv, [])
        top = ExtList('X', TOP, lst('X'), self.cv, can_add, self.save, meta=m.get('X'), fixed=('agent',),
                      base=lambda: ['agent'])
        top.on_add['kernel'] = self.kernel_take_on
        top.on_rm['kernel'] = self.kernel_take_off         # outside the lock: putting its procs to sleep takes up to 5 s
        for n in DECLARED:
            top.on_add[n] = lambda n=n: self.dom_take_on(n)
        top.notes['eca'] = self.note_eca_off
        top.why_fixed['agent'] = 'it is this agent itself'
        self.extd = {'X': top}
        for n, known in DOMS.items():
            self.extd[n] = ExtList(n, known, lst(n), self.cv, can_add, self.save, meta=m.get(n))
        ag = self.extd['agent']
        ag.on_rm_locked['goal'] = self.goal_take_off       # under the lock: no goal set between clearing it and the rm
        ag.on_rm_locked['image'] = self.image_take_off     # under the lock: no picture comes in between clearing and the rm
        ag.on_add['image'] = self.image_take_on
        ag.notes.update({'tools-call': self.note_tools_call, 'llm-self': self.note_llm_self,
                         'compact': self.note_compact, 'image': self.note_image})
        return self.extd

    def dom_take_on(self, name):
        """X ext add eca|wca (on_add, before X's list registers it): its folder X/<name>/ and its level's register
        X/<name>/meta.json, written only once it is there. Nothing is checked against the llm: it is a declaration."""
        if self.proc:
            if name == 'eca':
                ecalib.eca_dir(self.proc)       # X/eca/.exec, the attach program ("Where eca's things are")
            lv = self.extd[name]
            if lv.meta and lv.meta[0]:
                with self.cv:
                    enlist(lv.meta[1], lv.names())
                    write_meta(*lv.meta)
        if name == 'wca':
            self.wca_warn_compact()     # the one-line warning a wca without compact gives ("Which wca extensions it carries")
        log(f'ext add: {name} (declared; nothing checks that its llm fits)')
        return ''

    def image_take_on(self):
        """X agent ext add image: nothing to prepare; a start's warning about pictures kept without image goes. -> ''."""
        self.image_unwarn()
        return ''

    def image_take_off(self):
        """X agent ext rm image ("Removing image clears the images" in aos-spec/agent/image): every picture in the history
        and in the messages not taken in yet becomes its mark (agentmedia.media_strip); the copies go at the save after
        the call. Asks nothing, takes no flag. -> ''."""
        self.image_cleared = self.media_strip()
        n, k, drawn = self.image_cleared
        self.image_unwarn()
        log(f'ext rm: image ({n} pictures removed from {k} entries, {drawn} of them drawn by the model)')
        return ''

    # ----- what an rm says once it is off ("Remove now: rm" in aos-spec/base/ext: not checked, said) -----
    def note_tools_call(self):
        return 'aos-mcp needs tools-call: the calls it makes fail from now on' if self.has_ext('aos-mcp') else ''

    def note_llm_self(self):
        if self.ext_here('wca'):
            return 'a wca\'s webchat adapter needs llm-self: it may stop working from its next call (it is still a wca)'
        if self.eca_cli() is not None:
            return 'eca-llm needs llm-self: from its next call it gets no AOS_AGENT_SELF (no kept conversation, no tools)'
        return ''

    def note_compact(self):
        return ('a wca needs compact for an over-long turn: from now on such a turn is retried without compacting, then cut'
                if self.ext_here('wca') else '')

    def note_image(self):
        """What ext rm image cleared (image_take_off), and that it does not come back."""
        n, k, drawn = getattr(self, 'image_cleared', None) or (0, 0, 0)
        self.image_cleared = None
        if not n:
            return 'no pictures were in the history or waiting: nothing removed'
        return (f'removed {n} picture{"s" if n != 1 else ""} from {k} entr{"ies" if k != 1 else "y"} (history and messages '
                f'not taken in yet), {drawn} of them drawn by the model; the words stay, each picture left as a mark like '
                f'"[image png 97B red.png]". They do not come back: "{self.root()} agent ext add image" takes pictures again from '
                'then on')

    def note_eca_off(self):
        """X ext rm eca leaves an open screen as it is (removing is a declaration only); say how to end it."""
        if not self.proc or not self.screen_up():
            return ''
        return ('its eca screen is still open and "X eca close" no longer answers; it closes when the agent stops, or '
                f'"X ext add eca" then "X eca close", or: {" ".join(ecalib.tmux_argv(self.root()))} kill-server')

    def ext_call(self, level, argv, out):
        """The thin entry: "ext ..." at X, "<subdomain> ext ..." (agentcalls)."""
        d = getattr(self, 'extd', None) or self.ext_plug()
        if level == 'agent' and argv == ['rm', 'image'] and not self.has_ext('image') and self.media_left():
            return self.image_rm_absent(out)
        return d[level].call(argv, out)

    def image_rm_absent(self, out):
        """"image when X stops and starts again" in aos-spec/agent/image: image was taken off the list by hand while stopped
        and the history still has pictures; the warning at start suggests "ext rm image", which then clears them (the list
        is left as it is: image is not carried)."""
        with self.cv:
            if self.stopping:
                out.write('error: ext rm: the agent is stopping; nothing changed\n')
                return 1
            self.image_take_off()
        try:
            out.write('it does not carry image\n' + self.note_image() + '\n')
        finally:
            self.save()
        return 0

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
                self.kernel.wake_all()      # as-kernel: taken off and back, the ones it put to sleep wake
        except OSError as e:
            return f'its kernel part could not be made ({e})'
        except (kernreg.Unreadable, kernold.RootTaken) as e:      # its registry cannot be read; another kernel holds its root
            return f'its kernel part could not be made: {e}'
        log('ext add: kernel (a kernel from now on)')
        return ''

    def kernel_take_off(self):
        """X ext rm kernel (ExtList on_rm, before it is unregistered; "Remove" in aos-spec/proc/kernel/as-kernel): taken off first
        under the lock (no X kernel ... starts a proc from then on), then stopped: X/kernel/*.sock go, the procs it runs go
        to sleep (up to 5 s); X/kernel/ stays. When stopping it fails it is put back, serving again. -> '' or why not."""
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
        self.kernel_kept = k      # taken back on, the same one (its names in memory: the registry may be off)
        log(f'ext rm: kernel (no kernel from now on; {n} put to sleep)')
        return ''

    def ext_load(self):
        """After the source and save.json are in ("The list in the instance" in aos-spec/base/ext): each level takes on
        what its list says -- its own register's "ext" when it has one, else (its first start) the source's -- then
        registers what it has: X's register always (agent; kernel when its kernel part came up; eca, wca as listed), a
        subdomain's only while it is there. A warning (status, and a log line) for each name not known."""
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
            for n, known in DOMS.items():
                ws += unknown(known, n, want[n])
                self.extl[n] = [x for x in want[n] if x in known]
            ws += unknown(TOP + ('agent',), 'top-level', want['X'])
        if 'kernel' in want['X']:
            self.kernel_open()
        with self.cv:
            self.extl['X'] = [n for n in want['X'] if n in DECLARED or (n == 'kernel' and self.kernel is not None)]
            for lv in ['X'] + list(DOMS):
                p, doc, tmp = self.extdocs[lv]
                has = ['agent'] + self.extl['X'] if lv == 'X' else self.extl[lv]
                new = doc is None or set(carried(doc)) != set(has)       # same as registered: the file is left as it is
                doc = first_doc(has) if doc is None else doc
                if new:
                    enlist(doc, has)
                    if p and (lv == 'X' or self.ext_here(lv)):
                        write_meta(p, doc, tmp)
                self.extdocs[lv] = (p, doc, tmp)
        if self.proc and self.ext_here('eca'):
            ecalib.eca_dir(self.proc)       # X/eca/.exec from the start ("Where eca's things are")
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    # ----- the kernel domain (as-kernel in aos-spec/proc/kernel; without it: no X/kernel, its tools ask the kernel over it) -----
    def kernel_env(self):
        """AOS_KERNEL for its tools: itself when it is a kernel too; else the kernel that manages it (the AOS_KERNEL it was
        started with, "AOS_KERNEL" in aos-spec/proc/kernel), none when it had none."""
        if not self.proc:
            return {}
        if self.kernel is not None:
            return {kernlib.KERNEL_ENV: self.proc}
        return {kernlib.KERNEL_ENV: self.up_kernel} if self.up_kernel else {}

    def kernel_open(self):
        """The kernel part is made only when needed and only once: on a start whose list has kernel (ext_load), or "X ext
        add kernel" while it runs (kernel_take_on, then kernel_serve). Taken off and back on while it runs ("Remove" in
        aos-spec/proc/kernel/as-kernel): the one taken off comes back, its names as they were ("Switch for saving the registry
        list" in aos-spec/proc/kernel/registry: with the registry off they are in its memory only; its X/kernel/conf.json is not read again). True = made (or brought back) now."""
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
        """"One more step when stopping and starting again" in aos-spec/proc/kernel/as-kernel: on a start the procs it started wake before started is sent."""
        if self.kernel is not None:
            self.kernel.log(f'up: {self.proc} (the kernel of agent {self.proc})')
            self.kernel.wake_all()

    def kernel_down(self):
        """"How to carry it" in aos-spec/proc/kernel/as-kernel: on a stop the procs it started go to sleep (they wake when it starts again)."""
        if self.kernel is not None:
            self.kernel.shutdown()

    # ----- eca-a2a: eca-llm learns it from its argv -----
    def a2a_on(self):
        """eca-a2a is an extension of the eca level: carried only by a declared eca that lists it."""
        with self.cv:
            return self.ext_here('eca') and 'eca-a2a' in self.extl.get('eca', ())

    def llm_argv(self):
        """The llm argv as called: eca-llm on an agent that does not carry eca-a2a gets --a2a-unlisted after the CLI's
        name (agent llm still prints it as set)."""
        with self.cv:
            llm = list(self.llm)
        if not self.a2a_on() and ecalib.split_llm(llm) is not None:
            llm.insert(2, UNLISTED)
        return llm

    def llm_run(self, llm):
        """"Words with $" in aos-spec/base/req: the llm line as run now, its $AOS_... words replaced from our own env ->
        (argv, None), or (None, why) when it cannot be called (a failed llm call, "exit" null: agent/main/detail.md "llm").
        No line: why is the start's warning on a source line that could not be split (agent/source.md), else "no llm set"."""
        if not llm:
            return None, self.llm_warn or 'no llm set'
        try:
            return aoslater.replace(llm), None
        except aoslater.CannotCall as e:
            return None, f'the llm cannot be called: {e}; or give it another line: agent llm set ...'

    def ext_a2a(self, opts):
        """eca-llm's own options as the screen sees them (agenteca): eca-a2a off when it is not carried."""
        if opts and opts.get('a2a') and not self.a2a_on():
            opts = dict(opts, a2a=False, off=ecalib.UNLISTED_WHY)
        return opts
