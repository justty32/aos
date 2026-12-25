# kerntop: what the top kernel answers on K/.sock, and what it writes at K (state, meta.json); the entry `kernel` starts it.
import os, threading

import aos_lib as L
import aos_file
import extdom
import aos_use
import kernuse

TOP_HELP = [('kernel', 'the kernel domain: start, stop and list procs'), ('ext ls', 'what this kernel carries (only kernel)'),
            ('src', 'the source folder this kernel was started from (empty: started by hand or by aos-boot)',
             [('diff', 'what src merge would do (this kernel copied nothing from its source: prints nothing)'),
              ('merge', 'take what the source changed (nothing to take here)')]),
            ('state', 'this proc\'s state'), ('status', 'the same as state'), ('log', 'the last lines of its log'),
            ('readings <format> [-t <seconds>]', 'what runs below this kernel and what it uses, one JSON snapshot a line; the format: '
             + aos_use.FORMAT),
            ('ctl stop', 'stop this kernel; the procs it runs are put to sleep'), L.HELP_ROW]


class Top:
    """The top-level side of one kernel: K is its root, k the kernlib.Kernel; `done` is set by "ctl stop" or a signal."""

    def __init__(self, K, k, src=''):
        self.K, self.k, self.src = K, k, src      # src: S when run as S/.exec, else '' ("src" in aos-spec/proc)
        self.STATE = os.path.join(K, 'state')
        self.done = threading.Event()
        self.use = kernuse.Use(k)
        # K ext: the domains on K ("Each level manages its own" in aos-spec/base/ext)
        self.KEXT = extdom.ExtList('X', (), list, base=lambda: ['kernel'], fixed=('agent', 'eca'))
        self.KEXT.why_fixed['kernel'] = 'this is a kernel: it is that domain itself'     # K ext rm kernel ("Remove now: rm" in aos-spec/base/ext)

    def set_state(self, s):
        # the temp file is not at the top level ("Wrap the endpoint's top level" in aos-spec/base/req/top)
        aos_file.write_file(self.STATE, s + '\n', tmpdir=os.path.join(self.K, 'kernel'))

    def drop_state(self):
        try:      # "Cleanup when a proc ends" in aos-spec/proc/kernel: ended, K/state goes too, so "K state" is not answered (127) instead of an old "stopping"
            os.unlink(self.STATE)
        except OSError:
            pass

    def register(self):
        """"Its own list" in aos-spec/proc/kernel: a kernel is an object like any other, so K/meta.json registers what K
        carries ("The list in the instance" in aos-spec/base/ext): kernel, as K ext ls says. Called once K/kernel/.sock is up
        (registered only once it is there). First start (no such file, or none of the four keys): "ext" and "ext-original"
        are ["kernel"]; registered the same already: left as it is; anything else in "ext" (a hand edit): warned, taken
        out; "ext" or "ext-original" missing or not a list while other keys are there (a hand edit): warned, written again
        ("ext-original" as on a first start); a file written wrong: not overwritten. The top kernel and a kernel under a
        kernel alike; another writer's keys stay."""
        p = extdom.meta_path(self.K, 'X')
        doc, bad = extdom.read_meta(p)
        if bad:
            self.k.log(f'warning: {p}: cannot read it as a JSON object; not written (fix it and start again)')
            return
        has = self.KEXT.names()
        torn = doc is not None and [x for x in ('ext', 'ext-original') if not isinstance(doc.get(x), list)]
        if doc is None or not any(x in doc for x in extdom.KEYS):
            doc = extdom.first_doc(has)
        elif torn:      # a hand edit left "ext" or "ext-original" out (or not a list): both written again, the rest kept
            self.k.log(f'warning: {p}: {" and ".join(torn)} missing or not a list; written again')
            for w in extdom.unknown(has, 'top-level', extdom.carried(doc)):
                self.k.log('warning: ' + w)
            if 'ext-original' in torn:
                doc['ext-original'] = list(has)      # what a kernel has at first is what it always has: kernel
            extdom.enlist(doc, has)
        elif set(extdom.carried(doc)) != set(has):
            for w in extdom.unknown(has, 'top-level', extdom.carried(doc)):
                self.k.log('warning: ' + w)
            extdom.enlist(doc, has)
        else:
            return
        try:
            extdom.write_meta(p, doc, os.path.join(self.K, 'kernel'))      # the temp file in K/kernel/, not at the top of K
        except OSError as e:
            self.k.log(f'warning: {p}: cannot write it ({e.strerror or e}); this run goes on')

    def sign(self):
        """K/meta.json says that K answers the live format: a kernel above asks only those that say so."""
        why = extdom.offer(extdom.meta_path(self.K, 'X'), aos_use.FORMAT, True, os.path.join(self.K, 'kernel'))
        if why:
            self.k.log('warning: ' + why)

    def top(self, argv, stdin, out):
        """K/.sock: "kernel ..." goes to the kernel; the top kernel is a proc nobody started, so it also answers the proc calls
        it can (aos-spec/proc): state (= status), log, ctl stop. Anything else: 2, nothing done ("Unknown calls")."""
        rc = L.help_at(argv, TOP_HELP, out, '', lambda a: self.top(a, stdin, out), ('kernel', 'ext').__contains__)
        if rc is not None:      # "help" in aos-spec/base/call: help <word> goes down, <action> help explains it
            return rc
        if argv[:1] == ['kernel']:
            return self.k.cmd(argv[1:], stdin, out)
        if argv[:1] == ['readings']:
            return self.use.readings(argv[1:], out)
        if argv[:1] == ['ext']:
            return self.KEXT.call(argv[1:], out)
        if argv[:1] == ['src']:      # "src" in aos-spec/proc; "src diff" and "src merge" in aos-spec/proc/updatable
            if argv == ['src']:
                out.write(self.src + '\n')
                return 0
            if argv in (['src', 'diff'], ['src', 'merge']):      # copies nothing from S
                return 0
            raise L.UsageError(f'src {" ".join(argv[1:])}: not a call here (nothing done); "src help" says what it takes')
        if argv in (['state'], ['status']):
            with open(self.STATE, 'rb') as fh:
                out.write(fh.read())
            return 0
        if argv == ['log']:
            b = L.log_tail(L.find_log(self.K))      # "Finding the file" in aos-spec/proc/log: K/log, then K/log.* (a --log under another name is not found)
            if b is None:
                out.write(L.err_text(f'{self.K} keeps no log (no {self.K}/log nor {self.K}/log.*: started without --log, or with a '
                                     'name X log does not find)'))
                return 1
            out.write(b)
            return 0
        if argv == ['ctl', 'stop']:
            self.done.set()
            return 0
        if argv[:1] == ['ctl']:
            raise L.UsageError(f'ctl {" ".join(argv[1:])}: the only ctl word here is "ctl stop" (nothing done)')
        raise L.unknown_word(argv[0] if argv else '', TOP_HELP)     # "help" in aos-spec/base/call: exit 2
