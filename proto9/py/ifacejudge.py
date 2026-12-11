# ifacejudge: the judging half of iface-check -- iface rules 1-5 on an interface A and a target, every run and wait inside one deadline (iface-check rule 3), checkers run without AOS_PROC_SELF and AOS_AGENT_SELF (rule 6), their stderr dropped.
"""Not a program: imported by iface-check (same folder). Judge(opts).check(A, TARGET) gives FIT or NOFIT, with the
reason lines in .lines and the warnings in .warns; it raises Broken for "error: ..." (exit 2).

How each kind of A is read (iface rules 1-5 of proto9/spec/aos/iface.md 0.3.0; what that spec does not write but this
checker needs to be usable is marked "own"):
  1. an executable file: run  A TARGET  (directly, stdin empty). If the system says it is not a program, on to rule 2
     (own). An answer of "does not fit" is final; no later rule is tried (own).
  2. a readable file without x: with --with=PROGRAM run  PROGRAM A TARGET; without --with it is a description for
     people and AI (user 12-05 part 76 "B"): as A itself that cannot be judged (2), in a layout it fits by being there.
  3. writable only (e.g. a FIFO): append "TARGET RESULT\\n" (never blocks); RESULT is an empty file in a new temp
     folder; the other end writes its answer there, read like a stdout. A socket is not written to (2).
  4. a folder with an entry (.iface, else .exec): run  ENTRY TARGET  and nothing else.
  5. a folder without one: compare layouts by its .aosm and iface meta (ifacelayout). All that is missing, of the
     wrong kind, not allowed or not callable anywhere in the tree is listed first; only when there is none are the
     checkers run (and the "others" interfaces). A member that is a checker (an executable file, a folder with an
     entry) only needs the name there: the checker judges the rest (own).
A checker's answer is its stdout: line 1 "ok" fits, "error: ..." cannot tell, anything else does not fit; a stdout of
blanks goes by the exit code: 0 fits, 2 cannot tell, others do not fit (own). Links are followed (own)."""
import errno, os, shutil, signal, stat, subprocess, tempfile, time
from ifacelayout import (FIT, NOFIT, CANT, MISSING, WANT_DIR, WANT_FILE, NOT_ALLOWED, NOT_CALLABLE, Broken, kind,
                         a_stat, layout, entry, members, callable_at, enabling)

DROP = ("AOS_PROC_SELF", "AOS_AGENT_SELF")     # iface-check rule 6
RUNNING = []                                   # the process groups running now (killed on SIGTERM, see iface-check)


def kill_group(pid):
    """SIGTERM the group (a nested iface-check then takes its own down), SIGKILL whatever is left a moment later."""
    for sig, pause in ((signal.SIGTERM, 0.2), (signal.SIGKILL, 0)):
        try: os.killpg(pid, sig)
        except OSError: return
        time.sleep(pause)


def first_line(out): return out.split("\n", 1)[0].strip()


def answer(out, rc=None):
    if not out.strip(): return FIT if rc == 0 else CANT if rc == 2 else NOFIT
    first = first_line(out)
    return FIT if first == "ok" else CANT if first.startswith("error:") else NOFIT


class Judge:
    def __init__(self, seconds, run=True, with_=None):
        self.seconds, self.run_ok, self.with_ = seconds, run, with_
        self.deadline = time.monotonic() + seconds
        self.env = {k: v for k, v in os.environ.items() if k not in DROP}
        self.lines, self.warns = [], []

    def warn(self, msg): self.warns.append("iface-check: warning: %s" % msg)

    def late(self, who, target):
        raise Broken("timed out: waited %gs in all, still waiting for %s (checking %s)" % (self.seconds, who, target))

    # ---- running one checker -----------------------------------------------------------------------------------
    def run(self, argv, target, want_err=False):
        """Run argv inside the deadline, stdin empty, stderr dropped: (exit code or the OSError from starting it,
        stdout as text); with want_err stderr is caught and given as a third item (text; "" when it did not start). Past the deadline its whole group is taken down and the check cannot be told (rule 3)."""
        left = self.deadline - time.monotonic()
        if left <= 0: self.late(argv[0], target)
        try: p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE if want_err else subprocess.DEVNULL,
                                  start_new_session=True, env=self.env)
        except OSError as e: return (e, "", "") if want_err else (e, "")
        RUNNING.append(p.pid)
        try:
            so, se = p.communicate(timeout=left)
        except subprocess.TimeoutExpired:
            kill_group(p.pid)
            try: p.communicate(timeout=1)
            except subprocess.TimeoutExpired: pass        # something outside its group holds the pipe
            p.wait()
            self.late(argv[0], target)
        finally: RUNNING.remove(p.pid)
        out = (so or b"").decode("utf-8", "replace")
        return (p.returncode, out, (se or b"").decode("utf-8", "replace")) if want_err else (p.returncode, out)

    def verdict(self, r, so, target, a):
        if isinstance(r, OSError): why = "cannot run: %s" % r.strerror
        else:
            ans = answer(so, r)
            if ans == FIT: return FIT
            if ans == CANT:
                said = first_line(so) if so.strip() else "nothing on stdout, exit 2"
                raise Broken("%s (checking %s) cannot tell: %s" % (a, target, said))
            why = "killed by signal %d" % -r if r < 0 else "exit %d" % r
        self.lines.append("%s: does not fit %s (%s)" % (target, a, why))
        if so.strip(): self.lines.extend(so.rstrip("\n").split("\n"))
        return NOFIT

    def skip(self, a, top, why):
        if top: raise Broken("%s: %s, and --run=no" % (a, why))
        self.warn("%s: skipped (%s, --run=no), counted as fits" % (a, why))
        return FIT

    # ---- rules 1-3 ---------------------------------------------------------------------------------------------
    def rule3(self, a, target, top):
        if not self.run_ok: return self.skip(a, top, "rule 3 writes into it")
        if "\n" in target: raise Broken("%r: a target with a newline cannot go into rule 3's line" % target)
        d = tempfile.mkdtemp(prefix="iface-check-")
        try:
            res = os.path.join(d, "result")
            if any(c.isspace() for c in res): raise Broken("%s: the reply path has a blank in it (set TMPDIR)" % res)
            open(res, "wb").close()
            line = os.fsencode(target) + b" " + os.fsencode(res) + b"\n"
            try:                                       # never blocks: no reader on a FIFO is ENXIO at once
                fd = os.open(a, os.O_WRONLY | os.O_APPEND | os.O_NONBLOCK | os.O_NOCTTY)
                try: n = os.write(fd, line)
                finally: os.close(fd)
            except OSError as e:
                raise Broken("%s: cannot write rule 3's line: %s" % (a, "nobody is reading it" if e.errno == errno.ENXIO
                                                                     else e.strerror))
            if n != len(line): raise Broken("%s: rule 3's line went in cut short" % a)
            while True:
                with open(res, "rb") as fh: got = fh.read()
                if b"\n" in got: break
                if time.monotonic() >= self.deadline: self.late(a, target)
                time.sleep(0.02)
            got = got.decode("utf-8", "replace")
            ans = answer(got)
            if ans == FIT: return FIT
            if ans == CANT: raise Broken("%s (checking %s) cannot tell: %s" % (a, target, first_line(got)))
            self.lines.append("%s: does not fit %s (answered %r)" % (target, a, first_line(got)))
            return NOFIT
        finally: shutil.rmtree(d, ignore_errors=True)

    def text(self, a, top):
        if top: raise Broken("%s: readable but not executable, so a description; give --with=PROGRAM to judge by it" % a)
        return FIT

    def judge_file(self, a, st, target, top):
        reg = stat.S_ISREG(st.st_mode)
        if reg and os.access(a, os.X_OK):
            if not self.run_ok: return self.skip(a, top, "rule 1 runs it")
            r, so = self.run([a, target], target)
            if not (isinstance(r, OSError) and r.errno == errno.ENOEXEC): return self.verdict(r, so, target, a)
            if not top and kind(target) != "-":            # not a checker after all: same kind again (rule 5)
                self.lines.append("%s: %s" % (target, MISSING if kind(target) is None else WANT_FILE))
                return NOFIT
        if reg and os.access(a, os.R_OK):
            if not self.with_: return self.text(a, top)
            if not self.run_ok: return self.skip(a, top, "rule 2 runs --with")
            r, so = self.run([self.with_, a, target], target)
            if isinstance(r, OSError): raise Broken("--with=%s: cannot run: %s" % (self.with_, r.strerror))
            return self.verdict(r, so, target, a)
        if stat.S_ISSOCK(st.st_mode): raise Broken("%s: a socket; rule 3 does not write to sockets" % a)
        if os.access(a, os.W_OK): return self.rule3(a, target, top)
        raise Broken("%s: no rule applies (not executable, not readable, not writable)" % a)

    def judge_entry(self, e, target, top):
        if not self.run_ok: return self.skip(e, top, "rule 4 runs the entry")
        r, so = self.run([e, target], target)
        if isinstance(r, OSError) and r.errno == errno.ENOEXEC: raise Broken("%s: an entry must be a program" % e)
        return self.verdict(r, so, target, e)

    # ---- rule 5 ------------------------------------------------------------------------------------------------
    def walk(self, f, t, seen, todo, bad):
        """Compare rule 5 folder F with target folder T (None: only read F, to find what is written wrong)."""
        lay = layout(f)
        mem = members(f, lay.meta_name)
        here = set()
        for a, name in mem:
            here.add(name)
            st = a_stat(a)
            if st is None: raise Broken("%s: went away while reading" % a)
            bt = os.path.join(t, name) if t is not None else None
            k = kind(bt) if bt is not None else None
            gone = bt is not None and k is None
            if gone and lay.need(name): bad.add("%s: %s" % (bt, MISSING))
            if stat.S_ISDIR(st.st_mode):
                key = (st.st_dev, st.st_ino)
                if key in seen: raise Broken("%s: link loop (a folder inside itself)" % a)
                e = entry(a, self.warn)
                if e:
                    if k is not None: todo.append(("entry", e, None, bt))
                    continue
                if k is not None and k != "d": bad.add("%s: %s" % (bt, WANT_DIR))
                self.walk(a, bt if k == "d" else None, seen | {key}, todo, bad)
            elif k is not None:
                runs = stat.S_ISREG(st.st_mode) and os.access(a, os.X_OK)
                if k != "-" and not runs: bad.add("%s: %s" % (bt, WANT_FILE))
                else: todo.append(("file", a, st, bt))
        if t is None: return
        for n in sorted(lay.listed() - here - {"."}):
            there = kind(os.path.join(t, n)) is not None or (n in lay.callable and callable_at(t, n)[0])
            if not there and lay.need(n): bad.add("%s: %s" % (os.path.join(t, n), MISSING))
        pointed = here | lay.listed() | {".aosm"}
        for c in lay.callable:
            pointed |= enabling(c)
            there, ok = callable_at(t, c)
            p = t if c == "." else os.path.join(t, c)
            if not there and lay.need(c): bad.add("%s: %s" % (p, MISSING))
            elif there and not ok: bad.add("%s: %s" % (p, NOT_CALLABLE))
        if lay.others is True: return
        try: ns = sorted(os.listdir(t))
        except OSError as e: raise Broken("%s: cannot read: %s" % (t, e.strerror))
        for n in ns:
            if n in pointed: continue
            if lay.others is False: bad.add("%s: %s" % (os.path.join(t, n), NOT_ALLOWED))
            else: todo.append(("iface", lay.others, None, os.path.join(t, n)))

    def check(self, a, target, top=True):
        """FIT or NOFIT for interface A and TARGET; Broken for 2."""
        st = a_stat(a)
        if st is None: raise Broken("%s: no such interface" % a)
        if not stat.S_ISDIR(st.st_mode): return self.judge_file(a, st, target, top)
        e = entry(a, self.warn)
        if e: return self.judge_entry(e, target, top)
        k, todo, bad = kind(target), [], set()
        if k != "d": bad.add("%s: %s" % (target, MISSING if k is None else WANT_DIR))
        self.walk(a, target if k == "d" else None, {(st.st_dev, st.st_ino)}, todo, bad)
        if bad:
            self.lines.extend(sorted(bad))
            return NOFIT
        worst = FIT
        for how, node, nst, bt in todo:
            if how == "entry": r = self.judge_entry(node, bt, False)
            elif how == "file": r = self.judge_file(node, nst, bt, False)
            else: r = self.check(node, bt, False)
            worst = max(worst, r)
        return worst
