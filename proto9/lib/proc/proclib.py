# proclib.py: the proc part of a stand-alone proc that is not an agent (used by llm-kernel, eca-kernel, webchat, meweb).
# A proc started by kernel exec (AOS_PROC_SELF = its instance X; stdout and stderr joined by the kernel): X/state written
# through a temp file in its domain folder, X/.sock (all words) and X/<domain>/.sock (the words after "<domain>") served,
# the proc's own calls (ctl stop, state, status, log, help; anything else: exit 2, "Unknown calls" in aos-spec/proc),
# SIGTERM / SIGINT = the kernel's kill, the hang-up watch, and its log lines "<time> <domain>: ..." on stderr. A proc
# that calls own_list() (all four above do) also has its own list: X/meta.json and "X ext ..." (OwnList). One that defines
# use_lines() answers "X readings kernel.use/v1" at its root and says so in X/meta.json (the llm and eca kernels).
# The own list (OwnList) lives in procown.py; Proc takes it from OwnPart.
import os, select, signal, threading

import aos_lib as L
import aos_use
from aos_file import write_file     # others call P.write_file
from procown import OwnList, OwnPart     # moved to procown; callers still reach OwnList as proclib.OwnList

PROC_ENV = 'AOS_PROC_SELF'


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
    shows POLLHUP only when both halves are shut. out: the aos_lib.Out of the call (its socket is out.c)."""
    try:
        po = select.poll()
        po.register(out.c.fileno(), select.POLLHUP | select.POLLERR)
        return any(m & (select.POLLHUP | select.POLLERR) for _, m in po.poll(0))
    except (OSError, ValueError, AttributeError):
        return True


class Proc(OwnPart):
    """The proc part. A subclass sets DOMAIN and answers dom(argv, stdin, out) (the argv after the domain name); it may
    override stopping_now() (called once, when ctl stop or SIGTERM comes) and wait_done(kill) (blocks until it can end)."""
    DOMAIN = ''
    use_lines = None      # () -> the lines of kernel.use (aos_use.FORMAT), for a kernel of its kind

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
        self.src = None              # the source folder S it was started from; a subclass that knows it sets it ("src" in aos-spec/proc)
        self.ext = None              # OwnList once own_list() is called; None: no list, no "ext" word

    def log(self, msg):
        L.logline(self.DOMAIN, msg)

    def set_state(self, s):
        if s != self.state_text:
            self.state_text = s
            write_file(os.path.join(self.root, 'state'), s + '\n', self.dir)

    def handle(self, argv, stdin, out):
        """X/.sock: the proc's own calls, or "<domain> ..."."""
        rows = self.top_rows()
        if not argv:
            raise L.unknown_word('', rows)
        levels = (self.DOMAIN, 'ext') if self.ext else (self.DOMAIN,)
        rc = L.help_at(argv, rows, out, '', lambda a: self.handle(a, stdin, out), levels.__contains__)
        if rc is not None:      # "help" in aos-spec/base/call: help <domain> ... goes down to the domain
            return rc
        if argv[0] == 'readings' and self.use_lines:
            aos_use.timeout(argv[1:])      # it asks nobody: -t is only checked
            out.write(''.join(self.use_lines()))      # made under the part's lock, written outside it
            return 0
        if argv[0] == 'ext' and self.ext:    # "Each level manages its own" in aos-spec/base/ext
            return self.ext.call(argv[1:], out)
        if argv[0] == 'src' and self.src is not None:      # "src" in aos-spec/proc; "src diff", "src merge" in aos-spec/proc/updatable
            if argv == ['src']:
                out.write(self.src + '\n')
                return 0
            if argv in (['src', 'diff'], ['src', 'merge']):      # copies nothing from S: nothing to compare, nothing to take
                return 0
            raise L.UsageError(f'src {" ".join(argv[1:])}: not a call here (nothing done); "src help" says what it takes')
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
        try:
            self.wait_done()
        finally:      # whatever went wrong there, it stops
            self.end.set()

    def run(self):
        """Serve until stopped; then let the replies in flight get their trailers out, take the entries away ("Cleanup"
        in aos-spec/base/req), log "stopped"."""
        if self.ext:      # X/<domain>/.sock first, registered once it is there, then X/ext/.sock, X/.sock last ("Order
            self.srvs = [L.serve(os.path.join(self.dir, '.sock'), self.dom, self.DOMAIN)]      # of opening several socks")
            self.register()
            self.srvs += [self.ext.serve(self.root, self.DOMAIN),
                          L.serve(os.path.join(self.root, '.sock'), self.handle, self.DOMAIN)]
            if self.use_lines:      # answered now: the kernel above may ask
                self.sign()
        else:
            self.srvs = [L.serve(os.path.join(self.root, '.sock'), self.handle, self.DOMAIN),
                         L.serve(os.path.join(self.dir, '.sock'), self.dom, self.DOMAIN)]
        signal.signal(signal.SIGTERM, lambda *_: self.stop(kill=True))
        signal.signal(signal.SIGINT, lambda *_: self.stop(kill=True))
        self.up()
        if self.state_text is None:      # up() did not set one: X/state is a file ("state" in aos-spec/proc), word 1 running
            self.set_state('running')
        while not self.end.wait(0.2):
            pass
        L.each_step(self.log, lambda: L.stop_serving_all(self.srvs, 2), self.down)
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
