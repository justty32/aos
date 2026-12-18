# proclib.py: the proc part of a stand-alone proc that is not an agent (used by llm-kernel, the llm kernel L).
# A proc started by kernel exec (AOS_PROC_SELF = its instance X; stdout and stderr joined by the kernel): X/state written
# through a temp file in its domain folder, X/.sock (all words) and X/<domain>/.sock (the words after "<domain>") served,
# the proc's own calls (ctl stop, state, status, log, help; anything else: exit 2, "Unknown calls" in aos-spec/proc),
# SIGTERM / SIGINT = the kernel's kill, the hang-up watch, and its log lines "<time> <domain>: ..." on stderr. A proc
# that calls own_list() (the llm kernel; webchat does not) also has its own list: X/meta.json and "X ext ..." (OwnList).
# declare(levels), from up(): X/.decl/x.json (top_rows, the same rows help prints) and X/.decl/<domain>.json (aosdeclw).
import os, select, signal, threading

import aoslib as L
import aosdeclw
import extdom

PROC_ENV = 'AOS_PROC_SELF'


def write_file(path, text, tmpdir=None):
    tmp = os.path.join(tmpdir or os.path.dirname(path), '.' + os.path.basename(path) + '.tmp')
    with open(tmp, 'w') as fh:
        fh.write(text)
    os.replace(tmp, path)


def reply(out, rc, text):
    """A command's result; the exit code goes back in the trailer. A failure says why in English (our habit: "error: " in
    front, unless the text already says whose it is, as the llm kernel's "llm kernel <L>: ..."); 3 is not a failure."""
    if text and not text.endswith('\n'):
        text += '\n'
    if rc and rc != 3 and text and not text.startswith(('llm kernel ', 'webchat ', L.ERR)):
        text = L.ERR + text
    if text:
        out.write(text)
    return rc


def hung_up(out):
    """Has the caller closed the whole connection (not just its writing half, which is how its stdin ends)? A unix socket
    shows POLLHUP only when both halves are shut. out: the aoslib.Out of the call (its socket is out.c)."""
    try:
        po = select.poll()
        po.register(out.c.fileno(), select.POLLHUP | select.POLLERR)
        return any(m & (select.POLLHUP | select.POLLERR) for _, m in po.poll(0))
    except (OSError, ValueError, AttributeError):
        return True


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


class Proc:
    """The proc part. A subclass sets DOMAIN and answers dom(argv, stdin, out) (the argv after the domain name); it may
    override stopping_now() (called once, when ctl stop or SIGTERM comes) and wait_done(kill) (blocks until it can end)."""
    DOMAIN = ''

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.dir = os.path.join(self.root, self.DOMAIN)
        os.makedirs(self.dir, exist_ok=True)
        self.cv = threading.Condition(threading.RLock())
        self.stopping = False
        self.killed = False          # SIGTERM (kernel kill, "kill lets it stop itself first" in aos-spec/proc/kernel): at most 5 s, so the ones in flight are cut
        self.end = threading.Event()
        self.state_text = None
        self.srvs = []
        self.ext = None              # OwnList once own_list() is called; None: no list, no "ext" word (webchat)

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

    def log(self, msg):
        L.logline(self.DOMAIN, msg)

    def set_state(self, s):
        if s != self.state_text:
            self.state_text = s
            write_file(os.path.join(self.root, 'state'), s + '\n', self.dir)

    def top_rows(self):
        """X's own top-level words ("help" in aos-spec/base/call): handle's help prints them, declare declares them."""
        rows = [('ctl stop', 'stop this proc'), ('state', 'this proc\'s state'), ('status', 'the same as state'),
                ('log', 'the last lines of its log'), (self.DOMAIN, f'the {self.DOMAIN} domain')]
        rows += [('ext ls', f'what this proc carries (only {self.DOMAIN})')] if self.ext else []
        return rows + [L.HELP_ROW]

    def declare(self, levels):
        """X/.decl/ written anew (aos-spec/base/decl); call it from up(), once X's .socks are open: x.json (top_rows; ext
        from extdom) and <domain>.json. levels: {words: rows} of the domain's levels, (domain,) first ([] for one whose
        rows are not known here: only its entry). Left when it stops; failing to write: one log line, X goes on."""
        lv = dict(levels)
        if self.ext:
            lv[('ext',)] = extdom.HELP
        files = aosdeclw.by_aspect(aosdeclw.rows_to_calls('req', (), self.top_rows(), lv.get), [self.DOMAIN])
        why = aosdeclw.write_all(self.root, {n: aosdeclw.envelope(n, c) for n, c in files.items()})[1]
        if why:
            self.log('warning: ' + why)

    def handle(self, argv, stdin, out):
        """X/.sock: the proc's own calls, or "<domain> ..."."""
        rows = self.top_rows()
        if not argv:
            raise L.unknown_word('', rows)
        levels = (self.DOMAIN, 'ext') if self.ext else (self.DOMAIN,)
        rc = L.help_at(argv, rows, out, '', lambda a: self.handle(a, stdin, out), levels.__contains__)
        if rc is not None:      # "help" in aos-spec/base/call: help <domain> ... goes down to the domain
            return rc
        if argv[0] == 'ext' and self.ext:    # "Each level manages its own" in aos-spec/base/ext
            return self.ext.call(argv[1:], out)
        if argv == ['ctl', 'stop']:          # "ctl stop" in aos-spec/proc
            self.stop()
            return 0
        if argv in (['state'], ['status']):  # "state", "A proc with a sock also accepts state and log" in aos-spec/proc
            try:
                with open(os.path.join(self.root, 'state')) as fh:
                    out.write(fh.read())
            except OSError:
                out.write('running\n')
            return 0
        if argv == ['log']:                  # the same; "How to read it" in aos-spec/proc/log
            b = L.log_tail(L.find_log(self.root))      # "Finding the file" in aos-spec/proc/log: X/log, then X/log.*
            if b is None:
                return reply(out, 1, f'{self.root} keeps no log (no {self.root}/log nor {self.root}/log.*: started '
                                     'without --log, or with a name X log does not find)')
            out.write(b)
            return 0
        if argv[0] == self.DOMAIN:
            return self.dom(argv[1:], stdin, out)
        if argv[0] == 'ctl':
            raise L.UsageError(f'ctl {" ".join(argv[1:])}: the only ctl word here is "ctl stop" (nothing done)')
        raise L.unknown_word(argv[0], rows)     # "Unknown calls" in aos-spec/proc: exit 2

    def dom(self, argv, stdin, out):
        raise NotImplementedError

    def stop(self, kill=False):
        with self.cv:
            if kill:
                self.killed = True
            first = not self.stopping
            self.stopping = True
            self.cv.notify_all()
        if first:
            self.log('stopping' + (' (SIGTERM)' if kill else ''))
            self.set_state('stopping')
            self.stopping_now()
            threading.Thread(target=self._finish, daemon=True).start()
        elif kill:
            self.stopping_now()

    def stopping_now(self):
        pass

    def wait_done(self):
        pass

    def _finish(self):
        self.wait_done()
        self.end.set()

    def run(self):
        """Serve until stopped; then let the replies in flight get their trailers out, take the entries away ("Cleanup"
        in aos-spec/base/req), log "stopped"."""
        if self.ext:      # X/<domain>/.sock first, registered once it is there, then X/ext/.sock, X/.sock last ("Order
            self.srvs = [L.serve(os.path.join(self.dir, '.sock'), self.dom, self.DOMAIN)]      # of opening several socks")
            self.register()
            self.srvs += [self.ext.serve(self.root, self.DOMAIN),
                          L.serve(os.path.join(self.root, '.sock'), self.handle, self.DOMAIN)]
        else:
            self.srvs = [L.serve(os.path.join(self.root, '.sock'), self.handle, self.DOMAIN),
                         L.serve(os.path.join(self.dir, '.sock'), self.dom, self.DOMAIN)]
        signal.signal(signal.SIGTERM, lambda *_: self.stop(kill=True))
        signal.signal(signal.SIGINT, lambda *_: self.stop(kill=True))
        self.up()
        while not self.end.wait(0.2):
            pass
        L.stop_serving_all(self.srvs, 2)
        self.down()
        try:      # "state" in aos-spec/proc: ended, X/state goes too ("X state" is not answered, 127)
            os.unlink(os.path.join(self.root, 'state'))
        except OSError:
            pass
        self.log('stopped')
        return 0

    def up(self):
        pass

    def down(self):
        pass
