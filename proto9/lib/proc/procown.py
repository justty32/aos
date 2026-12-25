# procown: what a proc adds to carry its own list (X/meta.json, "X ext ...").
# Proc (proclib) takes OwnPart as a base; nothing here imports proclib.
import aos_lib as L
import aos_use
import extdom


class OwnList(extdom.ExtList):
    """X ext on a proc that carries its own domain and nothing else (as a kernel's "Its own list" in
    aos-spec/proc/kernel; the llm kernel's: the details of "L is a proc" in aos-spec/llm/kernel): ls prints the domain;
    add of it: 0, carried already; rm of it: 1, it is that domain itself; any other name: 1; nothing done."""

    def __init__(self, domain, what):
        super().__init__('X', (), list, base=lambda: [domain])
        self.domain, self.what = domain, what
        self.why_fixed[domain] = f'this is {what}: it is that domain itself'

    def add(self, name):
        if name == self.domain:
            return super().add(name)
        return 1, (f'ext add: {name} cannot be taken on ({self.what} carries {self.domain} and nothing else); '
                   'nothing done')

    def rm(self, name):
        if name == self.domain:
            return super().rm(name)
        return 1, (f'ext rm: "{name}" is not known at this level ({self.what} carries {self.domain} and nothing '
                   'else); nothing done')


class OwnPart:
    """The own-list and declaration half of Proc: needs self.DOMAIN, self.root, self.dir, self.ext and self.log()."""

    def own_list(self, what):
        """This proc has its own list, as any object ("The list in the instance" in aos-spec/base/ext): X/meta.json
        registers its domain once X/<domain>/.sock is open (register), and X/.sock and X/ext/.sock answer "ext ...".
        what: how it names itself ("an llm kernel"). Call it before run()."""
        self.ext = OwnList(self.DOMAIN, what)

    def register(self):
        """X/meta.json, as a kernel's K/meta.json ("Its own list" in aos-spec/proc/kernel): first start (no such file,
        or none of the four keys): "ext" and "ext-original" are [domain]; registered the same already: left as it is
        (content and mtime); anything else in "ext" (a hand edit): warned, taken out; "ext" or "ext-original" missing
        or not a list while other keys are there: warned, written again; a file that is not a JSON object: not
        overwritten, one log line. Another writer's keys stay; the temp file goes in X/<domain>/."""
        p = extdom.meta_path(self.root, 'X')
        doc, bad = extdom.read_meta(p)
        if bad:
            self.log(f'warning: {p}: cannot read it as a JSON object; not written (fix it and start again)')
            return
        has = self.ext.names()
        torn = doc is not None and [x for x in ('ext', 'ext-original') if not isinstance(doc.get(x), list)]
        if doc is None or not any(x in doc for x in extdom.KEYS):
            doc = extdom.first_doc(has)
        elif torn or set(extdom.carried(doc)) != set(has):
            if torn:
                self.log(f'warning: {p}: {" and ".join(torn)} missing or not a list; written again')
            for w in extdom.unknown(has, 'top-level', extdom.carried(doc)):
                self.log('warning: ' + w)
            if 'ext-original' in (torn or ()):
                doc['ext-original'] = list(has)
            extdom.enlist(doc, has)
        else:
            return
        try:
            extdom.write_meta(p, doc, self.dir)
        except OSError as e:
            self.log(f'warning: {p}: cannot write it ({e.strerror or e}); this run goes on')

    def sign(self):
        """X/meta.json says that X answers the live format kernel.use (aos-spec/proc/kernel/costs)."""
        why = extdom.offer(extdom.meta_path(self.root, 'X'), aos_use.FORMAT, True, self.dir)
        if why:
            self.log('warning: ' + why)

    def top_rows(self):
        """X's own top-level words ("help" in aos-spec/base/call): handle's help prints them."""
        rows = [('ctl stop', 'stop this proc'), ('state', 'this proc\'s state'), ('status', 'the same as state'),
                ('log', 'the last lines of its log'), (self.DOMAIN, f'the {self.DOMAIN} domain')]
        if getattr(self, 'src', None) is not None:      # "src" in aos-spec/proc/main; the two rows under it: aos-spec/proc/updatable
            rows.append(('src', 'the source folder this proc was started from',
                         [('diff', 'what src merge would do (this proc copied nothing from its source: prints nothing)'),
                          ('merge', 'take what the source changed (nothing to take here)')]))
        if getattr(self, 'use_lines', None):
            rows.append(('readings <format> [-t <seconds>]', 'who uses what here, one JSON snapshot a line; the format: ' + aos_use.FORMAT))
        rows += [('ext ls', f'what this proc carries (only {self.DOMAIN})')] if self.ext else []
        return rows + [L.HELP_ROW]
