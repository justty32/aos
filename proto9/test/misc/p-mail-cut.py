# p-mail-cut.py: the helper of p-mail-cut.sh.
#   unit HOME WORK        the in-process checks of mail's taking in and of SaveMixin.save: one PASS/FAIL line each, then "done"
#   kill ROOT NAME SPOOL LEFT   kernel start NAME, kill -9 its pid as soon as SPOOL holds at most LEFT files
#   once LS PREFIX N      the output of "mail ls -a -j" has each title PREFIX1..PREFIXN exactly once
#   numbers LS            ... and no number twice
import collections, json, os, shutil, signal, subprocess, sys, threading, time, traceback


def kill(R, n, S, left):
    p = subprocess.Popen(['aos', 'req', R, 'kernel', 'start', n], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    pid, end, me = None, time.time() + 20, f'AOS_PROC_SELF={R}/kernel/procs/{n}\0'
    while time.time() < end:
        if pid is None:
            for d in os.listdir('/proc'):
                if not d.isdigit():
                    continue
                try:
                    with open(f'/proc/{d}/cmdline') as f:
                        c = f.read()
                    with open(f'/proc/{d}/environ') as f:
                        e = f.read()
                except (OSError, UnicodeDecodeError):
                    continue
                if me in e and 'timerproc' not in c and 'agent' in c and 'aos-req' not in c:
                    pid = int(d)
                    break
        if len(os.listdir(S)) <= left:      # no sleep: the window is short
            break
    if pid:
        os.kill(pid, signal.SIGKILL)
    now = len(os.listdir(S))
    print(f'killed {pid}, spool now {now}')
    p.wait(15)
    while pid and time.time() < end:      # gone (or a zombie) before the next kernel start
        try:
            with open(f'/proc/{pid}/stat') as f:
                if f.read().rsplit(') ', 1)[1][0] == 'Z':
                    break
        except OSError:
            break
        time.sleep(0.05)
    return 0 if pid and now <= left else 1


def rows(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def once(path, prefix, n):
    have = collections.Counter(r['title'] for r in rows(path))
    lost = [f'{prefix}{i}' for i in range(1, n + 1) if not have[f'{prefix}{i}']]
    twice = [f'{prefix}{i}' for i in range(1, n + 1) if have[f'{prefix}{i}'] > 1]
    if lost or twice:
        print(f'lost {len(lost)}: {" ".join(lost[:12])}; twice {len(twice)}: {" ".join(twice[:12])}')
    return 1 if lost or twice else 0


def numbers(path):
    ns = [r['n'] for r in rows(path)]
    twice = [n for n, k in collections.Counter(ns).items() if k > 1]
    if twice or not ns:
        print(f'numbers twice: {twice[:12]} of {len(ns)}')
    return 1 if twice or not ns else 0


# ----- in-process -----

def unit(H, W):
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(H, 'lib', 'base'))
    import aos_path  # noqa: F401
    from agentmail import MailMixin
    from maildoor import DoorMixin
    import agentsave

    class Cut(BaseException):
        """Stands for kill -9: nothing catches it."""

    class Agent(MailMixin, DoorMixin):
        def __init__(self, proc, load=False):
            self.proc, self.cv = proc, threading.Condition(threading.RLock())
            self.up, self.stopping, self.saves, self.fail_save = threading.Event(), False, 0, False
            self.up.set()
            self.disk = os.path.join(proc, 'saved.json')
            self.mail_init()
            if load and os.path.exists(self.disk):
                with open(self.disk) as f:
                    self.mail = json.load(f)

        def emit(self, *a):
            pass

        def save(self):
            if self.fail_save:
                return 'No space left on device'      # agentsave.save: the reason, never an OSError
            self.saves += 1
            with self.cv:
                d = json.dumps(self.mail)
            with open(self.disk + '.tmp', 'w') as f:
                f.write(d)
            os.replace(self.disk + '.tmp', self.disk)
            return None

    def fresh(name):
        proc = os.path.join(W, name)
        shutil.rmtree(proc, ignore_errors=True)
        os.makedirs(os.path.join(proc, 'agent', 'mail', 'door', 'spool'))
        os.makedirs(os.path.join(proc, 'agent', 'mail', 'spool'))
        return proc

    def spool(proc):
        return os.path.join(proc, 'agent', 'mail', 'door', 'spool')

    def put(proc, i, title, name=None):
        p = os.path.join(spool(proc), name or f'{i:020d}-1.json')
        with open(p, 'w') as f:
            json.dump({'id': i, 'from': '/x/y', 'to': proc, 'title': title}, f)
        return p

    def left(proc):
        return len(os.listdir(spool(proc)))

    def titles(a):
        return sorted(r['letter']['title'] for r in a.mail['box'])

    def saved(a):
        if not os.path.exists(a.disk):
            return []
        with open(a.disk) as f:
            return [r['letter']['title'] for r in json.load(f)['box']]

    def need(ok, why):
        if not ok:
            raise AssertionError(why)

    real_unlink = os.unlink

    def watched(see, fn):
        """fn() with see(name, dir_fd) called before each unlink of a spool file."""
        def unlink(path, *a, dir_fd=None, **k):
            if dir_fd is not None and str(path).endswith('.json'):
                see(path, dir_fd)
            return real_unlink(path, *a, dir_fd=dir_fd, **k)
        os.unlink = unlink
        try:
            return fn()
        finally:
            os.unlink = real_unlink

    def save_before_delete():
        proc = fresh('order')
        for i in range(1, 4):
            put(proc, i, f't{i}')
        a, seen = Agent(proc), []

        def see(name, dir_fd):
            if not seen:
                with os.fdopen(os.open(name, os.O_RDONLY, dir_fd=dir_fd)) as f:
                    seen.append((json.load(f)['title'], saved(a)))
        watched(see, a.mail_take_spool)
        need(seen, 'no os.unlink of a spool file seen')
        need(seen[0][0] in seen[0][1], f'at the first delete the saved file does not hold {seen[0][0]}: it has {seen[0][1]}')

    def one_save_a_batch():
        proc = fresh('batch')
        for i in range(1, 201):
            put(proc, i, f't{i}')
        a = Agent(proc)
        a.mail_take_spool()
        need(1 <= a.saves <= 2, f'{a.saves} saves in the take of 200 letters (want 1 or 2)')
        need(len(set(saved(a))) == 200 and not left(proc), f'{len(saved(a))} letters saved, {left(proc)} files left')

    def cut_at(proc, at):
        """Three letters; the take is cut at the at-th delete of a spool file. -> (the cut agent, was anything saved by then)."""
        for i in range(1, 4):
            put(proc, i, f't{i}')
        a, calls = Agent(proc), []

        def see(name, dir_fd):
            calls.append(name)
            if len(calls) == at:
                raise Cut()
        try:
            watched(see, a.mail_take_spool)
        except Cut:
            return a, a.saves > 0
        raise AssertionError(f'the take made only {len(calls)} deletes of spool files')

    def cut(at, full=False):
        def run():
            proc = fresh(f'cut{at}{"full" if full else ""}')
            _, was_saved = cut_at(proc, at)
            if full:      # the mailbox is full with these three: their files go all the same
                with open(os.path.join(proc, 'agent', 'mail', 'limits.json'), 'w') as f:
                    json.dump({'letters': 3, 'sender_letters': 3}, f)
            b = Agent(proc, load=True)
            b.mail_take_spool()
            need(titles(b) == ['t1', 't2', 't3'], f'after the restart the mailbox has {titles(b)} (want t1 t2 t3, once each)')
            need(not left(proc), f'{left(proc)} files left in the spool')
            need(was_saved, 'the delete came before any save')
            need(sorted(saved(b)) == ['t1', 't2', 't3'], f'saved after the restart: {saved(b)}')
        return run

    def save_fails():
        proc = fresh('nosave')
        for i in range(1, 4):
            put(proc, i, f't{i}')
        a = Agent(proc)
        a.fail_save = True
        a.mail_take_spool()
        need(left(proc) == 3, f'the save failed and {left(proc)} of 3 files are left in the spool')
        a.mail_take_spool()
        need(left(proc) == 3 and titles(a) == ['t1', 't2', 't3'], f'second take, save still failing: {left(proc)} files, mailbox {titles(a)}')
        a.fail_save = False
        a.mail_take_spool()
        need(titles(a) == ['t1', 't2', 't3'], f'mailbox {titles(a)} (want each once)')
        need(not left(proc) and sorted(saved(a)) == ['t1', 't2', 't3'], f'{left(proc)} files left, saved {saved(a)}')

    def same_name():
        proc = fresh('name')
        p = put(proc, 1, 'first')
        a = Agent(proc)
        a.fail_save = True      # the file stays, noted as taken
        a.mail_take_spool()
        put(proc, 2, 'other', os.path.basename(p))
        os.utime(p, ns=(10 ** 18, 10 ** 18))
        a.mail_take_spool()
        need(titles(a) == ['first', 'other'], f'mailbox {titles(a)} (want first and other)')
        a.fail_save = False
        a.mail_take_spool()
        need(titles(a) == ['first', 'other'] and not left(proc), f'mailbox {titles(a)}, {left(proc)} files left')

    def older_save():
        proc = fresh('race')
        a_there, b_done, got = threading.Event(), threading.Event(), []

        class Gate:
            """save_lock that lets the second caller through first."""
            def __init__(self):
                self.lock = threading.Lock()

            def acquire(self, *a, **k):
                if threading.current_thread().name == 'A':
                    a_there.set()
                    b_done.wait(10)
                return self.lock.acquire(*a, **k)

            def release(self):
                self.lock.release()
                if threading.current_thread().name == 'B':
                    b_done.set()

            def __enter__(self):
                self.acquire()

            def __exit__(self, *a):
                self.release()

        class F(agentsave.SaveMixin):
            def media_gc(self):
                pass
        f = F()
        f.proc, f.cv, f.save_lock = proc, threading.Condition(threading.RLock()), Gate()
        f.n = f.llm_timeout = 0
        f.llm = f.cwd_set = f.original = f.stalled = f.round = f.forked = None
        f.system, f.history, f.tools, f.descs, f.hooks, f.usage, f.answers = '', ['old'], {}, {}, {}, {}, {}
        f.parked, f.retryq, f.inbox, f.known, f.heard = [], [], [], set(), set()

        def save():
            try:
                f.save()
            except BaseException as e:
                got.append(repr(e))
        a, b = threading.Thread(target=save, name='A', daemon=True), threading.Thread(target=save, name='B', daemon=True)
        a.start()
        need(a_there.wait(10), f'the first save never came to save_lock {got}')
        with f.cv:
            f.history = ['old', 'new']
        b.start()
        b.join(15)
        a.join(15)
        need(not got and not a.is_alive() and not b.is_alive(), f'save did not end: {got}')
        with open(os.path.join(proc, 'agent', 'save.json')) as fh:
            h = json.load(fh)['history']
        need(h == ['old', 'new'], f'on disk at the end: the older snapshot, history {h}')

    def refused():
        proc = fresh('refused')
        with open(put(proc, 1, 'x'), 'w') as f:
            f.write('[]')
        put(proc, 2, 'good')
        a = Agent(proc)
        a.door_note = lambda *x: None
        del a.mail['box'][:]
        a.mail.pop('taken', None)      # as an older save.json: no such key
        a.mail_take_spool()
        need(titles(a) == ['good'] and not left(proc), f'mailbox {titles(a)}, {left(proc)} files left')

    def show_words():
        from mailspool import field, field_key
        for k in ('', ' a', 'a ', 'from: /x', 'a"b', 'n', 'dir', 're letter', 'a\x7fb', 'a\u2028b', 'a\u0085b'):
            j = field_key(k)
            need(j != k and json.loads(j) == k and len(j.splitlines()) == 1, f'key {k!r} is shown as {j!r}')
        plain = ['status', 'not_done', 'two words', '\u984c']
        need([field_key(k) for k in plain] == plain, 'an ordinary key changed')
        need(field('a: "b"') == 'a: "b"' and field({'k': [1, '\u00e9']}) == '{"k": [1, "\u00e9"]}', 'an ordinary value changed')
        v = {'k\x9b': 'a\u2029\x7f\n'}
        need(json.loads(field(v)) == v and len(field(v).splitlines()) == 1 and '\x7f' not in field(v), f'shown as {field(v)!r}')

    for name, fn in (('refused-letter-goes-at-once', refused), ('show-keys-and-values', show_words),
                     ('saved-before-first-delete', save_before_delete), ('200-letters-at-most-2-saves', one_save_a_batch),
                     ('cut-at-first-delete', cut(1)), ('cut-at-second-delete', cut(2)), ('cut-then-full-box-files-go', cut(1, True)),
                     ('failed-save-keeps-files', save_fails), ('same-name-other-file-taken', same_name), ('older-save-does-not-win', older_save)):
        try:
            fn()
            print(f'PASS {name}', flush=True)
        except BaseException as e:      # a check that dies is a FAIL, the rest go on
            print(f'FAIL {name}\n  | {type(e).__name__}: {str(e)[:300]}', flush=True)
            traceback.print_exc()
        finally:
            os.unlink = real_unlink
    print('done')
    return 0


if __name__ == '__main__':
    what, args = sys.argv[1], sys.argv[2:]
    if what == 'unit':
        sys.exit(unit(*args))
    if what == 'kill':
        sys.exit(kill(args[0], args[1], args[2], int(args[3])))
    sys.exit(once(args[0], args[1], int(args[2])) if what == 'once' else numbers(args[0]))
