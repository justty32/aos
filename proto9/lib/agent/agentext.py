# agentext.py: how an agent hooks up ext (extdom.py) at X's level and at each subdomain's, and what adding or removing each name does.
# Levels: X ext (agent always; kernel, eca, wca as declared; the plugs attention, llm), X agent ext (goal, compact, tools-call, llm-self, aos-mcp, image),
# X eca ext (eca-a2a), X wca ext (none yet). A start takes on what the list says (the source's on a level's first start,
# then the level's own register X/meta.json, X/<subdomain>/meta.json) and registers what it took on.
# Whether it is an eca or a wca is its own declaration: the list names it, nothing else is looked at ("Which agent is an
# eca" in aos-spec/agent/eca/as-eca, "Which agent is a wca" in aos-spec/agent/wca/as-wca). While running anything at X's
# level may be added or removed except agent itself ("What X's level can add and remove" in aos-spec/agent).
# ExtMixin (a mixin of agent.Agent): has_ext, the calls, X/ext/.sock, image's switch, the llm line as called (llm_run_argv). What
# each level knows is EXT with each plug's PLUG 'ext' names laid in (agent.py: Agent.TOP, Agent.DOMS); a plug's switches (add, rm,
# notes, what a start does) are its PLUG 'ext' 'switch' (agent_plug.switch); the kernel part is agentextkern.py's.
import os

import aos_later
import agent_plug
from agentbase import log
from extdom import KEYS, ExtList, carried, enlist, first_doc, meta_path, read_meta, unknown, write_meta

# The names the body knows, level by level: X ext and X agent ext. The plugs lay theirs in and bring the other levels (PLUG 'ext'
# 'names'; agent.py puts them together: Agent.TOP, Agent.DOMS).
EXT = {'X': ('kernel',), 'agent': ('tools-call', 'llm-self', 'aos-mcp', 'image')}
CALLS = {'goal': 'goal', 'compact': 'compact', 'tools call': 'tools-call'}


class ExtMixin:
    """The switch of each extension: a mixin of agent.Agent. self.extl: {level: what it carries} ("X": kernel, eca,
    wca as taken on; each subdomain in Agent.DOMS: its extensions); filled by load_source, taken on and registered by
    ext_load."""

    def has_ext(self, name):
        with self.cv:
            return any(name in v for lv, v in self.extl.items() if lv != 'X')

    def ext_here(self, name):
        """A subdomain that is there now (it takes "X <name> ext ..."): agent always, a plug's level (eca, wca) while
        X's list names it."""
        if name == 'agent':
            return True
        with self.cv:
            return name in self.DOMS and name in self.extl.get('X', ())

    def ext_missing(self, call):
        """The usage line of a call that belongs to something this agent does not carry (rc 2, nothing done)."""
        if call == 'kernel':
            return 'kernel: this agent is no kernel ("X ext ls" has no kernel; "X ext add kernel" makes it one); nothing done'
        e = CALLS[call]
        return (f'agent {call}: this agent does not carry the extension {e} ("X agent ext ls" has no {e}; '
                f'"X agent ext add {e}" takes it on); nothing done')

    def ext_plug(self):
        """The lists of this agent (extdom.ExtList), under its lock, saved after each call: self.extd["X"] (X ext), and one
        a subdomain in Agent.DOMS (X agent ext, X eca ext, ...); each with the plugs' switches (PLUG 'ext' 'switch')."""
        def can_add():
            return 'the agent is stopping' if self.stopping else ''
        m = getattr(self, 'extdocs', {})
        lst = lambda lv: lambda: self.extl.setdefault(lv, [])
        top = ExtList('X', self.TOP, lst('X'), self.cv, can_add, self.save, meta=m.get('X'), fixed=('agent',),
                      base=lambda: ['agent'])
        top.on_add['kernel'] = self.kernel_take_on
        top.on_rm['kernel'] = self.kernel_take_off         # outside the lock: putting its procs to sleep takes up to 5 s
        top.why_fixed['agent'] = 'it is this agent itself'
        self.extd = {'X': top}
        for n, known in self.DOMS.items():
            dm = agent_plug.defaults(self.PLUGS, n)
            self.extd[n] = ExtList(n, known, lst(n), self.cv, can_add, self.save, meta=m.get(n),
                                   defaults=getattr(self, dm) if dm else None,
                                   reg=meta_path(self.proc, n) if self.proc else '')
        ag = self.extd['agent']
        ag.on_rm_locked['image'] = self.image_take_off     # under the lock: no picture comes in between clearing and the rm
        ag.on_add['image'] = self.image_take_on
        ag.notes.update({'tools-call': self.note_tools_call, 'image': self.note_image})
        for lv, d in self.extd.items():      # the plugs' switches, in their order
            for n in d.known:
                for kind, slot in (('add', d.on_add), ('rm', d.on_rm), ('rm_locked', d.on_rm_locked)):
                    ms = agent_plug.switch(self.PLUGS, lv, n, kind)
                    if ms:
                        slot[n] = getattr(self, ms[0])
                notes = agent_plug.switch(self.PLUGS, lv, n, 'note')
                if notes:      # more than one plug: the last that has something to say (llm-self: a declared wca's before eca-llm's)
                    d.notes[n] = lambda notes=notes: next((s for s in (getattr(self, k)() for k in reversed(notes)) if s), '')
                if lv == 'X' and n in self.DOMS:      # a plug's level (eca, wca): its register first, then the plug's 'add' (dom_take_on)
                    d.on_add[n] = lambda n=n: self.dom_take_on(n)
        return self.extd

    def dom_take_on(self, name):
        """X ext add <a plug's level> (eca, wca; on_add, before X's list registers it): its level's register
        X/<name>/meta.json, written only once it is there, then the plug's 'add' (eca: its folder X/eca/; wca: the warning
        without compact). Nothing is checked against the llm: it is a declaration."""
        if self.proc:
            lv = self.extd[name]
            if lv.meta and lv.meta[0]:
                with self.cv:
                    enlist(lv.meta[1], lv.kept())      # a default (claude) is not written in "ext"
                    write_meta(*lv.meta)
        for k in agent_plug.switch(self.PLUGS, 'X', name, 'add'):
            getattr(self, k)()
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
        for n in self.TOP:      # a plug's X name: its socket (attention, llm)
            for k in agent_plug.switch(self.PLUGS, 'X', n, 'serve')[:1]:
                getattr(self, k)()

    def ext_load(self):
        """After the source and save.json are in ("The list in the instance" in aos-spec/base/ext): each level takes on
        what its list says -- its own register's "ext" when it has one, else (its first start) the source's -- then
        registers what it has: X's register always (agent; kernel when its kernel part came up; eca, wca as listed), a
        subdomain's only while it is there. A warning (status, and a log line) for each name not known. A register whose
        "ext" or "ext-original" is missing or not a list while other keys of ours are there (a hand edit): warned, both
        written again ("ext-original" as on a first start: the source's list), another writer's keys kept."""
        self.extdocs, ws, want, torn = {}, [], {}, {}
        for lv in ['X'] + list(self.DOMS):
            p = meta_path(self.proc, lv) if self.proc else None
            doc, bad = read_meta(p) if p else (None, [])
            ws += bad
            first = doc is None or not any(k in doc for k in KEYS)      # X/meta.json: another writer's keys only
            src = list(self.extl.get(lv, []))                            # the source's list for this level
            torn[lv] = [] if first else [k for k in ('ext', 'ext-original') if not isinstance(doc.get(k), list)]
            if torn[lv]:    # a hand edit left "ext" or "ext-original" out (or not a list): both written again, the rest kept
                ws.append(f'{p}: {" and ".join(torn[lv])} missing or not a list; written again')
                if 'ext-original' in torn[lv]:      # as on a first start: what the source lists and this level knows
                    doc['ext-original'] = ['agent'] + [n for n in src if n in self.TOP] if lv == 'X' else [n for n in src if n in self.DOMS[lv]]
            want[lv] = src if first else carried(doc)
            self.extdocs[lv] = (None if bad else p, None if first else doc,
                                os.path.join(self.proc, 'agent') if lv == 'X' and self.proc else None)
        with self.cv:
            for n, known in self.DOMS.items():
                ws += unknown(known, n, want[n])
                self.extl[n] = [x for x in want[n] if x in known]
            ws += unknown(self.TOP + ('agent',), 'top-level', want['X'])
        if 'kernel' in want['X']:
            self.kernel_open()
        whys = {}      # a plug's 'load' (llm: "Stop and start" in aos-spec/llm/kernel/as-llm, as ext add llm): '' or why not taken on
        for n in self.TOP:
            ms = agent_plug.switch(self.PLUGS, 'X', n, 'load')
            why = getattr(self, ms[0])() if ms and n in want['X'] else ''
            if why:
                whys[n] = why
                ws.append(f'{n} in the top-level ext list was not taken on: {why}')
        with self.cv:
            self.extl['X'] = [n for n in want['X'] if n in self.TOP and n != 'kernel' and n not in whys
                              or (n == 'kernel' and self.kernel is not None)]
            for lv in ['X'] + list(self.DOMS):
                p, doc, tmp = self.extdocs[lv]
                has = ['agent'] + self.extl['X'] if lv == 'X' else self.extl[lv]
                new = doc is None or bool(torn[lv]) or set(carried(doc)) != set(has)     # same as registered: the file is left as it is
                doc = first_doc(has) if doc is None else doc
                if new:
                    enlist(doc, has)
                    if p and (lv == 'X' or self.ext_here(lv)):
                        write_meta(p, doc, tmp)
                self.extdocs[lv] = (p, doc, tmp)
        agent_plug.call(self, self.PLUGS, 'ext_loaded')       # eca: X/eca/.exec from the start ("Where eca's things are")
        for n in self.TOP:      # a plug's X name the list has: what it opens at the start (attention)
            ms = agent_plug.switch(self.PLUGS, 'X', n, 'open')
            if ms and self.proc and n in self.extl['X']:
                getattr(self, ms[0])()
        for w in ws:
            log('warning: ' + w)
            self.warn(w)

    def llm_run(self, llm):
        """"Words with $" in aos-spec/base/req: the llm line as run now, its $AOS_... words replaced from our own env ->
        (argv, None), or (None, why) when it cannot be called (a failed llm call, "exit" null: agent/main/detail.md "llm").
        No line: why is the start's warning on a source line that could not be split (agent/source.md), else "no llm set"."""
        if not llm:
            return None, self.llm_warn or 'no llm set'
        try:
            return aos_later.replace(llm), None
        except aos_later.CannotCall as e:
            return None, f'the llm cannot be called: {e}; or give it another line: agent llm set ...'

    def llm_run_argv(self):
        """The llm argv as called now -> (argv, None) or (None, why) as llm_run; each plug at llm_argv is given the argv
        and gives it back with its own flags (eca: eca-llm's, agentclaude.eca_flags). Decided from one reading of the line,
        under the lock (agent llm set waits); agent llm still prints the line as set."""
        with self.cv:
            run, why = self.llm_run(list(self.llm))
            for p in self.PLUGS:
                if run is not None and 'llm_argv' in p.get('at', {}):
                    run = getattr(self, p['at']['llm_argv'])(run)
            return run, why
