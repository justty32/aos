# agentext.py: how an agent hooks up ext (extdom.py) at X's level and at each subdomain's, and what adding or removing each name does.
# Levels: X ext (agent always; kernel, eca, wca as declared; the plugs attention, llm), X agent ext (goal, compact, tools-call, llm-self, aos-mcp, image),
# X eca ext (eca-a2a), X wca ext (none yet). A start takes on what the list says (the source's on a level's first start,
# then the level's own register X/meta.json, X/<subdomain>/meta.json) and registers what it took on.
# Whether it is an eca or a wca is its own declaration: the list names it, nothing else is looked at ("Which agent is an
# eca" in aos-spec/agent/eca/as-eca, "Which agent is a wca" in aos-spec/agent/wca/as-wca). While running anything at X's
# level may be added or removed except agent itself ("What X's level can add and remove" in aos-spec/agent).
# ExtMixin (a mixin of agent.Agent): has_ext, the calls, X/ext/.sock, the switches of eca and wca (their folder and
# register), llm-self, eca-a2a; claude's default (claude_on) and the llm line as called (llm_run_argv) are
# agentclaude.py's (ClaudeLineMixin), the kernel part agentextkern.py's.
import os

import aoslater
import ecalib
from agentclaude import ClaudeLineMixin
from agentbase import log
from extdom import KEYS, ExtList, carried, enlist, first_doc, meta_path, read_ext, read_meta, unknown, write_meta

# The subdomains with an ext list of their own, in the order "X ext ls" lists them; registered here and nowhere else.
# name -> the extensions that level knows.
DOMS = {'agent': ('goal', 'compact', 'tools-call', 'llm-self', 'aos-mcp', 'image'), 'eca': ('eca-a2a', 'claude'), 'wca': ()}
DECLARED = ('eca', 'wca')        # subdomains that are there only while X's list names them (their own declaration)
PLUGS = ('attention', 'llm')     # X-level domains a plug brings whole: its <name>_take_on, _take_off, _open, _serve
TOP = ('kernel',) + DECLARED + PLUGS     # what X ext can add and remove; agent is there anyway and cannot be removed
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


class ExtMixin(ClaudeLineMixin):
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
        for n in PLUGS:
            top.on_add[n], top.on_rm[n] = getattr(self, n + '_take_on'), getattr(self, n + '_take_off')
        top.on_add['attention'] = self.attention_add         # a failed add leaves nothing (its two notify hooks)
        top.notes['eca'] = self.note_eca_off
        top.why_fixed['agent'] = 'it is this agent itself'
        self.extd = {'X': top}
        for n, known in DOMS.items():
            self.extd[n] = ExtList(n, known, lst(n), self.cv, can_add, self.save, meta=m.get(n),
                                   defaults=self.claude_default if n == 'eca' else None,
                                   reg=meta_path(self.proc, n) if self.proc else '')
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
                    enlist(lv.meta[1], lv.kept())      # a default (claude) is not written in "ext"
                    write_meta(*lv.meta)
        if name == 'wca':
            self.wca_warn_compact()     # the one-line warning a wca without compact gives ("Which wca extensions it carries")
        log(f'ext add: {name} (declared; nothing checks that its llm fits)')
        return ''

    def attention_add(self):
        """X ext add attention: a failed add leaves nothing ("Cannot be added" in aos-spec/base/ext/main-detail), so what it
        put on before failing (its two notify hooks, its queue) is taken off again. -> '' or why not."""
        why = self.attention_take_on()
        if why and self.proc:
            self.attention_take_off()
        return why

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
        d = getattr(self, 'extd', None) or self.ext_plug()      # not made again: an "X ext ..." on X/.sock may hold them already
        self.srvs.append(d['X'].serve(self.proc, 'agent'))
        self.kernel_serve()
        for n in PLUGS:
            getattr(self, n + '_serve')()

    def ext_load(self):
        """After the source and save.json are in ("The list in the instance" in aos-spec/base/ext): each level takes on
        what its list says -- its own register's "ext" when it has one, else (its first start) the source's -- then
        registers what it has: X's register always (agent; kernel when its kernel part came up; eca, wca as listed), a
        subdomain's only while it is there. A warning (status, and a log line) for each name not known. A register whose
        "ext" or "ext-original" is missing or not a list while other keys of ours are there (a hand edit): warned, both
        written again ("ext-original" as on a first start: the source's list), another writer's keys kept."""
        self.extdocs, ws, want, torn = {}, [], {}, {}
        for lv in ['X'] + list(DOMS):
            p = meta_path(self.proc, lv) if self.proc else None
            doc, bad = read_meta(p) if p else (None, [])
            ws += bad
            first = doc is None or not any(k in doc for k in KEYS)      # X/meta.json: another writer's keys only
            src = list(self.extl.get(lv, []))                            # the source's list for this level
            torn[lv] = [] if first else [k for k in ('ext', 'ext-original') if not isinstance(doc.get(k), list)]
            if torn[lv]:    # a hand edit left "ext" or "ext-original" out (or not a list): both written again, the rest kept
                ws.append(f'{p}: {" and ".join(torn[lv])} missing or not a list; written again')
                if 'ext-original' in torn[lv]:      # as on a first start: what the source lists and this level knows
                    doc['ext-original'] = ['agent'] + [n for n in src if n in TOP] if lv == 'X' else [n for n in src if n in DOMS[lv]]
            want[lv] = src if first else carried(doc)
            self.extdocs[lv] = (None if bad else p, None if first else doc,
                                os.path.join(self.proc, 'agent') if lv == 'X' and self.proc else None)
        with self.cv:
            for n, known in DOMS.items():
                ws += unknown(known, n, want[n])
                self.extl[n] = [x for x in want[n] if x in known]
            ws += unknown(TOP + ('agent',), 'top-level', want['X'])
        if 'kernel' in want['X']:
            self.kernel_open()
        llm_why = self.llm_open() if 'llm' in want['X'] else ''      # "Stop and start" in aos-spec/llm/kernel/as-llm: as ext add llm
        if llm_why:
            ws.append(f'llm in the top-level ext list was not taken on: {llm_why}')
        with self.cv:
            self.extl['X'] = [n for n in want['X'] if n in DECLARED + PLUGS and not (n == 'llm' and llm_why)
                              or (n == 'kernel' and self.kernel is not None)]
            for lv in ['X'] + list(DOMS):
                p, doc, tmp = self.extdocs[lv]
                has = ['agent'] + self.extl['X'] if lv == 'X' else self.extl[lv]
                new = doc is None or bool(torn[lv]) or set(carried(doc)) != set(has)     # same as registered: the file is left as it is
                doc = first_doc(has) if doc is None else doc
                if new:
                    enlist(doc, has)
                    if p and (lv == 'X' or self.ext_here(lv)):
                        write_meta(p, doc, tmp)
                self.extdocs[lv] = (p, doc, tmp)
        if self.proc and self.ext_here('eca'):
            ecalib.eca_dir(self.proc)       # X/eca/.exec from the start ("Where eca's things are")
        for n in PLUGS:
            if self.proc and n in self.extl['X']:
                getattr(self, n + '_open')()
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    # ----- eca-a2a: eca-llm learns it from its argv -----
    def a2a_on(self):
        """eca-a2a is an extension of the eca level: carried only by a declared eca that lists it."""
        with self.cv:
            return self.ext_here('eca') and 'eca-a2a' in self.extl.get('eca', ())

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
